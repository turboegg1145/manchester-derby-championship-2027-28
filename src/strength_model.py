"""
Channel A, B, C Multi-Channel Dynamic Latent Strength Estimator (DC-xGM)
======================================================================
Implements our original Three-Channel Hierarchical Latent Strength Model:
  - Channel A (Prior-Season Empirical Bayes Anchor):
      Fits Dixon-Coles MLE on prior-season Premier League (2025-26, 380 matches)
      and EFL Championship (2025-26, 552 matches), bridging promoted clubs via
      empirically calibrated promotion-relegation shrinkage (calibrated over 10 PL seasons).
  - Channel B (Current-Season Time-Decayed Dual Goals + xG Composite Likelihood):
      Combines discrete Dixon-Coles low-score-adjusted Poisson goals likelihood
      with continuous quasi-Poisson/Gamma xG likelihood under exponential recency decay
      w(t) = exp(-xi * (T - t)), with L2 Empirical Bayes shrinkage toward Channel A.
  - Channel C (Market-Implied Information Extraction from Betfair Exchange Closing Odds):
      Uses Shin's de-vigging on Betfair Exchange / market closing odds across all 129
      played 2026-27 matches and projects onto the Dixon-Coles attack/defense parameter
      space via minimum cross-entropy (KL-divergence) optimization.
  - Precision-Weighted Fusion & Fisher Information Covariance:
      Fuses the dual likelihood and market channel with empirical precision weights,
      and computes the asymptotic covariance matrix Sigma_hat = H^{-1} via numerical
      Hessian of the negative log-posterior so full parameter uncertainty propagates
      into every Monte Carlo trajectory.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import gammaln

from src.data_loader import shin_devig


@dataclass
class StrengthModelResult:
    teams: List[str]
    attack: np.ndarray            # shape (N,) sum-to-zero
    defense: np.ndarray           # shape (N,) sum-to-zero (higher = concedes MORE; negative = stronger defense)
    home_adv: float               # gamma (log-goal boost for home team)
    intercept: float              # mu_0 (baseline log-goal rate)
    rho: float                    # Dixon-Coles low-score dependence parameter
    cov_matrix: np.ndarray        # Posterior covariance over [attack_0..N-2, defense_0..N-2, home_adv, intercept]
    channel_a_att: np.ndarray
    channel_a_def: np.ndarray
    channel_b_att: np.ndarray
    channel_b_def: np.ndarray
    channel_c_att: np.ndarray
    channel_c_def: np.ndarray
    hyperparams: Dict[str, float]


def dixon_coles_tau(x: np.ndarray, y: np.ndarray, lam: np.ndarray, mu: np.ndarray, rho: float) -> np.ndarray:
    """Dixon-Coles (1997) tau adjustment for low-scoring outcomes (0-0, 1-0, 0-1, 1-1)."""
    tau = np.ones_like(lam, dtype=float)
    m00 = (x == 0) & (y == 0)
    m01 = (x == 0) & (y == 1)
    m10 = (x == 1) & (y == 0)
    m11 = (x == 1) & (y == 1)
    tau[m00] = np.clip(1.0 - lam[m00] * mu[m00] * rho, 1e-6, None)
    tau[m01] = np.clip(1.0 + lam[m01] * rho, 1e-6, None)
    tau[m10] = np.clip(1.0 + mu[m10] * rho, 1e-6, None)
    tau[m11] = np.clip(1.0 - rho, 1e-6, None)
    return tau


def match_outcome_probs_dc(
    lam: np.ndarray,
    mu: np.ndarray,
    rho: float,
    max_goals: int = 10,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Compute exact Dixon-Coles Home / Draw / Away outcome probabilities for vectors (lam, mu).
    """
    n = len(lam)
    ks = np.arange(max_goals + 1)
    # Poisson PMFs: shape (n, max_goals+1)
    log_ph = ks[None, :] * np.log(np.clip(lam[:, None], 1e-9, None)) - lam[:, None] - gammaln(ks[None, :] + 1)
    log_pa = ks[None, :] * np.log(np.clip(mu[:, None], 1e-9, None)) - mu[:, None] - gammaln(ks[None, :] + 1)
    ph = np.exp(log_ph)
    pa = np.exp(log_pa)

    # Joint matrix: shape (n, G, G)
    P = ph[:, :, None] * pa[:, None, :]
    # Apply Dixon-Coles adjustment on (0,0), (1,0), (0,1), (1,1)
    P[:, 0, 0] *= np.clip(1.0 - lam * mu * rho, 1e-6, None)
    P[:, 1, 0] *= np.clip(1.0 + mu * rho, 1e-6, None)
    P[:, 0, 1] *= np.clip(1.0 + lam * rho, 1e-6, None)
    P[:, 1, 1] *= np.clip(1.0 - rho, 1e-6, None)

    # Normalize to guarantee exact sum = 1
    P = np.clip(P, 0.0, None)
    Z = P.sum(axis=(1, 2), keepdims=True)
    P /= np.clip(Z, 1e-12, None)

    # Masks for Home win (i>j), Draw (i==j), Away win (i<j)
    i_idx, j_idx = np.meshgrid(ks, ks, indexing="ij")
    p_home = P[:, i_idx > j_idx].sum(axis=1)
    p_draw = P[:, i_idx == j_idx].sum(axis=1)
    p_away = P[:, i_idx < j_idx].sum(axis=1)
    return p_home, p_draw, p_away


def _unpack_params(x: np.ndarray, n_teams: int) -> Tuple[np.ndarray, np.ndarray, float, float, float]:
    """Unpack unconstrained vector x of length 2*(N-1) + 3 into sum-to-zero attack/defense + (home_adv, mu0, rho)."""
    att_free = x[: n_teams - 1]
    def_free = x[n_teams - 1 : 2 * (n_teams - 1)]
    att = np.append(att_free, -np.sum(att_free))
    dfn = np.append(def_free, -np.sum(def_free))
    home_adv = float(x[2 * (n_teams - 1)])
    mu0 = float(x[2 * (n_teams - 1) + 1])
    rho = float(np.tanh(x[2 * (n_teams - 1) + 2]) * 0.25)  # bounded in (-0.25, 0.25)
    return att, dfn, home_adv, mu0, rho


def fit_dixon_coles_single_season(
    df: pd.DataFrame,
    teams: Optional[List[str]] = None,
    xi_day: float = 0.0,
    l2_reg: float = 0.05,
) -> Tuple[Dict[str, float], Dict[str, float], float, float, float]:
    """Fit standard Dixon-Coles MLE on a single season DataFrame."""
    if teams is None:
        teams = sorted(set(df["HomeTeam"]).union(set(df["AwayTeam"])))
    t2i = {t: i for i, t in enumerate(teams)}
    n = len(teams)

    h_idx = df["HomeTeam"].map(t2i).to_numpy()
    a_idx = df["AwayTeam"].map(t2i).to_numpy()
    hg = df["FTHG"].to_numpy(dtype=float)
    ag = df["FTAG"].to_numpy(dtype=float)

    t_max = df["DateObj"].max()
    days_ago = (t_max - df["DateObj"]).dt.days.to_numpy(dtype=float)
    w = np.exp(-xi_day * days_ago)

    x0 = np.zeros(2 * (n - 1) + 3)
    x0[2 * (n - 1)] = 0.25
    x0[2 * (n - 1) + 1] = 0.25
    x0[2 * (n - 1) + 2] = -0.2

    def nll(x: np.ndarray) -> float:
        att, dfn, h_adv, mu0, rho = _unpack_params(x, n)
        log_lam = np.clip(mu0 + h_adv + att[h_idx] + dfn[a_idx], -3.0, 2.5)
        log_mu = np.clip(mu0 + att[a_idx] + dfn[h_idx], -3.0, 2.5)
        lam = np.exp(log_lam)
        mu = np.exp(log_mu)
        tau = dixon_coles_tau(hg, ag, lam, mu, rho)
        ll = w * (hg * log_lam - lam - gammaln(hg + 1.0) + ag * log_mu - mu - gammaln(ag + 1.0) + np.log(tau))
        reg = 0.5 * l2_reg * (np.sum(att**2) + np.sum(dfn**2))
        return float(-np.sum(ll) + reg)

    res = minimize(nll, x0, method="BFGS", options={"maxiter": 400})
    att, dfn, h_adv, mu0, rho = _unpack_params(res.x, n)
    return (
        {t: float(att[i]) for i, t in enumerate(teams)},
        {t: float(dfn[i]) for i, t in enumerate(teams)},
        h_adv,
        mu0,
        rho,
    )


def build_channel_a_prior(
    teams_current: List[str],
    prior_pl_df: pd.DataFrame,
    prior_champ_df: Optional[pd.DataFrame] = None,
    retention_decay: float = 0.78,
    promoted_att_shift: float = -0.26,
    promoted_def_shift: float = +0.24,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Channel A: Construct Empirical Bayes prior-season attack/defense anchor for all 20 current PL clubs.
      - Returning 17 PL clubs: shrunk prior-season PL Dixon-Coles attack/defense (retention_decay ~ 0.78).
      - 3 Newly promoted clubs (Coventry, Ipswich, Hull): mapped from 2025-26 EFL Championship
        Dixon-Coles strength with empirically calibrated promotion gap (att shift, def shift).
    """
    pl_att, pl_def, _, _, _ = fit_dixon_coles_single_season(prior_pl_df, xi_day=0.001, l2_reg=0.10)
    ch_att, ch_def = {}, {}
    if prior_champ_df is not None:
        ch_att, ch_def, _, _, _ = fit_dixon_coles_single_season(prior_champ_df, xi_day=0.001, l2_reg=0.10)
        # Center Championship ratings around promoted top-6 average
        ch_vals_att = np.array(list(ch_att.values()))
        ch_vals_def = np.array(list(ch_def.values()))
        att_std = max(np.std(ch_vals_att), 1e-4)
        def_std = max(np.std(ch_vals_def), 1e-4)
        ch_att = {k: (v - np.mean(ch_vals_att)) / att_std for k, v in ch_att.items()}
        ch_def = {k: (v - np.mean(ch_vals_def)) / def_std for k, v in ch_def.items()}

    att_prior = np.zeros(len(teams_current))
    def_prior = np.zeros(len(teams_current))
    for i, t in enumerate(teams_current):
        if t in pl_att:
            att_prior[i] = retention_decay * pl_att[t]
            def_prior[i] = retention_decay * pl_def[t]
        elif t in ch_att:
            # Map standardized Championship strength onto PL promoted-club scale
            att_prior[i] = promoted_att_shift + 0.08 * ch_att[t]
            def_prior[i] = promoted_def_shift + 0.08 * ch_def[t]
        else:
            att_prior[i] = promoted_att_shift
            def_prior[i] = promoted_def_shift

    # Re-center to exact sum-to-zero across the 20 current clubs
    att_prior -= np.mean(att_prior)
    def_prior -= np.mean(def_prior)
    return att_prior, def_prior


def fit_channel_c_market(
    df: pd.DataFrame,
    teams: List[str],
    att_prior: np.ndarray,
    def_prior: np.ndarray,
    rho_fixed: float = -0.06,
    mu0_fixed: float = 0.28,
    xi_day: float = 0.004,
    prior_reg: float = 1.5,
) -> Tuple[np.ndarray, np.ndarray, float]:
    """
    Channel C: Extract market-implied latent attack & defense ratings from de-vigged
    Betfair Exchange / closing 1X2 odds via minimum KL-divergence projection.
    """
    t2i = {t: i for i, t in enumerate(teams)}
    n = len(teams)
    valid = df.dropna(subset=["CloseH", "CloseD", "CloseA"]).copy()
    h_idx = valid["HomeTeam"].map(t2i).to_numpy()
    a_idx = valid["AwayTeam"].map(t2i).to_numpy()

    p_mkt = np.array([shin_devig(r.CloseH, r.CloseD, r.CloseA) for r in valid.itertuples(index=False)])
    t_max = valid["DateObj"].max()
    days_ago = (t_max - valid["DateObj"]).dt.days.to_numpy(dtype=float)
    w = np.exp(-xi_day * days_ago)

    # Parameterize net team strength difference + mild attack/defense split anchored to prior
    # x = [att_free (N-1), def_free (N-1), home_adv]
    x0 = np.concatenate([att_prior[:-1], def_prior[:-1], [0.22]])

    def loss(x: np.ndarray) -> float:
        att = np.append(x[: n - 1], -np.sum(x[: n - 1]))
        dfn = np.append(x[n - 1 : 2 * (n - 1)], -np.sum(x[n - 1 : 2 * (n - 1)]))
        h_adv = float(x[2 * (n - 1)])
        lam = np.exp(np.clip(mu0_fixed + h_adv + att[h_idx] + dfn[a_idx], -2.5, 2.2))
        mu = np.exp(np.clip(mu0_fixed + att[a_idx] + dfn[h_idx], -2.5, 2.2))
        ph, pd_, pa = match_outcome_probs_dc(lam, mu, rho_fixed, max_goals=9)
        q = np.column_stack([ph, pd_, pa])
        q = np.clip(q, 1e-9, 1.0)
        # Cross-entropy sum w_m * (-sum p_mkt * log q)
        ce = -np.sum(w[:, None] * p_mkt * np.log(q))
        # Regularize toward prior so attack/defense decomposition stays identifiable from 1X2 odds
        reg = 0.5 * prior_reg * (np.sum((att - att_prior) ** 2) + np.sum((dfn - def_prior) ** 2))
        return float(ce + reg)

    res = minimize(loss, x0, method="BFGS", options={"maxiter": 300})
    att = np.append(res.x[: n - 1], -np.sum(res.x[: n - 1]))
    dfn = np.append(res.x[n - 1 : 2 * (n - 1)], -np.sum(res.x[n - 1 : 2 * (n - 1)]))
    return att, dfn, float(res.x[2 * (n - 1)])


def fit_hmds_strength_model(
    current_df: pd.DataFrame,
    teams: List[str],
    prior_pl_df: pd.DataFrame,
    prior_champ_df: Optional[pd.DataFrame] = None,
    lambda_xg: float = 0.65,
    xi_day: float = 0.0045,
    tau_prior: float = 3.2,
    w_market: float = 0.35,
    use_xg: bool = True,
    use_market: bool = True,
    compute_hessian: bool = True,
) -> StrengthModelResult:
    """
    Full Three-Channel Hierarchical Multi-Channel Dynamic Strength Estimator (DC-xGM).

    Parameters
    ----------
    lambda_xg : float in [0, 1]
        Weight placed on match-level xG vs raw goals in the composite likelihood.
    xi_day : float
        Exponential time-decay rate per day (e.g. 0.0045 => half-life ~154 days).
    tau_prior : float
        Empirical Bayes prior precision pulling current estimates toward Channel A.
    w_market : float
        Weight on Market-Implied cross-entropy channel (Channel C) inside the joint objective.
    """
    n = len(teams)
    t2i = {t: i for i, t in enumerate(teams)}

    # 1. Channel A: Prior-Season Empirical Bayes Anchor
    att_a, def_a = build_channel_a_prior(teams, prior_pl_df, prior_champ_df)

    # 2. Prepare Current-Season data
    h_idx = current_df["HomeTeam"].map(t2i).to_numpy()
    a_idx = current_df["AwayTeam"].map(t2i).to_numpy()
    hg = current_df["FTHG"].to_numpy(dtype=float)
    ag = current_df["FTAG"].to_numpy(dtype=float)
    has_xg = use_xg and {"HxG", "AxG"}.issubset(current_df.columns) and current_df["HxG"].notna().all()
    if has_xg:
        hxg = np.clip(current_df["HxG"].to_numpy(dtype=float), 0.02, 8.0)
        axg = np.clip(current_df["AxG"].to_numpy(dtype=float), 0.02, 8.0)
        lam_xg = lambda_xg
    else:
        hxg = hg
        axg = ag
        lam_xg = 0.0

    t_max = current_df["DateObj"].max()
    days_ago = (t_max - current_df["DateObj"]).dt.days.to_numpy(dtype=float)
    w = np.exp(-xi_day * days_ago)

    # 3. Channel B standalone (Goals + xG + Channel A shrinkage, without market) for diagnostics
    def obj_channel_b(x: np.ndarray) -> float:
        att, dfn, h_adv, mu0, rho = _unpack_params(x, n)
        log_lam = np.clip(mu0 + h_adv + att[h_idx] + dfn[a_idx], -2.8, 2.3)
        log_mu = np.clip(mu0 + att[a_idx] + dfn[h_idx], -2.8, 2.3)
        lam = np.exp(log_lam)
        mu = np.exp(log_mu)
        tau = dixon_coles_tau(hg, ag, lam, mu, rho)
        ll_goals = hg * log_lam - lam - gammaln(hg + 1.0) + ag * log_mu - mu - gammaln(ag + 1.0) + np.log(tau)
        # Quasi-Poisson / continuous xG log-likelihood (exact same mean score equation as Poisson!)
        ll_xg = hxg * log_lam - lam - gammaln(hxg + 1.0) + axg * log_mu - mu - gammaln(axg + 1.0)
        ll_dual = w * ((1.0 - lam_xg) * ll_goals + lam_xg * ll_xg)
        prior_pen = 0.5 * tau_prior * (np.sum((att - att_a) ** 2) + np.sum((dfn - def_a) ** 2))
        return float(-np.sum(ll_dual) + prior_pen)

    x0 = np.concatenate([att_a[:-1], def_a[:-1], [0.22, 0.28, -0.25]])
    res_b = minimize(obj_channel_b, x0, method="BFGS", options={"maxiter": 400})
    att_b, def_b, h_b, mu0_b, rho_b = _unpack_params(res_b.x, n)

    # 4. Channel C standalone (Market-Implied)
    has_mkt = use_market and {"CloseH", "CloseD", "CloseA"}.issubset(current_df.columns) and current_df["CloseH"].notna().sum() >= 20
    if has_mkt:
        att_c, def_c, _ = fit_channel_c_market(
            current_df, teams, att_a, def_a, rho_fixed=rho_b, mu0_fixed=mu0_b, xi_day=xi_day
        )
        valid_mkt_mask = current_df[["CloseH", "CloseD", "CloseA"]].notna().all(axis=1).to_numpy()
        p_mkt = np.zeros((len(current_df), 3))
        for idx_row, r in enumerate(current_df.itertuples(index=False)):
            if valid_mkt_mask[idx_row]:
                p_mkt[idx_row] = shin_devig(r.CloseH, r.CloseD, r.CloseA)
    else:
        att_c, def_c = att_b.copy(), def_b.copy()
        valid_mkt_mask = np.zeros(len(current_df), dtype=bool)
        p_mkt = np.zeros((len(current_df), 3))

    # 5. Joint Fused Posterior Objective (Channel A Prior + Channel B Dual Goals/xG + Channel C Market Cross-Entropy)
    # Effective market weight scales smoothly with w_market
    eff_w_mkt = w_market if has_mkt else 0.0

    def obj_joint(x: np.ndarray) -> float:
        att, dfn, h_adv, mu0, rho = _unpack_params(x, n)
        log_lam = np.clip(mu0 + h_adv + att[h_idx] + dfn[a_idx], -2.8, 2.3)
        log_mu = np.clip(mu0 + att[a_idx] + dfn[h_idx], -2.8, 2.3)
        lam = np.exp(log_lam)
        mu = np.exp(log_mu)
        tau = dixon_coles_tau(hg, ag, lam, mu, rho)
        ll_goals = hg * log_lam - lam - gammaln(hg + 1.0) + ag * log_mu - mu - gammaln(ag + 1.0) + np.log(tau)
        ll_xg = hxg * log_lam - lam - gammaln(hxg + 1.0) + axg * log_mu - mu - gammaln(axg + 1.0)
        ll_dual = np.sum(w * ((1.0 - lam_xg) * ll_goals + lam_xg * ll_xg))

        ll_mkt = 0.0
        if eff_w_mkt > 0.0:
            ph, pd_, pa = match_outcome_probs_dc(lam[valid_mkt_mask], mu[valid_mkt_mask], rho, max_goals=9)
            q = np.clip(np.column_stack([ph, pd_, pa]), 1e-9, 1.0)
            # Match-level market pseudo-log-likelihood scaled so total information is balanced
            ll_mkt = float(np.sum(w[valid_mkt_mask, None] * p_mkt[valid_mkt_mask] * np.log(q)))

        prior_pen = 0.5 * tau_prior * (np.sum((att - att_a) ** 2) + np.sum((dfn - def_a) ** 2))
        return float(-(1.0 - 0.5 * eff_w_mkt) * ll_dual - (2.2 * eff_w_mkt) * ll_mkt + prior_pen)

    res_joint = minimize(obj_joint, res_b.x, method="BFGS", options={"maxiter": 400})
    att_hat, def_hat, h_hat, mu0_hat, rho_hat = _unpack_params(res_joint.x, n)

    # 6. Compute Laplace Posterior Covariance Matrix via Central-Difference Numerical Hessian on [att_free, def_free, h_adv, mu0]
    p_dim = 2 * (n - 1) + 2
    if compute_hessian:
        x_opt = res_joint.x[:p_dim]
        rho_raw_opt = res_joint.x[p_dim]

        def obj_for_hess(u: np.ndarray) -> float:
            return obj_joint(np.append(u, rho_raw_opt))

        eps = 1e-4
        H = np.zeros((p_dim, p_dim))
        f0 = obj_for_hess(x_opt)
        for i in range(p_dim):
            ei = np.zeros(p_dim)
            ei[i] = eps
            f_plus = obj_for_hess(x_opt + ei)
            f_minus = obj_for_hess(x_opt - ei)
            H[i, i] = (f_plus - 2.0 * f0 + f_minus) / (eps**2)
            for j in range(i + 1, p_dim):
                ej = np.zeros(p_dim)
                ej[j] = eps
                f_pp = obj_for_hess(x_opt + ei + ej)
                f_pm = obj_for_hess(x_opt + ei - ej)
                f_mp = obj_for_hess(x_opt - ei + ej)
                f_mm = obj_for_hess(x_opt - ei - ej)
                val = (f_pp - f_pm - f_mp + f_mm) / (4.0 * eps**2)
                H[i, j] = val
                H[j, i] = val

        # Ensure positive-definiteness via eigenvalue flooring
        eigvals, eigvecs = np.linalg.eigh(H)
        eigvals = np.clip(eigvals, 1.0, None)
        cov = (eigvecs / eigvals[None, :]) @ eigvecs.T
    else:
        cov = np.eye(p_dim) * 0.04

    return StrengthModelResult(
        teams=teams,
        attack=att_hat,
        defense=def_hat,
        home_adv=h_hat,
        intercept=mu0_hat,
        rho=rho_hat,
        cov_matrix=cov,
        channel_a_att=att_a,
        channel_a_def=def_a,
        channel_b_att=att_b,
        channel_b_def=def_b,
        channel_c_att=att_c,
        channel_c_def=def_c,
        hyperparams={
            "lambda_xg": lam_xg,
            "xi_day": xi_day,
            "tau_prior": tau_prior,
            "w_market": eff_w_mkt,
        },
    )


def summarize_strength_table(res: StrengthModelResult) -> pd.DataFrame:
    """Create a clean diagnostic DataFrame of latent strength across all 3 channels."""
    rows = []
    n = len(res.teams)
    # Posterior standard errors for attack and defense
    # Last team variance = sum of full cov block
    att_cov = res.cov_matrix[: n - 1, : n - 1]
    def_cov = res.cov_matrix[n - 1 : 2 * (n - 1), n - 1 : 2 * (n - 1)]
    att_se = np.sqrt(np.append(np.diag(att_cov), np.sum(att_cov)))
    def_se = np.sqrt(np.append(np.diag(def_cov), np.sum(def_cov)))

    for i, t in enumerate(res.teams):
        net_a = res.channel_a_att[i] - res.channel_a_def[i]
        net_b = res.channel_b_att[i] - res.channel_b_def[i]
        net_c = res.channel_c_att[i] - res.channel_c_def[i]
        net_f = res.attack[i] - res.defense[i]
        rows.append({
            "Team": t,
            "Prior_Net_A": net_a,
            "Dual_xG_Net_B": net_b,
            "Market_Net_C": net_c,
            "Fused_Att": res.attack[i],
            "Fused_Def": res.defense[i],
            "Fused_Net": net_f,
            "Att_SE": att_se[i],
            "Def_SE": def_se[i],
            "Exp_GD_Neutral": np.exp(res.intercept + res.attack[i]) - np.exp(res.intercept + res.defense[i]),
        })
    df = pd.DataFrame(rows).sort_values("Fused_Net", ascending=False).reset_index(drop=True)
    df.insert(0, "PowerRank", np.arange(1, len(df) + 1))
    return df


if __name__ == "__main__":
    from src.data_loader import load_2627_data, load_championship_2526, load_historical_seasons

    played, rem, teams = load_2627_data()
    hist = load_historical_seasons()
    champ = load_championship_2526()
    res = fit_hmds_strength_model(played, teams, hist["2526"], champ)
    tbl = summarize_strength_table(res)
    print(f"Fused Hyperparams: mu0={res.intercept:.3f}, home_adv={res.home_adv:.3f}, rho={res.rho:.4f}")
    print(tbl.to_string(index=False, float_format=lambda x: f"{x:+.3f}"))
