#!/usr/bin/env python3
"""Robustness for the 2020 and 2024 camp gaps.

Two checks, and no new regression:
- keep only posts before polls open, then split Taiwan's 90-day window
  into early, mid, and late thirds
- rescore with the lexicon alone, and with v2 before the PTT push/boo blend

X earlier slices were not fetched: the full-archive search has no credits left.
Reddit stays the short stored sample. Core specification MAE is unchanged.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "sentiment_recent_two_robustness"
DATA = ROOT / "data" / "sentiment_integrated"

LEFT = {"TW": "DPP", "US": "DEM"}
RIGHT = {"TW": "KMT", "US": "GOP"}
YEARS = (2020, 2024)

# Polls open at 08:00 Taipei and the US samples stop at election-day midnight.
CUTOFF = {
    ("TW", 2020): "2020-01-11T00:00:00Z",
    ("TW", 2024): "2024-01-13T00:00:00Z",
    ("US", 2020): "2020-11-03T00:00:00Z",
    ("US", 2024): "2024-11-05T00:00:00Z",
}
WINDOW_START = {
    ("TW", 2020): "2019-10-13T00:00:00Z",
    ("TW", 2024): "2023-10-15T00:00:00Z",
}
SWING = {
    ("TW", 2020): 0.0113,
    ("TW", 2024): -0.1596,
    ("US", 2020): 0.0055,
    ("US", 2024): -0.0171,
}


def _se(values: list[float]) -> float | None:
    n = len(values)
    if n < 2:
        return None
    mean = sum(values) / n
    var = sum((v - mean) ** 2 for v in values) / (n - 1)
    return (var / n) ** 0.5


def norm_id(value) -> str:
    text = str(value).strip()
    if text.endswith(".0"):
        text = text[:-2]
    return text


def load_posts() -> pd.DataFrame:
    posts = pd.read_csv(ROOT / "data" / "sentiment_integrated" / "posts_v2_long.csv", dtype={"post_id": str})
    posts = posts[posts["election_year"].isin(YEARS)].copy()
    posts["post_id"] = posts["post_id"].map(norm_id)
    posts["cross_camp"] = posts["cross_camp"].astype(str).str.lower().isin(["true", "1"])

    forum = pd.read_csv(
        ROOT / "data" / "forum_sentiment_extension" / "posts_scored_long.csv",
        dtype={"post_id": str},
    )
    forum = forum[forum["election_year"].isin(YEARS)]
    forum["post_id"] = forum["post_id"].map(norm_id)
    forum_time = (
        forum.groupby(["platform", "post_id"], as_index=False)
        .agg(created_at=("created_utc", "first"), text=("title", "first"))
        .rename(columns={"platform": "source"})
    )
    forum_time["created_at"] = pd.to_datetime(forum_time["created_at"], utc=True, format="ISO8601")

    x = pd.read_csv(
        ROOT / "data" / "x_sentiment_extension" / "x_posts_scored_long.csv",
        dtype={"post_id": str},
    )
    x = x[x["year"].isin(YEARS)]
    x["post_id"] = x["post_id"].map(norm_id)
    x_time = (
        x.groupby("post_id", as_index=False)
        .agg(created_at=("created_at", "first"), text=("text", "first"))
    )
    x_time["source"] = "X"
    x_time["created_at"] = pd.to_datetime(x_time["created_at"], utc=True, format="ISO8601")

    forum_hit = posts.merge(forum_time, on=["source", "post_id"], how="left")
    x_hit = posts.merge(x_time, on=["source", "post_id"], how="left", suffixes=("", "_x"))
    merged = forum_hit.copy()
    merged["created_at"] = merged["created_at"].fillna(x_hit["created_at"])
    merged["text"] = merged["text"].fillna(x_hit["text"])
    missing = merged.loc[merged["created_at"].isna(), "source"].value_counts().to_dict()
    if missing:
        raise SystemExit(f"scored posts with no timestamp: {missing}")
    return merged


def assign_slice(row: pd.Series) -> str:
    key = (row["country"], int(row["election_year"]))
    cutoff = pd.Timestamp(CUTOFF[key], tz="UTC")
    if row["created_at"] >= cutoff:
        return "election_day"
    if key[0] != "TW":
        return "end_slice"
    start = pd.Timestamp(WINDOW_START[key], tz="UTC")
    if row["created_at"] < start + pd.Timedelta(days=30):
        return "early"
    if row["created_at"] < start + pd.Timedelta(days=60):
        return "mid"
    return "late"


def dedup(posts: pd.DataFrame, score_col: str) -> pd.DataFrame:
    use = posts[posts["side"].isin(["DPP", "KMT", "DEM", "GOP"]) & ~posts["cross_camp"]].copy()
    if score_col == "lexicon_score":
        use = use[use["n_lexicon_hits"].fillna(0).astype(float) > 0]
    return (
        use.groupby(
            ["source", "country", "election_year", "side", "post_id", "time_slice"],
            as_index=False,
        )
        .agg(score=(score_col, "mean"), created_at=("created_at", "min"), text=("text", "first"))
    )


def one_gap(block: pd.DataFrame, country: str) -> dict | None:
    left_name, right_name = LEFT[country], RIGHT[country]
    left = block.loc[block["side"] == left_name, "score"].tolist()
    right = block.loc[block["side"] == right_name, "score"].tolist()
    if not left or not right:
        return None
    gap = sum(left) / len(left) - sum(right) / len(right)
    se_l, se_r = _se(left), _se(right)
    se_gap = None if se_l is None or se_r is None else (se_l ** 2 + se_r ** 2) ** 0.5
    clears = se_gap is not None and abs(gap) > 1.96 * se_gap
    return {
        "n_left": len(left),
        "n_right": len(right),
        "camp_gap": round(gap, 4),
        "se_gap": None if se_gap is None else round(se_gap, 4),
        "clears_zero_95": bool(clears),
        "usable": bool(len(left) >= 20 and len(right) >= 20),
    }


def gap_table(posts: pd.DataFrame, score_col: str, score_name: str) -> list[dict]:
    rows = []
    grouped = dedup(posts, score_col)
    pre = grouped[grouped["time_slice"] != "election_day"].copy()
    pre["time_slice"] = "pre_election"
    both = pd.concat([grouped, pre], ignore_index=True)
    published = grouped.copy()
    published["time_slice"] = "published_window"
    both = pd.concat([both, published], ignore_index=True)
    for keys, block in both.groupby(["source", "country", "election_year", "time_slice"]):
        source, country, year, slice_name = keys
        stats = one_gap(block, country)
        if stats is None:
            continue
        swing = SWING[(country, int(year))]
        rows.append({
            "source": source,
            "country": country,
            "election_year": int(year),
            "time_slice": slice_name,
            "score": score_name,
            "national_swing": swing,
            "sign_matches_swing": bool(
                (stats["camp_gap"] > 0 and swing > 0) or (stats["camp_gap"] < 0 and swing < 0)
            ),
            **stats,
        })
    return rows


def annotation_sample(posts: pd.DataFrame) -> None:
    """Posts for a person to label. The model score stays in the key file."""
    use = posts[posts["side"].isin(["DPP", "KMT", "DEM", "GOP"]) & ~posts["cross_camp"]].copy()
    use = use[use["time_slice"] != "election_day"]
    use = (
        use.groupby(["source", "country", "election_year", "side", "post_id", "time_slice"], as_index=False)
        .agg(
            text=("text", "first"),
            created_at=("created_at", "min"),
            sentiment_v2=("sentiment_v2", "mean"),
            lexicon_score=("lexicon_score", "mean"),
            n_lexicon_hits=("n_lexicon_hits", "max"),
        )
    )
    rng = __import__("numpy").random.default_rng(2024)
    picked = []
    for _, block in use.groupby(["source", "country", "election_year", "side", "time_slice"]):
        take = min(4, len(block))
        choice = rng.choice(block.index.to_numpy(), size=take, replace=False)
        picked.append(block.loc[choice])
    sample = pd.concat(picked, ignore_index=True)
    sample = sample.sort_values(["country", "election_year", "source", "time_slice", "side", "post_id"])
    sample["created_at"] = sample["created_at"].dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    coding = sample[["source", "country", "election_year", "side", "time_slice", "post_id", "created_at", "text"]].copy()
    coding["human_tone"] = ""
    coding["human_note"] = ""
    key = sample.rename(columns={"time_slice": "phase"})
    coding = coding.rename(columns={"time_slice": "phase"})
    DATA.mkdir(parents=True, exist_ok=True)
    coding.to_csv(DATA / "annotation_sample_2020_2024.csv", index=False)
    key.to_csv(OUT / "annotation_sample_key.csv", index=False)
    print(f"annotation rows {len(coding)}")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    posts = load_posts()
    posts["time_slice"] = posts.apply(assign_slice, axis=1)
    rows = []
    rows.extend(gap_table(posts, "sentiment_v2", "v2"))
    rows.extend(gap_table(posts, "text_score_v2", "v2_no_push"))
    rows.extend(gap_table(posts, "lexicon_score", "lexicon_only"))
    tag = posts["text"].fillna("").str.extract(r"^(?:Re:\s*)?\[([^\]]+)\]", expand=False)
    discuss = posts[(posts["source"] != "PTT") | (tag.fillna("") != "公告")].copy()
    rows.extend(gap_table(discuss, "sentiment_v2", "v2_no_notice"))
    table = pd.DataFrame(rows).sort_values(["score", "country", "source", "election_year", "time_slice"])
    table.to_csv(OUT / "gaps_by_slice.csv", index=False)
    span = (
        posts.groupby(["source", "country", "election_year"])["created_at"]
        .agg(t_min="min", t_max="max", n="size")
        .reset_index()
    )
    span["hours"] = (span["t_max"] - span["t_min"]).dt.total_seconds() / 3600
    span.to_csv(OUT / "time_span.csv", index=False)
    summary = {
        "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "scope": "2020 and 2024",
        "pre_election_cutoff": {f"{country}_{year}": value for (country, year), value in CUTOFF.items()},
        "taiwan_phases": "30-day thirds of the 90-day window, ending before polls open",
        "scores": {
            "v2": "published blend, including the PTT push/boo weight",
            "v2_no_push": "v2 text score before the 0.65/0.35 push blend",
            "lexicon_only": "posts with at least one lexicon hit; score is the lexicon mean",
            "v2_no_notice": "v2 after dropping PTT titles tagged 公告",
        },
        "x_earlier_slices": "not fetched; full-archive search returned credits depleted",
        "human_labels": "annotation_sample_2020_2024.csv is unlabeled",
        "family_a_unchanged": True,
    }
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    show = table[table["score"] == "v2"][
        ["source", "country", "election_year", "time_slice", "n_left", "n_right", "camp_gap", "se_gap", "clears_zero_95", "usable", "sign_matches_swing"]
    ]
    print(show.to_string(index=False))
    print("--- lexicon and no-push, pre_election ---")
    alt = table[table["time_slice"] == "pre_election"][
        ["source", "country", "election_year", "score", "n_left", "n_right", "camp_gap", "se_gap", "clears_zero_95", "usable"]
    ]
    print(alt.to_string(index=False))
    annotation_sample(posts)


if __name__ == "__main__":
    main()
