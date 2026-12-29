#!/usr/bin/env python3
"""Platform sentiment for the two most recent elections (2020 and 2024).

The camp gap does not vary across counties. Inside this window each 2024
test has at most one earlier election, so the year-level slope is not fit.
The output compares the 2020 and 2024 gaps with the national swing.

Does not change Core specification MAE. Older elections stay in the
integrated CSV and are not used here.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "sentiment_by_platform_forecast"
GAPS = ROOT / "results" / "sentiment_integrated" / "by_source_country_year.csv"

FOCUS_YEARS = (2020, 2024)

PANELS = {
    "TW": {
        "path": ROOT / "data" / "county_panel_features_enriched_2000_2024.csv",
        "target": "target_DPP_vote_share",
        "prev": "prev_DPP_vote_share",
    },
    "US": {
        "path": ROOT / "fyp_us_core" / "us_county_panel_features_family_a.csv",
        "target": "target_dem_two_party_share",
        "prev": "prev_dem_two_party_share",
    },
}


def mae_rmse(y, pred) -> tuple[float, float]:
    err = np.asarray(y, dtype=float) - np.asarray(pred, dtype=float)
    return float(np.mean(np.abs(err))), float(np.sqrt(np.mean(err ** 2)))


def shrunk_swing(train_gaps: list[float], train_swings: list[float], test_gap: float) -> float:
    """Predict the national swing from past elections. Shrink toward the train mean."""
    x = np.asarray(train_gaps, dtype=float).reshape(-1, 1)
    y = np.asarray(train_swings, dtype=float)
    scaler = StandardScaler()
    model = Ridge(alpha=1.0)
    model.fit(scaler.fit_transform(x), y)
    return float(model.predict(scaler.transform(np.array([[test_gap]])))[0])


def recent_pair(direction: pd.DataFrame) -> pd.DataFrame:
    """2024 minus 2020, one row per platform. No slope is estimated."""
    rows = []
    for (source, country), block in direction.groupby(["source", "country"]):
        by_year = {int(r.election_year): r for r in block.itertuples(index=False)}
        if 2020 not in by_year or 2024 not in by_year:
            continue
        earlier, later = by_year[2020], by_year[2024]
        se_earlier = None if pd.isna(earlier.se_gap) else float(earlier.se_gap)
        se_later = None if pd.isna(later.se_gap) else float(later.se_gap)
        delta_gap = float(later.camp_gap_v2) - float(earlier.camp_gap_v2)
        delta_swing = float(later.national_swing) - float(earlier.national_swing)
        se_delta = None
        if se_earlier is not None and se_later is not None:
            se_delta = (se_earlier ** 2 + se_later ** 2) ** 0.5
        clears = se_delta is not None and abs(delta_gap) > 1.96 * se_delta
        rows.append({
            "source": source,
            "country": country,
            "gap_2020": earlier.camp_gap_v2,
            "se_2020": earlier.se_gap,
            "n_left_2020": int(earlier.n_left),
            "n_right_2020": int(earlier.n_right),
            "swing_2020": earlier.national_swing,
            "role_2020": earlier.role,
            "gap_2024": later.camp_gap_v2,
            "se_2024": later.se_gap,
            "n_left_2024": int(later.n_left),
            "n_right_2024": int(later.n_right),
            "swing_2024": later.national_swing,
            "role_2024": later.role,
            "delta_gap": round(delta_gap, 4),
            "delta_swing": round(delta_swing, 4),
            "se_delta_gap": None if se_delta is None else round(se_delta, 4),
            "delta_gap_clears_zero": bool(clears),
            "change_same_sign": bool(
                (delta_gap > 0 and delta_swing > 0) or (delta_gap < 0 and delta_swing < 0)
            ),
            "gap_2024_matches_swing": bool(later.sign_matches_swing),
        })
    return pd.DataFrame(rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    gaps = pd.read_csv(GAPS)
    gaps = gaps[gaps["election_year"].isin(FOCUS_YEARS)].copy()
    metric_rows = []
    direction_rows = []

    for (source, country), block in gaps.groupby(["source", "country"]):
        spec = PANELS[country]
        panel = pd.read_csv(spec["path"], usecols=["year", spec["target"], spec["prev"]])
        panel = panel.rename(columns={spec["target"]: "y", spec["prev"]: "prev"})
        panel = panel.dropna(subset=["y", "prev"])
        gap_map = dict(zip(block["election_year"].astype(int), block["camp_gap_v2"].astype(float)))
        se_map = {
            int(r.election_year): (None if pd.isna(r.se_gap) else float(r.se_gap))
            for r in block.itertuples(index=False)
        }
        n_map = {
            int(r.election_year): (int(r.n_left), int(r.n_right))
            for r in block.itertuples(index=False)
        }
        # A year with fewer than 20 posts on either side is kept as description only.
        usable = {y for y, (nl, nr) in n_map.items() if nl >= 20 and nr >= 20}
        years = sorted(gap_map)
        use = panel[panel["year"].isin(years)].copy()
        use["camp_gap"] = use["year"].map(gap_map)

        swings = {}
        for year, year_df in use.groupby("year"):
            swing = float((year_df["y"] - year_df["prev"]).mean())
            swings[int(year)] = swing
            gap = gap_map[int(year)]
            direction_rows.append({
                "source": source,
                "country": country,
                "election_year": int(year),
                "camp_gap_v2": round(gap, 4),
                "national_swing": round(swing, 4),
                "sign_matches_swing": bool((gap > 0 and swing > 0) or (gap < 0 and swing < 0)),
                "n_counties": int(len(year_df)),
                "n_left": n_map[int(year)][0],
                "n_right": n_map[int(year)][1],
                "se_gap": None if se_map[int(year)] is None else round(se_map[int(year)], 4),
                "role": "usable" if int(year) in usable else "thin_sample",
            })

        for test_year in years:
            train_years = [y for y in years if y < test_year and y in usable]
            test = use[use["year"] == test_year]
            common = {
                "source": source,
                "country": country,
                "test_year": int(test_year),
                "train_years": ",".join(str(y) for y in train_years),
                "n_train_elections": len(train_years),
                "n_train": int(use["year"].isin(train_years).sum()) if train_years else 0,
                "n_test": int(len(test)),
            }
            if test_year not in usable or len(train_years) < 2:
                if test_year not in usable:
                    status = "thin_sample"
                elif len(train_years) == 1:
                    status = "one_prior_election"
                else:
                    status = "need_two_earlier_elections"
                metric_rows.append({
                    **common,
                    "model": "not_fitted",
                    "predicted_swing": None,
                    "mae": None,
                    "rmse": None,
                    "delta_mae_vs_previous": None,
                    "status": status,
                })
                continue
            pred_swing = shrunk_swing(
                [gap_map[y] for y in train_years],
                [swings[y] for y in train_years],
                gap_map[test_year],
            )
            base_pred = test["prev"].to_numpy()
            sent_pred = base_pred + pred_swing
            base_mae, base_rmse = mae_rmse(test["y"], base_pred)
            sent_mae, sent_rmse = mae_rmse(test["y"], sent_pred)
            metric_rows.append({
                **common,
                "model": "PreviousShare",
                "predicted_swing": 0.0,
                "mae": round(base_mae, 4),
                "rmse": round(base_rmse, 4),
                "delta_mae_vs_previous": 0.0,
                "status": "fitted",
            })
            metric_rows.append({
                **common,
                "model": "YearRidge_gap",
                "predicted_swing": round(pred_swing, 4),
                "mae": round(sent_mae, 4),
                "rmse": round(sent_rmse, 4),
                "delta_mae_vs_previous": round(sent_mae - base_mae, 4),
                "status": "fitted",
            })

    metrics = pd.DataFrame(metric_rows)
    direction = pd.DataFrame(direction_rows)
    pair = recent_pair(direction)
    metrics.to_csv(OUT / "forecast_metrics.csv", index=False)
    direction.to_csv(OUT / "gap_vs_national_swing.csv", index=False)
    pair.to_csv(OUT / "recent_two_elections.csv", index=False)
    summary = {
        "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "scope": "2020 and 2024 only. Earlier elections remain in the integrated CSV and are not used.",
        "model": "No slope is fit. 2024 has at most one earlier election in this window, which is not enough to estimate a year-level Ridge.",
        "comparison": "delta_gap and delta_swing are 2024 minus 2020. delta_gap_clears_zero uses the combined standard error of the two gaps.",
        "family_a_unchanged": True,
        "fitted": False,
    }
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(metrics.to_string(index=False))
    print("---")
    print(pair.to_string(index=False))


if __name__ == "__main__":
    main()
