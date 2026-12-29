#!/usr/bin/env python3
"""Integrate X, PTT and Reddit sentiment by country and election year.

Rescores stored text with sentiment_model.v2. The comparable construct across
platforms is the camp gap (DPP−KMT or DEM−GOP), not the raw mean: PTT runs
negative even when a camp wins. Sources are averaged with equal weight so a
larger platform does not dominate. Issue-tone posts stay in their own table.

Does not change Core specification MAE.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sentiment_model import blend_push, blend_text, cross_camp, label, lexicon_score

ROOT = Path(__file__).resolve().parents[1]
OUT_DATA = ROOT / "data" / "sentiment_integrated"
OUT_RES = ROOT / "results" / "sentiment_integrated"

WINNERS = {
    ("TW", 2012): {"side": "KMT", "name": "馬英九", "dpp_share": 0.456300, "kmt_share": 0.516023, "dem_two_party": None},
    ("TW", 2016): {"side": "DPP", "name": "蔡英文", "dpp_share": 0.561234, "kmt_share": 0.310409, "dem_two_party": None},
    ("TW", 2020): {"side": "DPP", "name": "蔡英文", "dpp_share": 0.571307, "kmt_share": 0.386137, "dem_two_party": None},
    ("TW", 2024): {"side": "DPP", "name": "賴清德", "dpp_share": 0.400503, "kmt_share": 0.3349, "dem_two_party": None},
    ("US", 2012): {"side": "DEM", "name": "Obama", "dpp_share": None, "kmt_share": None, "dem_two_party": 0.520045},
    ("US", 2016): {"side": "GOP", "name": "Trump", "dpp_share": None, "kmt_share": None, "dem_two_party": 0.511043},
    ("US", 2020): {"side": "DEM", "name": "Biden", "dpp_share": None, "kmt_share": None, "dem_two_party": 0.522578},
    ("US", 2024): {"side": "GOP", "name": "Trump", "dpp_share": None, "kmt_share": None, "dem_two_party": 0.492378},
}
LEFT = {"TW": "DPP", "US": "DEM"}
RIGHT = {"TW": "KMT", "US": "GOP"}


def _se(values: list[float]) -> float | None:
    n = len(values)
    if n < 2:
        return None
    m = sum(values) / n
    var = sum((v - m) ** 2 for v in values) / (n - 1)
    return (var / n) ** 0.5


def _num(value) -> float | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip()
    if text == "" or text.lower() == "nan":
        return None
    return float(text)


def score_row(text: str, lang: str, base: float, push: float | None) -> dict:
    lex, n_lex = lexicon_score(text or "", lang)
    text_score = blend_text(base, lex)
    combined = blend_push(text_score, push)
    return {
        "lexicon_score": None if lex is None else round(lex, 4),
        "n_lexicon_hits": n_lex,
        "text_score_v2": round(text_score, 4),
        "sentiment_v2": round(combined, 4),
        "sent_label_v2": label(combined),
    }


def load_camp_posts() -> pd.DataFrame:
    from snownlp import SnowNLP
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    sia = SentimentIntensityAnalyzer()

    frames = []
    x = pd.read_csv(ROOT / "data" / "x_sentiment_extension" / "x_posts_scored_long.csv")
    for rec in x.to_dict("records"):
        text = str(rec.get("text") or "")
        lang = "zh" if rec["country"] == "TW" or rec.get("lang") == "zh" else "en"
        if lang == "zh":
            try:
                base = 2 * SnowNLP(text).sentiments - 1
            except Exception:
                base = float(rec["sentiment"])
        else:
            base = float(sia.polarity_scores(text)["compound"])
        scored = score_row(text, lang, base, None)
        frames.append({
            "source": "X",
            "platform": "X",
            "country": rec["country"],
            "election_year": int(rec["year"]),
            "entity": rec["entity"],
            "side": rec["side"],
            "kind": rec["kind"],
            "post_id": str(rec["post_id"]),
            "text": text,
            "sentiment_v1": float(rec["sentiment"]),
            "push_balance": None,
            "cross_camp": cross_camp(text, rec["country"]),
            **scored,
        })

    forum = pd.read_csv(ROOT / "data" / "forum_sentiment_extension" / "posts_scored_long.csv")
    for rec in forum.to_dict("records"):
        title = str(rec.get("title") or "")
        lang = "zh" if rec["country"] == "TW" else "en"
        push = _num(rec.get("push_balance"))
        scored = score_row(title, lang, float(rec["sentiment"]), push if rec["platform"] == "PTT" else None)
        frames.append({
            "source": rec["platform"],
            "platform": rec["platform"],
            "country": rec["country"],
            "election_year": int(rec["election_year"]),
            "entity": rec["entity"],
            "side": rec["side"],
            "kind": rec["kind"],
            "post_id": str(rec["post_id"]),
            "text": title,
            "sentiment_v1": float(rec["sentiment"]),
            "push_balance": push,
            "cross_camp": cross_camp(title, rec["country"]),
            **scored,
        })
    return pd.DataFrame(frames)


def load_issue_tone() -> pd.DataFrame:
    from snownlp import SnowNLP
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    sia = SentimentIntensityAnalyzer()
    path = ROOT / "data" / "extension_issue_news" / "issue_posts_scored_long.csv"
    raw = pd.read_csv(path)
    rows = []
    for rec in raw.to_dict("records"):
        text = str(rec.get("text") or "")
        lang = "zh" if rec["country"] == "TW" else "en"
        if lang == "zh":
            try:
                base = 2 * SnowNLP(text).sentiments - 1
            except Exception:
                base = float(rec["sentiment"])
        else:
            base = float(sia.polarity_scores(text)["compound"])
        scored = score_row(text, lang, base, None)
        rows.append({
            "country": rec["country"],
            "election_year": int(rec["year"]),
            "issue": rec["issue"],
            "issue_en": rec["issue_en"],
            "post_id": str(rec["id"]),
            "sentiment_v1": float(rec["sentiment"]),
            "sentiment_v2": scored["sentiment_v2"],
        })
    return pd.DataFrame(rows)


def deduped_side(posts: pd.DataFrame, score_col: str) -> pd.DataFrame:
    """One row per post and side. Drop posts that name both camps."""
    use = posts[posts["side"].isin(["DPP", "KMT", "DEM", "GOP"]) & ~posts["cross_camp"]].copy()
    return (
        use.groupby(["source", "country", "election_year", "side", "post_id"], as_index=False)[score_col]
        .mean()
    )


def source_gaps(posts: pd.DataFrame, score_col: str) -> pd.DataFrame:
    dedup = deduped_side(posts, score_col)
    rows = []
    keys = dedup.groupby(["source", "country", "election_year"]).size().reset_index()[["source", "country", "election_year"]]
    for rec in keys.to_dict("records"):
        block = dedup[
            (dedup["source"] == rec["source"])
            & (dedup["country"] == rec["country"])
            & (dedup["election_year"] == rec["election_year"])
        ]
        left_name = LEFT[rec["country"]]
        right_name = RIGHT[rec["country"]]
        left = block.loc[block["side"] == left_name, score_col].tolist()
        right = block.loc[block["side"] == right_name, score_col].tolist()
        if not left or not right:
            continue
        gap = sum(left) / len(left) - sum(right) / len(right)
        se_l, se_r = _se(left), _se(right)
        se_gap = None
        if se_l is not None and se_r is not None:
            se_gap = (se_l ** 2 + se_r ** 2) ** 0.5
        winner = WINNERS[(rec["country"], int(rec["election_year"]))]
        matches = (gap > 0 and winner["side"] == left_name) or (gap < 0 and winner["side"] == right_name)
        clears = se_gap is not None and abs(gap) > 1.96 * se_gap
        rows.append({
            "source": rec["source"],
            "country": rec["country"],
            "election_year": int(rec["election_year"]),
            "score": score_col,
            "n_left": len(left),
            "n_right": len(right),
            "mean_left": round(sum(left) / len(left), 4),
            "mean_right": round(sum(right) / len(right), 4),
            "camp_gap": round(gap, 4),
            "se_gap": None if se_gap is None else round(se_gap, 4),
            "clears_zero_95": bool(clears),
            "winner_side": winner["side"],
            "winner_name": winner["name"],
            "sign_matches_winner": bool(matches),
        })
    return pd.DataFrame(rows)


def integrate(gaps_v2: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (country, year), block in gaps_v2.groupby(["country", "election_year"]):
        gaps = block["camp_gap"].tolist()
        ses = [v for v in block["se_gap"].tolist() if pd.notna(v)]
        k = len(gaps)
        mean_gap = sum(gaps) / k
        pooled_se = None
        if len(ses) == k and k >= 1:
            pooled_se = (sum(v ** 2 for v in ses) / k ** 2) ** 0.5
        winner = WINNERS[(country, int(year))]
        left_name = LEFT[country]
        matches = (mean_gap > 0 and winner["side"] == left_name) or (mean_gap < 0 and winner["side"] == RIGHT[country])
        clears = pooled_se is not None and abs(mean_gap) > 1.96 * pooled_se
        rows.append({
            "country": country,
            "election_year": int(year),
            "n_sources": k,
            "sources": ",".join(block["source"].tolist()),
            "camp_gap_v2": round(mean_gap, 4),
            "gap_min": round(min(gaps), 4),
            "gap_max": round(max(gaps), 4),
            "se_gap": None if pooled_se is None else round(pooled_se, 4),
            "clears_zero_95": bool(clears),
            "winner_side": winner["side"],
            "winner_name": winner["name"],
            "dpp_vote_share": winner["dpp_share"],
            "kmt_vote_share": winner["kmt_share"],
            "dem_two_party_actual": winner["dem_two_party"],
            "sign_matches_winner": bool(matches),
            "construct": "equal-weight mean of within-source camp gaps",
        })
    return pd.DataFrame(rows).sort_values(["country", "election_year"])


def issue_summary(issues: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (country, year), block in issues.groupby(["country", "election_year"]):
        # one vote per post id
        uniq = block.groupby("post_id", as_index=False)["sentiment_v2"].mean()
        vals = uniq["sentiment_v2"].tolist()
        rows.append({
            "country": country,
            "election_year": int(year),
            "n_posts": len(vals),
            "issue_tone_v2": round(sum(vals) / len(vals), 4),
            "se": None if _se(vals) is None else round(_se(vals), 4),
            "construct": "issue keywords on X; not a camp gap",
        })
    return pd.DataFrame(rows).sort_values(["country", "election_year"])


def entity_means(posts: pd.DataFrame) -> pd.DataFrame:
    rows = []
    group_cols = ["source", "country", "election_year", "entity", "side", "kind"]
    for key, block in posts.groupby(group_cols):
        vals = block["sentiment_v2"].tolist()
        rows.append({
            **dict(zip(group_cols, key)),
            "n_posts": len(vals),
            "mean_v1": round(float(block["sentiment_v1"].mean()), 4),
            "mean_v2": round(sum(vals) / len(vals), 4),
            "n_cross_camp": int(block["cross_camp"].sum()),
        })
    return pd.DataFrame(rows).sort_values(["country", "election_year", "source", "kind", "entity"])


def check_lexicon() -> None:
    pos, _ = lexicon_score("這次一定要支持", "zh")
    neg, _ = lexicon_score("完全不支持", "zh")
    assert pos is not None and pos > 0
    assert neg is not None and neg < 0
    shrunk = blend_text(1.0, None)
    assert abs(shrunk - 0.55) < 1e-9
    led = blend_text(0.2, 1.0)
    assert led > 0.7


def main() -> None:
    check_lexicon()
    OUT_DATA.mkdir(parents=True, exist_ok=True)
    OUT_RES.mkdir(parents=True, exist_ok=True)
    posts = load_camp_posts()
    issues = load_issue_tone()
    gaps_v1 = source_gaps(posts, "sentiment_v1")
    gaps_v2 = source_gaps(posts, "sentiment_v2")
    merged = gaps_v1.merge(
        gaps_v2,
        on=["source", "country", "election_year"],
        suffixes=("_v1", "_v2"),
    )
    source_table = merged.rename(columns={
        "n_left_v2": "n_left",
        "n_right_v2": "n_right",
        "mean_left_v2": "mean_left",
        "mean_right_v2": "mean_right",
        "se_gap_v2": "se_gap",
        "clears_zero_95_v2": "clears_zero_95",
        "winner_side_v2": "winner_side",
        "winner_name_v2": "winner_name",
        "sign_matches_winner_v2": "sign_matches_winner",
    })
    source_cols = [
        "source", "country", "election_year", "n_left", "n_right",
        "mean_left", "mean_right", "camp_gap_v1", "camp_gap_v2", "se_gap",
        "clears_zero_95", "winner_side", "winner_name",
        "sign_matches_winner_v1", "sign_matches_winner",
    ]
    source_table = source_table[source_cols].sort_values(["country", "election_year", "source"])
    country_year = integrate(gaps_v2)
    issues_out = issue_summary(issues)
    entities = entity_means(posts)

    posts.drop(columns=["text"]).to_csv(OUT_DATA / "posts_v2_long.csv", index=False, encoding="utf-8")
    source_table.to_csv(OUT_RES / "by_source_country_year.csv", index=False, encoding="utf-8")
    country_year.to_csv(OUT_RES / "by_country_year.csv", index=False, encoding="utf-8")
    issues_out.to_csv(OUT_RES / "issue_tone_by_country_year.csv", index=False, encoding="utf-8")
    entities.to_csv(OUT_RES / "entity_means_v2.csv", index=False, encoding="utf-8")

    summary = {
        "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "n_camp_rows": int(len(posts)),
        "n_cross_camp_rows": int(posts["cross_camp"].sum()),
        "family_a_unchanged": True,
        "model": {
            "lexicon_weight_when_present": 0.70,
            "generic_weight_when_present": 0.30,
            "generic_shrink_when_no_lexicon": 0.55,
            "ptt_text_weight": 0.65,
            "ptt_push_weight": 0.35,
            "integration": "equal weight per source on camp gap; cross-camp posts dropped; duplicate post ids counted once",
        },
        "by_country_year": country_year.to_dict("records"),
        "by_source": source_table.to_dict("records"),
    }
    (OUT_RES / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(country_year.to_string(index=False))
    print("--- sources ---")
    print(source_table.to_string(index=False))
    print("--- issue tone ---")
    print(issues_out.to_string(index=False))


if __name__ == "__main__":
    main()
