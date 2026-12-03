#!/usr/bin/env python3
"""
End-to-End Reproducible Pipeline for HMDS-JRLM
==============================================
Executes the entire research workflow:
  1. Loads 11 Premier League seasons (2016-17 to 2026-27), 2025-26 Championship,
     and the exact 251 remaining 2026-27 fixtures.
  2. Fits the Three-Channel Hierarchical Latent Strength Model (DC-xGM) with
     exact Laplace Fisher Information covariance.
  3. Runs N = 100,000 coupled season + SML-SP regulatory Monte Carlo trajectories
     across 4 regimes (No_Sanction, Conservative, Baseline, Aggressive).
  4. Runs the deterministic Man City deduction-response & 3-slot crowding curve.
  5. Runs the 4-way information-channel ablation study.
  6. Runs one-way tornado sensitivity + second-order Bayesian epistemic UQ.
  7. Runs the 9-season out-of-sample rolling backtest (2017-18 to 2025-26).
  8. Exports all tables/metrics to data/processed/ and generates all 6 vector
     PDF figures in paper/figures/.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from src.backtest import run_historical_backtest
from src.coupled_simulator import SimulationConfig, run_coupled_simulation
from src.data_loader import (
    PROCESSED_DIR,
    PROJECT_ROOT,
    build_league_table,
    historical_relegation_benchmark,
    load_2627_data,
    load_championship_2526,
    load_historical_seasons,
)
from src.plotting import (
    plot_fig1_strength_decomposition,
    plot_fig2_regulatory_process,
    plot_fig3_crowding_and_joint_dist,
    plot_fig4_relegation_vs_market,
    plot_fig5_sensitivity_uq,
    plot_fig6_backtest_validation,
)
from src.regulatory_model import (
    preset_regulatory_scenarios,
    sample_regulatory_trajectories,
    summarize_regulatory_draw,
)
from src.sensitivity import (
    run_ablation_study,
    run_deduction_response_curve,
    run_second_order_bayesian_uq,
    run_tornado_sensitivity,
)
from src.strength_model import fit_hmds_strength_model, summarize_strength_table


def main() -> None:
    t0 = time.time()
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    fig_dir = PROJECT_ROOT / "paper" / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    print("[1/7] Loading real Premier League & EFL Championship datasets...")
    played_df, remaining_df, teams = load_2627_data()
    hist = load_historical_seasons()
    champ_2526 = load_championship_2526()
    standings_2627 = build_league_table(played_df, teams)
    standings_2627.to_csv(PROCESSED_DIR / "standings_2627_mw13.csv", index=False)

    hist_summary, mw13_hist = historical_relegation_benchmark()
    hist_summary.to_csv(PROCESSED_DIR / "historical_relegation_10yr.csv", index=False)

    # Man City Pre- vs Post-Sept 29 Verdict stats & Man United remaining schedule strength
    mc = played_df[(played_df["HomeTeam"] == "Man City") | (played_df["AwayTeam"] == "Man City")].copy()
    mc["IsHome"] = mc["HomeTeam"] == "Man City"
    mc["GF"] = np.where(mc["IsHome"], mc["FTHG"], mc["FTAG"])
    mc["GA"] = np.where(mc["IsHome"], mc["FTAG"], mc["FTHG"])
    mc["xG"] = np.where(mc["IsHome"], mc["HxG"], mc["AxG"])
    mc["xGA"] = np.where(mc["IsHome"], mc["AxG"], mc["HxG"])
    mc["Pts"] = np.where(mc["GF"] > mc["GA"], 3, np.where(mc["GF"] == mc["GA"], 1, 0))
    mc_pre = mc[mc["DateObj"] < pd.Timestamp("2026-09-29")]
    mc_post = mc[mc["DateObj"] >= pd.Timestamp("2026-09-29")]

    print("[2/7] Fitting Three-Channel Hierarchical Latent Strength Model (DC-xGM)...")
    strength = fit_hmds_strength_model(played_df, teams, hist["2526"], champ_2526, compute_hessian=True)
    strength_tbl = summarize_strength_table(strength)
    strength_tbl.to_csv(PROCESSED_DIR / "strength_table_2627.csv", index=False)

    # Schedule asymmetry audit for Man United
    st_net = dict(zip(strength_tbl["Team"], strength_tbl["Fused_Net"]))
    mu_played_opps = [
        r.AwayTeam if r.HomeTeam == "Man United" else r.HomeTeam
        for r in played_df[(played_df["HomeTeam"] == "Man United") | (played_df["AwayTeam"] == "Man United")].itertuples(index=False)
    ]
    mu_rem_opps = [
        r.AwayTeam if r.HomeTeam == "Man United" else r.HomeTeam
        for r in remaining_df[(remaining_df["HomeTeam"] == "Man United") | (remaining_df["AwayTeam"] == "Man United")].itertuples(index=False)
    ]
    schedule_stats = {
        "MUN_Played_Opp_Mean_Net": float(np.mean([st_net[o] for o in mu_played_opps])),
        "MUN_Remaining_Opp_Mean_Net": float(np.mean([st_net[o] for o in mu_rem_opps])),
        "MUN_Remaining_Home_Matches": int((remaining_df["HomeTeam"] == "Man United").sum()),
        "MUN_Remaining_Away_Matches": int((remaining_df["AwayTeam"] == "Man United").sum()),
        "MCI_PreVerdict_PPG": float(mc_pre["Pts"].mean()),
        "MCI_PreVerdict_xG": float(mc_pre["xG"].mean()),
        "MCI_PreVerdict_xGA": float(mc_pre["xGA"].mean()),
        "MCI_PostVerdict_PPG": float(mc_post["Pts"].mean()),
        "MCI_PostVerdict_xG": float(mc_post["xG"].mean()),
        "MCI_PostVerdict_xGA": float(mc_post["xGA"].mean()),
    }

    print("[3/7] Running N = 100,000 Coupled Monte Carlo Simulations across 4 Regulatory Regimes...")
    scens = preset_regulatory_scenarios()
    sim_cfg = SimulationConfig(n_sims=100_000, seed=20261203)
    sim_outputs = {}
    scenario_metrics = {}
    reg_plot_samples = {}
    rng_reg = np.random.default_rng(20261203)

    for name in ["No_Sanction", "Conservative", "Baseline", "Aggressive"]:
        out = run_coupled_simulation(played_df, remaining_df, strength, scens[name], sim_cfg)
        sim_outputs[name] = out
        scenario_metrics[name] = {**out.metrics, **out.reg_summary}
        if name != "No_Sanction":
            rdraw = sample_regulatory_trajectories(100_000, scens[name], rng_reg)
            reg_plot_samples[name] = {
                "t_total": rdraw.t_total_days,
                "appeal": rdraw.appeal_outcome,
                "ded_m1": rdraw.deduction_2627[rdraw.modality == 1],
            }
        print(
            f"   -> {name:<13}: P(Derby)={100*out.metrics['P_Derby_Championship']:.3f}% "
            f"(MCI Champ={100*out.metrics['P_MCI_Championship']:.2f}%, "
            f"MUN Champ={100*out.metrics['P_MUN_Championship']:.2f}%, "
            f"kappa={out.metrics['Crowding_Factor_Kappa']:.3f})"
        )

    sim_outputs["Baseline"].team_summary.to_csv(PROCESSED_DIR / "projected_table_baseline.csv", index=False)
    sim_outputs["No_Sanction"].team_summary.to_csv(PROCESSED_DIR / "projected_table_nosanction.csv", index=False)

    print("[4/7] Running Deduction-Response & 3-Slot Crowding Curve...")
    curve_df = run_deduction_response_curve(played_df, remaining_df, strength, n_sims=30_000, seed=777)
    curve_df.to_csv(PROCESSED_DIR / "deduction_response_curve.csv", index=False)

    print("[5/7] Running 4-Way Channel Ablation & One-Way Tornado Sensitivity...")
    ablation_df = run_ablation_study(
        played_df, remaining_df, teams, hist["2526"], champ_2526, scens["Baseline"], n_sims=40_000, seed=20261203
    )
    ablation_df.to_csv(PROCESSED_DIR / "ablation_study.csv", index=False)

    tornado_df = run_tornado_sensitivity(played_df, remaining_df, strength, scens["Baseline"], sim_cfg, n_sims=25_000)
    tornado_df.to_csv(PROCESSED_DIR / "tornado_sensitivity.csv", index=False)

    print("[6/7] Running Second-Order Bayesian Epistemic UQ (120 outer x 10,000 inner = 1.2M trajectories)...")
    uq_df, uq_summary = run_second_order_bayesian_uq(
        played_df, remaining_df, strength, n_outer=120, n_inner=10_000, seed=9999
    )
    uq_df.to_csv(PROCESSED_DIR / "epistemic_uq_draws.csv", index=False)

    print("[7/7] Running 9-Season Out-of-Sample Rolling Backtest (2017-18 to 2025-26)...")
    bt_summary, bt_rel_df = run_historical_backtest(mw_cutoff_matches=130, n_sims_per_season=4000)
    bt_summary.to_csv(PROCESSED_DIR / "backtest_summary.csv", index=False)
    bt_rel_df.to_csv(PROCESSED_DIR / "backtest_relegation_records.csv", index=False)

    # Save master JSON digest
    master_digest = {
        "reference_date": "2026-12-03",
        "played_matches_2627": int(len(played_df)),
        "remaining_matches_2627": int(len(remaining_df)),
        "strength_global_params": {
            "mu0": float(strength.intercept),
            "home_adv": float(strength.home_adv),
            "rho": float(strength.rho),
            **strength.hyperparams,
        },
        "schedule_and_structural_stats": schedule_stats,
        "scenarios": scenario_metrics,
        "epistemic_uq": uq_summary,
        "backtest_summary": bt_summary.to_dict(orient="records"),
        "ablation_summary": ablation_df.to_dict(orient="records"),
        "tornado_summary": tornado_df.to_dict(orient="records"),
        "runtime_seconds": float(time.time() - t0),
    }
    with open(PROCESSED_DIR / "master_results.json", "w", encoding="utf-8") as f:
        json.dump(master_digest, f, ensure_ascii=False, indent=2)

    print("[Plotting] Generating 6 publication-grade vector PDF figures...")
    plot_fig1_strength_decomposition(strength_tbl, standings_2627, fig_dir)
    plot_fig2_regulatory_process(reg_plot_samples, fig_dir)
    base_out = sim_outputs["Baseline"]
    plot_fig3_crowding_and_joint_dist(
        curve_df,
        base_out.mci_final_pts,
        base_out.mun_final_pts,
        base_out.derby_in_champ,
        base_out.pts_17th,
        fig_dir,
    )
    plot_fig4_relegation_vs_market(
        base_out.team_summary,
        sim_outputs["No_Sanction"].team_summary,
        scenario_metrics,
        fig_dir,
    )
    plot_fig5_sensitivity_uq(tornado_df, uq_df, uq_summary, fig_dir)
    plot_fig6_backtest_validation(bt_summary, bt_rel_df, fig_dir)

    print(f"\nALL DONE in {time.time() - t0:.1f}s! Master digest saved to {PROCESSED_DIR / 'master_results.json'}")
    print(f"Epistemic UQ Summary: Mean={100*uq_summary['Epistemic_Mean']:.2f}%, "
          f"Median={100*uq_summary['Epistemic_Median']:.2f}%, "
          f"90% CI=[{100*uq_summary['Epistemic_CI05']:.2f}%, {100*uq_summary['Epistemic_CI95']:.2f}%], "
          f"95% CI=[{100*uq_summary['Epistemic_CI025']:.2f}%, {100*uq_summary['Epistemic_CI975']:.2f}%]")


if __name__ == "__main__":
    main()
