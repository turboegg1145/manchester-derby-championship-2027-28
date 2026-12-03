"""
Semi-Markov Legal-Regulatory Adjudication & Sanction Process (SML-SP)
=====================================================================
Models the multi-stage stochastic legal trajectory of Manchester City's 114/115
Premier League financial-breach guilty verdict (29 September 2026) from the
reference date t_0 = 3 December 2026 through the 2027-28 division constitution
cutoff t* = 10 June 2027 (T_cutoff = 189 days).

Stages:
  1. Appeal Panel Verdict (A in {Upheld, Partial, Overturned})
  2. Phase-Type Procedural Stopping Time (T_total vs T_cutoff = 189 days)
  3. Sanction Modality & Severity-Proportional Penalty Scaling:
       M1: Single-Season Points Deduction D (severity-proportional power law
           anchored to Everton £19.5m -> 6 pts and Forest £34.5m -> 4 pts)
       M2: Multi-Season Staggered Points Deduction (first-year installment)
       M3: Premier League Rule B.6 Expulsion (>=15/20 clubs vote) ->
           M3a (EFL 72-club vote admits to Championship) vs
           M3b (Default EFL League Two / non-Championship)
       M4: Non-Relegating Sanction (Fine / Transfer Ban / Title Stripping / Suspended)
  4. State-Dependent Morale & January Transfer Exodus Shock (Delta_City)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Tuple

import numpy as np


@dataclass
class RegulatoryConfig:
    """Hyperparameters governing the SML-SP legal-regulatory stochastic process."""
    name: str = "Baseline"

    # Stage 1: Appeal Verdict Probabilities (must sum to 1)
    p_appeal_upheld: float = 0.72
    p_appeal_partial: float = 0.20
    p_appeal_overturned: float = 0.08

    # Stage 2: Procedural Stopping-Time Parameters (days from 3 Dec 2026)
    t_cutoff_days: float = 189.0          # 10 June 2027 (PL AGM / 2027-28 constitution deadline)
    # Appeal hearing mid-Dec 2026, verdict expected ~Jan 23, 2027 (~51 days)
    appeal_shape: float = 9.0
    appeal_scale: float = 5.6             # mean = 50.4 days
    # Separate sanction hearing after liability appeal
    sanction_shape: float = 5.5
    sanction_scale: float = 10.5          # mean = 57.8 days
    # Probability & duration of sanction appeal
    p_sanction_appeal: float = 0.85
    s_appeal_shape: float = 4.0
    s_appeal_scale: float = 12.5          # mean = 50.0 days
    # Probability & duration of High Court Sec. 68 Arbitration Act stay
    p_high_court_stay: float = 0.30
    hc_stay_shape: float = 3.0
    hc_stay_scale: float = 32.0           # mean = 96.0 days

    # Stage 3: Sanction Modality Probabilities conditional on Appeal Outcome
    # Order: (M1: Single-Season Deduction, M2: Staggered Deduction, M3: Rule B.6 Expulsion, M4: Non-Relegating)
    modes_upheld: Tuple[float, float, float, float] = (0.68, 0.16, 0.10, 0.06)
    modes_partial: Tuple[float, float, float, float] = (0.52, 0.22, 0.02, 0.24)

    # Conditional on Rule B.6 expulsion, probability EFL admits City directly into Championship
    p_efl_championship_admission: float = 0.65

    # Severity-Proportional Penalty Scaling Law Parameters (anchored to Everton £19.5m -> 6 pts)
    d0_everton: float = 6.0
    breach_ref_m: float = 19.5            # Everton £19.5m breach
    breach_city_m: float = 900.0          # Commission finding: >£900m disguised funding/cost reduction
    kappa_upheld: float = 0.52            # Concave scaling exponent -> 46.15^0.52 = 7.34x -> 44.0 base pts
    aggravating_mult: float = 1.35        # 34/35 non-cooperation + sham contracts -> median ~59.5 pts
    sigma_ded_log: float = 0.24           # Log-normal dispersion around proportional anchor
    partial_scale_factor: float = 0.54    # Partial overturn reduces median deduction to ~32 pts

    # Staggered deduction (M2) first-year (2026-27) deduction range [low, high]
    staggered_min: int = 12
    staggered_max: int = 24

    # Stage 4: State-dependent post-verdict morale & winter exodus shock on City log-strength
    # Applied to City matches after T_appeal if appeal fails/partial
    exodus_shock_mean_upheld: float = -0.14   # ~13% attack drop / defense leak under severe crisis
    exodus_shock_sd_upheld: float = 0.08
    exodus_shock_mean_partial: float = -0.06
    exodus_shock_sd_partial: float = 0.04


def preset_regulatory_scenarios() -> Dict[str, RegulatoryConfig]:
    """Three benchmark regulatory scenarios (Conservative / Baseline / Aggressive) + No-Sanction Counterfactual."""
    return {
        "No_Sanction": RegulatoryConfig(
            name="No_Sanction",
            p_appeal_upheld=0.0,
            p_appeal_partial=0.0,
            p_appeal_overturned=1.0,
        ),
        "Conservative": RegulatoryConfig(
            name="Conservative",
            p_appeal_upheld=0.58,
            p_appeal_partial=0.27,
            p_appeal_overturned=0.15,
            p_high_court_stay=0.45,
            modes_upheld=(0.52, 0.28, 0.06, 0.14),
            modes_partial=(0.35, 0.30, 0.01, 0.34),
            kappa_upheld=0.49,
            aggravating_mult=1.25,
            exodus_shock_mean_upheld=-0.08,
        ),
        "Baseline": RegulatoryConfig(name="Baseline"),
        "Aggressive": RegulatoryConfig(
            name="Aggressive",
            p_appeal_upheld=0.82,
            p_appeal_partial=0.14,
            p_appeal_overturned=0.04,
            p_high_court_stay=0.18,
            p_sanction_appeal=0.75,
            modes_upheld=(0.76, 0.08, 0.14, 0.02),
            modes_partial=(0.62, 0.18, 0.04, 0.16),
            kappa_upheld=0.55,
            aggravating_mult=1.42,
            exodus_shock_mean_upheld=-0.18,
        ),
    }


@dataclass
class RegulatoryDraw:
    """Vectorized batch of N regulatory trajectories for Manchester City."""
    appeal_outcome: np.ndarray        # 0=Upheld, 1=Partial, 2=Overturned
    t_appeal_days: np.ndarray         # Days after 3 Dec 2026 when appeal verdict drops
    t_total_days: np.ndarray          # Total procedural duration until sanction enforceable
    enforced_2627: np.ndarray         # bool: sanction takes effect for 2026-27 final standings
    modality: np.ndarray              # 0=None, 1=SingleSeasonDed, 2=StaggeredDed, 3=ExpelChamp, 4=ExpelLower, 5=NonRelSanction
    deduction_2627: np.ndarray        # int points deducted in 2026-27 (0 if expelled or delayed/overturned)
    expelled_to_champ: np.ndarray     # bool: direct expulsion + EFL admits to Championship
    expelled_below_champ: np.ndarray  # bool: direct expulsion -> League One/Two/Non-League (NOT Championship!)
    morale_shock: np.ndarray          # post-appeal log-strength shift applied to City matches after t_appeal


def sample_regulatory_trajectories(
    n_sims: int,
    cfg: RegulatoryConfig,
    rng: np.random.Generator,
) -> RegulatoryDraw:
    """Sample N coupled trajectories from the SML-SP regulatory process."""
    # Stage 1: Appeal Verdict
    p_app = np.array([cfg.p_appeal_upheld, cfg.p_appeal_partial, cfg.p_appeal_overturned], dtype=float)
    p_app /= p_app.sum()
    appeal_outcome = rng.choice(3, size=n_sims, p=p_app)
    liable = appeal_outcome < 2

    # Stage 2: Phase-Type Procedural Stopping Time
    t_appeal = rng.gamma(cfg.appeal_shape, cfg.appeal_scale, size=n_sims)
    t_sanction = rng.gamma(cfg.sanction_shape, cfg.sanction_scale, size=n_sims)
    has_s_app = rng.random(n_sims) < cfg.p_sanction_appeal
    t_s_app = np.where(has_s_app, rng.gamma(cfg.s_appeal_shape, cfg.s_appeal_scale, size=n_sims), 0.0)
    has_hc = rng.random(n_sims) < cfg.p_high_court_stay
    t_hc = np.where(has_hc, rng.gamma(cfg.hc_stay_shape, cfg.hc_stay_scale, size=n_sims), 0.0)
    t_total = t_appeal + t_sanction + t_s_app + t_hc
    enforced_2627 = liable & (t_total <= cfg.t_cutoff_days)

    # Stage 3: Sanction Modality & Magnitude
    modality = np.zeros(n_sims, dtype=int)
    deduction = np.zeros(n_sims, dtype=int)
    expel_champ = np.zeros(n_sims, dtype=bool)
    expel_lower = np.zeros(n_sims, dtype=bool)

    base_anchor = cfg.d0_everton * ((cfg.breach_city_m / cfg.breach_ref_m) ** cfg.kappa_upheld) * cfg.aggravating_mult

    # Draw modalities for Upheld & enforced
    mask_u = enforced_2627 & (appeal_outcome == 0)
    n_u = int(mask_u.sum())
    if n_u > 0:
        mu_p = np.array(cfg.modes_upheld, dtype=float)
        mu_p /= mu_p.sum()
        m_draw = rng.choice(4, size=n_u, p=mu_p)  # 0=M1, 1=M2, 2=M3, 3=M4
        idx_u = np.where(mask_u)[0]

        # M1: Single-season points deduction
        i_m1 = idx_u[m_draw == 0]
        if len(i_m1) > 0:
            modality[i_m1] = 1
            d_raw = base_anchor * rng.lognormal(mean=0.0, sigma=cfg.sigma_ded_log, size=len(i_m1))
            deduction[i_m1] = np.clip(np.rint(d_raw).astype(int), 20, 120)

        # M2: Staggered multi-season points deduction
        i_m2 = idx_u[m_draw == 1]
        if len(i_m2) > 0:
            modality[i_m2] = 2
            deduction[i_m2] = rng.integers(cfg.staggered_min, cfg.staggered_max + 1, size=len(i_m2))

        # M3: Expulsion (split into Championship vs Lower EFL)
        i_m3 = idx_u[m_draw == 2]
        if len(i_m3) > 0:
            admit_ch = rng.random(len(i_m3)) < cfg.p_efl_championship_admission
            i_m3a = i_m3[admit_ch]
            i_m3b = i_m3[~admit_ch]
            modality[i_m3a] = 3
            expel_champ[i_m3a] = True
            modality[i_m3b] = 4
            expel_lower[i_m3b] = True

        # M4: Non-relegating sanction
        i_m4 = idx_u[m_draw == 3]
        modality[i_m4] = 5

    # Draw modalities for Partial & enforced
    mask_p = enforced_2627 & (appeal_outcome == 1)
    n_p = int(mask_p.sum())
    if n_p > 0:
        mp_p = np.array(cfg.modes_partial, dtype=float)
        mp_p /= mp_p.sum()
        m_draw = rng.choice(4, size=n_p, p=mp_p)
        idx_p = np.where(mask_p)[0]

        i_m1 = idx_p[m_draw == 0]
        if len(i_m1) > 0:
            modality[i_m1] = 1
            d_raw = (base_anchor * cfg.partial_scale_factor) * rng.lognormal(
                mean=0.0, sigma=cfg.sigma_ded_log, size=len(i_m1)
            )
            deduction[i_m1] = np.clip(np.rint(d_raw).astype(int), 10, 80)

        i_m2 = idx_p[m_draw == 1]
        if len(i_m2) > 0:
            modality[i_m2] = 2
            deduction[i_m2] = rng.integers(8, 17, size=len(i_m2))

        i_m3 = idx_p[m_draw == 2]
        if len(i_m3) > 0:
            admit_ch = rng.random(len(i_m3)) < cfg.p_efl_championship_admission
            i_m3a = i_m3[admit_ch]
            i_m3b = i_m3[~admit_ch]
            modality[i_m3a] = 3
            expel_champ[i_m3a] = True
            modality[i_m3b] = 4
            expel_lower[i_m3b] = True

        i_m4 = idx_p[m_draw == 3]
        modality[i_m4] = 5

    # Stage 4: State-dependent post-verdict morale & winter exodus shock
    morale_shock = np.zeros(n_sims, dtype=float)
    u_all = appeal_outcome == 0
    p_all = appeal_outcome == 1
    if u_all.any():
        morale_shock[u_all] = np.clip(
            rng.normal(cfg.exodus_shock_mean_upheld, cfg.exodus_shock_sd_upheld, size=int(u_all.sum())),
            -0.40,
            0.05,
        )
    if p_all.any():
        morale_shock[p_all] = np.clip(
            rng.normal(cfg.exodus_shock_mean_partial, cfg.exodus_shock_sd_partial, size=int(p_all.sum())),
            -0.25,
            0.05,
        )

    return RegulatoryDraw(
        appeal_outcome=appeal_outcome,
        t_appeal_days=t_appeal,
        t_total_days=t_total,
        enforced_2627=enforced_2627,
        modality=modality,
        deduction_2627=deduction,
        expelled_to_champ=expel_champ,
        expelled_below_champ=expel_lower,
        morale_shock=morale_shock,
    )


def summarize_regulatory_draw(draw: RegulatoryDraw) -> Dict[str, float]:
    """Compute diagnostic summary probabilities for the regulatory module."""
    m1 = draw.modality == 1
    return {
        "P_Appeal_Upheld": float(np.mean(draw.appeal_outcome == 0)),
        "P_Appeal_Partial": float(np.mean(draw.appeal_outcome == 1)),
        "P_Appeal_Overturned": float(np.mean(draw.appeal_outcome == 2)),
        "P_Enforced_2627": float(np.mean(draw.enforced_2627)),
        "P_Delayed_2728_Given_Liable": float(
            np.mean(~draw.enforced_2627[draw.appeal_outcome < 2])
            if np.any(draw.appeal_outcome < 2) else 0.0
        ),
        "P_Mode_SingleSeasonDed": float(np.mean(draw.modality == 1)),
        "P_Mode_StaggeredDed": float(np.mean(draw.modality == 2)),
        "P_Mode_ExpelChamp": float(np.mean(draw.modality == 3)),
        "P_Mode_ExpelLower": float(np.mean(draw.modality == 4)),
        "P_Mode_NonRelegating": float(np.mean(draw.modality == 5)),
        "Mean_SingleSeason_Ded": float(np.mean(draw.deduction_2627[m1])) if np.any(m1) else 0.0,
        "Median_SingleSeason_Ded": float(np.median(draw.deduction_2627[m1])) if np.any(m1) else 0.0,
        "Mean_T_Total_Days": float(np.mean(draw.t_total_days)),
    }


if __name__ == "__main__":
    rng = np.random.default_rng(42)
    for name, cfg in preset_regulatory_scenarios().items():
        if name == "No_Sanction":
            continue
        d = sample_regulatory_trajectories(100_000, cfg, rng)
        s = summarize_regulatory_draw(d)
        print(f"=== Scenario: {name} ===")
        for k, v in s.items():
            print(f"  {k:<30}: {v:.4f}")
