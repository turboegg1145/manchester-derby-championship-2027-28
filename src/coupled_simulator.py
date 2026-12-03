"""
Coupled Season & Regulatory Monte Carlo Simulator (HMDS-JRLM Core Engine)
=========================================================================
Simulates N = 100,000 joint trajectories of the remaining 251 fixtures of the
2026-27 Premier League season coupled with Manchester City's SML-SP regulatory
process.

Key Structural Features:
  1. Full Posterior Parameter Propagation:
       Draws (attack, defense, home_adv, intercept) ~ N(theta_hat, Sigma_hat)
       from the Fisher/Laplace covariance matrix.
  2. Chronological AR(1) Dynamic Form Innovations across 25 remaining matchweeks
     (captures mid-season momentum, injury clusters, and winter transfer window).
  3. Structural Regime Shocks:
       - Manchester United post-Carrick / Pochettino managerial regime shift
         Delta_mgr ~ N(mu_mgr, sigma_mgr^2).
       - Manchester City state-dependent post-appeal morale & January exodus
         shock applied chronologically only to City matches played after T_appeal.
  4. Exact Dixon-Coles Correlated Bivariate Scoreline Sampling for all 251
     remaining fixtures in chronological order (including Matchweek 30 Etihad
     Manchester Derby on 20 March 2027).
  5. Exact Premier League Tie-Breaking (Points -> GD -> GF) and Explicit
     3-Slot Relegation Crowding Decomposition (Independence Bias Ratio &
     Conditional Crowding Factor kappa_crowd).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from src.data_loader import build_league_table
from src.regulatory_model import (
    RegulatoryConfig,
    RegulatoryDraw,
    sample_regulatory_trajectories,
    summarize_regulatory_draw,
)
from src.strength_model import StrengthModelResult


@dataclass
class SimulationConfig:
    n_sims: int = 100_000
    seed: int = 20261203
    use_param_uncertainty: bool = True
    param_uncertainty_scale: float = 0.85   # mild shrinkage to avoid double-counting with AR(1) drift
    ar1_phi: float = 0.88                   # weekly persistence of latent form drift
    ar1_sigma: float = 0.045                # weekly form innovation SD (log-goal scale)
    # Man United Pochettino managerial regime shift (appointed 18 Nov 2026)
    mun_mgr_mean: float = 0.03              # slight expected positive regression/organization bounce
    mun_mgr_sd: float = 0.11                # substantial two-sided uncertainty (bounce vs continued collapse)
    # Reference date for chronological shock timing
    ref_date: str = "2026-12-03"


def _sample_dixon_coles_scores(
    lam: np.ndarray,
    mu: np.ndarray,
    rho: float,
    rng: np.random.Generator,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Fast vectorized exact sampling from Dixon-Coles adjusted bivariate Poisson.
    Draws independent Poisson(lam), Poisson(mu), then applies exact rejection/re-weighting
    correction on the low-score cell {(0,0), (1,0), (0,1), (1,1)} in O(N) time.
    """
    hg = rng.poisson(lam)
    ag = rng.poisson(mu)
    if abs(rho) < 1e-6:
        return hg, ag

    # Exact low-score block adjustment via direct categorical sampling inside {(0,0),(1,0),(0,1),(1,1)}
    low_mask = (hg <= 1) & (ag <= 1)
    if not np.any(low_mask):
        return hg, ag

    l_m = lam[low_mask]
    m_m = mu[low_mask]
    # Unadjusted relative weights inside the 2x2 low-score block
    w00 = np.clip(1.0 - l_m * m_m * rho, 1e-6, None)
    w10 = l_m * np.clip(1.0 + m_m * rho, 1e-6, None)
    w01 = m_m * np.clip(1.0 + l_m * rho, 1e-6, None)
    w11 = l_m * m_m * np.clip(1.0 - rho, 1e-6, None)
    tot = w00 + w10 + w01 + w11
    c0 = w00 / tot
    c1 = (w00 + w10) / tot
    c2 = (w00 + w10 + w01) / tot

    u = rng.random(len(l_m))
    new_hg = np.where(u < c0, 0, np.where(u < c1, 1, np.where(u < c2, 0, 1)))
    new_ag = np.where(u < c0, 0, np.where(u < c1, 0, np.where(u < c2, 1, 1)))
    hg[low_mask] = new_hg
    ag[low_mask] = new_ag
    return hg, ag


@dataclass
class SimulationOutput:
    scenario_name: str
    n_sims: int
    teams: List[str]
    # Per-team summary DataFrame
    team_summary: pd.DataFrame
    # Key Manchester Derby & Crowding metrics
    metrics: Dict[str, float]
    # Raw distributions for downstream plotting (subsampled or full)
    mci_final_pts: np.ndarray
    mun_final_pts: np.ndarray
    mci_final_rank: np.ndarray
    mun_final_rank: np.ndarray
    mci_in_champ: np.ndarray
    mun_in_champ: np.ndarray
    derby_in_champ: np.ndarray
    pts_17th: np.ndarray
    pts_18th: np.ndarray
    reg_summary: Dict[str, float]


def run_coupled_simulation(
    played_df: pd.DataFrame,
    remaining_df: pd.DataFrame,
    strength: StrengthModelResult,
    reg_cfg: RegulatoryConfig,
    sim_cfg: SimulationConfig = SimulationConfig(),
    fixed_mci_deduction: Optional[int] = None,
) -> SimulationOutput:
    """
    Run N vectorized coupled trajectories of remaining 251 fixtures + Man City SML-SP.
    If fixed_mci_deduction is provided (int), overrides stochastic regulatory deduction
    with an exact deterministic deduction (used for the crowding/response curve).
    """
    rng = np.random.default_rng(sim_cfg.seed)
    n_sims = sim_cfg.n_sims
    teams = strength.teams
    n_teams = len(teams)
    t2i = {t: i for i, t in enumerate(teams)}
    i_mci = t2i["Man City"]
    i_mun = t2i["Man United"]

    # 1. Baseline standings from the 129 played matches
    base_tbl = build_league_table(played_df, teams).set_index("Team")
    init_pts = np.array([int(base_tbl.loc[t, "Pts"]) for t in teams], dtype=np.int32)
    init_gf = np.array([int(base_tbl.loc[t, "GF"]) for t in teams], dtype=np.int32)
    init_ga = np.array([int(base_tbl.loc[t, "GA"]) for t in teams], dtype=np.int32)

    # 2. Sample latent strength parameters from Laplace posterior
    p_dim = 2 * (n_teams - 1) + 2
    mean_vec = np.concatenate([
        strength.attack[:-1],
        strength.defense[:-1],
        [strength.home_adv, strength.intercept],
    ])
    if sim_cfg.use_param_uncertainty:
        cov_scaled = (sim_cfg.param_uncertainty_scale**2) * strength.cov_matrix
        # Cholesky with tiny jitter for numerical safety
        L = np.linalg.cholesky(cov_scaled + 1e-8 * np.eye(p_dim))
        draws = mean_vec[None, :] + rng.standard_normal((n_sims, p_dim)) @ L.T
    else:
        draws = np.repeat(mean_vec[None, :], n_sims, axis=0)

    att_free = draws[:, : n_teams - 1]
    def_free = draws[:, n_teams - 1 : 2 * (n_teams - 1)]
    att = np.column_stack([att_free, -att_free.sum(axis=1)])   # shape (n_sims, 20)
    dfn = np.column_stack([def_free, -def_free.sum(axis=1)])   # shape (n_sims, 20)
    h_adv = draws[:, 2 * (n_teams - 1)]                        # shape (n_sims,)
    mu0 = draws[:, 2 * (n_teams - 1) + 1]                      # shape (n_sims,)
    rho = strength.rho

    # Apply Manchester United Pochettino managerial regime shift (splits evenly between att & -def)
    if sim_cfg.mun_mgr_sd > 0 or abs(sim_cfg.mun_mgr_mean) > 0:
        mgr_shift = rng.normal(sim_cfg.mun_mgr_mean, sim_cfg.mun_mgr_sd, size=n_sims)
        att[:, i_mun] += 0.5 * mgr_shift
        dfn[:, i_mun] -= 0.5 * mgr_shift

    # 3. Sample regulatory trajectories (or apply deterministic deduction)
    if fixed_mci_deduction is None:
        reg_draw = sample_regulatory_trajectories(n_sims, reg_cfg, rng)
        reg_sum = summarize_regulatory_draw(reg_draw)
    else:
        reg_draw = RegulatoryDraw(
            appeal_outcome=np.zeros(n_sims, dtype=int) if fixed_mci_deduction > 0 else np.full(n_sims, 2, dtype=int),
            t_appeal_days=np.full(n_sims, 50.0),
            t_total_days=np.full(n_sims, 120.0),
            enforced_2627=np.full(n_sims, fixed_mci_deduction > 0, dtype=bool),
            modality=np.full(n_sims, 1 if fixed_mci_deduction > 0 else 0, dtype=int),
            deduction_2627=np.full(n_sims, int(fixed_mci_deduction), dtype=int),
            expelled_to_champ=np.zeros(n_sims, dtype=bool),
            expelled_below_champ=np.zeros(n_sims, dtype=bool),
            morale_shock=np.zeros(n_sims, dtype=float),
        )
        reg_sum = {"Fixed_Deduction": float(fixed_mci_deduction)}

    # 4. Prepare chronological remaining fixtures grouped by RoundNumber for AR(1) form evolution
    rem = remaining_df.copy()
    ref_ts = pd.Timestamp(sim_cfg.ref_date, tz="UTC")
    rem["DaysFromRef"] = (rem["DateUtc"] - ref_ts).dt.total_seconds() / 86400.0
    rem["H_idx"] = rem["HomeTeam"].map(t2i).astype(int)
    rem["A_idx"] = rem["AwayTeam"].map(t2i).astype(int)

    pts = np.broadcast_to(init_pts[None, :], (n_sims, n_teams)).copy()
    gf = np.broadcast_to(init_gf[None, :], (n_sims, n_teams)).copy()
    ga = np.broadcast_to(init_ga[None, :], (n_sims, n_teams)).copy()

    # Dynamic AR(1) team form drift (initialized at 0)
    form = np.zeros((n_sims, n_teams), dtype=np.float32)

    # Simulate fixture-by-fixture in chronological round order
    rounds = sorted(rem["RoundNumber"].unique())
    for rnd in rounds:
        # Evolve AR(1) form state at each round boundary
        if sim_cfg.ar1_sigma > 0:
            form = sim_cfg.ar1_phi * form + rng.normal(0.0, sim_cfg.ar1_sigma, size=(n_sims, n_teams)).astype(np.float32)

        sub = rem[rem["RoundNumber"] == rnd]
        for row in sub.itertuples(index=False):
            hi = row.H_idx
            ai = row.A_idx
            d_ref = float(row.DaysFromRef)

            # Effective attack & defense including AR(1) form drift
            att_h = att[:, hi] + 0.5 * form[:, hi]
            def_h = dfn[:, hi] - 0.5 * form[:, hi]
            att_a = att[:, ai] + 0.5 * form[:, ai]
            def_a = dfn[:, ai] - 0.5 * form[:, ai]

            # State-dependent Man City post-appeal morale/exodus shock
            if hi == i_mci:
                active = d_ref >= reg_draw.t_appeal_days
                shock = np.where(active, reg_draw.morale_shock, 0.0)
                att_h = att_h + 0.5 * shock
                def_h = def_h - 0.5 * shock
            elif ai == i_mci:
                active = d_ref >= reg_draw.t_appeal_days
                shock = np.where(active, reg_draw.morale_shock, 0.0)
                att_a = att_a + 0.5 * shock
                def_a = def_a - 0.5 * shock

            lam = np.exp(np.clip(mu0 + h_adv + att_h + def_a, -2.5, 2.2))
            mu = np.exp(np.clip(mu0 + att_a + def_h, -2.5, 2.2))

            hg, ag = _sample_dixon_coles_scores(lam, mu, rho, rng)

            gf[:, hi] += hg
            ga[:, hi] += ag
            gf[:, ai] += ag
            ga[:, ai] += hg

            h_win = hg > ag
            draw_m = hg == ag
            a_win = hg < ag
            pts[:, hi] += np.where(h_win, 3, np.where(draw_m, 1, 0))
            pts[:, ai] += np.where(a_win, 3, np.where(draw_m, 1, 0))

    # 5. Apply 2026-27 points deduction & Rule B.6 expulsion to final league standings
    pts_before_ded = pts.copy()
    pts[:, i_mci] -= reg_draw.deduction_2627.astype(np.int32)

    # Under Rule B.6 expulsion, Man City is forcibly placed at the bottom (rank 20)
    # occupying one of the 3 Premier League exit slots
    expelled_any = reg_draw.expelled_to_champ | reg_draw.expelled_below_champ
    sort_pts = pts.astype(np.float64)
    sort_pts[expelled_any, i_mci] = -9999.0

    gd = (gf - ga).astype(np.float64)
    # Exact tie-break composite key: Points * 1e6 + GD * 1e3 + GF + tiny uniform tiebreaker
    key = sort_pts * 1e6 + gd * 1e3 + gf.astype(np.float64) + rng.uniform(0.0, 0.01, size=(n_sims, n_teams))
    order = np.argsort(-key, axis=1)  # descending: column 0 is 1st, column 19 is 20th

    ranks = np.empty_like(order, dtype=np.int32)
    row_idx = np.arange(n_sims)[:, None]
    ranks[row_idx, order] = np.arange(1, n_teams + 1, dtype=np.int32)[None, :]

    # Relegated on final table (positions 18, 19, 20)
    relegated_table = ranks >= 18

    # Division membership in 2027-28:
    # - For all non-City clubs: relegated_table => Championship
    # - For Man City:
    #     if expelled_below_champ => Lower EFL (NOT Championship!)
    #     elif expelled_to_champ  => Championship
    #     elif relegated_table    => Championship
    #     else                    => Premier League
    mci_in_champ = (relegated_table[:, i_mci] & ~reg_draw.expelled_below_champ) | reg_draw.expelled_to_champ
    mci_out_of_pl = relegated_table[:, i_mci] | expelled_any
    mun_in_champ = relegated_table[:, i_mun]
    derby_in_champ = mci_in_champ & mun_in_champ

    # 17th and 18th place points (excluding expelled -9999 sentinel)
    sorted_pts = np.take_along_axis(pts, order, axis=1)
    pts_17th = sorted_pts[:, 16]
    pts_18th = sorted_pts[:, 17]

    # 6. Compute Exact Relegation-Slot Crowding & Independence Bias Decomposition
    p_mci_champ = float(np.mean(mci_in_champ))
    p_mci_out = float(np.mean(mci_out_of_pl))
    p_mun_champ = float(np.mean(mun_in_champ))
    p_derby = float(np.mean(derby_in_champ))

    # Conditional Man United relegation probabilities given Man City fate
    p_mun_given_mci_champ = float(np.mean(mun_in_champ[mci_in_champ])) if np.any(mci_in_champ) else np.nan
    p_mun_given_mci_pl = float(np.mean(mun_in_champ[~mci_out_of_pl])) if np.any(~mci_out_of_pl) else np.nan
    p_mun_given_mci_out = float(np.mean(mun_in_champ[mci_out_of_pl])) if np.any(mci_out_of_pl) else np.nan

    kappa_crowd = (
        p_mun_given_mci_champ / p_mun_given_mci_pl
        if (not np.isnan(p_mun_given_mci_champ) and not np.isnan(p_mun_given_mci_pl) and p_mun_given_mci_pl > 0)
        else np.nan
    )
    naive_indep = p_mci_champ * p_mun_champ
    ibr = naive_indep / p_derby if p_derby > 0 else np.nan
    mc_se_derby = float(np.sqrt(p_derby * (1.0 - p_derby) / n_sims))

    # Decomposition of Derby probability by Man City sanction pathway
    p_derby_m1 = float(np.mean(derby_in_champ & (reg_draw.modality == 1)))
    p_derby_m2 = float(np.mean(derby_in_champ & (reg_draw.modality == 2)))
    p_derby_m3a = float(np.mean(derby_in_champ & (reg_draw.modality == 3)))
    p_derby_onpitch = float(np.mean(derby_in_champ & ((reg_draw.modality == 0) | (reg_draw.modality == 5))))

    metrics = {
        "P_Derby_Championship": p_derby,
        "MC_SE_Derby": mc_se_derby,
        "Fair_Odds_Decimal": (1.0 / p_derby) if p_derby > 0 else np.inf,
        "Fair_Odds_Fractional_Num": (1.0 / p_derby - 1.0) if p_derby > 0 else np.inf,
        "P_MCI_Championship": p_mci_champ,
        "P_MCI_Exit_PL": p_mci_out,
        "P_MCI_Expelled_Lower": float(np.mean(reg_draw.expelled_below_champ)),
        "P_MUN_Championship": p_mun_champ,
        "P_MUN_given_MCI_Champ": p_mun_given_mci_champ,
        "P_MUN_given_MCI_PL": p_mun_given_mci_pl,
        "P_MUN_given_MCI_ExitPL": p_mun_given_mci_out,
        "Crowding_Factor_Kappa": kappa_crowd,
        "Naive_Indep_Product": naive_indep,
        "Independence_Bias_Ratio": ibr,
        "P_Derby_via_SingleSeasonDed": p_derby_m1,
        "P_Derby_via_StaggeredDed": p_derby_m2,
        "P_Derby_via_ExpelChamp": p_derby_m3a,
        "P_Derby_via_OnPitchOnly": p_derby_onpitch,
        "Mean_Pts_17th": float(np.mean(pts_17th)),
        "Mean_Pts_18th": float(np.mean(pts_18th)),
        "Mean_MUN_Pts": float(np.mean(pts[:, i_mun])),
        "Median_MUN_Pts": float(np.median(pts[:, i_mun])),
        "Mean_MCI_OnPitch_Pts": float(np.mean(pts_before_ded[:, i_mci])),
        "Mean_MCI_Final_Pts": float(np.mean(pts[:, i_mci])),
    }

    # Per-team summary table
    t_rows = []
    for idx, t in enumerate(teams):
        t_rows.append({
            "Team": t,
            "Current_Pts": int(init_pts[idx]),
            "Exp_Final_Pts": float(np.mean(pts[:, idx])),
            "Pts_P10": float(np.percentile(pts[:, idx], 10)),
            "Pts_P90": float(np.percentile(pts[:, idx], 90)),
            "Exp_Rank": float(np.mean(ranks[:, idx])),
            "P_Title": float(np.mean(ranks[:, idx] == 1)),
            "P_Top4": float(np.mean(ranks[:, idx] <= 4)),
            "P_Relegated": float(np.mean(mci_out_of_pl if idx == i_mci else relegated_table[:, idx])),
            "P_Championship": float(np.mean(mci_in_champ if idx == i_mci else relegated_table[:, idx])),
        })
    team_summary = pd.DataFrame(t_rows).sort_values("Exp_Rank").reset_index(drop=True)

    return SimulationOutput(
        scenario_name=reg_cfg.name if fixed_mci_deduction is None else f"FixedDed_{fixed_mci_deduction}",
        n_sims=n_sims,
        teams=teams,
        team_summary=team_summary,
        metrics=metrics,
        mci_final_pts=pts[:, i_mci],
        mun_final_pts=pts[:, i_mun],
        mci_final_rank=ranks[:, i_mci],
        mun_final_rank=ranks[:, i_mun],
        mci_in_champ=mci_in_champ,
        mun_in_champ=mun_in_champ,
        derby_in_champ=derby_in_champ,
        pts_17th=pts_17th,
        pts_18th=pts_18th,
        reg_summary=reg_sum,
    )


if __name__ == "__main__":
    from src.data_loader import load_2627_data, load_championship_2526, load_historical_seasons
    from src.regulatory_model import preset_regulatory_scenarios
    from src.strength_model import fit_hmds_strength_model

    played, rem, teams = load_2627_data()
    hist = load_historical_seasons()
    champ = load_championship_2526()
    strength = fit_hmds_strength_model(played, teams, hist["2526"], champ)

    scens = preset_regulatory_scenarios()
    for name in ["No_Sanction", "Conservative", "Baseline", "Aggressive"]:
        out = run_coupled_simulation(
            played, rem, strength, scens[name], SimulationConfig(n_sims=50_000, seed=20261203)
        )
        m = out.metrics
        print(f"\n================ {name} (N={out.n_sims}) ================")
        print(f"  P(MCI in 2027-28 Championship) : {100*m['P_MCI_Championship']:.2f}% (Exit PL: {100*m['P_MCI_Exit_PL']:.2f}%)")
        print(f"  P(MUN in 2027-28 Championship) : {100*m['P_MUN_Championship']:.2f}% (Exp Pts: {m['Mean_MUN_Pts']:.1f})")
        print(f"  P(MUN | MCI stays in PL)       : {100*m['P_MUN_given_MCI_PL']:.2f}%")
        print(f"  P(MUN | MCI in Championship)   : {100*m['P_MUN_given_MCI_Champ']:.2f}%  (Crowding kappa = {m['Crowding_Factor_Kappa']:.3f})")
        print(f"  Naive Independent Product      : {100*m['Naive_Indep_Product']:.2f}%")
        print(f"  TRUE COUPLED P(Champ Derby)    : {100*m['P_Derby_Championship']:.3f}% +/- {100*1.96*m['MC_SE_Derby']:.3f}%  (Fair Odds: {m['Fair_Odds_Decimal']:.1f}x / {m['Fair_Odds_Fractional_Num']:.1f}/1)")
        print(f"  Independence Bias Ratio (IBR)  : {m['Independence_Bias_Ratio']:.3f}x")
        if name == "Baseline":
            print("\n--- Baseline Projected Final 2026-27 Premier League Table ---")
            print(out.team_summary.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
