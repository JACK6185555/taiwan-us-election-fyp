#!/usr/bin/env python3
"""
Hypothetical / demo illustration of a demographic composition effect.

Uses the REAL county × election-year age-share panels.
Applies a TRANSPARENT ASSUMED age→party lean schedule (not a survey,
not an estimate from this project, not an empirical finding).

predicted_share = sum_b (real_population_share_b × assumed_lean_b)

Does NOT modify Core specification, empirical correlation/OOT tables,
or official age-structure panels. Does NOT fill documented population gaps.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "extension_age_structure"
RESULTS = ROOT / "results" / "extension_age_structure"

# Assumed leans are illustrative only. They are NOT fitted to residuals
# or calibrated to make the story come true.
# Scenario A — 常見印象（假想）：年輕人較傾 DPP／Dem，年長較傾 KMT／GOP。
# Scenario B — 較溫和梯度（假想）：同一方向，幅度較細，用嚟示範排序主要由人口組成驅動。
SCENARIOS = {
    "common_impression": {
        "scenario_id": "common_impression",
        "label_zh": "常見印象（假想）",
        "note_zh": "純假想數字，用嚟示範組成效應；唔係民調、唔係本專案估計、亦唔係由殘差校準出嚟。",
        "leans": {"young": 0.60, "30_44": 0.50, "45_64": 0.40, "65plus": 0.30},
    },
    "mild_gradient": {
        "scenario_id": "mild_gradient",
        "label_zh": "較溫和梯度（假想）",
        "note_zh": "同一方向嘅較細差距，同樣係假想，唔係估計。",
        "leans": {"young": 0.52, "30_44": 0.48, "45_64": 0.44, "65plus": 0.40},
    },
}

TW_BANDS = [
    ("share_va20_20_29", "young", "20_29"),
    ("share_va20_30_44", "30_44", "30_44"),
    ("share_va20_45_64", "45_64", "45_64"),
    ("share_va20_65plus", "65plus", "65plus"),
]
US18_BANDS = [
    ("share_va18_18_29", "young", "18_29"),
    ("share_va18_30_44", "30_44", "30_44"),
    ("share_va18_45_64", "45_64", "45_64"),
    ("share_va18_65plus", "65plus", "65plus"),
]
US20_BANDS = [
    ("share_va20_20_29", "young", "20_29"),
    ("share_va20_30_44", "30_44", "30_44"),
    ("share_va20_45_64", "45_64", "45_64"),
    ("share_va20_65plus", "65plus", "65plus"),
]


def lean_table() -> pd.DataFrame:
    rows = []
    for sc in SCENARIOS.values():
        for key, band in [
            ("young", "young (TW 20_29 / US 18_29 or 20_29)"),
            ("30_44", "30_44"),
            ("45_64", "45_64"),
            ("65plus", "65plus"),
        ]:
            rows.append(
                {
                    "scenario_id": sc["scenario_id"],
                    "label_zh": sc["label_zh"],
                    "age_band_key": key,
                    "age_band": band,
                    "assumed_lean_dpp_or_dem": sc["leans"][key],
                    "is_hypothetical": True,
                    "note_zh": sc["note_zh"],
                }
            )
    return pd.DataFrame(rows)


def predict(df: pd.DataFrame, band_map, scenario, share_check_cols) -> pd.DataFrame:
    leans = scenario["leans"]
    complete = df[share_check_cols].notna().all(axis=1)
    out = df.loc[complete].copy()
    pred = np.zeros(len(out), dtype=float)
    for col, lean_key, _ in band_map:
        pred = pred + out[col].to_numpy(dtype=float) * leans[lean_key]
    out["demo_predicted_share"] = pred
    out["scenario_id"] = scenario["scenario_id"]
    out["scenario_label_zh"] = scenario["label_zh"]
    out["is_hypothetical"] = True
    return out


def tw_block() -> pd.DataFrame:
    tw = pd.read_csv(DATA / "tw_county_age_with_votes.csv")
    cols = [b[0] for b in TW_BANDS]
    parts = []
    for sc in SCENARIOS.values():
        p = predict(tw, TW_BANDS, sc, cols)
        p["actual_share"] = p["target_DPP_vote_share"]
        p["actual_label"] = "target_DPP_vote_share"
        p["demo_error"] = p["demo_predicted_share"] - p["actual_share"]
        p["demo_abs_error"] = p["demo_error"].abs()
        p["spec"] = "TW_va20_bands"
        parts.append(p)
    cols_out = [
        "country", "election_year", "region_id", "region_name", "scenario_id",
        "scenario_label_zh", "spec", "is_hypothetical",
        "share_va20_20_29", "share_va20_30_44", "share_va20_45_64", "share_va20_65plus",
        "demo_predicted_share", "actual_share", "actual_label", "demo_error", "demo_abs_error",
        "target_KMT_vote_share",
    ]
    return pd.concat(parts, ignore_index=True)[cols_out]


def us_block() -> pd.DataFrame:
    us = pd.read_csv(DATA / "us_county_age_with_votes.csv")
    name = us["region_name_vote"] if "region_name_vote" in us.columns else us.get("region_name")
    us = us.copy()
    us["region_name"] = name
    parts = []
    for sc in SCENARIOS.values():
        p18 = predict(us, US18_BANDS, sc, [b[0] for b in US18_BANDS])
        p18["spec"] = "US_va18_bands"
        p20 = predict(us, US20_BANDS, sc, [b[0] for b in US20_BANDS])
        p20["spec"] = "US_va20_bands"
        for p in (p18, p20):
            p["actual_share"] = p["target_dem_two_party_share"]
            p["actual_label"] = "target_dem_two_party_share"
            p["demo_error"] = p["demo_predicted_share"] - p["actual_share"]
            p["demo_abs_error"] = p["demo_error"].abs()
            p["election_year"] = p["year"]
            parts.append(p)
    cols_out = [
        "country", "election_year", "region_id", "region_name", "state_po",
        "scenario_id", "scenario_label_zh", "spec", "is_hypothetical",
        "share_va18_18_29", "share_va18_30_44", "share_va18_45_64", "share_va18_65plus",
        "share_va20_20_29", "share_va20_30_44", "share_va20_45_64", "share_va20_65plus",
        "demo_predicted_share", "actual_share", "actual_label", "demo_error", "demo_abs_error",
    ]
    out = pd.concat(parts, ignore_index=True)
    return out[cols_out]


def examples(tw: pd.DataFrame, us: pd.DataFrame) -> pd.DataFrame:
    """Hand-picked teaching examples from the common-impression scenario."""
    rows = []
    tw_a = tw[(tw.scenario_id == "common_impression") & (tw.election_year == 2024)]
    picks_tw = [
        ("臺北市", "2024 年 65+ 最高之一；假想預測會偏低 DPP"),
        ("嘉義縣", "較老化、實際 DPP 偏高；假想預測相對較低，組成故事唔完全對到"),
        ("連江縣", "20–29 最高，假想會預測較高 DPP，但實際 DPP 極低——簡單故事在此失敗"),
        ("金門縣", "年輕人比例偏高，假想預測偏高 DPP，實際極低——簡單故事在此失敗"),
        ("桃園市", "相對年輕嘅六都；對照用"),
        ("臺南市", "實際 DPP 偏高；對照用"),
    ]
    for name, why in picks_tw:
        r = tw_a[tw_a.region_name == name]
        if r.empty:
            continue
        rec = r.iloc[0]
        rows.append(
            {
                "country": "TW",
                "election_year": 2024,
                "district": name,
                "scenario_id": "common_impression",
                "spec": rec["spec"],
                "share_young": rec["share_va20_20_29"],
                "share_65plus": rec["share_va20_65plus"],
                "demo_predicted_share": rec["demo_predicted_share"],
                "actual_share": rec["actual_share"],
                "demo_error": rec["demo_error"],
                "why_shown_zh": why,
                "is_hypothetical": True,
            }
        )
    us_a = us[
        (us.scenario_id == "common_impression")
        & (us.election_year == 2024)
        & (us.spec == "US_va18_bands")
    ]
    picks_us = [
        (12119, "Sumter County, FL", "65+ 最高嘅大郡之一；假想預測 Dem 偏低，實際亦偏低，方向大致相符"),
        (4012, "La Paz County, AZ", "65+ 次高；實際 Dem 亦偏低"),
        (16065, "Madison County, ID", "18–29 最高，假想會預測高 Dem，但實際只有約 17%——簡單故事在此失敗"),
        (51678, "Lexington city, VA", "年輕人比例高，實際 Dem 亦較高，方向大致相符"),
        (51750, "Radford city, VA", "年輕人比例高，實際 Dem 約一半，方向大致相符"),
    ]
    for rid, label, why in picks_us:
        r = us_a[us_a.region_id == rid]
        if r.empty:
            continue
        rec = r.iloc[0]
        rows.append(
            {
                "country": "US",
                "election_year": 2024,
                "district": label,
                "scenario_id": "common_impression",
                "spec": rec["spec"],
                "share_young": rec["share_va18_18_29"],
                "share_65plus": rec["share_va18_65plus"],
                "demo_predicted_share": rec["demo_predicted_share"],
                "actual_share": rec["actual_share"],
                "demo_error": rec["demo_error"],
                "why_shown_zh": why,
                "is_hypothetical": True,
            }
        )
    return pd.DataFrame(rows)


def demo_mae_by_year(df: pd.DataFrame, country: str) -> pd.DataFrame:
    """Teaching comparison only. Must not be mixed with Core or empirical OOT MAE."""
    rows = []
    for (sid, spec, year), g in df.groupby(["scenario_id", "spec", "election_year"]):
        g2 = g.dropna(subset=["demo_predicted_share", "actual_share"])
        if not len(g2):
            continue
        rows.append(
            {
                "country": country,
                "scenario_id": sid,
                "spec": spec,
                "election_year": int(year),
                "n": int(len(g2)),
                "demo_mae": float((g2["demo_abs_error"]).mean()),
                "demo_mean_predicted": float(g2["demo_predicted_share"].mean()),
                "demo_mean_actual": float(g2["actual_share"].mean()),
                "is_hypothetical": True,
                "label": "HYPOTHETICAL DEMO MAE — not Core, not Extension OOT, not a model claim",
            }
        )
    return pd.DataFrame(rows)


def main():
    RESULTS.mkdir(parents=True, exist_ok=True)
    leans = lean_table()
    leans.to_csv(RESULTS / "demo_assumed_leans.csv", index=False)

    tw = tw_block()
    us = us_block()
    tw.to_csv(RESULTS / "demo_tw_predicted_shares.csv", index=False)
    us.to_csv(RESULTS / "demo_us_predicted_shares.csv", index=False)

    ex = examples(tw, us)
    ex.to_csv(RESULTS / "demo_examples.csv", index=False)

    mae = pd.concat(
        [demo_mae_by_year(tw, "TW"), demo_mae_by_year(us, "US")],
        ignore_index=True,
    )
    mae.to_csv(RESULTS / "demo_mae_teaching_only.csv", index=False)

    skipped = {
        "tw_incomplete_rows": 0,
        "us_2008_va18": "skipped (18_29 officially GAP — 5-year 15–19 bin not split)",
        "us_2024_CT_8_counties": "skipped (no real age shares under Vintage 2024 FIPS)",
        "us_2008_Loving_TX_va20": "skipped if 65plus missing — no invented share",
    }
    print("TW rows", tw.shape, "years", sorted(tw.election_year.unique()))
    print("US rows", us.shape)
    print("US 2008 va18 rows", len(us[(us.election_year == 2008) & (us.spec == "US_va18_bands")]))
    print("US 2008 va20 rows", len(us[(us.election_year == 2008) & (us.spec == "US_va20_bands")]))
    print("US 2024 va18 rows", len(us[(us.election_year == 2024) & (us.spec == "US_va18_bands")]))
    print("\n=== examples (common impression) ===")
    pd.set_option("display.float_format", lambda x: f"{x:.4f}")
    print(ex.to_string(index=False))
    print("\n=== teaching MAE (NOT core) common_impression ===")
    print(
        mae[mae.scenario_id == "common_impression"][
            ["country", "spec", "election_year", "n", "demo_mae", "demo_mean_predicted", "demo_mean_actual"]
        ].to_string(index=False)
    )
    (RESULTS / "demo_README.txt").write_text(
        "These demo_* files are a HYPOTHETICAL illustration only.\n"
        "Assumed leans are not surveys or project estimates.\n"
        "Do not mix demo MAE with Core or empirical Extension OOT tables.\n"
        "Documented population gaps were not filled.\n",
        encoding="utf-8",
    )
    print("skipped policy:", skipped)


if __name__ == "__main__":
    main()
