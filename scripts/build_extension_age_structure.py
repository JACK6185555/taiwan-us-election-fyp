#!/usr/bin/env python3
"""
Extension only: county × election-year age-structure panels and analysis.

Does NOT modify Core specification, Family A scripts, or locked MAE tables.
Public official sources only. Associations are ecological, not causal.

Download date recorded in PROVENANCE: 2026-11-29 Asia/Hong_Kong (UTC+8).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "extension_age_structure"
SRC_TW = DATA / "source" / "tw"
TMP_US = Path("/tmp/age_raw/us")
RESULTS = ROOT / "results" / "extension_age_structure"
MUST = ROOT / "data" / "extension_must_have"

TW_PANEL_PATH = ROOT / "data" / "county_panel_features_enriched_2000_2024.csv"
US_PANEL_PATH = ROOT / "fyp_us_core" / "us_county_panel_features_family_a.csv"

# Legal voting age: Taiwan presidential elections 2000–2024 remain 20
# (the 2022 constitutional amendment to lower it to 18 did not pass).
# US voting age is 18 (26th Amendment).
TW_VOTING_AGE = 20
US_VOTING_AGE = 18

TW_22 = [
    "彰化縣", "嘉義市", "嘉義縣", "新竹縣", "新竹市", "花蓮縣", "宜蘭縣", "基隆市",
    "高雄市", "金門縣", "連江縣", "苗栗縣", "南投縣", "新北市", "澎湖縣", "屏東縣",
    "桃園市", "臺南市", "臺北市", "臺東縣", "臺中市", "雲林縣",
]

# Election date → closest preceding official stock (month-end household register).
# January elections use previous December; March elections use February.
TW_ALIGN = {
    2000: {
        "file": "moi_c0110203_8800_ann.csv",
        "pop_date": "1999-12-31",
        "roc": "88年年底",
        "rule": "2000-03-18 總統選舉。89年2月單齡月檔（moi_c0110203_8902.csv）欄位全部為「-」，無法使用；改用最接近且早於選日、有完整單齡人數嘅 88 年年底（1999-12-31）年資料（cycle=4, ym=8800）。",
    },
    2004: {
        "file": "moi_c0110203_9302.csv",
        "pop_date": "2004-02-29",
        "roc": "93年2月",
        "rule": "2004-03-20 總統選舉；用 93年2月底",
    },
    2008: {
        "file": "moi_c0110203_9702.csv",
        "pop_date": "2008-02-29",
        "roc": "97年2月",
        "rule": "2008-03-22 總統選舉；用 97年2月底",
    },
    2012: {
        "file": "moi_c0110203_10012.csv",
        "pop_date": "2011-12-31",
        "roc": "100年12月",
        "rule": "2012-01-14 總統選舉；用上一曆年年底（100年12月底）",
    },
    2016: {
        "file": "moi_c0110203_10412.csv",
        "pop_date": "2015-12-31",
        "roc": "104年12月",
        "rule": "2016-01-16 總統選舉；用上一曆年年底（104年12月底）",
    },
    2020: {
        "file": "moi_c0110203_10812.csv",
        "pop_date": "2019-12-31",
        "roc": "108年12月",
        "rule": "2020-01-11 總統選舉；用上一曆年年底（108年12月底）",
    },
    2024: {
        "file": "moi_c0110203_11212.csv",
        "pop_date": "2023-12-31",
        "roc": "112年12月",
        "rule": "2024-01-13 總統選舉；用上一曆年年底（112年12月底）",
    },
}

US_URLS = {
    "pep_2000_2010": "https://www2.census.gov/programs-surveys/popest/datasets/2000-2010/intercensal/county/co-est00int-agesex-5yr.csv",
    "pep_2010_2020_int": "https://www2.census.gov/programs-surveys/popest/datasets/2010-2020/intercensal/county/asrh/cc-est2020int-agesex-all.csv",
    "pep_2020_2024": "https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/counties/asrh/cc-est2024-agesex-all.csv",
    "layout_2010_2020_int": "https://www2.census.gov/programs-surveys/popest/technical-documentation/file-layouts/2010-2020/intercensal/county/CC-EST2020INT-AGESEX.pdf",
    "layout_2020_2024": "https://www2.census.gov/programs-surveys/popest/technical-documentation/file-layouts/2020-2024/CC-EST2024-AGESEX.pdf",
    "dataset_2000_2010": "https://www.census.gov/data/datasets/time-series/demo/popest/intercensal-2000-2010-counties.html",
    "tw_data_gov": "https://data.gov.tw/dataset/14226",
    "tw_micst_base": "https://statis.moi.gov.tw/micst/webMain.aspx?sys=220&kind=21&type=1&funid=c0110203&cycle=41&outmode=12&utf=1&compmode=0&outkind=3&fldspc=0,103,&codspc0=0,2,3,2,6,1,9,1,12,1,15,16,&codlst1=111",
}

# Census CO-EST00INT-AGESEX-5YR: AGEGRP 0=total, 1=0-4, …, 18=85+; SEX 0=total.
# 15–19 (group 4) cannot be split into 18–19 without inventing a split, so
# US share_va18_18_29 is left missing in 2008.
AGEGRP_2000 = {
    1: (0, 4), 2: (5, 9), 3: (10, 14), 4: (15, 19), 5: (20, 24), 6: (25, 29),
    7: (30, 34), 8: (35, 39), 9: (40, 44), 10: (45, 49), 11: (50, 54),
    12: (55, 59), 13: (60, 64), 14: (65, 69), 15: (70, 74), 16: (75, 79),
    17: (80, 84), 18: (85, 200),
}

LABEL_RE = re.compile(
    r"^(?P<roc>\d+)年"
    r"(?:\s*(?:\((?P<a>\d+)~(?P<b>\d+)月\)|(?P<m>\d+)月))?"
    r"\s*/\s*(?P<region>[^/]+)\s*/\s*(?P<sex>性別總計|男|女)\s*$"
)


def _num(s):
    if pd.isna(s):
        return 0.0
    t = str(s).strip().replace(",", "").replace("—", "").replace("-", "")
    if t in {"", ".", "NA", "n/a", "不詳"}:
        return 0.0
    try:
        return float(t)
    except ValueError:
        return 0.0


def parse_tw_file(path: Path, election_year: int, meta: dict) -> pd.DataFrame:
    df = pd.read_csv(path, encoding="utf-8-sig")
    age_cols = [f"{a}歲" for a in range(0, 100)] + ["100歲以上"]
    missing = [c for c in age_cols if c not in df.columns]
    if missing:
        raise RuntimeError(f"{path.name} missing age cols: {missing[:8]}")

    rows = []
    for _, rec in df.iterrows():
        lab = str(rec.iloc[0]).strip()
        m = LABEL_RE.match(lab)
        if not m or m.group("sex") != "性別總計":
            continue
        region = m.group("region").strip()
        if region == "區域別總計":
            continue
        ages = {a: _num(rec[f"{a}歲"]) for a in range(0, 100)}
        ages[100] = _num(rec["100歲以上"])
        unknown = _num(rec["不詳"]) if "不詳" in df.columns else 0.0
        total_col = _num(rec["總計"]) if "總計" in df.columns else None
        pop_known = sum(ages.values())
        pop_0_19 = sum(ages[a] for a in range(0, 20))
        pop_18plus = sum(ages[a] for a in range(18, 101))
        pop_20plus = sum(ages[a] for a in range(20, 101))
        c20_29 = sum(ages[a] for a in range(20, 30))
        c18_29 = sum(ages[a] for a in range(18, 30))
        c15_29 = sum(ages[a] for a in range(15, 30))
        c30_44 = sum(ages[a] for a in range(30, 45))
        c45_64 = sum(ages[a] for a in range(45, 65))
        c65 = sum(ages[a] for a in range(65, 101))
        rows.append(
            {
                "country": "TW",
                "election_year": election_year,
                "pop_date": meta["pop_date"],
                "roc_period": meta["roc"],
                "region_name": region,
                "pop_total_known": pop_known,
                "pop_total_reported": total_col,
                "pop_unknown": unknown,
                "pop_0_19": pop_0_19,
                "pop_18plus": pop_18plus,
                "pop_20plus": pop_20plus,
                "count_15_29": c15_29,
                "count_18_29": c18_29,
                "count_20_29": c20_29,
                "count_30_44": c30_44,
                "count_45_64": c45_64,
                "count_65plus": c65,
                "source_file": path.name,
                "alignment_rule": meta["rule"],
            }
        )

    out = pd.DataFrame(rows)
    # Monthly extracts may repeat the same counts under two label formats.
    out = out.drop_duplicates(subset=["region_name"], keep="first")
    if (out["pop_20plus"] <= 0).all():
        raise RuntimeError(f"{path.name} has no usable single-age counts (all zero or dash)")
    if set(out["region_name"]) != set(TW_22):
        raise RuntimeError(
            f"{path.name} regions {sorted(out['region_name'])} != 22-county panel"
        )
    # Voting-age shares among 20+ (legal voting age).
    d = out["pop_20plus"].replace(0, np.nan)
    out["share_va20_20_29"] = out["count_20_29"] / d
    out["share_va20_30_44"] = out["count_30_44"] / d
    out["share_va20_45_64"] = out["count_45_64"] / d
    out["share_va20_65plus"] = out["count_65plus"] / d
    out["share_young"] = out["share_va20_20_29"]
    out["share_65plus"] = out["share_va20_65plus"]
    # Also shares of total known population (for description, not voting-age).
    t = out["pop_total_known"].replace(0, np.nan)
    out["share_total_20_29"] = out["count_20_29"] / t
    out["share_total_65plus"] = out["count_65plus"] / t
    out["voting_age_used"] = TW_VOTING_AGE
    out["grain"] = "county_x_election_year"
    return out.sort_values("region_name").reset_index(drop=True)


def build_tw() -> pd.DataFrame:
    parts = []
    for year, meta in TW_ALIGN.items():
        path = SRC_TW / meta["file"]
        if not path.exists():
            raise FileNotFoundError(path)
        parts.append(parse_tw_file(path, year, meta))
    tw = pd.concat(parts, ignore_index=True)
    assert tw.groupby(["election_year", "region_name"]).size().max() == 1
    assert tw.groupby("election_year").size().eq(22).all()
    return tw


def _fips(state, county) -> int:
    return int(state) * 1000 + int(county)


def build_us_2008() -> pd.DataFrame:
    path = TMP_US / "co-est00int-agesex-5yr.csv"
    df = pd.read_csv(path, encoding="latin1")
    df = df[df["SEX"] == 0].copy()
    wide = df.pivot_table(
        index=["STATE", "COUNTY", "STNAME", "CTYNAME"],
        columns="AGEGRP",
        values="POPESTIMATE2008",
        aggfunc="first",
    ).reset_index()
    # columns 0..18
    def grp(i):
        return wide[i].astype(float)

    pop_total = grp(0)
    pop_20_24, pop_25_29 = grp(5), grp(6)
    pop_30_44 = grp(7) + grp(8) + grp(9)
    pop_45_64 = grp(10) + grp(11) + grp(12) + grp(13)
    pop_65 = grp(14) + grp(15) + grp(16) + grp(17) + grp(18)
    pop_0_19 = grp(1) + grp(2) + grp(3) + grp(4)
    pop_20plus = pop_total - pop_0_19
    pop_20_29 = pop_20_24 + pop_25_29
    out = pd.DataFrame(
        {
            "country": "US",
            "election_year": 2008,
            "pop_date": "2008-07-01",
            "region_id": [_fips(s, c) for s, c in zip(wide["STATE"], wide["COUNTY"])],
            "region_name": wide["CTYNAME"],
            "state_name": wide["STNAME"],
            "pop_total": pop_total,
            "pop_18plus": np.nan,  # 15–19 not splittable
            "pop_20plus": pop_20plus,
            "count_18_29": np.nan,
            "count_20_29": pop_20_29,
            "count_30_44": pop_30_44,
            "count_45_64": pop_45_64,
            "count_65plus": pop_65,
            "source_file": path.name,
            "source_series": "PEP 2000-2010 intercensal 5-year age groups (CO-EST00INT-AGESEX-5YR)",
            "alignment_rule": "2008-11 總統選舉；用選舉年 7月1日 PEP intercensal（早於 11 月）",
            "share_va18_18_29": np.nan,
            "share_va18_20_29": np.nan,
            "share_va18_30_44": np.nan,
            "share_va18_45_64": np.nan,
            "share_va18_65plus": np.nan,
        }
    )
    d20 = out["pop_20plus"].replace(0, np.nan)
    out["share_va20_20_29"] = out["count_20_29"] / d20
    out["share_va20_30_44"] = out["count_30_44"] / d20
    out["share_va20_45_64"] = out["count_45_64"] / d20
    out["share_va20_65plus"] = out["count_65plus"] / d20
    out["share_young"] = out["share_va20_20_29"]
    out["share_65plus"] = out["share_va20_65plus"]
    out["voting_age_used"] = US_VOTING_AGE
    out["va18_available"] = False
    out["grain"] = "county_x_election_year"
    return out


def _from_agesex(df: pd.DataFrame, year_code: int, election_year: int,
                 pop_date: str, source_file: str, series: str, rule: str) -> pd.DataFrame:
    sub = df[df["YEAR"] == year_code].copy()
    pop18 = sub["AGE18PLUS_TOT"].astype(float)
    c18_29 = sub["AGE1824_TOT"].astype(float) + sub["AGE2529_TOT"].astype(float)
    c20_29 = sub["AGE2024_TOT"].astype(float) + sub["AGE2529_TOT"].astype(float)
    c30_44 = (
        sub["AGE3034_TOT"].astype(float)
        + sub["AGE3539_TOT"].astype(float)
        + sub["AGE4044_TOT"].astype(float)
    )
    c45_64 = sub["AGE4564_TOT"].astype(float)
    c65 = sub["AGE65PLUS_TOT"].astype(float)
    # 20+ = 18+ minus 18–19; 18–19 = (18–24) − (20–24)
    c18_19 = sub["AGE1824_TOT"].astype(float) - sub["AGE2024_TOT"].astype(float)
    pop20 = pop18 - c18_19
    out = pd.DataFrame(
        {
            "country": "US",
            "election_year": election_year,
            "pop_date": pop_date,
            "region_id": [_fips(s, c) for s, c in zip(sub["STATE"], sub["COUNTY"])],
            "region_name": sub["CTYNAME"].values,
            "state_name": sub["STNAME"].values,
            "pop_total": sub["POPESTIMATE"].astype(float).values,
            "pop_18plus": pop18.values,
            "pop_20plus": pop20.values,
            "count_18_29": c18_29.values,
            "count_20_29": c20_29.values,
            "count_30_44": c30_44.values,
            "count_45_64": c45_64.values,
            "count_65plus": c65.values,
            "source_file": source_file,
            "source_series": series,
            "alignment_rule": rule,
        }
    )
    d18 = out["pop_18plus"].replace(0, np.nan)
    d20 = out["pop_20plus"].replace(0, np.nan)
    out["share_va18_18_29"] = out["count_18_29"] / d18
    out["share_va18_20_29"] = out["count_20_29"] / d18
    out["share_va18_30_44"] = out["count_30_44"] / d18
    out["share_va18_45_64"] = out["count_45_64"] / d18
    out["share_va18_65plus"] = out["count_65plus"] / d18
    out["share_va20_20_29"] = out["count_20_29"] / d20
    out["share_va20_30_44"] = out["count_30_44"] / d20
    out["share_va20_45_64"] = out["count_45_64"] / d20
    out["share_va20_65plus"] = out["count_65plus"] / d20
    # Primary "young" for US charts: 18–29 among 18+ when available.
    out["share_young"] = out["share_va18_18_29"]
    out["share_65plus"] = out["share_va18_65plus"]
    out["voting_age_used"] = US_VOTING_AGE
    out["va18_available"] = True
    out["grain"] = "county_x_election_year"
    return out


def build_us() -> pd.DataFrame:
    int10 = pd.read_csv(TMP_US / "cc-est2020int-agesex-all.csv", encoding="latin1")
    v24 = pd.read_csv(TMP_US / "cc-est2024-agesex-all.csv", encoding="latin1")
    parts = [
        build_us_2008(),
        _from_agesex(
            int10, 4, 2012, "2012-07-01", "cc-est2020int-agesex-all.csv",
            "PEP 2010-2020 intercensal AGESEX (CC-EST2020INT-AGESEX); YEAR=4 is 7/1/2012",
            "2012-11 總統選舉；用選舉年 7月1日 intercensal",
        ),
        _from_agesex(
            int10, 8, 2016, "2016-07-01", "cc-est2020int-agesex-all.csv",
            "PEP 2010-2020 intercensal AGESEX (CC-EST2020INT-AGESEX); YEAR=8 is 7/1/2016",
            "2016-11 總統選舉；用選舉年 7月1日 intercensal",
        ),
        _from_agesex(
            int10, 12, 2020, "2020-04-01", "cc-est2020int-agesex-all.csv",
            "PEP 2010-2020 intercensal AGESEX; YEAR=12 is 4/1/2020 Census (preserves pre-2022 CT county FIPS)",
            "2020-11 總統選舉。唔用 Vintage 2024 嘅 7/1/2020，因為該系列採用 2024 年邊界，康涅狄格州改為 planning regions，同投票面板舊 county FIPS 對唔上。改用 intercensal 4/1/2020 普查人口（早於選日，且保留舊 county FIPS）。",
        ),
        _from_agesex(
            v24, 6, 2024, "2024-07-01", "cc-est2024-agesex-all.csv",
            "PEP Vintage 2024 AGESEX (CC-EST2024-AGESEX); YEAR=6 is 7/1/2024",
            "2024-11 總統選舉；用選舉年 7月1日 Vintage 2024",
        ),
    ]
    us = pd.concat(parts, ignore_index=True)
    us["region_id"] = us["region_id"].astype(int)
    return us


def merge_tw(tw: pd.DataFrame) -> pd.DataFrame:
    votes = pd.read_csv(TW_PANEL_PATH)
    votes["year"] = votes["year"].astype(int)
    keep = [
        "region_id", "region_name", "year", "target_DPP_vote_share",
        "prev_DPP_vote_share", "prev_KMT_vote_share",
        "KMT_votes", "DPP_votes", "valid_votes",
    ]
    if "target_KMT_vote_share" in votes.columns:
        keep.append("target_KMT_vote_share")
    votes["target_KMT_vote_share"] = votes["KMT_votes"] / votes["valid_votes"]
    m = tw.merge(
        votes[keep + (["target_KMT_vote_share"] if "target_KMT_vote_share" not in keep else [])],
        left_on=["region_name", "election_year"],
        right_on=["region_name", "year"],
        how="left",
        suffixes=("", "_v"),
    )
    return m


def merge_us(us: pd.DataFrame) -> pd.DataFrame:
    votes = pd.read_csv(US_PANEL_PATH)
    votes["year"] = votes["year"].astype(int)
    votes["region_id"] = votes["region_id"].astype(int)
    keep = [
        "region_id", "region_name", "state_po", "year",
        "target_dem_two_party_share", "prev_dem_two_party_share",
    ]
    m = votes[keep].merge(
        us,
        left_on=["region_id", "year"],
        right_on=["region_id", "election_year"],
        how="left",
        suffixes=("_vote", ""),
    )
    return m


def pearson(x, y):
    x = pd.to_numeric(x, errors="coerce")
    y = pd.to_numeric(y, errors="coerce")
    mask = x.notna() & y.notna()
    if mask.sum() < 5:
        return np.nan, int(mask.sum())
    return float(np.corrcoef(x[mask], y[mask])[0, 1]), int(mask.sum())


def corr_table(df, year_col, xcols, ycol, country) -> pd.DataFrame:
    rows = []
    years = [None] + sorted(df[year_col].dropna().unique().tolist())
    for yr in years:
        sub = df if yr is None else df[df[year_col] == yr]
        for xc in xcols:
            r, n = pearson(sub[xc], sub[ycol])
            rows.append(
                {
                    "country": country,
                    "scope": "pooled" if yr is None else "year",
                    "election_year": "all" if yr is None else int(yr),
                    "x": xc,
                    "y": ycol,
                    "pearson_r": r,
                    "n": n,
                }
            )
    return pd.DataFrame(rows)


def extrema(df, year, share_col, vote_col, name_cols, k=3, country="TW"):
    sub = df[df["election_year"] == year].dropna(subset=[share_col, vote_col]).copy()
    rows = []
    for kind, part in [
        ("oldest_share_65plus", sub.nlargest(k, share_col if "65" in share_col else "share_65plus")),
        ("youngest_share_young", sub.nlargest(k, "share_young") if "young" in share_col or True else sub),
    ]:
        pass
    oldest = sub.nlargest(k, "share_65plus")
    youngest = sub.nlargest(k, "share_young")
    for tag, part in [("highest_65plus", oldest), ("highest_young", youngest)]:
        for _, r in part.iterrows():
            rec = {
                "country": country,
                "election_year": year,
                "example_type": tag,
                "vote_col": vote_col,
                "vote_share": float(r[vote_col]),
                "share_65plus": float(r["share_65plus"]),
                "share_young": float(r["share_young"]) if pd.notna(r["share_young"]) else np.nan,
            }
            for c in name_cols:
                rec[c] = r[c]
            if "pop_20plus" in r:
                rec["pop_20plus"] = float(r["pop_20plus"]) if pd.notna(r["pop_20plus"]) else np.nan
            if "pop_18plus" in r and pd.notna(r["pop_18plus"]):
                rec["pop_18plus"] = float(r["pop_18plus"])
            rows.append(rec)
    return rows


def oot_mae(df, year_col, ycol, prev_col, feature_cols, test_years, min_train_rows=20):
    """Expanding-window OOT: train on years < test_year, same protocol as Core."""
    rows = []
    frame = df.dropna(subset=[ycol]).copy()
    for test_year in test_years:
        train = frame[frame[year_col] < test_year]
        test = frame[frame[year_col] == test_year]
        # Prev
        both = test.dropna(subset=[prev_col, ycol])
        if len(both):
            rows.append({
                "model": "Prev",
                "test_year": int(test_year),
                "n_test": int(len(both)),
                "n_train": int(train.dropna(subset=[prev_col, ycol]).shape[0]),
                "mae": float(mean_absolute_error(both[ycol], both[prev_col])),
                "features": prev_col,
            })
        # Age only / Prev + age, require complete features
        need = feature_cols + [ycol]
        tr = train.dropna(subset=need)
        te = test.dropna(subset=need)
        if len(tr) >= min_train_rows and len(te) >= 5:
            pipe = Pipeline([
                ("scaler", StandardScaler()),
                ("ridge", Ridge(alpha=1.0)),
            ])
            pipe.fit(tr[feature_cols], tr[ycol])
            pred = pipe.predict(te[feature_cols])
            rows.append({
                "model": "Ridge_age",
                "test_year": int(test_year),
                "n_test": int(len(te)),
                "n_train": int(len(tr)),
                "mae": float(mean_absolute_error(te[ycol], pred)),
                "features": "+".join(feature_cols),
            })
        need2 = feature_cols + [ycol, prev_col]
        tr2 = train.dropna(subset=need2)
        te2 = test.dropna(subset=need2)
        if len(tr2) >= min_train_rows and len(te2) >= 5:
            cols = [prev_col] + feature_cols
            pipe = Pipeline([
                ("scaler", StandardScaler()),
                ("ridge", Ridge(alpha=1.0)),
            ])
            pipe.fit(tr2[cols], tr2[ycol])
            pred = pipe.predict(te2[cols])
            rows.append({
                "model": "Ridge_prev_age",
                "test_year": int(test_year),
                "n_test": int(len(te2)),
                "n_train": int(len(tr2)),
                "mae": float(mean_absolute_error(te2[ycol], pred)),
                "features": "+".join(cols),
            })
    return pd.DataFrame(rows)


def write_provenance(tw, us, tw_m, us_m):
    prov = {
        "built_at": "2026-11-29 Asia/Hong_Kong (UTC+8)",
        "download_date": "2026-11-29 Asia/Hong_Kong (UTC+8)",
        "family_a_modified": False,
        "core_specification_modified": False,
        "purpose": "Extension: county × election-year age structure (demographic composition)",
        "ecological_fallacy": (
            "County-level association (older share high, party share high) is a regional "
            "correlation only; it is not evidence that people of that age voted for that party. "
            "No TEDS/ANES microdata is used."
        ),
        "taiwan": {
            "source": "內政部統計處 人口數單一年齡組─按性別、區域別分 (funid=c0110203)",
            "data_gov_tw": US_URLS["tw_data_gov"],
            "api_pattern": US_URLS["tw_micst_base"] + "&ym={roc}{mm}&ymt={roc}{mm}",
            "grain": "縣市 × 單齡；只用性別總計，加總成年齡帶",
            "geography": (
                "內政部 STATIS 以現行 22 縣市名稱回溯提供（含合併後嘅新北市／臺中市／臺南市／高雄市／桃園市）。"
                "唔係由本專案自行把舊縣市加總。"
            ),
            "voting_age": 20,
            "voting_age_reason": "2000–2024 總統選舉法定投票年齡均為 20 歲；2022 年降至 18 歲嘅修憲案未通過。",
            "alignment": {str(k): v for k, v in TW_ALIGN.items()},
            "age_bands_primary": "20_29 / 30_44 / 45_64 / 65plus, shares among population aged 20+",
            "years": sorted(tw["election_year"].unique().tolist()),
            "n_rows": int(len(tw)),
            "n_counties_per_year": 22,
        },
        "united_states": {
            "source": "U.S. Census Bureau Population Estimates Program (PEP)",
            "files": US_URLS,
            "alignment": "Presidential elections in November; use July 1 PEP of the election year (precedes November).",
            "voting_age": 18,
            "years": {
                "2008": "CO-EST00INT-AGESEX-5YR POPESTIMATE2008 (July 1 2008). 18_29 GAP because 15–19 is a single bin.",
                "2012": "CC-EST2020INT-AGESEX YEAR=4 → 7/1/2012",
                "2016": "CC-EST2020INT-AGESEX YEAR=8 → 7/1/2016",
                "2020": "CC-EST2020INT-AGESEX YEAR=12 → 4/1/2020 Census (old county FIPS, including CT); not Vintage 2024 July 1, which uses 2024 CT planning-region FIPS",
                "2024": "CC-EST2024-AGESEX YEAR=6 → 7/1/2024",
            },
            "age_bands": (
                "Comparable with TW: 20_29 / 30_44 / 45_64 / 65plus among 20+. "
                "US-only: 18_29 / 30_44 / 45_64 / 65plus among 18+ for 2012–2024. "
                "Do not treat 18_29 and 20_29 as the same bin."
            ),
            "n_rows_pep": int(len(us)),
            "vote_panel_years": [2008, 2012, 2016, 2020, 2024],
        },
        "outputs": [
            "data/extension_age_structure/",
            "results/extension_age_structure/",
            "docs/人口結構延伸說明.md",
        ],
    }
    (DATA / "PROVENANCE.json").write_text(
        json.dumps(prov, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return prov


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    RESULTS.mkdir(parents=True, exist_ok=True)

    print("Building TW county×year panel...", flush=True)
    tw = build_tw()
    tw_path = DATA / "tw_county_age_structure_election_years.csv"
    tw.to_csv(tw_path, index=False)
    print(f"  {tw_path} {tw.shape}", flush=True)

    print("Building US county×year panel...", flush=True)
    us = build_us()
    us_path = DATA / "us_county_age_structure_election_years.csv"
    us.to_csv(us_path, index=False)
    print(f"  {us_path} {us.shape}", flush=True)

    tw_m = merge_tw(tw)
    us_m = merge_us(us)
    tw_m.to_csv(DATA / "tw_county_age_with_votes.csv", index=False)
    us_m.to_csv(DATA / "us_county_age_with_votes.csv", index=False)

    # Coverage
    us_votes = pd.read_csv(US_PANEL_PATH)
    us_votes["region_id"] = us_votes["region_id"].astype(int)
    us_votes["year"] = us_votes["year"].astype(int)
    cov_rows = []
    for yr in sorted(us_votes["year"].unique()):
        v = us_votes[us_votes["year"] == yr]
        matched = v["region_id"].isin(us.loc[us["election_year"] == yr, "region_id"])
        miss = v.loc[~matched, ["region_id", "region_name", "state_po"]]
        cov_rows.append({
            "country": "US",
            "election_year": int(yr),
            "vote_panel_counties": int(len(v)),
            "matched": int(matched.sum()),
            "unmatched": int((~matched).sum()),
            "unmatched_states": ",".join(sorted(miss["state_po"].dropna().unique())) if len(miss) else "",
            "note": "Vintage 2024 uses Jan 1 2024 boundaries (CT planning regions may not match older county FIPS)"
            if yr == 2024 and (~matched).any()
            else "",
        })
        if len(miss):
            miss.assign(election_year=int(yr)).to_csv(
                RESULTS / f"us_unmatched_counties_{yr}.csv", index=False
            )
    for yr in sorted(tw["election_year"].unique()):
        cov_rows.append({
            "country": "TW",
            "election_year": int(yr),
            "vote_panel_counties": 22,
            "matched": int((tw_m["election_year"] == yr).sum() and tw_m.loc[tw_m["election_year"] == yr, "target_DPP_vote_share"].notna().sum()),
            "unmatched": int((tw_m["election_year"] == yr).sum() - tw_m.loc[tw_m["election_year"] == yr, "target_DPP_vote_share"].notna().sum()),
            "unmatched_states": "",
            "note": "22 縣市全部對到投票面板" if tw_m.loc[tw_m["election_year"] == yr, "target_DPP_vote_share"].notna().all() else "GAP",
        })
    cov = pd.DataFrame(cov_rows)
    cov.to_csv(RESULTS / "coverage.csv", index=False)
    print(cov.to_string(index=False), flush=True)

    # Correlations
    tw_corr = corr_table(
        tw_m, "election_year",
        ["share_va20_65plus", "share_va20_20_29", "share_va20_30_44", "share_va20_45_64"],
        "target_DPP_vote_share", "TW",
    )
    us_corr_20 = corr_table(
        us_m.dropna(subset=["share_va20_65plus"]),
        "year",
        ["share_va20_65plus", "share_va20_20_29", "share_va20_30_44", "share_va20_45_64"],
        "target_dem_two_party_share", "US",
    )
    us_corr_18 = corr_table(
        us_m.dropna(subset=["share_va18_65plus"]),
        "year",
        ["share_va18_65plus", "share_va18_18_29", "share_va18_30_44", "share_va18_45_64"],
        "target_dem_two_party_share", "US",
    )
    us_corr_20["band_basis"] = "shares_among_age_20plus"
    us_corr_18["band_basis"] = "shares_among_age_18plus"
    tw_corr["band_basis"] = "shares_among_age_20plus"
    # Robustness: TW without 金門縣 / 連江縣 (offshore, distinctive party geography)
    tw_m_main = tw_m[~tw_m["region_name"].isin(["金門縣", "連江縣"])].copy()
    tw_corr_ex = corr_table(
        tw_m_main, "election_year",
        ["share_va20_65plus", "share_va20_20_29", "share_va20_30_44", "share_va20_45_64"],
        "target_DPP_vote_share", "TW",
    )
    tw_corr_ex["band_basis"] = "shares_among_age_20plus_excl_kinmen_lienchiang"
    tw_corr["sample"] = "all_22"
    tw_corr_ex["sample"] = "excl_kinmen_lienchiang"
    us_corr_20["sample"] = "matched_counties"
    us_corr_18["sample"] = "matched_counties"
    corrs = pd.concat([tw_corr, tw_corr_ex, us_corr_20, us_corr_18], ignore_index=True)
    corrs.to_csv(RESULTS / "correlations.csv", index=False)

    # Examples
    ex = []
    for yr in [2008, 2012, 2016, 2020, 2024]:
        ex.extend(extrema(tw_m, yr, "share_65plus", "target_DPP_vote_share",
                          ["region_name", "region_id"], country="TW"))
    for yr in [2008, 2012, 2016, 2020, 2024]:
        sub = us_m[us_m["year"] == yr]
        # extrema expects election_year
        tmp = sub.copy()
        tmp["election_year"] = tmp["year"]
        name_cols = ["region_name_vote", "region_id", "state_po"]
        if "region_name_vote" not in tmp.columns:
            tmp["region_name_vote"] = tmp.get("region_name_vote", tmp.get("region_name"))
        # after merge, vote name is region_name_vote or region_name
        if "region_name_vote" not in tmp.columns:
            name_cols = ["region_id", "state_po"]
        ex.extend(extrema(tmp, yr, "share_65plus", "target_dem_two_party_share",
                          [c for c in ["region_name_vote", "region_name", "region_id", "state_po"] if c in tmp.columns],
                          country="US"))
    examples = pd.DataFrame(ex)
    examples.to_csv(RESULTS / "example_districts.csv", index=False)

    # OOT MAE (Extension only)
    tw_oot = oot_mae(
        tw_m, "election_year", "target_DPP_vote_share", "prev_DPP_vote_share",
        ["share_va20_20_29", "share_va20_30_44", "share_va20_65plus"],
        test_years=[2012, 2016, 2020, 2024],
        min_train_rows=20,
    )
    tw_oot["country"] = "TW"
    tw_oot["spec"] = "va20_bands_20_29_30_44_65plus"
    us_oot_20 = oot_mae(
        us_m, "year", "target_dem_two_party_share", "prev_dem_two_party_share",
        ["share_va20_20_29", "share_va20_30_44", "share_va20_65plus"],
        test_years=[2012, 2016, 2020, 2024],
        min_train_rows=200,
    )
    us_oot_20["country"] = "US"
    us_oot_20["spec"] = "va20_bands_20_29_30_44_65plus"
    us_oot_18 = oot_mae(
        us_m, "year", "target_dem_two_party_share", "prev_dem_two_party_share",
        ["share_va18_18_29", "share_va18_30_44", "share_va18_65plus"],
        test_years=[2012, 2016, 2020, 2024],
        min_train_rows=200,
    )
    us_oot_18["country"] = "US"
    us_oot_18["spec"] = "va18_bands_18_29_30_44_65plus"
    oot = pd.concat([tw_oot, us_oot_20, us_oot_18], ignore_index=True)
    oot.to_csv(RESULTS / "oot_mae_extension.csv", index=False)

    # Mean MAE by model
    summary = (
        oot.groupby(["country", "spec", "model"], as_index=False)
        .agg(mean_mae=("mae", "mean"), n_folds=("test_year", "nunique"), mean_n_test=("n_test", "mean"))
        .sort_values(["country", "spec", "mean_mae"])
    )
    summary["label"] = "EXTENSION_ONLY — not Core locked MAE (TW Prev 0.0793 / US Prev 0.0345)"
    summary.to_csv(RESULTS / "oot_mae_extension_mean.csv", index=False)
    print("\n=== Extension OOT mean MAE ===", flush=True)
    print(summary.to_string(index=False), flush=True)
    print("\n=== Correlations (pooled) ===", flush=True)
    print(corrs[corrs.scope == "pooled"].to_string(index=False), flush=True)

    # STATUS
    status = pd.DataFrame([
        {
            "country": "TW",
            "status": "EXTENSION_COUNTY_ELECTION_YEAR",
            "note": "MOI STATIS c0110203 single-age by county, aligned to 2000/04/08 Feb and 2012/16/20/24 previous Dec; 22-region panel complete. NOT in Family A / Core.",
            "family_a": "NOT_INCLUDED",
            "path": "data/extension_age_structure/tw_county_age_structure_election_years.csv",
            "years": "2000,2004,2008,2012,2016,2020,2024",
        },
        {
            "country": "US",
            "status": "EXTENSION_COUNTY_ELECTION_YEAR",
            "note": "PEP county age: 2008 intercensal 5yr (18_29 GAP); 2012/2016 intercensal AGESEX; 2020/2024 Vintage 2024 AGESEX. Some 2024 FIPS (e.g. CT) may not match the vote panel. NOT in Family A / Core.",
            "family_a": "NOT_INCLUDED",
            "path": "data/extension_age_structure/us_county_age_structure_election_years.csv",
            "years": "2008,2012,2016,2020,2024",
        },
        {
            "country": "TW",
            "status": "EXTENSION_PROXY_NATIONAL_KEPT",
            "note": "National MOI 105/107 PROXY retained and distinct from the new county×election-year panel.",
            "family_a": "NOT_INCLUDED",
            "path": "data/extension_must_have/tw_national_age_structure_proxy_moi.csv",
            "years": "2016,2018",
        },
        {
            "country": "US",
            "status": "EXTENSION_PROXY_NATIONAL_KEPT",
            "note": "National World Bank PROXY retained and distinct from the new county PEP panel.",
            "family_a": "NOT_INCLUDED",
            "path": "data/extension_must_have/us_national_age_structure_proxy_worldbank.csv",
            "years": "2000-2024 election years",
        },
    ])
    status.to_csv(DATA / "age_structure_STATUS.csv", index=False)
    status.to_csv(MUST / "age_structure_STATUS.csv", index=False)

    write_provenance(tw, us, tw_m, us_m)

    # Compact findings JSON for docs/dashboard
    def rget(cdf, country, year, x):
        q = cdf[(cdf.country == country) & (cdf.election_year == year) & (cdf.x == x)]
        if not len(q):
            q = cdf[(cdf.country == country) & (cdf.scope == "year") & (cdf.election_year.astype(str) == str(year)) & (cdf.x == x)]
        if not len(q):
            return None
        # if multiple band bases, prefer va20 for TW, listed order
        return {"r": None if pd.isna(q.iloc[0]["pearson_r"]) else round(float(q.iloc[0]["pearson_r"]), 4),
                "n": int(q.iloc[0]["n"])}

    findings = {
        "built_at": "2026-11-29 Asia/Hong_Kong (UTC+8)",
        "core_untouched": True,
        "tw_n": int(len(tw)),
        "us_pep_n": int(len(us)),
        "correlations_pooled": corrs[corrs.scope == "pooled"].to_dict(orient="records"),
        "correlations_by_year": corrs[corrs.scope == "year"].to_dict(orient="records"),
        "oot_mean": summary.to_dict(orient="records"),
        "oot_by_year": oot.to_dict(orient="records"),
        "coverage": cov.to_dict(orient="records"),
        "examples": examples.to_dict(orient="records"),
        "tw_2024_share_65plus_mean": float(tw_m.loc[tw_m.election_year == 2024, "share_65plus"].mean()),
        "tw_2000_share_65plus_mean": float(tw_m.loc[tw_m.election_year == 2000, "share_65plus"].mean()),
    }
    (RESULTS / "findings.json").write_text(
        json.dumps(findings, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )
    print("Done.", flush=True)


if __name__ == "__main__":
    main()
