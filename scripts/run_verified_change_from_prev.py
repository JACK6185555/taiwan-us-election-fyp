#!/usr/bin/env python3
"""Step 3: predict change from Prev (residual-on-Prev), using verified poll swing.

Extension only. Does not change Core locked MAE headlines.
Reuses the verified poll series; updates (does not silently contradict)
earlier beat_prev_residual work that relied on less-verified polls.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "extension_change_from_prev"
OUT.mkdir(parents=True, exist_ok=True)
VERIFIED = ROOT / "data" / "extension_poll_platform" / "verified"
TEST_YEARS = [2012, 2016, 2020, 2024]
LOCKED = {"TW": 0.0793, "US": 0.0345}

spec = importlib.util.spec_from_file_location(
    "verified_polls", ROOT / "scripts" / "build_verified_poll_swing_extension.py"
)
vp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vp)


def sc(y, p):
    return {
        "mae": float(mean_absolute_error(y, p)),
        "rmse": float(np.sqrt(mean_squared_error(y, p))),
    }


def attach_poll_swing(df: pd.DataFrame, poll_by_year: dict, country: str) -> pd.DataFrame:
    df = df.copy()
    nat = vp.national_tw(df) if country == "TW" else vp.national_us(df)
    years = sorted(nat)
    prev_nat = {y: (nat[years[i - 1]] if i else np.nan) for i, y in enumerate(years)}
    df["poll_share"] = df["year"].map(poll_by_year)
    df["poll_swing"] = df["poll_share"] - df["year"].map(prev_nat)
    return df


def residual_oot(df, target, prev, feats, country, experiment):
    rows = []
    use = [f for f in feats if f in df.columns]
    for ty in TEST_YEARS:
        need = [target, prev] + use
        train = df[df["year"] < ty].dropna(subset=need)
        test = df[df["year"] == ty].dropna(subset=need)
        if len(train) < 10 or test.empty:
            rows.append(
                {
                    "country": country,
                    "experiment": experiment,
                    "model": "Ridge_residual",
                    "test_year": ty,
                    "n_train": int(len(train)),
                    "n_test": int(len(test)),
                    "n_features": len(use),
                    "features": "|".join(use),
                    "mae": np.nan,
                    "rmse": np.nan,
                    "note": "insufficient_train_or_test_after_dropna",
                }
            )
            continue
        model = make_pipeline(StandardScaler(), Ridge(alpha=10.0))
        ytr = (train[target] - train[prev]).to_numpy(dtype=float)
        model.fit(train[use], ytr)
        pred = np.clip(test[prev].to_numpy(dtype=float) + model.predict(test[use]), 0, 1)
        s = sc(test[target].to_numpy(dtype=float), pred)
        # coefficient on poll_swing if single feature after scaler is not raw beta;
        # also fit unscaled univariate for interpretability when only poll_swing
        note = ""
        if use == ["poll_swing"]:
            raw = Ridge(alpha=0.0, fit_intercept=True)
            raw.fit(train[["poll_swing"]], ytr)
            note = f"unregularized_beta_poll_swing={float(raw.coef_[0]):.4f}; intercept={float(raw.intercept_):.4f}"
        rows.append(
            {
                "country": country,
                "experiment": experiment,
                "model": "Ridge_residual",
                "test_year": ty,
                "n_train": int(len(train)),
                "n_test": int(len(test)),
                "n_features": len(use),
                "features": "|".join(use),
                "mae": s["mae"],
                "rmse": s["rmse"],
                "note": note,
            }
        )
    return rows


def extra_tw_training_polls() -> dict:
    """2004/2008 poll shares for training folds only, same window rules."""
    polls = vp.load_tw_polls()
    polls, _ = vp.repair_2024_en_blackout_labels(polls)
    out = {}
    for y in (2004, 2008):
        by_w = {}
        for w in (15, 30, 60):
            q = vp.poll_window(polls, y, w)
            by_w[w] = vp.summarize_polls(q, y)
        pw, ps = vp.choose_primary(by_w)
        if ps["n_polls_used"] >= 1 and np.isfinite(ps["dpp_among_named"]):
            out[y] = float(ps["dpp_among_named"])
            out[f"_{y}_window"] = pw
            out[f"_{y}_n"] = ps["n_polls_used"]
    return out


def main():
    tw_p = pd.read_csv(VERIFIED / "tw_national_poll_averages_verified.csv")
    us_p = pd.read_csv(VERIFIED / "us_national_poll_averages_verified.csv")
    tw_poll = {
        int(r.election_year): float(r.poll_share_among_named)
        for r in tw_p.itertuples()
        if r.series_role == "primary"
    }
    extra = extra_tw_training_polls()
    for y in (2004, 2008):
        if y in extra:
            tw_poll[y] = extra[y]
    us_poll = {
        int(r.election_year): float(r.dem_two_party_share_poll)
        for r in us_p.itertuples()
        if r.series_role == "primary"
    }

    tw = pd.read_csv(ROOT / "data" / "county_panel_features_enriched_2000_2024.csv")
    tw["target"] = tw["DPP_votes"] / tw["valid_votes"]
    tw = attach_poll_swing(tw, tw_poll, "TW")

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
    us = attach_poll_swing(us, us_poll, "US")

    # verified UniformPollSwing (reload from Step 2 results for exact comparison)
    step2 = pd.read_csv(ROOT / "results" / "extension_poll_swing_verified" / "metrics_by_year.csv")

    rows = []
    rows += vp.prev_rows(tw, "target", "prev_DPP_vote_share", "TW")
    rows += vp.prev_rows(us, "target_dem_two_party_share", "prev_dem_two_party_share", "US")
    rows += residual_oot(tw, "target", "prev_DPP_vote_share", ["poll_swing"], "TW", "Residual_on_Prev__poll_swing")
    rows += residual_oot(us, "target_dem_two_party_share", "prev_dem_two_party_share", ["poll_swing"], "US", "Residual_on_Prev__poll_swing")
    rows += residual_oot(
        tw,
        "target",
        "prev_DPP_vote_share",
        ["poll_swing", "lag_unemployment_pct", "lag_log_mean_income"],
        "TW",
        "Residual_on_Prev__poll_swing_plus_lag_econ",
    )
    rows += residual_oot(
        us,
        "target_dem_two_party_share",
        "prev_dem_two_party_share",
        ["poll_swing", "unemployment", "log_median_income"],
        "US",
        "Residual_on_Prev__poll_swing_plus_lag_econ",
    )
    # economy without polls — secondary check that socio alone should not beat Prev
    rows += residual_oot(
        tw,
        "target",
        "prev_DPP_vote_share",
        ["lag_unemployment_pct", "lag_log_mean_income"],
        "TW",
        "Residual_on_Prev__lag_econ_only",
    )
    rows += residual_oot(
        us,
        "target_dem_two_party_share",
        "prev_dem_two_party_share",
        ["unemployment", "log_median_income"],
        "US",
        "Residual_on_Prev__lag_econ_only",
    )

    # attach UniformPollSwing from step 2 (verified primary)
    for _, r in step2[step2["experiment"] == "UniformPollSwing_verified"].iterrows():
        rows.append(
            {
                "country": r["country"],
                "experiment": "UniformPollSwing_verified",
                "model": r["model"],
                "test_year": int(r["test_year"]),
                "n_train": np.nan,
                "n_test": int(r["n_test"]),
                "n_features": 1,
                "features": "poll_swing_beta=1",
                "mae": float(r["mae"]),
                "rmse": float(r["rmse"]),
                "note": "from_step2_verified; no training",
            }
        )

    metrics = pd.DataFrame(rows)
    metrics.to_csv(OUT / "metrics_by_year.csv", index=False, float_format="%.6f")

    mean_rows = []
    for (c, exp), g in metrics.groupby(["country", "experiment"]):
        oot = g[g["test_year"].isin(TEST_YEARS) & g["mae"].notna()]
        if oot.empty:
            continue
        rec = {
            "country": c,
            "experiment": exp,
            "n_years": int(oot["test_year"].nunique()),
            "mean_mae_available_years": float(oot["mae"].mean()),
            "locked_prev": LOCKED[c],
            "family": "Extension (not Core)",
        }
        for y in TEST_YEARS:
            hit = oot[oot["test_year"] == y]
            rec[f"mae_{y}"] = float(hit["mae"].iloc[0]) if len(hit) else np.nan
        mean_rows.append(rec)
    means = pd.DataFrame(mean_rows)
    means.to_csv(OUT / "mean_mae.csv", index=False, float_format="%.6f")

    findings = {
        "core_locked_untouched": LOCKED,
        "training_support_tw_polls": {k: extra[k] for k in extra if not str(k).startswith("_")},
        "training_support_meta": {k: extra[k] for k in extra if str(k).startswith("_")},
        "relation_to_beat_prev_residual": (
            "Earlier beat_prev_residual used less-verified poll definitions "
            "(2020 date contamination; 2024 window missed late polls). "
            "This script supersedes those Extension poll-residual numbers; "
            "it does not change Core MAE. Directional conclusion is consistent: "
            "national poll swing can beat Prev when the national climate moves, "
            "especially TW 2024; socio/economic residuals alone do not."
        ),
        "means": means.to_dict("records"),
    }
    # highlight 2024
    for c in ("TW", "US"):
        findings[f"{c}_2024"] = {
            r["experiment"]: r.get("mae")
            for r in metrics[(metrics.country == c) & (metrics.test_year == 2024)].to_dict("records")
        }
    (OUT / "findings.json").write_text(json.dumps(findings, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(means.to_string(index=False))
    print("TW 2024", findings["TW_2024"])
    print("US 2024", findings["US_2024"])
    print("TW training polls", findings["training_support_tw_polls"], findings["training_support_meta"])


if __name__ == "__main__":
    main()
