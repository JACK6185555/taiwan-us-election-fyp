#!/usr/bin/env python3
"""Guide section 6.1: add R-squared beside the locked out-of-time MAE.

Reads saved county predictions only. Does not refit models and does not
rewrite the canonical MAE tables.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "TW": ROOT / "results" / "family_a_county_presidential" / "backtest_predictions.csv",
    "US": ROOT / "fyp_us_core" / "results" / "backtest_predictions.csv",
}
OUT = {
    "TW": ROOT / "results" / "family_a_county_presidential" / "family_a_r2_by_year.csv",
    "US": ROOT / "fyp_us_core" / "results" / "family_a_us_r2_by_year.csv",
}


def one_country(frame: pd.DataFrame, country: str) -> pd.DataFrame:
    rows = []
    for (year, model), block in frame.groupby(["test_year", "model"], sort=True):
        actual = block["actual"].to_numpy(float)
        pred = block["prediction"].to_numpy(float)
        err = actual - pred
        ss_tot = ((actual - actual.mean()) ** 2).sum()
        r2 = float("nan") if ss_tot == 0 else 1.0 - (err ** 2).sum() / ss_tot
        rows.append({
            "country": country,
            "test_year": int(year),
            "model": model,
            "n": int(len(block)),
            "mae": float(abs(err).mean()),
            "rmse": float((err ** 2).mean() ** 0.5),
            "r2": float(r2),
        })
    detail = pd.DataFrame(rows)
    # test_year 0 is the unweighted mean of the four election years, the same
    # average used for the published mean MAE. n is the sum of county-years.
    means = (
        detail.groupby("model", as_index=False)
        .agg(mae=("mae", "mean"), rmse=("rmse", "mean"), r2=("r2", "mean"), n=("n", "sum"))
        .assign(country=country, test_year=0)
    )
    return pd.concat([detail, means[detail.columns]], ignore_index=True)


def main() -> None:
    frames = []
    for country, path in SOURCES.items():
        table = one_country(pd.read_csv(path), country)
        table.to_csv(OUT[country], index=False)
        frames.append(table)
        print(country)
        print(table.round(4).to_string(index=False))
    both = pd.concat(frames, ignore_index=True)
    both.to_csv(ROOT / "results" / "family_a_county_presidential" / "family_a_r2_tw_us.csv", index=False)


if __name__ == "__main__":
    main()
