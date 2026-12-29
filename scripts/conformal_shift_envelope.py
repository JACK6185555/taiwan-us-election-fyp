#!/usr/bin/env python3
"""Split conformal plus a pre-test county-swing floor.

Models are refit on years strictly before the calibration year, matching the
existing US core conformal. The swing floor uses only earlier elections.
Saved core MAE files are not rewritten.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "conformal_shift_envelope"
ALPHA = 0.1
SEED = 42
TEST_YEARS = [2016, 2020, 2024]

US_FEATURES = [
    "prev_dem_two_party_share",
    "prev_gop_two_party_share",
    "prev2_dem_two_party_share",
    "prev2_gop_two_party_share",
    "prev_log_total_votes",
    "dem_change_1",
    "gop_change_1",
    "prev_dem_gop_margin",
    "dem_gop_margin_change_1",
    "abs_dem_change_1",
    "log_votes_change_1",
    "unemployment",
    "education_rate",
    "log_median_income",
    "log_density",
]
TW_FEATURES = [
    "prev_DPP_vote_share",
    "prev_KMT_vote_share",
    "prev_Other_vote_share",
    "prev2_DPP_vote_share",
    "prev2_KMT_vote_share",
    "prev2_Other_vote_share",
    "prev_turnout",
    "DPP_change_1",
    "KMT_change_1",
    "Other_change_1",
    "prev_DPP_KMT_margin",
    "prev_DPP_Other_margin",
    "DPP_KMT_margin_change_1",
    "previous_party_change_abs_mean",
    "previous_party_change_std",
    "turnout_change_1",
]


def finite_quantile(values: np.ndarray) -> float:
    sample = np.sort(np.asarray(values, dtype=float))
    sample = sample[np.isfinite(sample)]
    n = int(sample.size)
    rank = int(np.ceil((n + 1) * (1 - ALPHA)))
    rank = min(max(rank, 1), n)
    return float(sample[rank - 1])


def make_model(name: str, country: str):
    if name == "Ridge":
        return make_pipeline(StandardScaler(), Ridge(alpha=10.0))
    if name == "Random Forest":
        leaf = 5 if country == "US" else 3
        trees = 150 if country == "US" else 200
        return RandomForestRegressor(
            n_estimators=trees,
            min_samples_leaf=leaf,
            random_state=SEED,
            n_jobs=-1,
        )
    if country == "US":
        return HistGradientBoostingRegressor(
            max_iter=150,
            learning_rate=0.06,
            max_leaf_nodes=31,
            min_samples_leaf=20,
            l2_regularization=1.0,
            random_state=SEED,
        )
    return HistGradientBoostingRegressor(
        max_iter=150,
        learning_rate=0.06,
        max_leaf_nodes=7,
        min_samples_leaf=5,
        l2_regularization=1.0,
        random_state=SEED,
    )


def swing_quantile(frame: pd.DataFrame, target: str, test_year: int) -> float:
    hist = frame[frame["year"] < test_year][["region_id", "year", target]].dropna()
    changes = []
    for _, group in hist.groupby("region_id"):
        share = group.sort_values("year")[target].to_numpy(float)
        if share.size >= 2:
            changes.append(np.abs(np.diff(share)))
    if not changes:
        return float("nan")
    return finite_quantile(np.concatenate(changes))


def fill_median(train: pd.DataFrame, other: pd.DataFrame, cols: list[str]):
    train = train.copy()
    other = other.copy()
    for col in cols:
        med = float(np.nanmedian(train[col].to_numpy(float)))
        train[col] = train[col].fillna(med)
        other[col] = other[col].fillna(med)
    return train, other


def evaluate(frame: pd.DataFrame, country: str, features: list[str], target: str, anchor: str):
    rows = []
    usable = frame.dropna(subset=[target, anchor]).copy()
    for test_year in TEST_YEARS:
        prior = sorted(y for y in usable["year"].unique() if y < test_year)
        calib_year = prior[-1]
        train = usable[usable["year"] < calib_year]
        calib = usable[usable["year"] == calib_year]
        test = usable[usable["year"] == test_year]
        train, calib = fill_median(train, calib, features)
        _, test = fill_median(train, test, features)
        swing_q = swing_quantile(usable, target, test_year)
        specs = [("Previous-election baseline", None)] + [
            (name, make_model(name, country))
            for name in ("Ridge", "Random Forest", "HistGradientBoosting")
        ]
        for name, fitted in specs:
            if name == "Previous-election baseline":
                calib_pred = calib[anchor].to_numpy(float)
                test_pred = test[anchor].to_numpy(float)
            else:
                fitted.fit(train[features], train[target])
                calib_pred = fitted.predict(calib[features])
                test_pred = fitted.predict(test[features])
            conf_q = finite_quantile(np.abs(calib[target].to_numpy(float) - calib_pred))
            half = float(np.nanmax([conf_q, swing_q]))
            err = np.abs(test[target].to_numpy(float) - test_pred)
            rows.append(
                {
                    "country": country,
                    "test_year": int(test_year),
                    "calib_year": int(calib_year),
                    "model": name,
                    "n_train": int(len(train)),
                    "n_calib": int(len(calib)),
                    "n_test": int(len(test)),
                    "conformal_halfwidth": conf_q,
                    "swing_halfwidth": swing_q,
                    "halfwidth": half,
                    "width": half * 2,
                    "conformal_coverage": float(np.mean(err <= conf_q)),
                    "coverage": float(np.mean(err <= half)),
                    "target_coverage": 1 - ALPHA,
                }
            )
            print(
                f"{country} {name} {test_year} conformal={rows[-1]['conformal_coverage']:.3f} "
                f"envelope={rows[-1]['coverage']:.3f} width={rows[-1]['width']:.3f}",
                flush=True,
            )
    return rows


def main() -> None:
    us = pd.read_csv(
        ROOT / "fyp_us_core" / "us_county_panel_features_family_a.csv",
        dtype={"region_id": str},
    )
    tw = pd.read_csv(
        ROOT / "cleaned" / "county_panel_features_2000_2024.csv",
        dtype={"region_id": str},
    )
    rows = []
    rows += evaluate(
        us,
        "US",
        US_FEATURES,
        "target_dem_two_party_share",
        "prev_dem_two_party_share",
    )
    rows += evaluate(
        tw,
        "TW",
        TW_FEATURES,
        "target_DPP_vote_share",
        "prev_DPP_vote_share",
    )
    table = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUT / "coverage_by_year.csv", index=False)
    summary = (
        table.groupby(["country", "model"], as_index=False)
        .agg(
            mean_conformal=("conformal_coverage", "mean"),
            min_conformal=("conformal_coverage", "min"),
            mean_envelope=("coverage", "mean"),
            min_envelope=("coverage", "min"),
            mean_width=("width", "mean"),
        )
        .sort_values(["country", "min_envelope"], ascending=[True, False])
    )
    summary.to_csv(OUT / "coverage_summary.csv", index=False)
    (OUT / "protocol.json").write_text(
        json.dumps(
            {
                "conformal": "fit on years < calibration year; calibration year is the previous election",
                "envelope": "half-width = max(conformal quantile, 90% quantile of pre-test county absolute swings)",
                "alpha": ALPHA,
                "core_mae_unchanged": True,
                "test_labels_used_to_choose_width": False,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(summary.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
