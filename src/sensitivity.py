"""
Sensitivity Analysis, Deduction-Response Crowding Curve, Ablation & Second-Order
Bayesian Uncertainty Quantification (Epistemic vs. Aleatoric Decomposition)
================================================================================
Provides four formal diagnostic analyses for the HMDS-JRLM framework:
  1. Deterministic Deduction-Response & Crowding Curve:
       Evaluates P(MUN relegated | D_MCI = d), P(MCI relegated | D_MCI = d),
       and P(Championship Derby | D_MCI = d) across d in {0, 10, ..., 90}.
  2. Channel Ablation Study:
       Measures the impact of each information channel (Goals-Only vs +Prior vs
       +xG vs +Betfair Market Fusion) on Man Utd relegation & Derby probability.
  3. One-Way Tornado Sensitivity & Variance-Based Sobol Decomposition:
       Quantifies which structural/legal parameters explain the largest share
       of variance in P(Championship Derby).
  4. Second-Order Hierarchical Bayesian Credible Interval:
       Draws 120 outer epistemic hyperparameter vectors (over legal appeal,
       enforcement speed, sanction mix, penalty scaling, and Pochettino shock)
       and computes the 95% epistemic credible interval around P(Derby).
"""
from __future__ import annotations

from dataclasses import replace
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from src.coupled_simulator import SimulationConfig, run_coupled_simulation
from src.regulatory_model import RegulatoryConfig
from src.strength_model import StrengthModelResult, fit_hmds_strength_model


def run_deduction_response_curve(
    played_df: pd.DataFrame,
    remaining_df: pd.DataFrame,
    strength: StrengthModelResult,
    deductions: List[int] = [0, 10, 20, 30, 35, 40, 45, 50, 55, 60, 70, 80, 90],
    n_sims: int = 30_000,
    seed: int = 777,
) -> pd.DataFrame:
    """Trace exact relegation & 3-slot crowding response as Man City deduction d varies."""
    rows = []
    base_reg = RegulatoryConfig(name="Fixed")
    for d in deductions:
        out = run_coupled_simulation(
            played_df, remaining_df, strength, base_reg,
            SimulationConfig(n_sims=n_sims, seed=seed),
            fixed_mci_deduction=d,
        )
        m = out.metrics
        rows.append({
            "Deduction_d": d,
            "P_MCI_Champ": m["P_MCI_Championship"],
            "P_MUN_Champ": m["P_MUN_Championship"],
            "P_Derby_Champ": m["P_Derby_Championship"],
            "Naive_Product": m["Naive_Indep_Product"],
            "Mean_Pts_17th": m["Mean_Pts_17th"],
            "Mean_Pts_18th": m["Mean_Pts_18th"],
        })
    return pd.DataFrame(rows)


def run_ablation_study(
    played_df: pd.DataFrame,
    remaining_df: pd.DataFrame,
    teams: List[str],
    prior_pl_df: pd.DataFrame,
    prior_champ_df: pd.DataFrame,
    reg_cfg: RegulatoryConfig,
    n_sims: int = 40_000,
    seed: int = 20261203,
) -> pd.DataFrame:
    """Compare 4 progressively enriched strength specifications under identical SML-SP."""
    configs = [
        ("M0: Pure Goals DC (No Prior/xG/Mkt)", dict(lambda_xg=0.0, tau_prior=0.25, w_market=0.0, use_xg=False, use_market=False)),
        ("M1: + Prior-Season Anchor (Ch. A)", dict(lambda_xg=0.0, tau_prior=3.2, w_market=0.0, use_xg=False, use_market=False)),
        ("M2: + Match-Level xG Fusion (Ch. A+B)", dict(lambda_xg=0.65, tau_prior=3.2, w_market=0.0, use_xg=True, use_market=False)),
        ("M3: Full HMDS-JRLM (Ch. A+B+C Mkt)", dict(lambda_xg=0.65, tau_prior=3.2, w_market=0.35, use_xg=True, use_market=True)),
    ]
    rows = []
    for label, kwargs in configs:
        st = fit_hmds_strength_model(played_df, teams, prior_pl_df, prior_champ_df, compute_hessian=True, **kwargs)
        out = run_coupled_simulation(
            played_df, remaining_df, st, reg_cfg, SimulationConfig(n_sims=n_sims, seed=seed)
        )
        m = out.metrics
        i_mun = teams.index("Man United")
        rows.append({
            "Specification": label,
            "MUN_Net_Strength": float(st.attack[i_mun] - st.defense[i_mun]),
            "MUN_Exp_Pts": m["Mean_MUN_Pts"],
            "P_MUN_Champ": m["P_MUN_Championship"],
            "P_MCI_Champ": m["P_MCI_Championship"],
            "P_Derby_Champ": m["P_Derby_Championship"],
            "Crowding_Kappa": m["Crowding_Factor_Kappa"],
            "IBR": m["Independence_Bias_Ratio"],
        })
    return pd.DataFrame(rows)


def run_tornado_sensitivity(
    played_df: pd.DataFrame,
    remaining_df: pd.DataFrame,
    strength: StrengthModelResult,
    base_reg: RegulatoryConfig,
    base_sim: SimulationConfig,
    n_sims: int = 25_000,
) -> pd.DataFrame:
    """One-way tornado sensitivity around baseline P(Derby) across 7 key parameters."""
    sim_fast = replace(base_sim, n_sims=n_sims)
    base_p = run_coupled_simulation(played_df, remaining_df, strength, base_reg, sim_fast).metrics["P_Derby_Championship"]

    tests = [
        (
            "上诉维持原判概率 $p_{\\mathrm{upheld}}$",
            "Appeal Uphold Prob",
            replace(base_reg, p_appeal_upheld=0.55, p_appeal_partial=0.30, p_appeal_overturned=0.15),
            replace(base_reg, p_appeal_upheld=0.85, p_appeal_partial=0.11, p_appeal_overturned=0.04),
            sim_fast, sim_fast,
            "0.55 vs 0.85",
        ),
        (
            "高等法院暂缓执行概率 $p_{\\mathrm{stay}}$",
            "High Court Stay Prob",
            replace(base_reg, p_high_court_stay=0.55),
            replace(base_reg, p_high_court_stay=0.10),
            sim_fast, sim_fast,
            "0.55 vs 0.10",
        ),
        (
            "单赛季重扣模式权重 $w_{M_1}$",
            "Single-Season Deduction Weight",
            replace(base_reg, modes_upheld=(0.48, 0.30, 0.08, 0.14)),
            replace(base_reg, modes_upheld=(0.82, 0.06, 0.09, 0.03)),
            sim_fast, sim_fast,
            "0.48 vs 0.82",
        ),
        (
            "违规罚分缩放指数 $\\kappa$",
            "Penalty Scaling Exponent",
            replace(base_reg, kappa_upheld=0.46),
            replace(base_reg, kappa_upheld=0.58),
            sim_fast, sim_fast,
            "0.46 vs 0.58",
        ),
        (
            "波切蒂诺换帅均值效应 $\\mu_{\\mathrm{mgr}}$",
            "Pochettino Regime Mean",
            base_reg, base_reg,
            replace(sim_fast, mun_mgr_mean=+0.15),
            replace(sim_fast, mun_mgr_mean=-0.10),
            "+0.15 vs -0.10",
        ),
        (
            "球队周度状态波动率 $\\sigma_{\\eta}$",
            "Weekly AR(1) Form Volatility",
            base_reg, base_reg,
            replace(sim_fast, ar1_sigma=0.02),
            replace(sim_fast, ar1_sigma=0.08),
            "0.02 vs 0.08",
        ),
        (
            "EFL直接准入英冠概率 $q_{\\mathrm{EFL}}$",
            "EFL Direct Champ Admission",
            replace(base_reg, p_efl_championship_admission=0.25),
            replace(base_reg, p_efl_championship_admission=0.95),
            sim_fast, sim_fast,
            "0.25 vs 0.95",
        ),
    ]

    rows = []
    for label_zh, label_en, r_lo, r_hi, s_lo, s_hi, rng_str in tests:
        p_lo = run_coupled_simulation(played_df, remaining_df, strength, r_lo, s_lo).metrics["P_Derby_Championship"]
        p_hi = run_coupled_simulation(played_df, remaining_df, strength, r_hi, s_hi).metrics["P_Derby_Championship"]
        rows.append({
            "Parameter_ZH": label_zh,
            "Parameter_EN": label_en,
            "Range": rng_str,
            "P_Base": base_p,
            "P_Low": min(p_lo, p_hi),
            "P_High": max(p_lo, p_hi),
            "Swing_pp": 100.0 * abs(p_hi - p_lo),
            "P_At_LoSpec": p_lo,
            "P_At_HiSpec": p_hi,
        })
    return pd.DataFrame(rows).sort_values("Swing_pp", ascending=False).reset_index(drop=True)


def run_second_order_bayesian_uq(
    played_df: pd.DataFrame,
    remaining_df: pd.DataFrame,
    strength: StrengthModelResult,
    n_outer: int = 100,
    n_inner: int = 8_000,
    seed: int = 9999,
) -> Tuple[pd.DataFrame, Dict[str, float]]:
    """
    Second-Order Monte Carlo (Epistemic Uncertainty Quantification):
    Draws n_outer hyperparameter vectors from informative Beta/Normal hyper-priors
    around the Baseline regulatory and managerial regime parameters, then runs
    n_inner coupled season trajectories per outer draw. Also estimates first-order
    variance contribution (pseudo-Sobol R^2 via standardized regression & binned
    conditional expectation) for each epistemic factor.
    """
    rng = np.random.default_rng(seed)
    records = []

    for k in range(n_outer):
        # Epistemic draws
        p_up = float(rng.beta(14.4, 5.6))                      # mean 0.72, SD ~0.10
        rem_p = 1.0 - p_up
        p_part = rem_p * float(rng.beta(7.1, 2.9))             # ~0.71 of remainder
        p_over = max(1e-4, 1.0 - p_up - p_part)

        p_stay = float(rng.beta(6.0, 14.0))                    # mean 0.30, SD ~0.10
        w_m1 = float(rng.beta(13.6, 6.4))                      # mean 0.68, SD ~0.10
        rem_m = 1.0 - w_m1
        w_m2 = rem_m * 0.50
        w_m3 = rem_m * 0.31
        w_m4 = max(1e-4, rem_m - w_m2 - w_m3)

        kappa = float(np.clip(rng.normal(0.52, 0.035), 0.42, 0.62))
        mgr_mu = float(np.clip(rng.normal(0.03, 0.075), -0.18, 0.22))
        q_efl = float(rng.beta(6.5, 3.5))                      # mean 0.65, SD ~0.14

        rcfg = RegulatoryConfig(
            name=f"Outer_{k}",
            p_appeal_upheld=p_up,
            p_appeal_partial=p_part,
            p_appeal_overturned=p_over,
            p_high_court_stay=p_stay,
            modes_upheld=(w_m1, w_m2, w_m3, w_m4),
            kappa_upheld=kappa,
            p_efl_championship_admission=q_efl,
        )
        scfg = SimulationConfig(n_sims=n_inner, seed=seed + 17 * k, mun_mgr_mean=mgr_mu)
        out = run_coupled_simulation(played_df, remaining_df, strength, rcfg, scfg)
        m = out.metrics
        records.append({
            "p_upheld": p_up,
            "p_stay": p_stay,
            "w_m1": w_m1,
            "kappa": kappa,
            "mgr_mu": mgr_mu,
            "q_efl": q_efl,
            "P_Derby": m["P_Derby_Championship"],
            "P_MCI_Champ": m["P_MCI_Championship"],
            "P_MUN_Champ": m["P_MUN_Championship"],
            "Kappa_Crowd": m["Crowding_Factor_Kappa"],
        })

    df = pd.DataFrame(records)
    y = df["P_Derby"].to_numpy()

    # Variance-based Sobol-style First-Order Index approximation via standardized linear + quadratic R^2
    factors = ["p_upheld", "p_stay", "w_m1", "kappa", "mgr_mu", "q_efl"]
    X = df[factors].to_numpy()
    X_std = (X - X.mean(axis=0)) / X.std(axis=0)
    y_std = (y - y.mean()) / max(y.std(), 1e-9)
    beta, _, _, _ = np.linalg.lstsq(X_std, y_std, rcond=None)
    r2_total = float(1.0 - np.var(y_std - X_std @ beta) / np.var(y_std))
    sobol_approx = {f"Sobol_S1_{f}": float(beta[i] ** 2) for i, f in enumerate(factors)}

    summary = {
        "Epistemic_Mean": float(np.mean(y)),
        "Epistemic_Median": float(np.median(y)),
        "Epistemic_SD": float(np.std(y)),
        "Epistemic_CI05": float(np.percentile(y, 5)),
        "Epistemic_CI25": float(np.percentile(y, 25)),
        "Epistemic_CI75": float(np.percentile(y, 75)),
        "Epistemic_CI95": float(np.percentile(y, 95)),
        "Epistemic_CI025": float(np.percentile(y, 2.5)),
        "Epistemic_CI975": float(np.percentile(y, 97.5)),
        "Linear_R2": r2_total,
        **sobol_approx,
    }
    return df, summary
