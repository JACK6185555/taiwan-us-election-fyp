#!/usr/bin/env python3
"""Rebuild the forum CSV from saved checkpoints. Does not crawl.

PTT comes from the 90-day HatePolitics checkpoint. Reddit 2016/2020/2024
stay the earlier small PullPush sample. Reddit 2012 is the PullPush person
sample (Obama and Romney, 200 each). Arctic Shift is not queried here.
Checkpoints are left in place.
"""
from __future__ import annotations

import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_forum_sentiment_extension import (  # noqa: E402
    OUT_DATA,
    OUT_RES,
    aggregate,
    differentials,
    write_csv,
)

FIELDS = [
    "country", "platform", "board", "election_year", "entity", "side", "kind",
    "window", "post_id", "created_utc", "title", "sentiment", "sent_label",
    "method", "n_push", "n_boo", "n_arrow", "push_balance", "reddit_score",
    "n_comments", "url",
]


def _blank(value):
    if value is None:
        return ""
    return value


def _norm(row: dict) -> dict:
    out = {key: _blank(row.get(key, "")) for key in FIELDS}
    out["election_year"] = int(out["election_year"])
    return out


def main() -> None:
    ptt_path = OUT_DATA / "ptt_partial.json"
    reddit_path = OUT_DATA / "reddit_partial.json"
    csv_path = OUT_DATA / "posts_scored_long.csv"
    if not ptt_path.exists() or not reddit_path.exists() or not csv_path.exists():
        raise SystemExit("Missing PTT checkpoint, Reddit checkpoint, or the current forum CSV.")

    ptt = json.loads(ptt_path.read_text(encoding="utf-8"))
    reddit = json.loads(reddit_path.read_text(encoding="utf-8"))
    ptt_rows = [_norm(row) for row in ptt["rows"]]
    reddit_2012 = [_norm(row) for row in reddit["rows"] if int(row["election_year"]) == 2012]

    kept = []
    with csv_path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["platform"] == "Reddit" and int(row["election_year"]) != 2012:
                kept.append(_norm(row))

    rows = ptt_rows + kept + reddit_2012
    if len(ptt_rows) < 700 or len(kept) < 90 or len(reddit_2012) < 300:
        raise SystemExit(
            f"Refusing to overwrite CSV: ptt={len(ptt_rows)} old_reddit={len(kept)} reddit_2012={len(reddit_2012)}"
        )

    agg = aggregate(rows)
    diffs = differentials(agg)
    write_csv(csv_path, rows)
    write_csv(OUT_DATA / "entity_year_aggregates.csv", agg)
    write_csv(OUT_RES / "entity_year_aggregates.csv", agg)
    write_csv(OUT_RES / "sentiment_differential_vs_winner.csv", diffs)
    built = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    summary = {
        "n_posts_scored": len(rows),
        "n_ptt": len(ptt_rows),
        "n_reddit_2016_2024_kept": len(kept),
        "n_reddit_2012_pullpush": len(reddit_2012),
        "family_a_unchanged": True,
        "grain": "election-year x entity, national forums; no county join",
        "ptt_windows": ptt.get("logs") or [],
        "reddit_2012_queries": reddit.get("logs") or [],
        "differentials": diffs,
        "built_utc": built,
        "crawl": "none; merged saved checkpoints only",
    }
    (OUT_RES / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    prov = {
        "taiwan_source": "https://www.ptt.cc/bbs/HatePolitics public HTML. 90-day windows from ptt_partial.json.",
        "us_2016_2020_2024": "Earlier PullPush r/politics sample kept as-is (about 8 posts per entity). Not recrawled.",
        "us_2012": "PullPush r/politics, persons only: Obama 200 and Romney 200, two pages each, cap 200. No party query in this partial.",
        "arctic_shift": "Not used in this merge. Earlier Arctic Shift attempts returned HTTP 422 timeouts and were stopped.",
        "pullpush_later_status": "A later PullPush request returned HTTP 429 and said it does not provide free scraping for agents. The 2012 rows were already stored before that refusal.",
        "not_x_html_scrape": True,
        "bodies_stored": False,
        "ptt_2012": "HatePolitics in the 90-day window does not reach 20 posts per side. Left as a thin sample.",
        "checkpoints_kept": ["ptt_partial.json", "reddit_partial.json"],
        "not_family_a": True,
        "robots": "PTT User-agent * Allow /; Content-Signal search=yes, ai-train=no, use=reference. No model training on the text.",
        "date_built": built,
    }
    (OUT_DATA / "PROVENANCE.json").write_text(json.dumps(prov, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "n_posts": len(rows),
        "n_ptt": len(ptt_rows),
        "n_reddit_kept": len(kept),
        "n_reddit_2012": len(reddit_2012),
        "diffs": diffs,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
