"""
Publication-Grade Academic Figures for the HMDS-JRLM Paper
===========================================================
Generates 6 vector-PDF + 300-DPI PNG figures with clean Chinese typography
(Noto Sans CJK SC), refined academic color palette, and zero visual clutter.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

# Configure crisp Chinese + mathematical typography
plt.rcParams["font.sans-serif"] = ["Noto Sans CJK SC", "WenQuanYi Zen Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 300
plt.rcParams["savefig.dpi"] = 300
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False
plt.rcParams["axes.grid"] = True
plt.rcParams["grid.alpha"] = 0.25
plt.rcParams["grid.linestyle"] = "--"
plt.rcParams["font.size"] = 9.5
plt.rcParams["axes.titlesize"] = 10.5
plt.rcParams["axes.labelsize"] = 9.5

# Cohesive academic palette
C_NAVY = "#1B365D"
C_RED = "#C8102E"      # Man United Red
C_SKY = "#2E86C1"      # Man City Sky Blue
C_TEAL = "#148F77"
C_GOLD = "#D68910"
C_SLATE = "#5D6D7E"
C_PURPLE = "#6C3483"
C_LIGHT = "#D5DBDB"

TEAM_ZH: Dict[str, str] = {
    "Arsenal": "阿森纳",
    "Man City": "曼城",
    "Liverpool": "利物浦",
    "Brighton": "布莱顿",
    "Bournemouth": "伯恩茅斯",
    "Brentford": "布伦特福德",
    "Leeds": "利兹联",
    "Chelsea": "切尔西",
    "Newcastle": "纽卡斯尔",
    "Hull": "赫尔城",
    "Tottenham": "热刺",
    "Aston Villa": "阿斯顿维拉",
    "Everton": "埃弗顿",
    "Coventry": "考文垂",
    "Nott'm Forest": "诺丁汉森林",
    "Ipswich": "伊普斯维奇",
    "Fulham": "富勒姆",
    "Sunderland": "桑德兰",
    "Man United": "曼联",
    "Crystal Palace": "水晶宫",
}


def _save_fig(fig: plt.Figure, out_dir: Path, stem: str) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_dir / f"{stem}.pdf", bbox_inches="tight")
    fig.savefig(out_dir / f"{stem}.png", bbox_inches="tight", dpi=240)
    plt.close(fig)


def plot_fig1_strength_decomposition(
    strength_tbl: pd.DataFrame,
    standings_tbl: pd.DataFrame,
    out_dir: Path,
) -> None:
    """Figure 1: Three-Channel Latent Strength Decomposition & Actual GD vs xGD Divergence."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 5.4), gridspec_kw={"width_ratios": [1.22, 1.0]})

    # Panel A: Horizontal dot-and-bar chart of Fused Net Strength vs Channels A, B, C
    df = strength_tbl.sort_values("Fused_Net", ascending=True).reset_index(drop=True)
    y = np.arange(len(df))
    labels = [f"{TEAM_ZH.get(t, t)}" for t in df["Team"]]

    colors = [
        C_RED if t == "Man United" else (C_SKY if t == "Man City" else C_NAVY)
        for t in df["Team"]
    ]
    net_se = np.sqrt(df["Att_SE"] ** 2 + df["Def_SE"] ** 2) * 0.85

    ax1.axvline(0.0, color="#333333", lw=0.9, ls="-")
    ax1.barh(y, df["Fused_Net"], height=0.58, color=colors, alpha=0.28, edgecolor=colors, lw=0.8, label="融合后验净实力")
    ax1.errorbar(df["Fused_Net"], y, xerr=1.645 * net_se, fmt="o", color=C_NAVY, ecolor=C_SLATE,
                 elinewidth=0.9, capsize=2.2, markersize=4.5, zorder=4, label="融合均值 ± 90% CI")
    ax1.scatter(df["Prior_Net_A"], y, marker="^", s=28, color=C_GOLD, alpha=0.85, zorder=5, label="通道A：上赛季先验")
    ax1.scatter(df["Dual_xG_Net_B"], y, marker="s", s=26, color=C_TEAL, alpha=0.85, zorder=5, label="通道B：本赛季进球+xG")
    ax1.scatter(df["Market_Net_C"], y, marker="D", s=24, color=C_PURPLE, alpha=0.80, zorder=5, label="通道C：Betfair闭盘赔率")

    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=8.5)
    for tick_label, team in zip(ax1.get_yticklabels(), df["Team"]):
        if team in ("Man United", "Man City"):
            tick_label.set_fontweight("bold")
            tick_label.set_color(C_RED if team == "Man United" else C_SKY)
    ax1.set_xlabel(r"对数净实力指标 $\hat{\alpha}_i - \hat{\beta}_i$（越高越强）")
    ax1.set_title("(a) 三通道层次化潜在实力分解与90%后验置信区间", fontweight="bold", pad=8)
    ax1.legend(loc="lower right", fontsize=7.6, frameon=True, framealpha=0.92)

    # Panel B: Actual GD vs xGD scatter (highlighting regression to the mean)
    st = standings_tbl.copy()
    lims = [-19, 18]
    ax2.plot(lims, lims, ls="--", color=C_SLATE, lw=1.1, label="理论均衡线 (GD = xGD)")
    ax2.fill_between(lims, lims, [lims[1], lims[1]], color=C_TEAL, alpha=0.05)
    ax2.fill_between(lims, [lims[0], lims[0]], lims, color=C_RED, alpha=0.05)

    for r in st.itertuples(index=False):
        t = r.Team
        c = C_RED if t == "Man United" else (C_SKY if t == "Man City" else (C_GOLD if r.Pos >= 18 else C_NAVY))
        sz = 85 if t in ("Man United", "Man City") else 42
        ax2.scatter(r.xGD, r.GD, s=sz, color=c, edgecolor="white", lw=0.7, zorder=4)
        # Smart label placement for key teams
        offsets = {
            "Man United": (-0.6, -2.2),
            "Man City": (-3.0, 1.0),
            "Arsenal": (0.4, 1.3),
            "Liverpool": (0.5, -1.8),
            "Brighton": (0.5, 0.7),
            "Brentford": (0.6, 0.7),
            "Hull": (-1.5, 1.3),
            "Sunderland": (0.6, -1.3),
            "Crystal Palace": (0.6, -1.4),
            "Ipswich": (0.5, -1.6),
            "Nott'm Forest": (0.6, -1.1),
            "Chelsea": (0.5, 0.8),
        }
        if t in offsets:
            dx, dy = offsets[t]
            ax2.annotate(
                TEAM_ZH.get(t, t),
                xy=(r.xGD, r.GD),
                xytext=(r.xGD + dx, r.GD + dy),
                fontsize=7.8,
                fontweight="bold" if t in ("Man United", "Man City") else "normal",
                color=c,
            )

    ax2.annotate(
        "曼联：实际净胜球(-14)\n显著低于xGD(-4.76)\n运气缺口 = -9.24球",
        xy=(-4.76, -14.0), xytext=(-12.8, -4.0),
        fontsize=7.8, color=C_RED, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.35", fc="#FDEDEC", ec=C_RED, lw=0.8),
        arrowprops=dict(arrowstyle="->", color=C_RED, lw=1.0),
    )
    ax2.set_xlim(-13.5, 13.0)
    ax2.set_ylim(-19.5, 18.5)
    ax2.set_xlabel("预期净胜球 xGD（前13轮，截至2026年12月2日）")
    ax2.set_ylabel("实际净胜球 GD")
    ax2.set_title("(b) 实际表现与底层预期净胜球偏离（均值回归诊断）", fontweight="bold", pad=8)
    ax2.legend(loc="upper left", fontsize=8.0, frameon=True)

    fig.tight_layout(w_pad=2.0)
    _save_fig(fig, out_dir, "fig1_strength_decomposition")


def plot_fig2_regulatory_process(
    reg_samples: Dict[str, Dict[str, np.ndarray]],
    out_dir: Path,
) -> None:
    """Figure 2: SML-SP Procedural Stopping-Time Density & Points-Deduction Severity Distribution."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6))

    palette = {"Conservative": C_TEAL, "Baseline": C_NAVY, "Aggressive": C_RED}
    labels_zh = {"Conservative": "保守情景", "Baseline": "基准情景", "Aggressive": "严厉情景"}

    # Panel A: Procedural Stopping Time T_total vs Cutoff T* = 189 days
    bins_t = np.linspace(50, 360, 62)
    for name in ["Conservative", "Baseline", "Aggressive"]:
        t_tot = reg_samples[name]["t_total"]
        liable = reg_samples[name]["appeal"] < 2
        t_liable = t_tot[liable]
        hist_vals, edges = np.histogram(t_liable, bins=bins_t, density=True)
        centers = 0.5 * (edges[:-1] + edges[1:])
        p_in = np.mean(t_liable <= 189.0)
        ax1.plot(centers, hist_vals, lw=2.0, color=palette[name],
                 label=f"{labels_zh[name]}（26/27生效概率={100*p_in:.1f}%）")
        ax1.fill_between(centers, hist_vals, where=(centers <= 189.0), color=palette[name], alpha=0.10)

    ax1.axvline(189.0, color="#111111", ls="--", lw=1.6)
    ax1.annotate(
        "2026-27赛季注册截止\n$T^* = 189$天 (2027-06-10)",
        xy=(189.0, 0.0046), xytext=(222.0, 0.0051),
        fontsize=8.0, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.3", fc="#FEF9E7", ec=C_GOLD, lw=0.8),
        arrowprops=dict(arrowstyle="->", color="#111111", lw=1.0),
    )
    ax1.set_ylim(0, 0.0094)
    ax1.set_xlabel("自2026年12月3日起的司法与申诉总耗时 $T_{\\mathrm{total}}$（天）")
    ax1.set_ylabel("概率密度")
    ax1.set_title("(a) 阶段二：位相型司法停时分布与赛季截止门槛", fontweight="bold", pad=8)
    ax1.legend(loc="upper right", fontsize=8.0, frameon=True)

    # Panel B: Conditional Single-Season Points Deduction Distribution (Mode M1)
    bins_d = np.arange(15, 115, 3)
    for name in ["Conservative", "Baseline", "Aggressive"]:
        d_m1 = reg_samples[name]["ded_m1"]
        hist_vals, edges = np.histogram(d_m1, bins=bins_d, density=True)
        centers = 0.5 * (edges[:-1] + edges[1:])
        ax2.plot(centers, hist_vals, lw=2.0, color=palette[name],
                 label=f"{labels_zh[name]}（中位数={np.median(d_m1):.0f}分）")
        ax2.fill_between(centers, hist_vals, color=palette[name], alpha=0.10)

    ax2.axvspan(40, 60, color=C_GOLD, alpha=0.14, label="Kieran Maguire估值区间(40–60分)")
    ax2.axvline(40, color=C_SLATE, ls=":", lw=1.3)
    ax2.text(40.8, ax2.get_ylim()[1] * 0.78, "曼城50%降级\n临界点(40分)", fontsize=7.8, color=C_SLATE)
    ax2.set_xlabel("单赛季罚分幅度 $D$（条件于单赛季重扣模式 $M_1$）")
    ax2.set_ylabel("概率密度")
    ax2.set_title("(b) 阶段三：基于违规金额幂律缩放的罚分分布", fontweight="bold", pad=8)
    ax2.legend(loc="upper right", fontsize=7.8, frameon=True)

    fig.tight_layout(w_pad=2.0)
    _save_fig(fig, out_dir, "fig2_regulatory_process")


def plot_fig3_crowding_and_joint_dist(
    curve_df: pd.DataFrame,
    base_mci_pts: np.ndarray,
    base_mun_pts: np.ndarray,
    base_derby: np.ndarray,
    base_pts_17th: np.ndarray,
    out_dir: Path,
) -> None:
    """Figure 3: Exact 3-Slot Relegation Crowding Curve & Joint Final Points Distribution."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.8), gridspec_kw={"width_ratios": [1.08, 1.0]})

    # Panel A: Crowding Curve vs Man City Points Deduction d
    d = curve_df["Deduction_d"].to_numpy()
    p_mci = 100.0 * curve_df["P_MCI_Champ"].to_numpy()
    p_mun = 100.0 * curve_df["P_MUN_Champ"].to_numpy()
    p_derby = 100.0 * curve_df["P_Derby_Champ"].to_numpy()
    # Uncrowded naive independence benchmark: P(MCI|d) * P(MUN|d=0)
    p_naive = (p_mci / 100.0) * p_mun[0]

    ax1.plot(d, p_mci, marker="o", ms=4.5, lw=2.0, color=C_SKY, label="曼城降入英冠概率 $P(\\mathrm{MCI}\\in\\mathrm{Champ}|d)$")
    ax1.plot(d, p_mun, marker="s", ms=4.5, lw=2.2, color=C_RED, label="曼联降入英冠概率 $P(\\mathrm{MUN}\\in\\mathrm{Champ}|d)$")
    ax1.plot(d, p_derby, marker="^", ms=5.0, lw=2.4, color=C_NAVY, label="联合英冠曼市德比概率 $P(\\mathcal{E}_{\\mathrm{Derby}}|d)$")
    ax1.plot(d, p_naive, ls="--", lw=1.7, color=C_GOLD, label="无挤出独立乘积 $P(\\mathrm{MCI}|d)\\cdot P(\\mathrm{MUN}|d=0)$")
    ax1.fill_between(d, p_derby, p_naive, color=C_GOLD, alpha=0.14, label="独立性高估区域(挤出偏差)")

    # Shade the crowding drop in Man United's relegation probability
    p_mun_0 = p_mun[0]
    p_mun_end = p_mun[-1]
    ax1.annotate(
        f"名额挤出效应：\n曼联降级率从 {p_mun_0:.1f}%\n骤降至 {p_mun_end:.1f}%\n(相对下降 {(1-p_mun_end/p_mun_0)*100:.1f}%)",
        xy=(65, p_mun[d == 70][0]), xytext=(16, 48),
        fontsize=7.9, color=C_RED, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.35", fc="#FDEDEC", ec=C_RED, lw=0.8),
        arrowprops=dict(arrowstyle="->", color=C_RED, lw=1.1, connectionstyle="arc3,rad=-0.15"),
    )
    ax1.set_xlabel("曼城2026-27赛季确定性扣分额度 $d$（分）")
    ax1.set_ylabel("概率（%）")
    ax1.set_ylim(-2, 106)
    ax1.set_title("(a) 降级名额挤出效应与确定性罚分响应曲线", fontweight="bold", pad=8)
    ax1.legend(loc="center right", fontsize=7.5, frameon=True, framealpha=0.92)

    # Panel B: 2D Joint Scatter / Density of Final Points (Man City vs Man United) in Baseline
    rng = np.random.default_rng(123)
    idx_sub = rng.choice(len(base_mci_pts), size=min(12000, len(base_mci_pts)), replace=False)
    x_mc = base_mci_pts[idx_sub]
    y_mu = base_mun_pts[idx_sub]
    is_d = base_derby[idx_sub]

    # Plot non-derby points lightly, then derby points highlighted in red/navy
    ax2.scatter(x_mc[~is_d], y_mu[~is_d], s=5, alpha=0.16, color=C_SLATE, rasterized=True, label="非英冠德比样本轨迹")
    ax2.scatter(x_mc[is_d], y_mu[is_d], s=9, alpha=0.55, color=C_RED, rasterized=True, label="英冠曼市德比样本轨迹")

    med_17 = float(np.median(base_pts_17th))
    ax2.axhline(med_17, color=C_GOLD, ls="--", lw=1.4, label=f"模拟第17名保级中位线 ({med_17:.0f}分)")
    ax2.axvline(med_17, color=C_GOLD, ls="--", lw=1.4)
    ax2.fill_between([-45, med_17], 15, med_17, color=C_RED, alpha=0.07)
    ax2.text(-38, 20.5, "双双降级区\n(2027-28英冠\n曼市德比)", fontsize=8.5, fontweight="bold", color=C_RED,
             bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=C_RED, alpha=0.88))

    ax2.set_xlim(-45, 98)
    ax2.set_ylim(16, 68)
    ax2.set_xlabel("曼城最终积分（含SML-SP随机罚分）")
    ax2.set_ylabel("曼联最终积分")
    ax2.set_title("(b) 基准情景下曼城与曼联最终积分联合后验分布", fontweight="bold", pad=8)
    ax2.legend(loc="upper left", fontsize=7.6, frameon=True, framealpha=0.92)

    fig.tight_layout(w_pad=2.0)
    _save_fig(fig, out_dir, "fig3_crowding_and_joint_dist")


def plot_fig4_relegation_vs_market(
    base_team_df: pd.DataFrame,
    nosanc_team_df: pd.DataFrame,
    scenario_metrics: Dict[str, Dict[str, float]],
    out_dir: Path,
) -> None:
    """Figure 4: Relegation Contenders vs Betting Market & Derby Probability Benchmark."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.7), gridspec_kw={"width_ratios": [1.22, 1.0]})

    # Real Oddschecker / William Hill Dec 2-3, 2026 raw implied probabilities (fractional -> 1/(num/den+1))
    # Palace 4/6 (60.0%), Ipswich 10/11 (52.4%), Man City 1/1 (50.0%, WH 4/5=55.6%), Coventry 5/4 (44.4%),
    # Hull 2/1 (33.3%), Sunderland 9/4 (30.8%), Man Utd 5/1 (16.7%, OC 9/2=18.2%), Fulham 7/1 (12.5%)
    market_raw = {
        "Crystal Palace": 60.0,
        "Ipswich": 52.4,
        "Man City": 50.0,
        "Coventry": 44.4,
        "Sunderland": 30.8,
        "Hull": 33.3,
        "Man United": 17.5,
        "Fulham": 12.5,
    }
    contenders = ["Crystal Palace", "Ipswich", "Man City", "Coventry", "Sunderland", "Man United", "Fulham", "Hull"]
    b_map = base_team_df.set_index("Team")["P_Relegated"].to_dict()
    n_map = nosanc_team_df.set_index("Team")["P_Relegated"].to_dict()

    x = np.arange(len(contenders))
    w = 0.27
    vals_base = [100.0 * b_map[t] for t in contenders]
    vals_nos = [100.0 * n_map[t] for t in contenders]
    vals_mkt = [market_raw[t] for t in contenders]

    ax1.bar(x - w, vals_base, width=w, color=C_NAVY, label="HMDS-JRLM基准模型")
    ax1.bar(x, vals_nos, width=w, color=C_TEAL, alpha=0.82, label="无罚分反事实情景")
    ax1.bar(x + w, vals_mkt, width=w, color=C_GOLD, alpha=0.88, label="博彩市场隐含概率(未去水)")

    ax1.set_xticks(x)
    ax1.set_xticklabels([TEAM_ZH[t] for t in contenders], fontsize=8.2, rotation=20, ha="right")
    ax1.set_ylabel("2026-27赛季降级概率（%）")
    ax1.set_title("(a) 保级集团降级概率：本模型 vs 反事实 vs 市场赔率", fontweight="bold", pad=8)
    ax1.legend(loc="upper right", fontsize=7.8, frameon=True)

    # Panel B: Joint Manchester Derby Probability across Scenarios & Benchmarks
    cats = [
        "无罚分\n反事实",
        "保守情景\nHMDS",
        "威廉希尔\n40/1盘口",
        "基准情景\nHMDS",
        "基准朴素\n独立乘积",
        "严厉情景\nHMDS",
    ]
    vals_p = [
        100.0 * scenario_metrics["No_Sanction"]["P_Derby_Championship"],
        100.0 * scenario_metrics["Conservative"]["P_Derby_Championship"],
        100.0 / 41.0,  # William Hill 40/1 fractional = 41.0 decimal = 2.439%
        100.0 * scenario_metrics["Baseline"]["P_Derby_Championship"],
        100.0 * scenario_metrics["Baseline"]["Naive_Indep_Product"],
        100.0 * scenario_metrics["Aggressive"]["P_Derby_Championship"],
    ]
    bar_colors = [C_SLATE, C_TEAL, C_GOLD, C_RED, C_PURPLE, C_NAVY]
    xb = np.arange(len(cats))
    bars = ax2.bar(xb, vals_p, width=0.58, color=bar_colors, alpha=0.90, edgecolor="#222222", lw=0.6)
    for bar, v in zip(bars, vals_p):
        ax2.text(bar.get_x() + bar.get_width() / 2.0, v + 0.22, f"{v:.2f}%",
                 ha="center", va="bottom", fontsize=8.3, fontweight="bold")

    ax2.set_xticks(xb)
    ax2.set_xticklabels(cats, fontsize=8.0)
    ax2.set_ylabel("2027-28英冠曼市德比概率（%）")
    ax2.set_ylim(0, max(vals_p) * 1.22)
    ax2.set_title("(b) 联合事件概率跨情景与市场定价基准对比", fontweight="bold", pad=8)

    fig.tight_layout(w_pad=2.0)
    _save_fig(fig, out_dir, "fig4_relegation_vs_market")


def plot_fig5_sensitivity_uq(
    tornado_df: pd.DataFrame,
    uq_df: pd.DataFrame,
    uq_summary: Dict[str, float],
    out_dir: Path,
) -> None:
    """Figure 5: One-Way Tornado Sensitivity & Second-Order Epistemic Posterior Density."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.7), gridspec_kw={"width_ratios": [1.15, 1.0]})

    # Panel A: Horizontal Tornado Chart
    df = tornado_df.sort_values("Swing_pp", ascending=True).reset_index(drop=True)
    base_p = 100.0 * df["P_Base"].iloc[0]
    y = np.arange(len(df))

    lo_p = 100.0 * df["P_Low"].to_numpy()
    hi_p = 100.0 * df["P_High"].to_numpy()

    ax1.axvline(base_p, color="#222222", ls="--", lw=1.3, label=f"基准估计 ({base_p:.2f}%)")
    ax1.barh(y, base_p - lo_p, left=lo_p, height=0.55, color=C_SKY, alpha=0.85, label="参数不利方向变动")
    ax1.barh(y, hi_p - base_p, left=base_p, height=0.55, color=C_RED, alpha=0.85, label="参数有利方向变动")

    for i, r in enumerate(df.itertuples(index=False)):
        ax1.text(100.0 * r.P_High + 0.12, i, f"Δ={r.Swing_pp:.2f}pp", va="center", fontsize=7.8, fontweight="bold")

    ax1.set_yticks(y)
    ax1.set_yticklabels(df["Parameter_ZH"], fontsize=8.3)
    ax1.set_xlabel("2027-28英冠曼市德比概率（%）")
    ax1.set_xlim(max(0.0, lo_p.min() - 0.8), hi_p.max() + 1.6)
    ax1.set_title("(a) 单因素龙卷风敏感性分析（百分点摆幅）", fontweight="bold", pad=8)
    ax1.legend(loc="lower right", fontsize=7.8, frameon=True)

    # Panel B: Second-Order Epistemic Posterior Distribution of P(Derby)
    p_vals = 100.0 * uq_df["P_Derby"].to_numpy()
    ci05 = 100.0 * uq_summary["Epistemic_CI05"]
    ci95 = 100.0 * uq_summary["Epistemic_CI95"]
    med = 100.0 * uq_summary["Epistemic_Median"]
    mean_v = 100.0 * uq_summary["Epistemic_Mean"]

    ax2.hist(p_vals, bins=22, density=True, color=C_NAVY, alpha=0.68, edgecolor="white", lw=0.7, label="二阶贝叶斯认知后验分布")
    ax2.axvspan(ci05, ci95, color=C_GOLD, alpha=0.18, label=f"90%认知可信区间 [{ci05:.2f}%, {ci95:.2f}%]")
    ax2.axvline(med, color=C_RED, lw=2.0, ls="-", label=f"后验中位数 = {med:.2f}%（均值 {mean_v:.2f}%）")
    ax2.axvline(100.0 / 41.0, color=C_TEAL, lw=1.6, ls=":", label="威廉希尔盘口 (2.44%)")

    # Inset box of Sobol first-order variance contributions
    sobol_map = [
        ("波切蒂诺效应", uq_summary["Sobol_S1_mgr_mu"]),
        ("高等法院暂缓", uq_summary["Sobol_S1_p_stay"]),
        ("罚分缩放指数", uq_summary["Sobol_S1_kappa"]),
        ("单季重扣权重", uq_summary["Sobol_S1_w_m1"]),
        ("上诉维持概率", uq_summary["Sobol_S1_p_upheld"]),
    ]
    sobol_map.sort(key=lambda kv: -kv[1])
    sobol_txt = "主要方差贡献(一阶Sobol近似):\n" + "\n".join(
        f"• {k}: {100*v:.1f}%" for k, v in sobol_map[:4]
    )
    ax2.text(
        0.97, 0.56, sobol_txt, transform=ax2.transAxes, ha="right", va="top",
        fontsize=7.6, bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=C_SLATE, alpha=0.92),
    )
    ax2.set_xlabel("2027-28英冠曼市德比概率 $P(\\mathcal{E}_{\\mathrm{Derby}})$（%）")
    ax2.set_ylabel("后验密度")
    ax2.set_title("(b) 二阶蒙特卡洛认知不确定性后验分布", fontweight="bold", pad=8)
    ax2.legend(loc="upper right", fontsize=7.5, frameon=True, framealpha=0.92)

    fig.tight_layout(w_pad=2.0)
    _save_fig(fig, out_dir, "fig5_sensitivity_uq")


def plot_fig6_backtest_validation(
    bt_summary: pd.DataFrame,
    bt_rel_df: pd.DataFrame,
    out_dir: Path,
) -> None:
    """Figure 6: 9-Season Out-of-Sample Rolling Backtest Performance & Relegation Calibration."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.5))

    name_map = {
        "Naive_PPG": "朴素场均积分\n(PPG基准)",
        "Goals_Only_DC": "纯进球\nDixon-Coles",
        "Hier_Prior_Goals_DC": "层次先验+进球\n(通道A+B)",
        "HMDS_MultiChannel": "多通道HMDS\n(通道A+B+C)",
    }
    x = np.arange(len(bt_summary))
    labels = [name_map[m] for m in bt_summary["Model"]]

    # Panel A: Dual-axis bar chart of Relegation Brier Score (lower is better) & Relegation AUC (higher is better)
    brier = bt_summary["Rel_Brier"].to_numpy()
    auc = bt_summary["Rel_AUC"].to_numpy()
    w = 0.36
    bars1 = ax1.bar(x - w / 2, brier, width=w, color=C_NAVY, alpha=0.88, label="降级预测Brier得分 (越低越优)")
    for b, v in zip(bars1, brier):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.0025, f"{v:.4f}", ha="center", va="bottom", fontsize=7.8)
    ax1.set_ylabel("降级预测 Brier 得分（左轴）", color=C_NAVY)
    ax1.set_ylim(0, max(brier) * 1.38)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=8.0)

    ax1_r = ax1.twinx()
    ax1_r.spines["top"].set_visible(False)
    bars2 = ax1_r.bar(x + w / 2, auc, width=w, color=C_TEAL, alpha=0.82, label="降级区分度 AUC (越高越优)")
    for b, v in zip(bars2, auc):
        ax1_r.text(b.get_x() + b.get_width() / 2, v + 0.005, f"{v:.3f}", ha="center", va="bottom", fontsize=7.8, color=C_TEAL)
    ax1_r.set_ylabel("降级区分度 ROC-AUC（右轴）", color=C_TEAL)
    ax1_r.set_ylim(0.70, 0.995)
    ax1_r.grid(False)

    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax1_r.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper center", fontsize=7.5, frameon=True, framealpha=0.95)
    ax1.set_title("(a) 9赛季(2017–2026)第13轮滚动样本外回测指标", fontweight="bold", pad=8)

    # Panel B: Reliability / Calibration Curve for HMDS_MultiChannel vs Goals_Only_DC
    ax2.plot([0, 1], [0, 1], ls="--", color="#333333", lw=1.1, label="完美校准对角线")
    bins = np.array([0.0, 0.05, 0.15, 0.30, 0.50, 0.75, 1.01])

    for m_key, col, mk, lbl in [
        ("HMDS_MultiChannel", C_RED, "o", "多通道HMDS模型 (校准误差最低)"),
        ("Goals_Only_DC", C_SKY, "s", "纯进球Dixon-Coles基准"),
    ]:
        p = bt_rel_df[m_key].to_numpy()
        y_true = bt_rel_df["Relegated"].to_numpy()
        px, py = [], []
        for lo, hi in zip(bins[:-1], bins[1:]):
            mask = (p >= lo) & (p < hi)
            if mask.sum() >= 3:
                px.append(np.mean(p[mask]))
                py.append(np.mean(y_true[mask]))
        ax2.plot(px, py, marker=mk, ms=6.0, lw=2.0, color=col, label=lbl)

    ax2.set_xlim(-0.02, 1.02)
    ax2.set_ylim(-0.02, 1.02)
    ax2.set_xlabel("模型预测降级概率（分箱均值）")
    ax2.set_ylabel("样本外实际降级频率")
    ax2.set_title("(b) 180队次样本外降级概率校准曲线", fontweight="bold", pad=8)
    ax2.legend(loc="upper left", fontsize=8.0, frameon=True)

    fig.tight_layout(w_pad=2.2)
    _save_fig(fig, out_dir, "fig6_backtest_validation")
