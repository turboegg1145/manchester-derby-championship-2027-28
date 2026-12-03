"""
Historical Out-of-Sample Rolling Backtest (2017-18 to 2025-26, 9 Seasons)
=========================================================================
Evaluates our on-pitch strength estimator (HMDS Multi-Channel DC) at the exact
Matchweek-13 cutoff (first 130 matches of each season) against three baselines:
  1. Naive PPG Extrapolation
  2. Pure Current-Season Goals Dixon-Coles (No Prior, No Market)
  3. Hierarchical Prior + Current Goals Dixon-Coles (Channels A + B)
  4. Full Multi-Channel HMDS (Channels A + B + C Betfair/Closing Odds)

Metrics computed out-of-sample on the remaining ~250 matches & final relegation
tables across all 9 seasons (180 club-seasons, 2,250 matches):
  - Match-level Ranked Probability Score (RPS), Multi-class Brier Score, Log-Loss
  - Season-end Relegation Brier Score, Relegation Log-Loss, and Relegation AUC
"""
from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from src.data_loader import (
    HISTORICAL_DEDUCTIONS,
    HISTORICAL_SEASONS,
    build_league_table,
    load_historical_seasons,
)
from src.strength_model import (
    fit_dixon_coles_single_season,
    fit_hmds_strength_model,
    match_outcome_probs_dc,
)


def compute_match_metrics(probs: np.ndarray, outcomes: np.ndarray) -> Dict[str, float]:
    """
    probs: shape (M, 3) for [P(H), P(D), P(A)]
    outcomes: int array in {0=H, 1=D, 2=A}
    """
    m = len(outcomes)
    y = np.zeros((m, 3), dtype=float)
    y[np.arange(m), outcomes] = 1.0
    p = np.clip(probs, 1e-6, 1.0)
    p /= p.sum(axis=1, keepdims=True)

    brier = float(np.mean(np.sum((p - y) ** 2, axis=1)))
    logloss = float(-np.mean(np.log(p[np.arange(m), outcomes])))
    # Ranked Probability Score (Epstein 1969; Constantinou & Fenton 2012)
    cdf_p = np.cumsum(p, axis=1)[:, :2]
    cdf_y = np.cumsum(y, axis=1)[:, :2]
    rps = float(np.mean(0.5 * np.sum((cdf_p - cdf_y) ** 2, axis=1)))
    return {"RPS": rps, "Match_Brier": brier, "Match_LogLoss": logloss}


def compute_binary_auc(y_true: np.ndarray, y_score: np.ndarray) -> float:
    """Mann-Whitney U exact AUC without requiring scikit-learn."""
    pos = y_score[y_true == 1]
    neg = y_score[y_true == 0]
    if len(pos) == 0 or len(neg) == 0:
        return np.nan
    diff = pos[:, None] - neg[None, :]
    return float(np.mean((diff > 0) + 0.5 * (diff == 0)))


def simulate_season_relegation_probs(
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    teams: List[str],
    att: np.ndarray,
    dfn: np.ndarray,
    home_adv: float,
    mu0: float,
    rho: float,
    n_sims: int = 4000,
    seed: int = 101,
    deductions: Dict[str, int] | None = None,
) -> Dict[str, float]:
    """Fast vectorized remaining-season simulation for historical backtesting."""
    rng = np.random.default_rng(seed)
    t2i = {t: i for i, t in enumerate(teams)}
    n_teams = len(teams)
    deductions = deductions or {}

    base_tbl = build_league_table(train_df, teams).set_index("Team")
    pts = np.broadcast_to(
        np.array([int(base_tbl.loc[t, "Pts"]) - deductions.get(t, 0) for t in teams], dtype=np.int32)[None, :],
        (n_sims, n_teams),
    ).copy()
    gf = np.broadcast_to(
        np.array([int(base_tbl.loc[t, "GF"]) for t in teams], dtype=np.int32)[None, :],
        (n_sims, n_teams),
    ).copy()
    ga = np.broadcast_to(
        np.array([int(base_tbl.loc[t, "GA"]) for t in teams], dtype=np.int32)[None, :],
        (n_sims, n_teams),
    ).copy()

    h_idx = test_df["HomeTeam"].map(t2i).to_numpy()
    a_idx = test_df["AwayTeam"].map(t2i).to_numpy()
    lam = np.exp(np.clip(mu0 + home_adv + att[h_idx] + dfn[a_idx], -2.5, 2.2))
    mu = np.exp(np.clip(mu0 + att[a_idx] + dfn[h_idx], -2.5, 2.2))

    for k in range(len(test_df)):
        hi, ai = h_idx[k], a_idx[k]
        hg = rng.poisson(lam[k], size=n_sims)
        ag = rng.poisson(mu[k], size=n_sims)
        gf[:, hi] += hg
        ga[:, hi] += ag
        gf[:, ai] += ag
        ga[:, ai] += hg
        pts[:, hi] += np.where(hg > ag, 3, np.where(hg == ag, 1, 0))
        pts[:, ai] += np.where(ag > hg, 3, np.where(hg == ag, 1, 0))

    key = pts.astype(float) * 1e6 + (gf - ga).astype(float) * 1e3 + gf.astype(float) + rng.uniform(0, 0.01, (n_sims, n_teams))
    order = np.argsort(-key, axis=1)
    ranks = np.empty_like(order)
    ranks[np.arange(n_sims)[:, None], order] = np.arange(1, n_teams + 1)[None, :]
    rel_p = np.mean(ranks >= 18, axis=0)
    return {t: float(rel_p[i]) for i, t in enumerate(teams)}


def run_historical_backtest(
    mw_cutoff_matches: int = 130,
    n_sims_per_season: int = 4000,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Execute rolling MW13 -> MW38 out-of-sample backtest across 9 PL seasons (2017-18 to 2025-26).
    """
    hist = load_historical_seasons()
    eval_seasons = HISTORICAL_SEASONS[1:]  # 1718..2526 (each has prior season available)

    model_names = [
        "Naive_PPG",
        "Goals_Only_DC",
        "Hier_Prior_Goals_DC",
        "HMDS_MultiChannel",
    ]
    match_probs_store: Dict[str, List[np.ndarray]] = {m: [] for m in model_names}
    match_outcomes_all: List[np.ndarray] = []

    rel_records = []

    for idx_s, s in enumerate(eval_seasons):
        prev_s = HISTORICAL_SEASONS[idx_s]
        df_prev = hist[prev_s]
        df_curr = hist[s]
        teams = sorted(set(df_curr["HomeTeam"]).union(set(df_curr["AwayTeam"])))
        t2i = {t: i for i, t in enumerate(teams)}

        train_df = df_curr.iloc[:mw_cutoff_matches].copy()
        test_df = df_curr.iloc[mw_cutoff_matches:].copy()
        ded = HISTORICAL_DEDUCTIONS.get(s, {})
        final_tbl = build_league_table(df_curr, teams, deductions=ded)
        relegated_set = set(final_tbl.iloc[17:]["Team"])

        h_test = test_df["HomeTeam"].map(t2i).to_numpy()
        a_test = test_df["AwayTeam"].map(t2i).to_numpy()
        y_out = np.where(test_df["FTHG"] > test_df["FTAG"], 0, np.where(test_df["FTHG"] == test_df["FTAG"], 1, 2))
        match_outcomes_all.append(y_out)

        # Model 1: Naive PPG baseline (convert PPG diff into simple logistic match probs + rank-based relegation prob)
        mw13_tbl = build_league_table(train_df, teams).set_index("Team")
        ppg = np.array([mw13_tbl.loc[t, "Pts"] / max(mw13_tbl.loc[t, "P"], 1) for t in teams])
        ppg_centered = ppg - np.mean(ppg)
        att_ppg = 0.28 * ppg_centered
        def_ppg = -0.28 * ppg_centered
        lam_1 = np.exp(np.clip(0.22 + 0.22 + att_ppg[h_test] + def_ppg[a_test], -2.5, 2.2))
        mu_1 = np.exp(np.clip(0.22 + att_ppg[a_test] + def_ppg[h_test], -2.5, 2.2))
        p1 = np.column_stack(match_outcome_probs_dc(lam_1, mu_1, -0.05))
        match_probs_store["Naive_PPG"].append(p1)
        rel_1 = simulate_season_relegation_probs(
            train_df, test_df, teams, att_ppg, def_ppg, 0.22, 0.22, -0.05, n_sims_per_season, seed=100 + idx_s, deductions=ded
        )

        # Model 2: Goals-Only Dixon-Coles (No Prior, No Market)
        att_d2, def_d2, h2, mu2, rho2 = fit_dixon_coles_single_season(train_df, teams, xi_day=0.004, l2_reg=0.25)
        att2 = np.array([att_d2[t] for t in teams])
        def2 = np.array([def_d2[t] for t in teams])
        lam_2 = np.exp(np.clip(mu2 + h2 + att2[h_test] + def2[a_test], -2.5, 2.2))
        mu_2 = np.exp(np.clip(mu2 + att2[a_test] + def2[h_test], -2.5, 2.2))
        p2 = np.column_stack(match_outcome_probs_dc(lam_2, mu_2, rho2))
        match_probs_store["Goals_Only_DC"].append(p2)
        rel_2 = simulate_season_relegation_probs(
            train_df, test_df, teams, att2, def2, h2, mu2, rho2, n_sims_per_season, seed=200 + idx_s, deductions=ded
        )

        # Model 3: Hierarchical Prior + Current Goals DC (Channels A + B, no Market)
        res3 = fit_hmds_strength_model(
            train_df, teams, df_prev, prior_champ_df=None,
            lambda_xg=0.0, xi_day=0.0045, tau_prior=3.2, w_market=0.0,
            use_xg=False, use_market=False, compute_hessian=False,
        )
        lam_3 = np.exp(np.clip(res3.intercept + res3.home_adv + res3.attack[h_test] + res3.defense[a_test], -2.5, 2.2))
        mu_3 = np.exp(np.clip(res3.intercept + res3.attack[a_test] + res3.defense[h_test], -2.5, 2.2))
        p3 = np.column_stack(match_outcome_probs_dc(lam_3, mu_3, res3.rho))
        match_probs_store["Hier_Prior_Goals_DC"].append(p3)
        rel_3 = simulate_season_relegation_probs(
            train_df, test_df, teams, res3.attack, res3.defense, res3.home_adv, res3.intercept, res3.rho,
            n_sims_per_season, seed=300 + idx_s, deductions=ded
        )

        # Model 4: Full HMDS Multi-Channel (Channels A + B + C Market Fusion)
        res4 = fit_hmds_strength_model(
            train_df, teams, df_prev, prior_champ_df=None,
            lambda_xg=0.0, xi_day=0.0045, tau_prior=3.2, w_market=0.35,
            use_xg=False, use_market=True, compute_hessian=False,
        )
        lam_4 = np.exp(np.clip(res4.intercept + res4.home_adv + res4.attack[h_test] + res4.defense[a_test], -2.5, 2.2))
        mu_4 = np.exp(np.clip(res4.intercept + res4.attack[a_test] + res4.defense[h_test], -2.5, 2.2))
        p4 = np.column_stack(match_outcome_probs_dc(lam_4, mu_4, res4.rho))
        match_probs_store["HMDS_MultiChannel"].append(p4)
        rel_4 = simulate_season_relegation_probs(
            train_df, test_df, teams, res4.attack, res4.defense, res4.home_adv, res4.intercept, res4.rho,
            n_sims_per_season, seed=400 + idx_s, deductions=ded
        )

        for t in teams:
            rel_records.append({
                "Season": f"20{s[:2]}-{s[2:]}",
                "Team": t,
                "Relegated": int(t in relegated_set),
                "Naive_PPG": rel_1[t],
                "Goals_Only_DC": rel_2[t],
                "Hier_Prior_Goals_DC": rel_3[t],
                "HMDS_MultiChannel": rel_4[t],
            })

    y_all = np.concatenate(match_outcomes_all)
    rel_df = pd.DataFrame(rel_records)
    y_rel = rel_df["Relegated"].to_numpy(dtype=float)

    summary_rows = []
    for m in model_names:
        p_all = np.vstack(match_probs_store[m])
        mm = compute_match_metrics(p_all, y_all)
        p_rel = np.clip(rel_df[m].to_numpy(dtype=float), 1e-4, 1.0 - 1e-4)
        rel_brier = float(np.mean((p_rel - y_rel) ** 2))
        rel_logloss = float(-np.mean(y_rel * np.log(p_rel) + (1.0 - y_rel) * np.log(1.0 - p_rel)))
        rel_auc = compute_binary_auc(y_rel, p_rel)
        summary_rows.append({
            "Model": m,
            "OOS_Matches": len(y_all),
            "Match_RPS": mm["RPS"],
            "Match_Brier": mm["Match_Brier"],
            "Match_LogLoss": mm["Match_LogLoss"],
            "Rel_Brier": rel_brier,
            "Rel_LogLoss": rel_logloss,
            "Rel_AUC": rel_auc,
        })

    return pd.DataFrame(summary_rows), rel_df


if __name__ == "__main__":
    summary, rel_df = run_historical_backtest()
    print("=== 9-Season Out-of-Sample Backtest (MW13 -> MW38, 2017-18 to 2025-26) ===")
    print(summary.to_string(index=False, float_format=lambda x: f"{x:.4f}"))
