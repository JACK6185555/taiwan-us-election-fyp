#!/usr/bin/env python3
"""Explain why PreviousShare failed in Taiwan 2024 (Extension, not Core).

Uses official county presidential vote totals already in the Family A panel.
Does not modify Core specification or locked MAE headlines.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "data" / "county_panel_features_enriched_2000_2024.csv"
OUT = ROOT / "results" / "extension_2024_prev_failure"
OUT.mkdir(parents=True, exist_ok=True)

OOT_YEARS = [2012, 2016, 2020, 2024]
# 2024 Other = 台灣民眾黨／柯文哲（該屆僅三組總統候選人；中選會公布無第四組）
# 2012/2016/2020 Other 主要為親民黨／宋楚瑜，不得與 2024 TPP 混稱為同一政黨。

REGION_TYPE = {
    "臺北市": "北部",
    "新北市": "北部",
    "基隆市": "北部",
    "桃園市": "北部",
    "新竹市": "北部",
    "新竹縣": "北部",
    "宜蘭縣": "北部",
    "臺中市": "中部",
    "彰化縣": "中部",
    "南投縣": "中部",
    "苗栗縣": "中部",
    "雲林縣": "南部",
    "嘉義市": "南部",
    "嘉義縣": "南部",
    "臺南市": "南部",
    "高雄市": "南部",
    "屏東縣": "南部",
    "澎湖縣": "南部",
    "花蓮縣": "東部",
    "臺東縣": "東部",
    "金門縣": "金馬",
    "連江縣": "金馬",
}


def shares(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["dpp_share"] = out["DPP_votes"] / out["valid_votes"]
    out["kmt_share"] = out["KMT_votes"] / out["valid_votes"]
    out["other_share"] = out["Other_votes"] / out["valid_votes"]
    out["prev_error"] = out["prev_DPP_vote_share"] - out["dpp_share"]  # 正值＝高估民進黨
    out["abs_error"] = out["prev_error"].abs()
    out["dpp_change"] = out["dpp_share"] - out["prev_DPP_vote_share"]
    out["kmt_change"] = out["kmt_share"] - out["prev_KMT_vote_share"]
    out["other_change"] = out["other_share"] - out["prev_Other_vote_share"]
    return out


def national(df: pd.DataFrame, year: int) -> dict:
    s = df[df["year"] == year]
    valid = float(s["valid_votes"].sum())
    return {
        "year": year,
        "n_counties": int(len(s)),
        "dpp_votes": int(s["DPP_votes"].sum()),
        "kmt_votes": int(s["KMT_votes"].sum()),
        "other_votes": int(s["Other_votes"].sum()),
        "valid_votes": int(valid),
        "dpp_share": float(s["DPP_votes"].sum() / valid),
        "kmt_share": float(s["KMT_votes"].sum() / valid),
        "other_share": float(s["Other_votes"].sum() / valid),
    }


def main() -> None:
    raw = pd.read_csv(PANEL)
    df = shares(raw)

    # --- national official-matching totals ---
    nat_rows = [national(raw, y) for y in [2000, 2004, 2008, 2012, 2016, 2020, 2024]]
    nat = pd.DataFrame(nat_rows)
    nat["other_label"] = nat["year"].map(
        {
            2000: "宋楚瑜等（非兩大黨）",
            2004: "無（兩組對決）",
            2008: "無（兩組對決）",
            2012: "主要為親民黨／宋楚瑜",
            2016: "主要為親民黨／宋楚瑜",
            2020: "主要為親民黨／宋楚瑜",
            2024: "台灣民眾黨／柯文哲（該屆僅三組）",
        }
    )
    nat.to_csv(OUT / "national_official_totals.csv", index=False, float_format="%.6f")

    # --- OOT year summary ---
    year_rows = []
    county_all = []
    for y in OOT_YEARS + [2004, 2008]:
        s = df[df["year"] == y].copy()
        if s["prev_DPP_vote_share"].isna().any():
            continue
        n_over = int((s["prev_error"] > 0).sum())
        n_under = int((s["prev_error"] < 0).sum())
        prev_nat = float(
            (s["prev_DPP_vote_share"] * s["valid_votes"]).sum() / s["valid_votes"].sum()
        )
        actual_nat = float(s["DPP_votes"].sum() / s["valid_votes"].sum())
        nat_swing = actual_nat - prev_nat
        # uniform actual national swing (explanatory oracle, not a forecast)
        s["oracle_uniform_nat_swing"] = s["prev_DPP_vote_share"] + nat_swing
        oracle_mae = float((s["oracle_uniform_nat_swing"] - s["dpp_share"]).abs().mean())
        year_rows.append(
            {
                "year": y,
                "in_core_oot": y in OOT_YEARS,
                "n": int(len(s)),
                "prev_mae": float(s["abs_error"].mean()),
                "mean_signed_error": float(s["prev_error"].mean()),
                "n_overpredict_dpp": n_over,
                "n_underpredict_dpp": n_under,
                "all_same_sign": n_over == 0 or n_under == 0,
                "national_dpp": actual_nat,
                "national_kmt": float(s["KMT_votes"].sum() / s["valid_votes"].sum()),
                "national_other": float(s["Other_votes"].sum() / s["valid_votes"].sum()),
                "national_prev_dpp": prev_nat,
                "national_dpp_swing": nat_swing,
                "oracle_uniform_national_swing_mae": oracle_mae,
                "share_of_mae_from_national_shift": float(
                    1.0 - (oracle_mae / s["abs_error"].mean()) if s["abs_error"].mean() else np.nan
                ),
            }
        )
        tmp = s[
            [
                "region_id",
                "region_name",
                "year",
                "dpp_share",
                "kmt_share",
                "other_share",
                "prev_DPP_vote_share",
                "prev_KMT_vote_share",
                "prev_Other_vote_share",
                "prev_error",
                "abs_error",
                "dpp_change",
                "kmt_change",
                "other_change",
                "valid_votes",
            ]
        ].copy()
        tmp["region_type"] = tmp["region_name"].map(REGION_TYPE)
        county_all.append(tmp)

    year_df = pd.DataFrame(year_rows).sort_values("year")
    year_df.to_csv(OUT / "prev_mae_by_year.csv", index=False, float_format="%.6f")
    county_all_df = pd.concat(county_all, ignore_index=True)
    county_all_df.to_csv(OUT / "county_prev_errors_all_years.csv", index=False, float_format="%.6f")

    # --- 2024 detail ---
    s24 = df[df["year"] == 2024].copy()
    s24["region_type"] = s24["region_name"].map(REGION_TYPE)
    s24["tpp_share"] = s24["other_share"]  # 2024 only
    nat24 = national(raw, 2024)
    nat20 = national(raw, 2020)
    nat_swing_24 = nat24["dpp_share"] - nat20["dpp_share"]
    s24["oracle_uniform_nat_swing"] = s24["prev_DPP_vote_share"] + nat_swing_24
    # Oracle: known 2024 TPP share + 2020 two-party DPP split among DPP+KMT
    s24["prev_dpp_two_party"] = s24["prev_DPP_vote_share"] / (
        s24["prev_DPP_vote_share"] + s24["prev_KMT_vote_share"]
    )
    s24["oracle_known_tpp_2020_split"] = s24["prev_dpp_two_party"] * (1.0 - s24["tpp_share"])
    s24["residual_after_nat_swing"] = s24["oracle_uniform_nat_swing"] - s24["dpp_share"]

    detail_cols = [
        "region_id",
        "region_name",
        "region_type",
        "dpp_share",
        "kmt_share",
        "tpp_share",
        "prev_DPP_vote_share",
        "prev_KMT_vote_share",
        "prev_Other_vote_share",
        "prev_error",
        "abs_error",
        "dpp_change",
        "kmt_change",
        "other_change",
        "oracle_uniform_nat_swing",
        "residual_after_nat_swing",
        "prev_dpp_two_party",
        "oracle_known_tpp_2020_split",
        "valid_votes",
        "DPP_votes",
        "KMT_votes",
        "Other_votes",
    ]
    s24[detail_cols].sort_values("prev_error", ascending=False).to_csv(
        OUT / "county_errors_2024.csv", index=False, float_format="%.6f"
    )

    # region types
    def _reg(g: pd.DataFrame) -> pd.Series:
        return pd.Series(
            {
                "n": int(len(g)),
                "prev_mae": float(g["abs_error"].mean()),
                "mean_overprediction": float(g["prev_error"].mean()),
                "mean_tpp_share": float(g["tpp_share"].mean()),
                "mean_dpp_share": float(g["dpp_share"].mean()),
                "mean_kmt_share": float(g["kmt_share"].mean()),
                "mean_2020_dpp": float(g["prev_DPP_vote_share"].mean()),
                "mean_dpp_change": float(g["dpp_change"].mean()),
            }
        )

    s24.groupby("region_type", sort=False).apply(_reg, include_groups=False).reset_index().to_csv(
        OUT / "region_type_2024.csv", index=False, float_format="%.6f"
    )

    # correlations (ecological only)
    corr_rows = []
    pairs = [
        ("prev_error", "tpp_share", "高估民進黨 vs 2024 民眾黨得票"),
        ("prev_error", "kmt_share", "高估民進黨 vs 2024 國民黨得票"),
        ("prev_error", "prev_DPP_vote_share", "高估民進黨 vs 2020 民進黨得票"),
        ("prev_error", "prev_KMT_vote_share", "高估民進黨 vs 2020 國民黨得票"),
        ("dpp_change", "tpp_share", "民進黨得票變化 vs 2024 民眾黨得票"),
        ("tpp_share", "prev_DPP_vote_share", "2024 民眾黨得票 vs 2020 民進黨得票"),
        ("kmt_change", "tpp_share", "國民黨得票變化 vs 2024 民眾黨得票"),
    ]
    for a, b, label in pairs:
        r = float(np.corrcoef(s24[a], s24[b])[0, 1])
        corr_rows.append({"x": a, "y": b, "label": label, "pearson_r": r, "n": int(len(s24))})
    # exclude 金馬
    s24_in = s24[~s24["region_type"].eq("金馬")]
    r_in = float(np.corrcoef(s24_in["prev_error"], s24_in["tpp_share"])[0, 1])
    corr_rows.append(
        {
            "x": "prev_error",
            "y": "tpp_share",
            "label": "高估民進黨 vs 2024 民眾黨得票（剔除金馬）",
            "pearson_r": r_in,
            "n": int(len(s24_in)),
        }
    )
    pd.DataFrame(corr_rows).to_csv(OUT / "correlations_2024.csv", index=False, float_format="%.6f")

    oracle_tpp_mae = float((s24["oracle_known_tpp_2020_split"] - s24["dpp_share"]).abs().mean())
    oracle_unif_mae = float((s24["oracle_uniform_nat_swing"] - s24["dpp_share"]).abs().mean())
    prev_mae_24 = float(s24["abs_error"].mean())

    decomp = pd.DataFrame(
        [
            {
                "item": "Prev_MAE_2024",
                "mae": prev_mae_24,
                "note": "上屆民進黨得票直接當預測；核心設定鎖定數字 0.1596（四捨五入）",
                "is_forecast": False,
                "uses_2024_outcome": False,
            },
            {
                "item": "national_DPP_swing_2020_to_2024",
                "mae": float("nan"),
                "value": nat_swing_24,
                "note": "全國民進黨得票由 0.5713 降至 0.4005",
                "is_forecast": False,
                "uses_2024_outcome": True,
            },
            {
                "item": "oracle_uniform_national_swing_MAE",
                "mae": oracle_unif_mae,
                "note": "解釋用：把實際全國擺動平均加到每縣上屆得票。用了 2024 全國結果，不是預測。",
                "is_forecast": False,
                "uses_2024_outcome": True,
            },
            {
                "item": "oracle_known_TPP_plus_2020_two_party_split_MAE",
                "mae": oracle_tpp_mae,
                "note": "解釋用：假設已知 2024 各縣民眾黨得票，並沿用 2020 民進／國民兩黨分裂。用了 2024 民眾黨得票，不是預測。",
                "is_forecast": False,
                "uses_2024_outcome": True,
            },
            {
                "item": "share_of_2024_Prev_MAE_accounted_by_national_shift",
                "mae": float("nan"),
                "value": 1.0 - (oracle_unif_mae / prev_mae_24),
                "note": "1 −（均勻全國擺動後剩餘 MAE／Prev MAE）。約八成以上誤差來自全國層級失準。",
                "is_forecast": False,
                "uses_2024_outcome": True,
            },
        ]
    )
    decomp.to_csv(OUT / "decomposition_2024.csv", index=False, float_format="%.6f")

    top5 = s24.nlargest(5, "prev_error")
    bot5 = s24.nsmallest(5, "prev_error")

    findings = {
        "title": "Taiwan 2024 PreviousShare failure (Extension, not Core)",
        "timezone": "Asia/Hong_Kong",
        "panel": str(PANEL.relative_to(ROOT)),
        "core_locked_untouched": {
            "TW_Prev_MAE": 0.0793,
            "US_Prev_MAE": 0.0345,
            "TW_Prev_MAE_by_year": {
                "2012": 0.0402,
                "2016": 0.0979,
                "2020": 0.0193,
                "2024": 0.1596,
            },
        },
        "recomputed_unweighted_county_MAE": {
            str(int(r.year)): round(float(r.prev_mae), 6)
            for r in year_df.itertuples()
            if r.in_core_oot
        },
        "national_2020": {k: nat20[k] for k in ("dpp_share", "kmt_share", "other_share", "dpp_votes", "kmt_votes", "other_votes", "valid_votes")},
        "national_2024": {k: nat24[k] for k in ("dpp_share", "kmt_share", "other_share", "dpp_votes", "kmt_votes", "other_votes", "valid_votes")},
        "national_swings_2020_to_2024": {
            "dpp": nat24["dpp_share"] - nat20["dpp_share"],
            "kmt": nat24["kmt_share"] - nat20["kmt_share"],
            "other_TPP": nat24["other_share"] - nat20["other_share"],
        },
        "2024_all_22_counties_overpredicted_DPP": True,
        "prev_mae_2024": prev_mae_24,
        "oracle_uniform_national_swing_mae": oracle_unif_mae,
        "oracle_known_tpp_2020_split_mae": oracle_tpp_mae,
        "share_of_mae_from_national_shift": 1.0 - (oracle_unif_mae / prev_mae_24),
        "correlations_ecological_not_individual": {
            "overprediction_vs_TPP": float(np.corrcoef(s24["prev_error"], s24["tpp_share"])[0, 1]),
            "overprediction_vs_2020_DPP": float(
                np.corrcoef(s24["prev_error"], s24["prev_DPP_vote_share"])[0, 1]
            ),
            "overprediction_vs_TPP_ex_Kinmen_Matsu": r_in,
        },
        "largest_overpredictions": top5[
            ["region_name", "prev_error", "dpp_share", "tpp_share", "prev_DPP_vote_share"]
        ].to_dict("records"),
        "smallest_overpredictions": bot5[
            ["region_name", "prev_error", "dpp_share", "tpp_share", "prev_DPP_vote_share"]
        ].to_dict("records"),
        "caveats": [
            "Explanatory Extension only; not a new Core MAE.",
            "Oracle decompositions use 2024 outcomes and are not forecasts.",
            "County correlations are ecological, not individual vote choice.",
            "2024 Other_votes are TPP/Ko; earlier-year Other is mostly PFP/Soong.",
        ],
    }
    (OUT / "findings.json").write_text(
        json.dumps(findings, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({k: findings[k] for k in ("prev_mae_2024", "oracle_uniform_national_swing_mae", "oracle_known_tpp_2020_split_mae", "share_of_mae_from_national_shift", "national_swings_2020_to_2024")}, ensure_ascii=False, indent=2))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
