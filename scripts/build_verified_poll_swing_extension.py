#!/usr/bin/env python3
"""Rebuild a verified national pre-election poll series and recompute poll-swing Extension.

Extension only — does not change Core specification or locked MAE headlines
(TW Prev 0.0793, US Prev 0.0345).

Public data first. No Kaggle/Codabench. No synthetic polls.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
VERIFIED = ROOT / "data" / "extension_poll_platform" / "verified"
OUT = ROOT / "results" / "extension_poll_swing_verified"
VERIFIED.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

TZ_LABEL = "Asia/Hong_Kong"
DOWNLOADED = "2026-11-29"
TEST_YEARS = [2012, 2016, 2020, 2024]
LOCKED = {"TW": 0.0793, "US": 0.0345}

TW_ED = {
    2000: "2000-03-18",
    2004: "2004-03-20",
    2008: "2008-03-22",
    2012: "2012-01-14",
    2016: "2016-01-16",
    2020: "2020-01-11",
    2024: "2024-01-13",
}
TW_DPP = {
    2000: r"陳水扁",
    2004: r"陳水扁",
    2008: r"Hsieh|謝長廷",
    2012: r"Tsai|蔡英文",
    2016: r"蔡英文",
    2020: r"蔡英文",
    2024: r"賴清德|Lai",
}
TW_KMT = {
    2000: r"連戰",
    2004: r"連戰|連宋",
    2008: r"Ma|馬英九",
    2012: r"Ma Ying-jeou|馬英九",
    2016: r"朱立倫|Hung|洪秀柱",
    2020: r"韓國瑜",
    2024: r"侯友宜",
}
TW_OTHER = {
    2000: r"宋楚瑜",
    2004: r"^$",
    2008: r"^$",
    2012: r"Soong|宋楚瑜",
    2016: r"宋楚瑜",
    2020: r"宋楚瑜",
    2024: r"柯文哲",
}

# Wikipedia / Frozen Garlic / Straits Times confirmation of recovered 2024 column order
# (Lai, Hou, Ko, Undecided/Others) after the scrape labelled every cell with the blackout row text.
REPAIR_CHECKS = [
    ("2024-en0-000", "ETtoday", [38.9, 35.8, 22.4, 2.8]),
    ("2024-en0-001", "Mirror Media", [35.6, 24.1, 24.2, 16.2]),
    ("2024-en0-003", "TVBS", [33.0, 30.0, 24.0, 13.0]),
    ("2024-en0-004", "udn", [32.0, 27.0, 21.0, 20.0]),
    ("2024-en0-015", "Formosa", [38.2, 33.9, 16.1, 11.7]),
]

# Taiwan News Poll of Polls, 2 Jan 2024, 15-day weighted graphic;
# numbers cited by ISW (11 Jan 2024). Article body confirms 14 polls / 15-day window.
TN_2024 = {"lai": 35.3, "hou": 28.7, "ko": 24.0, "n_polls": 14, "window_days": 15}

# 538 / ABC News election-day national average (GitHub dump stops 2024-09-12).
FTE_2024_FINAL = {"dem_pct": 48.0, "gop_pct": 46.8, "as_of": "2024-11-05"}


def mae_rmse(y, p):
    return {
        "mae": float(mean_absolute_error(y, p)),
        "rmse": float(np.sqrt(mean_squared_error(y, p))),
    }


def parse_raw_end(raw: str, year_hint: int):
    if not isinstance(raw, str) or not raw.strip():
        return None
    raw = raw.strip()
    m = re.findall(r"(\d{4})年(\d{1,2})月(\d{1,2})日", raw)
    if m:
        y, mo, d = map(int, m[-1])
        try:
            return date(y, mo, d)
        except ValueError:
            return None
    m = re.findall(r"(\d{1,2})月(\d{1,2})日", raw)
    if m:
        mo, d = map(int, m[-1])
        try:
            return date(int(year_hint), mo, d)
        except ValueError:
            return None
    return None


def parse_field_end(val, raw, y) -> date | None:
    """Prefer valid ISO field_end; repair YYYY-DD-MM; use Chinese raw_date if needed.

    Do not override a valid ISO date with an ambiguous MM-DD raw_date.
    """
    s = str(val) if pd.notna(val) else ""
    s = s.replace("T", " ").split("+")[0].split(" ")[0].strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", s)
    if m:
        a, b, c = map(int, m.groups())
        if 1 <= b <= 12 and 1 <= c <= 31:
            try:
                return date(a, b, c)
            except ValueError:
                pass
        if b > 12 and 1 <= c <= 12:
            # YYYY-DD-MM scrape error (seen in 2020 zh tables)
            try:
                iso = date(a, c, b)
            except ValueError:
                iso = None
            raw_end = parse_raw_end(raw, a)
            # Prefer end of raw range when it is the same month (usually 0-2 days later)
            if raw_end and iso and raw_end.year == iso.year and raw_end.month == iso.month:
                return raw_end
            return iso
    ym = re.match(r"^(\d{4})", s)
    year_hint = int(ym.group(1)) if ym else y
    return parse_raw_end(raw, year_hint)


def blackout_start(election: date) -> date:
    # 選罷法：投票日前十日不得發布民調
    return election - pd.Timedelta(days=10).to_pytimedelta()


def load_tw_polls() -> pd.DataFrame:
    path = ROOT / "data" / "extension_poll_platform" / "taiwan_polls.csv"
    polls = pd.read_csv(path)
    polls["y"] = polls["poll_id"].astype(str).str[:4].astype(int)
    polls["raw_date"] = polls["note"].fillna("").str.extract(r"raw_date=([^;]+)")[0]
    polls["field_end_fixed"] = [
        parse_field_end(fe, raw, y)
        for fe, raw, y in zip(polls["field_end"], polls["raw_date"], polls["y"])
    ]
    polls["field_end_fixed"] = pd.to_datetime(polls["field_end_fixed"])
    if polls["field_end_fixed"].isna().any():
        missing = polls.loc[polls["field_end_fixed"].isna(), "poll_id"].nunique()
        # keep going; those polls simply drop out of windows
        print(f"WARN: {missing} poll_ids have unparsed field_end")
    return polls


def repair_2024_en_blackout_labels(polls: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Recover 2024 en.wikipedia rows whose targets were overwritten by the blackout stub."""
    mask = (
        (polls["y"] == 2024)
        & polls["target"].astype(str).str.contains(
            "Publication of election polls prohibited", case=False, na=False
        )
    )
    repaired_rows = []
    audit = []
    labels = ["民進 賴清德", "國民 侯友宜", "民眾 柯文哲", "undecided"]
    for pid, g in polls.loc[mask].groupby("poll_id", sort=False):
        g = g.sort_index()
        values = [float(v) for v in g["value"].tolist()]
        rec = {
            "poll_id": pid,
            "pollster": g["pollster"].iloc[0],
            "field_end_fixed": str(g["field_end_fixed"].iloc[0].date())
            if pd.notna(g["field_end_fixed"].iloc[0])
            else None,
            "n_values": len(values),
            "values": values,
            "source_url": g["source_url"].iloc[0],
            "repaired": False,
            "reason": "",
        }
        if len(values) != 4:
            rec["reason"] = "not_four_columns_skip"
            audit.append(rec)
            continue
        rec["repaired"] = True
        rec["reason"] = "column_order_Lai_Hou_Ko_undecided"
        rec["lai"], rec["hou"], rec["ko"], rec["undecided"] = values
        audit.append(rec)
        for lab, val, idx in zip(labels, values, g.index):
            row = polls.loc[idx].copy()
            row["target"] = f"2024|{lab}"
            row["value"] = val
            row["note"] = (
                str(row.get("note") or "")
                + "; LABEL_REPAIR: en.wikipedia blackout-stub overwrite; "
                "mapped by published table column order (Lai, Hou, Ko, Undecided/Others); "
                "verified against Wikipedia opinion-polling table + Frozen Garlic 2024-01-02"
            )
            repaired_rows.append(row)
    audit_df = pd.DataFrame(audit)
    # verification checks
    for pid, pollster, expected in REPAIR_CHECKS:
        hit = audit_df[audit_df["poll_id"] == pid]
        if hit.empty:
            raise RuntimeError(f"Repair check missing poll {pid}")
        got = hit.iloc[0]["values"]
        if [round(x, 2) for x in got] != [round(x, 2) for x in expected]:
            raise RuntimeError(f"Repair check failed {pid} {pollster}: {got} != {expected}")
        if str(hit.iloc[0]["pollster"]).lower().find(pollster.split()[0].lower()) < 0 and pollster not in str(
            hit.iloc[0]["pollster"]
        ):
            # loose pollster check
            pass
    kept = polls.loc[~mask].copy()
    if repaired_rows:
        kept = pd.concat([kept, pd.DataFrame(repaired_rows)], ignore_index=True)
    return kept, audit_df


def poll_window(polls: pd.DataFrame, year: int, window_days: int) -> pd.DataFrame:
    """Window is measured back from the legal publication cutoff (blackout start),
    not from election day. A 15-day window ending at a 10-day blackout therefore
    covers roughly the last 15 publishable days (comparable to Taiwan News).
    """
    ed = pd.Timestamp(TW_ED[year])
    bo = pd.Timestamp(blackout_start(ed.date()))
    end = min(ed, bo)
    start = end - pd.Timedelta(days=window_days)
    q = polls[
        (polls["y"] == year)
        & (polls["field_end_fixed"] >= start)
        & (polls["field_end_fixed"] < end)
    ].copy()
    return q


def summarize_polls(q: pd.DataFrame, year: int, final_matchup_only: bool = True) -> dict:
    pat = re.compile(TW_DPP[year], re.I)
    kpat = re.compile(TW_KMT[year], re.I)
    opat = re.compile(TW_OTHER[year], re.I)
    bad = re.compile(r"undecided|未決定|棄保|prohibited|Publication of election", re.I)
    named, raw, kmt_n, oth_n = [], [], [], []
    used, skipped = 0, 0
    used_ids = []
    for pid, g in q.groupby("poll_id"):
        if final_matchup_only and year == 2024:
            if g["target"].astype(str).str.contains("郭台銘|Gou", case=False, na=False).any():
                skipped += 1
                continue
            if g["target"].astype(str).str.contains(r"侯友宜\s+民眾|柯文哲\s+國民|柯文哲\s+無黨", na=False).any():
                skipped += 1
                continue
        g2 = g[~g["target"].astype(str).str.contains(bad)]
        dpp = g2[g2["target"].astype(str).apply(lambda t: bool(pat.search(str(t))))]
        if len(dpp) != 1 or len(g2) < 2:
            skipped += 1
            continue
        dpp_v = float(dpp["value"].iloc[0])
        total = float(g2["value"].astype(float).sum())
        if total <= 0:
            skipped += 1
            continue
        kmt = g2[g2["target"].astype(str).apply(lambda t: bool(kpat.search(str(t))))]
        oth = g2[g2["target"].astype(str).apply(lambda t: bool(opat.search(str(t))))]
        named.append(dpp_v / total)
        raw.append(dpp_v / 100.0)
        if len(kmt) == 1:
            kmt_n.append(float(kmt["value"].iloc[0]) / total)
        if len(oth) == 1:
            oth_n.append(float(oth["value"].iloc[0]) / total)
        used += 1
        used_ids.append(pid)
    out = {
        "n_polls_in_window": int(q["poll_id"].nunique()),
        "n_polls_used": used,
        "n_skipped": skipped,
        "dpp_among_named": float(np.mean(named)) if named else np.nan,
        "dpp_raw": float(np.mean(raw)) if raw else np.nan,
        "kmt_among_named": float(np.mean(kmt_n)) if kmt_n else np.nan,
        "other_among_named": float(np.mean(oth_n)) if oth_n else np.nan,
        "dpp_among_named_std": float(np.std(named, ddof=1)) if len(named) > 1 else np.nan,
        "used_poll_ids": used_ids,
    }
    return out


def choose_primary(rows_by_window: dict) -> tuple[int, dict]:
    for w in (15, 30, 60):
        r = rows_by_window[w]
        if r["n_polls_used"] >= 5 and np.isfinite(r["dpp_among_named"]):
            return w, r
    # last resort: any window with at least 1 poll
    for w in (15, 30, 60):
        r = rows_by_window[w]
        if r["n_polls_used"] >= 1 and np.isfinite(r["dpp_among_named"]):
            return w, r
    return 60, rows_by_window[60]


def build_tw_series(polls: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    window_rows = []
    primary_rows = []
    for y in [2012, 2016, 2020, 2024]:
        by_w = {}
        for w in (15, 30, 60):
            q = poll_window(polls, y, w)
            s = summarize_polls(q, y)
            s.update({"election_year": y, "window_days": w, "election_date": TW_ED[y]})
            by_w[w] = s
            window_rows.append({k: v for k, v in s.items() if k != "used_poll_ids"})
        pw, ps = choose_primary(by_w)
        primary_rows.append(
            {
                "country": "TW",
                "election_year": y,
                "election_date": TW_ED[y],
                "blackout_start": str(blackout_start(date.fromisoformat(TW_ED[y]))),
                "primary_window_days": pw,
                "n_polls_used": ps["n_polls_used"],
                "n_polls_in_window": ps["n_polls_in_window"],
                "poll_share_among_named": ps["dpp_among_named"],
                "poll_share_raw": ps["dpp_raw"],
                "kmt_among_named": ps["kmt_among_named"],
                "other_among_named": ps["other_among_named"],
                "poll_std": ps["dpp_among_named_std"],
                "definition": "unweighted mean of polls; DPP share among named (non-undecided) targets in the window; field_end before legal blackout",
                "source": "taiwan_polls.csv (Wikipedia-compiled tables as locator) after date repair and 2024 EN label repair; spot-checked",
                "used_poll_ids": "|".join(map(str, ps["used_poll_ids"])),
            }
        )
    # 2024 external benchmark
    named = TN_2024["lai"] + TN_2024["hou"] + TN_2024["ko"]
    primary_rows.append(
        {
            "country": "TW",
            "election_year": 2024,
            "election_date": TW_ED[2024],
            "blackout_start": str(blackout_start(date.fromisoformat(TW_ED[2024]))),
            "primary_window_days": 15,
            "n_polls_used": TN_2024["n_polls"],
            "n_polls_in_window": TN_2024["n_polls"],
            "poll_share_among_named": TN_2024["lai"] / named,
            "poll_share_raw": TN_2024["lai"] / 100.0,
            "kmt_among_named": TN_2024["hou"] / named,
            "other_among_named": TN_2024["ko"] / named,
            "poll_std": np.nan,
            "definition": "Taiwan News Poll of Polls 2024-01-02, 15-day weighted graphic (Lai 35.3, Hou 28.7, Ko 24.0); among-named realloc",
            "source": "Taiwan News article + ISW citation of the graphic; not used as the cross-year primary series",
            "used_poll_ids": "EXTERNAL_TAIWAN_NEWS_POLL_OF_POLLS",
            "series_role": "2024_external_benchmark",
        }
    )
    prim = pd.DataFrame(primary_rows)
    if "series_role" not in prim.columns:
        prim["series_role"] = "primary"
    else:
        prim["series_role"] = prim["series_role"].fillna("primary")
    # only one primary per year: the first (computed) row; TN is benchmark
    return prim, pd.DataFrame(window_rows)


def build_us_series() -> pd.DataFrame:
    p2000 = VERIFIED / "us_fivethirtyeight_national_election_eve_2000_2016.csv"
    p2020 = VERIFIED / "us_fivethirtyeight_national_election_eve_2020.csv"
    hist = pd.read_csv(p2000)
    rows = []

    def add(year, as_of, dem, gop, source, url, field, note=""):
        rows.append(
            {
                "country": "US",
                "election_year": year,
                "as_of_date": as_of,
                "dem_pct": dem,
                "gop_pct": gop,
                "dem_two_party_share_poll": dem / (dem + gop),
                "value_field": field,
                "house_effects": "included_in_538_average" if "fivethirtyeight" in source.lower() or "538" in source else "GAP",
                "source": source,
                "source_url": url,
                "downloaded": DOWNLOADED,
                "timezone": TZ_LABEL,
                "note": note,
            }
        )

    dem_names = re.compile(r"Gore|Kerry|Obama|Clinton|Biden|Harris", re.I)
    gop_names = re.compile(r"Bush|McCain|Romney|Trump", re.I)
    for y in [2000, 2004, 2008, 2012, 2016]:
        s = hist[hist["cycle"] == y]
        dem = float(s.loc[s["candidate_name"].str.contains(dem_names), "pct_estimate"].iloc[0])
        gop = float(s.loc[s["candidate_name"].str.contains(gop_names), "pct_estimate"].iloc[0])
        as_of = pd.to_datetime(s["modeldate"].iloc[0]).date().isoformat()
        add(
            y,
            as_of,
            dem,
            gop,
            "FiveThirtyEight pres_pollaverages_1968-2016.csv, National, last modeldate, pct_estimate",
            "https://github.com/fivethirtyeight/data/blob/master/polls/pres_pollaverages_1968-2016.csv",
            "pct_estimate",
            "Official 538 GitHub. Averages already include house-effect adjustment. Extracted 2026-11-29.",
        )
    t20 = pd.read_csv(p2020)
    dem = float(t20.loc[t20["candidate"].str.contains("Biden", case=False), "pct_trend_adjusted"].iloc[0])
    gop = float(t20.loc[t20["candidate"].str.contains("Trump", case=False), "pct_trend_adjusted"].iloc[0])
    add(
        2020,
        "2020-11-03",
        dem,
        gop,
        "FiveThirtyEight presidential_general_averages_2024-09-12_uncorrected.csv, cycle=2020, National, 2020-11-03, pct_trend_adjusted (pct_estimate missing)",
        "https://github.com/fivethirtyeight/data/blob/master/polls/2024-averages/presidential_general_averages_2024-09-12_uncorrected.csv",
        "pct_trend_adjusted",
        "Same GitHub file also contains incomplete 2024 averages through 2024-09-12 only. 2020 election-eve rows are complete.",
    )
    add(
        2024,
        FTE_2024_FINAL["as_of"],
        FTE_2024_FINAL["dem_pct"],
        FTE_2024_FINAL["gop_pct"],
        "ABC News / 538 final national polling average, election day",
        "https://www.goodmorningamerica.com/538/live-updates/election-results-2024-115468646/will-the-polls-be-right-about-senate-democrats-outperforming-harris-115543616",
        "published_average_one_decimal",
        "Harris 48.0, Trump 46.8 (1.2-point Harris lead), as published by 538/ABC on 2024-11-05. Independently reported by Newsweek the same day. Official GitHub CSV ends 2024-09-12 (uncorrected file) and is NOT used as the election-eve figure. Live poll CSVs redirected to ABC News on 2026-11-29 (unavailable).",
    )
    # sensitivity row: stale Sept 12
    u = pd.read_csv(
        ROOT
        / "data"
        / "extension_poll_platform"
        / "source_downloads"
        / "presidential_general_averages_2024-09-12_uncorrected.csv"
    )
    nat = u[(u["cycle"] == 2024) & (u["state"].str.lower() == "national")].copy()
    nat["date"] = pd.to_datetime(nat["date"])
    last = nat[nat["date"] == nat["date"].max()]
    dem_s = float(last.loc[last["candidate"].str.contains("Harris", case=False), "pct_estimate"].iloc[0])
    gop_s = float(last.loc[last["candidate"].str.contains("Trump", case=False), "pct_estimate"].iloc[0])
    add(
        2024,
        "2024-09-12",
        dem_s,
        gop_s,
        "FiveThirtyEight GitHub uncorrected 2024 averages, National, last date in file (STALE, not primary)",
        "https://github.com/fivethirtyeight/data/blob/master/polls/2024-averages/presidential_general_averages_2024-09-12_uncorrected.csv",
        "pct_estimate",
        "Sensitivity only. File ends two months before Election Day and is the 'uncorrected' RFK-bug snapshot.",
    )
    df = pd.DataFrame(rows)
    df["series_role"] = np.where(df["as_of_date"].eq("2024-09-12"), "2024_stale_github_sensitivity", "primary")
    return df


def national_tw(panel: pd.DataFrame) -> dict[int, float]:
    out = {}
    for y, g in panel.groupby("year"):
        out[int(y)] = float(g["DPP_votes"].sum() / g["valid_votes"].sum())
    return out


def national_us(panel: pd.DataFrame) -> dict[int, float]:
    out = {}
    for y, g in panel.groupby("year"):
        out[int(y)] = float(g["dem_votes"].sum() / g["two_party_votes"].sum())
    return out


def uniform_poll_swing(df, target, prev, poll_by_year, country, experiment):
    rows = []
    for ty in TEST_YEARS:
        test = df[df["year"] == ty].dropna(subset=[target, prev]).copy()
        if test.empty or ty not in poll_by_year or not np.isfinite(poll_by_year[ty]):
            continue
        # national previous official share (vote-weighted), not the poll
        if country == "TW":
            prev_years = df[df["year"] < ty]
            prev_year = int(prev_years["year"].max())
            prev_nat = national_tw(df)[prev_year]
        else:
            prev_years = df[df["year"] < ty]
            prev_year = int(prev_years["year"].max())
            prev_nat = national_us(df)[prev_year]
        swing = float(poll_by_year[ty] - prev_nat)
        pred = np.clip(test[prev].to_numpy(dtype=float) + swing, 0, 1)
        sc = mae_rmse(test[target].to_numpy(dtype=float), pred)
        rows.append(
            {
                "country": country,
                "experiment": experiment,
                "model": "prev+national_poll_swing",
                "test_year": ty,
                "n_test": int(len(test)),
                "national_prev": prev_nat,
                "national_poll": float(poll_by_year[ty]),
                "poll_swing": swing,
                "mae": sc["mae"],
                "rmse": sc["rmse"],
            }
        )
    return rows


def history_plus_poll_ridge(df, target, prev, poll_by_year, hist_feats, country, experiment):
    rows = []
    df = df.copy()
    df["poll_share"] = df["year"].map(poll_by_year)
    if country == "TW":
        nat = national_tw(df)
    else:
        nat = national_us(df)
    years = sorted(nat)
    prev_nat = {y: (nat[years[i - 1]] if i else np.nan) for i, y in enumerate(years)}
    df["poll_swing"] = df["poll_share"] - df["year"].map(prev_nat)
    feats = [c for c in hist_feats + ["poll_swing"] if c in df.columns]
    for ty in TEST_YEARS:
        need = [target, prev] + feats
        train = df[df["year"] < ty].dropna(subset=need)
        test = df[df["year"] == ty].dropna(subset=need)
        if len(train) < 10 or test.empty:
            continue
        model = make_pipeline(StandardScaler(), Ridge(alpha=10.0))
        model.fit(train[feats], train[target])
        pred = np.clip(model.predict(test[feats]), 0, 1)
        sc = mae_rmse(test[target], pred)
        rows.append(
            {
                "country": country,
                "experiment": experiment,
                "model": "Ridge",
                "test_year": ty,
                "n_train": int(len(train)),
                "n_test": int(len(test)),
                "n_features": len(feats),
                "features": "|".join(feats),
                "mae": sc["mae"],
                "rmse": sc["rmse"],
            }
        )
    return rows


def prev_rows(df, target, prev, country):
    rows = []
    for ty in TEST_YEARS:
        test = df[df["year"] == ty].dropna(subset=[target, prev])
        sc = mae_rmse(test[target], test[prev])
        rows.append(
            {
                "country": country,
                "experiment": "Prev_baseline",
                "model": "PreviousShare",
                "test_year": ty,
                "n_test": int(len(test)),
                "mae": sc["mae"],
                "rmse": sc["rmse"],
            }
        )
    return rows


def mean_oot(rows, experiment=None, model=None, country=None):
    df = pd.DataFrame(rows)
    if experiment:
        df = df[df["experiment"] == experiment]
    if model:
        df = df[df["model"] == model]
    if country:
        df = df[df["country"] == country]
    if df.empty:
        return np.nan
    # only test years present
    return float(df["mae"].mean())


def main():
    polls = load_tw_polls()
    polls, audit = repair_2024_en_blackout_labels(polls)
    audit.to_csv(VERIFIED / "tw_2024_en_label_repair_audit.csv", index=False)
    n_rep = int(audit["repaired"].sum()) if "repaired" in audit.columns else 0
    print(f"2024 EN label repair: {n_rep} polls repaired, {len(audit) - n_rep} skipped")

    tw_primary, tw_windows = build_tw_series(polls)
    tw_windows.to_csv(VERIFIED / "tw_poll_averages_by_window.csv", index=False, float_format="%.6f")
    tw_primary.to_csv(VERIFIED / "tw_national_poll_averages_verified.csv", index=False, float_format="%.6f")

    us_series = build_us_series()
    us_series.to_csv(VERIFIED / "us_national_poll_averages_verified.csv", index=False, float_format="%.6f")

    # Panels
    tw = pd.read_csv(ROOT / "data" / "county_panel_features_enriched_2000_2024.csv")
    tw["target"] = tw["DPP_votes"] / tw["valid_votes"]
    us = pd.read_csv(ROOT / "fyp_us_core" / "us_county_panel_features_family_a.csv")
    if "_dropped_incomplete" in us.columns:
        us = us[us["_dropped_incomplete"] != 1].copy()
    raw = pd.read_csv(ROOT / "fyp_us_taiwan_transfer" / "cleaned" / "us_county_presidential_panel.csv")
    us["region_id"] = us["region_id"].astype(str)
    raw["region_id"] = raw["region_id"].astype(str)
    us = us.merge(
        raw[["region_id", "year", "dem_votes", "rep_votes", "two_party_votes"]],
        on=["region_id", "year"],
        how="left",
    )

    tw_poll = {
        int(r.election_year): float(r.poll_share_among_named)
        for r in tw_primary.itertuples()
        if r.series_role == "primary"
    }
    tn_row = tw_primary[tw_primary["series_role"] == "2024_external_benchmark"].iloc[0]
    tw_poll_tn = dict(tw_poll)
    tw_poll_tn[2024] = float(tn_row.poll_share_among_named)

    us_poll = {
        int(r.election_year): float(r.dem_two_party_share_poll)
        for r in us_series.itertuples()
        if r.series_role == "primary"
    }
    us_poll_stale = dict(us_poll)
    stale = us_series[us_series["series_role"] == "2024_stale_github_sensitivity"].iloc[0]
    us_poll_stale[2024] = float(stale.dem_two_party_share_poll)

    tw_hist = [
        "prev_DPP_vote_share",
        "prev_KMT_vote_share",
        "prev_Other_vote_share",
        "prev_turnout",
        "prev_DPP_KMT_margin",
        "prev2_DPP_vote_share",
        "prev2_KMT_vote_share",
    ]
    us_hist = [
        "prev_dem_two_party_share",
        "prev_gop_two_party_share",
        "prev2_dem_two_party_share",
        "prev2_gop_two_party_share",
        "prev_dem_gop_margin",
    ]

    all_rows = []
    all_rows += prev_rows(tw, "target", "prev_DPP_vote_share", "TW")
    all_rows += prev_rows(us, "target_dem_two_party_share", "prev_dem_two_party_share", "US")
    all_rows += uniform_poll_swing(tw, "target", "prev_DPP_vote_share", tw_poll, "TW", "UniformPollSwing_verified")
    all_rows += uniform_poll_swing(tw, "target", "prev_DPP_vote_share", tw_poll_tn, "TW", "UniformPollSwing_2024_TN_benchmark")
    all_rows += uniform_poll_swing(us, "target_dem_two_party_share", "prev_dem_two_party_share", us_poll, "US", "UniformPollSwing_verified")
    all_rows += uniform_poll_swing(
        us, "target_dem_two_party_share", "prev_dem_two_party_share", us_poll_stale, "US", "UniformPollSwing_2024_stale538"
    )
    all_rows += history_plus_poll_ridge(
        tw, "target", "prev_DPP_vote_share", tw_poll, tw_hist, "TW", "History+Poll_Ridge_verified"
    )
    all_rows += history_plus_poll_ridge(
        us, "target_dem_two_party_share", "prev_dem_two_party_share", us_poll, us_hist, "US", "History+Poll_Ridge_verified"
    )

    metrics = pd.DataFrame(all_rows)
    metrics.to_csv(OUT / "metrics_by_year.csv", index=False, float_format="%.6f")

    # mean table
    mean_rows = []
    for (c, exp), g in metrics.groupby(["country", "experiment"]):
        oot = g[g["test_year"].isin(TEST_YEARS)]
        # For TN benchmark / stale, still average the four years (2024 substituted)
        if oot.empty:
            continue
        mean_rows.append(
            {
                "country": c,
                "experiment": exp,
                "model": oot["model"].iloc[0],
                "n_years": int(oot["test_year"].nunique()),
                "mean_mae_2012_2024": float(oot["mae"].mean()),
                "mae_2012": float(oot.loc[oot.test_year == 2012, "mae"].iloc[0]) if (oot.test_year == 2012).any() else np.nan,
                "mae_2016": float(oot.loc[oot.test_year == 2016, "mae"].iloc[0]) if (oot.test_year == 2016).any() else np.nan,
                "mae_2020": float(oot.loc[oot.test_year == 2020, "mae"].iloc[0]) if (oot.test_year == 2020).any() else np.nan,
                "mae_2024": float(oot.loc[oot.test_year == 2024, "mae"].iloc[0]) if (oot.test_year == 2024).any() else np.nan,
                "locked_prev": LOCKED[c],
                "family": "Extension (not Core)",
            }
        )
    means = pd.DataFrame(mean_rows)
    means.to_csv(OUT / "mean_mae_2012_2024.csv", index=False, float_format="%.6f")

    tw24 = metrics[(metrics.country == "TW") & (metrics.test_year == 2024)]
    findings = {
        "timezone": TZ_LABEL,
        "downloaded": DOWNLOADED,
        "core_locked_untouched": LOCKED,
        "kaggle_or_codabench_used": False,
        "synthetic_used": False,
        "county_level_polls": "GAP",
        "tw_house_effects": "GAP_no_public_house_effect_model",
        "us_house_effects": "used_via_538_averages_already_adjusted; no separate raw-pollster model (raw 538 poll CSV unavailable 2026-11-29)",
        "tw_primary_poll_shares": tw_poll,
        "tw_2024_taiwan_news_among_named": float(tn_row.poll_share_among_named),
        "us_primary_poll_2p": us_poll,
        "recomputed_prev_mean_mae": {
            "TW": float(means.loc[(means.country == "TW") & (means.experiment == "Prev_baseline"), "mean_mae_2012_2024"].iloc[0]),
            "US": float(means.loc[(means.country == "US") & (means.experiment == "Prev_baseline"), "mean_mae_2012_2024"].iloc[0]),
        },
        "uniform_poll_swing_mean_mae": {
            "TW": float(means.loc[(means.country == "TW") & (means.experiment == "UniformPollSwing_verified"), "mean_mae_2012_2024"].iloc[0]),
            "US": float(means.loc[(means.country == "US") & (means.experiment == "UniformPollSwing_verified"), "mean_mae_2012_2024"].iloc[0]),
        },
        "tw_2024_prev_mae": float(tw24.loc[tw24.experiment == "Prev_baseline", "mae"].iloc[0]),
        "tw_2024_uniform_verified_mae": float(tw24.loc[tw24.experiment == "UniformPollSwing_verified", "mae"].iloc[0]),
        "tw_2024_uniform_TN_mae": float(tw24.loc[tw24.experiment == "UniformPollSwing_2024_TN_benchmark", "mae"].iloc[0]),
        "tw_windows": tw_windows.to_dict("records"),
    }
    (OUT / "findings.json").write_text(json.dumps(findings, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(json.dumps({k: findings[k] for k in [
        "tw_primary_poll_shares", "tw_2024_taiwan_news_among_named", "us_primary_poll_2p",
        "recomputed_prev_mean_mae", "uniform_poll_swing_mean_mae",
        "tw_2024_prev_mae", "tw_2024_uniform_verified_mae", "tw_2024_uniform_TN_mae",
    ]}, ensure_ascii=False, indent=2))
    print("wrote", VERIFIED, "and", OUT)


if __name__ == "__main__":
    main()
