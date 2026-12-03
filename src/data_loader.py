"""
Data loading, standardization, and empirical preprocessing for 11 Premier League
seasons (2016-17 through 2026-27), 2025-26 EFL Championship, and the exact
remaining 2026-27 Premier League fixture calendar.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

# Canonical team-name normalization mapping across football-data.co.uk and fixturedownload.com
TEAM_NAME_MAP: Dict[str, str] = {
    "Man Utd": "Man United",
    "Manchester United": "Man United",
    "Manchester City": "Man City",
    "Spurs": "Tottenham",
    "Tottenham Hotspur": "Tottenham",
    "Nottingham Forest": "Nott'm Forest",
    "Brighton & Hove Albion": "Brighton",
    "AFC Bournemouth": "Bournemouth",
    "Leeds United": "Leeds",
    "Hull City": "Hull",
    "Coventry City": "Coventry",
    "Ipswich Town": "Ipswich",
    "Newcastle United": "Newcastle",
    "Wolverhampton Wanderers": "Wolves",
    "West Ham United": "West Ham",
    "Leicester City": "Leicester",
    "Sheffield United": "Sheffield United",
    "Luton Town": "Luton",
    "Norwich City": "Norwich",
    "Cardiff City": "Cardiff",
    "Stoke City": "Stoke",
    "Swansea City": "Swansea",
    "Huddersfield Town": "Huddersfield",
    "West Bromwich Albion": "West Brom",
}

HISTORICAL_SEASONS = [
    "1617", "1718", "1819", "1920", "2021",
    "2122", "2223", "2324", "2425", "2526",
]

# Official Premier League historical points deductions (for accurate historical table reconstruction)
HISTORICAL_DEDUCTIONS: Dict[str, Dict[str, int]] = {
    "2324": {"Everton": 8, "Nott'm Forest": 4},
}


def canonical_team(name: str) -> str:
    s = str(name).strip()
    return TEAM_NAME_MAP.get(s, s)


def load_football_data_csv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, encoding="utf-8-sig")
    df = df.dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"]).copy()
    df["HomeTeam"] = df["HomeTeam"].map(canonical_team)
    df["AwayTeam"] = df["AwayTeam"].map(canonical_team)
    df["FTHG"] = df["FTHG"].astype(int)
    df["FTAG"] = df["FTAG"].astype(int)
    # Parse date robustly (dd/mm/yyyy or dd/mm/yy)
    df["DateObj"] = pd.to_datetime(df["Date"], dayfirst=True, format="mixed")
    df = df.sort_values(["DateObj", "HomeTeam"]).reset_index(drop=True)

    # Extract best available closing 1X2 odds (Betfair Exchange -> Market Avg -> Bet365)
    for col in ["BFECH", "BFECD", "BFECA", "AvgCH", "AvgCD", "AvgCA", "B365CH", "B365CD", "B365CA",
                "PSCH", "PSCD", "PSCA", "AvgH", "AvgD", "AvgA", "B365H", "B365D", "B365A"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    if {"BFECH", "BFECD", "BFECA"}.issubset(df.columns):
        df["CloseH"] = df["BFECH"].fillna(df.get("AvgCH", np.nan)).fillna(df.get("B365CH", np.nan))
        df["CloseD"] = df["BFECD"].fillna(df.get("AvgCD", np.nan)).fillna(df.get("B365CD", np.nan))
        df["CloseA"] = df["BFECA"].fillna(df.get("AvgCA", np.nan)).fillna(df.get("B365CA", np.nan))
    elif {"PSCH", "PSCD", "PSCA"}.issubset(df.columns):
        df["CloseH"] = df["PSCH"].fillna(df.get("AvgCH", np.nan)).fillna(df.get("B365H", np.nan))
        df["CloseD"] = df["PSCD"].fillna(df.get("AvgCD", np.nan)).fillna(df.get("B365D", np.nan))
        df["CloseA"] = df["PSCA"].fillna(df.get("AvgCA", np.nan)).fillna(df.get("B365A", np.nan))
    elif {"AvgCH", "AvgCD", "AvgCA"}.issubset(df.columns):
        df["CloseH"] = df["AvgCH"].fillna(df.get("B365CH", np.nan))
        df["CloseD"] = df["AvgCD"].fillna(df.get("B365CD", np.nan))
        df["CloseA"] = df["AvgCA"].fillna(df.get("B365CA", np.nan))
    else:
        df["CloseH"] = df.get("B365H", np.nan)
        df["CloseD"] = df.get("B365D", np.nan)
        df["CloseA"] = df.get("B365A", np.nan)

    for col in ["HxG", "AxG", "HS", "AS", "HST", "AST"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    return df


def load_2627_data() -> Tuple[pd.DataFrame, pd.DataFrame, List[str]]:
    """Load 2026-27 played matches (with match-level xG & Betfair closing odds) and exact remaining 251 fixtures."""
    played_df = load_football_data_csv(RAW_DIR / "E0_2627.csv")
    with open(RAW_DIR / "epl_2026_fixtures.json", encoding="utf-8") as f:
        raw_fixtures = json.load(f)

    fix_rows = []
    for m in raw_fixtures:
        fix_rows.append({
            "MatchNumber": m["MatchNumber"],
            "RoundNumber": m["RoundNumber"],
            "DateUtc": pd.to_datetime(m["DateUtc"]),
            "HomeTeam": canonical_team(m["HomeTeam"]),
            "AwayTeam": canonical_team(m["AwayTeam"]),
            "HomeTeamScore": m["HomeTeamScore"],
            "AwayTeamScore": m["AwayTeamScore"],
        })
    fixtures_df = pd.DataFrame(fix_rows)

    # Identify exact played pairs from played_df to guarantee 100% consistency
    played_pairs = set(zip(played_df["HomeTeam"], played_df["AwayTeam"]))
    remaining_df = fixtures_df[
        ~fixtures_df.apply(lambda r: (r["HomeTeam"], r["AwayTeam"]) in played_pairs, axis=1)
    ].sort_values(["DateUtc", "RoundNumber", "MatchNumber"]).reset_index(drop=True)

    teams = sorted(set(fixtures_df["HomeTeam"]).union(set(fixtures_df["AwayTeam"])))
    assert len(teams) == 20, f"Expected 20 teams, got {len(teams)}"
    assert len(played_df) + len(remaining_df) == 380, (
        f"Played ({len(played_df)}) + Remaining ({len(remaining_df)}) != 380"
    )
    return played_df, remaining_df, teams


def load_historical_seasons() -> Dict[str, pd.DataFrame]:
    """Load 10 historical Premier League seasons (2016-17 to 2025-26)."""
    return {s: load_football_data_csv(RAW_DIR / f"E0_{s}.csv") for s in HISTORICAL_SEASONS}


def load_championship_2526() -> pd.DataFrame:
    """Load 2025-26 EFL Championship (552 matches) for promoted clubs Coventry, Ipswich, Hull."""
    return load_football_data_csv(RAW_DIR / "E1_2526.csv")


def build_league_table(
    matches_df: pd.DataFrame,
    teams: List[str] | None = None,
    deductions: Dict[str, int] | None = None,
) -> pd.DataFrame:
    """Compute exact Premier League standings with optional points deductions."""
    if teams is None:
        teams = sorted(set(matches_df["HomeTeam"]).union(set(matches_df["AwayTeam"])))
    deductions = deductions or {}
    has_xg = {"HxG", "AxG"}.issubset(matches_df.columns)

    stats = {
        t: {"Team": t, "P": 0, "W": 0, "D": 0, "L": 0, "GF": 0, "GA": 0,
            "xG": 0.0, "xGA": 0.0, "Pts": -deductions.get(t, 0), "Ded": deductions.get(t, 0)}
        for t in teams
    }
    for row in matches_df.itertuples(index=False):
        h, a = row.HomeTeam, row.AwayTeam
        hg, ag = int(row.FTHG), int(row.FTAG)
        stats[h]["P"] += 1
        stats[a]["P"] += 1
        stats[h]["GF"] += hg
        stats[h]["GA"] += ag
        stats[a]["GF"] += ag
        stats[a]["GA"] += hg
        if has_xg:
            stats[h]["xG"] += float(row.HxG)
            stats[h]["xGA"] += float(row.AxG)
            stats[a]["xG"] += float(row.AxG)
            stats[a]["xGA"] += float(row.HxG)
        if hg > ag:
            stats[h]["W"] += 1
            stats[h]["Pts"] += 3
            stats[a]["L"] += 1
        elif hg < ag:
            stats[a]["W"] += 1
            stats[a]["Pts"] += 3
            stats[h]["L"] += 1
        else:
            stats[h]["D"] += 1
            stats[h]["Pts"] += 1
            stats[a]["D"] += 1
            stats[a]["Pts"] += 1

    tbl = pd.DataFrame(stats.values())
    tbl["GD"] = tbl["GF"] - tbl["GA"]
    tbl["xGD"] = tbl["xG"] - tbl["xGA"]
    tbl["GD_minus_xGD"] = tbl["GD"] - tbl["xGD"]
    tbl = tbl.sort_values(["Pts", "GD", "GF", "Team"], ascending=[False, False, False, True]).reset_index(drop=True)
    tbl.insert(0, "Pos", np.arange(1, len(tbl) + 1))
    return tbl


def historical_relegation_benchmark() -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Compute 10-season (2016-17 to 2025-26) relegation threshold stats and
    empirical survival rate for teams with <= 10 points after 13 matches.
    """
    hist = load_historical_seasons()
    season_rows = []
    mw13_records = []

    for s, df in hist.items():
        ded = HISTORICAL_DEDUCTIONS.get(s, {})
        final_tbl = build_league_table(df, deductions=ded)
        relegated_teams = set(final_tbl.iloc[17:]["Team"])

        p17 = int(final_tbl.iloc[16]["Pts"])
        p18 = int(final_tbl.iloc[17]["Pts"])
        p19 = int(final_tbl.iloc[18]["Pts"])
        p20 = int(final_tbl.iloc[19]["Pts"])
        season_rows.append({
            "Season": f"20{s[:2]}-{s[2:]}",
            "Pts_17th": p17,
            "Pts_18th": p18,
            "Pts_19th": p19,
            "Pts_20th": p20,
            "Safe_Line": p18 + 1,
            "Relegated": ", ".join(final_tbl.iloc[17:]["Team"].tolist()),
        })

        # Reconstruct each club's first 13 played matches
        teams = sorted(set(df["HomeTeam"]).union(set(df["AwayTeam"])))
        for t in teams:
            t_matches = df[(df["HomeTeam"] == t) | (df["AwayTeam"] == t)].iloc[:13]
            pts, gf, ga = 0, 0, 0
            for r in t_matches.itertuples(index=False):
                if r.HomeTeam == t:
                    g1, g2 = int(r.FTHG), int(r.FTAG)
                else:
                    g1, g2 = int(r.FTAG), int(r.FTHG)
                gf += g1
                ga += g2
                pts += 3 if g1 > g2 else (1 if g1 == g2 else 0)
            final_pos = int(final_tbl.loc[final_tbl["Team"] == t, "Pos"].iloc[0])
            final_pts = int(final_tbl.loc[final_tbl["Team"] == t, "Pts"].iloc[0])
            mw13_records.append({
                "Season": f"20{s[:2]}-{s[2:]}",
                "Team": t,
                "Pts_MW13": pts,
                "GD_MW13": gf - ga,
                "Final_Pos": final_pos,
                "Final_Pts": final_pts,
                "Relegated": int(t in relegated_teams),
            })

    return pd.DataFrame(season_rows), pd.DataFrame(mw13_records)


def shin_devig(odds_h: float, odds_d: float, odds_a: float) -> Tuple[float, float, float]:
    """
    Convert 1X2 decimal odds into zero-margin probabilities using Shin's (1993) insider-trading model,
    falling back to proportional normalization if odds are already near-fair (e.g., Betfair Exchange).
    """
    inv = np.array([1.0 / odds_h, 1.0 / odds_d, 1.0 / odds_a], dtype=float)
    s = float(inv.sum())
    if s <= 1.005:
        p = inv / s
        return float(p[0]), float(p[1]), float(p[2])
    # Solve for Shin z in (0, 0.5) via bisection
    lo, hi = 0.0, 0.49
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        probs = (np.sqrt(mid**2 + 4.0 * (1.0 - mid) * (inv**2) / s) - mid) / (2.0 * (1.0 - mid))
        if probs.sum() > 1.0:
            lo = mid
        else:
            hi = mid
    z = 0.5 * (lo + hi)
    p = (np.sqrt(z**2 + 4.0 * (1.0 - z) * (inv**2) / s) - z) / (2.0 * (1.0 - z))
    p = p / p.sum()
    return float(p[0]), float(p[1]), float(p[2])


if __name__ == "__main__":
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    played, rem, teams = load_2627_data()
    tbl = build_league_table(played, teams)
    print("=== 2026-27 Premier League Standings (as of 2 Dec 2026, 129 matches) ===")
    print(tbl.to_string(index=False))

    print("\n=== Man City Pre- vs Post-Sept 29 Guilty Verdict Split ===")
    mc = played[(played["HomeTeam"] == "Man City") | (played["AwayTeam"] == "Man City")].copy()
    mc["IsHome"] = mc["HomeTeam"] == "Man City"
    mc["GF"] = np.where(mc["IsHome"], mc["FTHG"], mc["FTAG"])
    mc["GA"] = np.where(mc["IsHome"], mc["FTAG"], mc["FTHG"])
    mc["xG"] = np.where(mc["IsHome"], mc["HxG"], mc["AxG"])
    mc["xGA"] = np.where(mc["IsHome"], mc["AxG"], mc["HxG"])
    mc["Pts"] = np.where(mc["GF"] > mc["GA"], 3, np.where(mc["GF"] == mc["GA"], 1, 0))
    mc["Period"] = np.where(mc["DateObj"] < pd.Timestamp("2026-09-29"), "Pre-Verdict (<Sep 29)", "Post-Verdict (>=Sep 29)")
    print(mc.groupby("Period")[["Pts", "GF", "GA", "xG", "xGA"]].agg(["count", "mean", "sum"]))

    print("\n=== Man United 2026-27 Match-by-Match ===")
    mu = played[(played["HomeTeam"] == "Man United") | (played["AwayTeam"] == "Man United")].copy()
    mu["IsHome"] = mu["HomeTeam"] == "Man United"
    mu["Opp"] = np.where(mu["IsHome"], mu["AwayTeam"], mu["HomeTeam"])
    mu["GF"] = np.where(mu["IsHome"], mu["FTHG"], mu["FTAG"])
    mu["GA"] = np.where(mu["IsHome"], mu["FTAG"], mu["FTHG"])
    mu["xG"] = np.where(mu["IsHome"], mu["HxG"], mu["AxG"])
    mu["xGA"] = np.where(mu["IsHome"], mu["AxG"], mu["HxG"])
    print(mu[["Date", "IsHome", "Opp", "GF", "GA", "xG", "xGA"]].to_string(index=False))

    hist_sum, mw13 = historical_relegation_benchmark()
    print("\n=== 10-Season Premier League Relegation Thresholds (2016-17 to 2025-26) ===")
    print(hist_sum.to_string(index=False))
    sub8 = mw13[mw13["Pts_MW13"] <= 8]
    sub10 = mw13[mw13["Pts_MW13"] <= 10]
    print(f"\nHistorical teams with <=8 pts after MW13 (2016-26): {sub8['Relegated'].sum()}/{len(sub8)} relegated ({100*sub8['Relegated'].mean():.1f}%)")
    print(f"Historical teams with <=10 pts after MW13 (2016-26): {sub10['Relegated'].sum()}/{len(sub10)} relegated ({100*sub10['Relegated'].mean():.1f}%)")
    print("Teams with <=8 pts after MW13 who SURVIVED:")
    print(sub8[sub8["Relegated"] == 0][["Season", "Team", "Pts_MW13", "GD_MW13", "Final_Pos", "Final_Pts"]].to_string(index=False))
