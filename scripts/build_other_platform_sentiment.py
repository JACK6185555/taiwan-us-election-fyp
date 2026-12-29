#!/usr/bin/env python3
"""Bluesky and Mastodon samples for the 2020 and 2024 sentiment extension.

Threads is not collected: it did not exist for the 2020 elections, and keyword
search needs an approved Meta token that this project does not have. Dcard's
public JSON returned 403 from this host and is not bypassed. X is not retried.

Each platform stays its own source. Nothing is pooled into PTT, Reddit, or X,
and nothing is fitted. Core specification MAE is not read or written.

Bluesky uses the public AppView search (no login). Mastodon uses the public
hashtag timeline on mastodon.social only. Sampling is one capped page per
7-day slice so the last hour of the campaign cannot fill the file. Boosts are
dropped. Mastodon keeps English and Chinese only, because the scorer has no
other language. Text is scored, not used to train a model.
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_sentiment_integrated import score_row
from sentiment_model import cross_camp

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "other_platform_sentiment" / "slices"
OUT_DATA = ROOT / "data" / "other_platform_sentiment"
OUT_RES = ROOT / "results" / "other_platform_sentiment"

UA = "HKBU-FYP-election-research/1.0 (public aggregate sentiment; academic reference)"
BSKY = "https://api.bsky.app/xrpc/app.bsky.feed.searchPosts"
MASTO = "https://mastodon.social/api/v1/timelines/tag/{tag}"

CAP = 40
MAX_PAGES = 3
DELAY_BSKY = 1.2
DELAY_MASTO = 1.05
BUDGET = 800
KEEP_LANG = {"en", "zh", "zh-tw", "zh-cn", "zh-hans", "zh-hant"}

LEFT = {"TW": "DPP", "US": "DEM"}
RIGHT = {"TW": "KMT", "US": "GOP"}
SWING = {("TW", 2020): 0.0113, ("TW", 2024): -0.1596, ("US", 2020): 0.0055, ("US", 2024): -0.0171}

# Exclusive end is polls-open for Taiwan (08:00 Taipei = 00:00 UTC) and
# election-day midnight for the US samples. Start is 90 days earlier.
WINDOWS = {
    ("TW", 2020): ("2019-10-13T00:00:00Z", "2020-01-11T00:00:00Z"),
    ("TW", 2024): ("2023-10-15T00:00:00Z", "2024-01-13T00:00:00Z"),
    ("US", 2020): ("2020-08-05T00:00:00Z", "2020-11-03T00:00:00Z"),
    ("US", 2024): ("2024-08-07T00:00:00Z", "2024-11-05T00:00:00Z"),
}

# Bluesky did not have a public network in 2020. Those rows are a single
# full-window probe. 2024 is sliced by week.
BSKY_JOBS = [
    ("US", 2024, "trump", "Trump", "GOP", "person", "Trump", "en", "weekly"),
    ("US", 2024, "harris", "Harris", "DEM", "person", "Harris", "en", "weekly"),
    ("US", 2024, "dem", "Democrats", "DEM", "party", "Democrats", "en", "weekly"),
    ("US", 2024, "gop", "Republicans", "GOP", "party", "Republicans", "en", "weekly"),
    ("TW", 2024, "lai", "賴清德", "DPP", "person", "賴清德", "zh", "weekly"),
    ("TW", 2024, "hou", "侯友宜", "KMT", "person", "侯友宜", "zh", "weekly"),
    ("TW", 2024, "dpp", "民進黨", "DPP", "party", "民進黨", "zh", "weekly"),
    ("TW", 2024, "kmt", "國民黨", "KMT", "party", "國民黨", "zh", "weekly"),
    ("TW", 2024, "ko", "柯文哲", "TPP", "person", "柯文哲", "zh", "weekly"),
    ("US", 2020, "biden", "Biden", "DEM", "person", "Biden", "en", "probe"),
    ("US", 2020, "trump", "Trump", "GOP", "person", "Trump", "en", "probe"),
    ("TW", 2020, "tsai", "蔡英文", "DPP", "person", "蔡英文", "zh", "probe"),
    ("TW", 2020, "han", "韓國瑜", "KMT", "person", "韓國瑜", "zh", "probe"),
]

# Hashtag sample on one server, not a keyword census of the fediverse.
MASTO_JOBS = [
    ("US", 2024, "harris", "Harris", "DEM", "person", "harris"),
    ("US", 2024, "trump", "Trump", "GOP", "person", "trump"),
    ("US", 2020, "biden", "Biden", "DEM", "person", "biden"),
    ("US", 2020, "trump", "Trump", "GOP", "person", "trump"),
    ("TW", 2024, "lai", "賴清德", "DPP", "person", "賴清德"),
    ("TW", 2024, "hou", "侯友宜", "KMT", "person", "侯友宜"),
    ("TW", 2024, "dpp", "民進黨", "DPP", "party", "民進黨"),
    ("TW", 2024, "kmt", "國民黨", "KMT", "party", "國民黨"),
    ("TW", 2024, "ko", "柯文哲", "TPP", "person", "柯文哲"),
    ("TW", 2020, "tsai", "蔡英文", "DPP", "person", "蔡英文"),
    ("TW", 2020, "han", "韓國瑜", "KMT", "person", "韓國瑜"),
]


class _HTMLText(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def html_to_text(raw: str) -> str:
    parser = _HTMLText()
    parser.feed(raw or "")
    parser.close()
    return " ".join("".join(parser.parts).split())


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def stamp(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def bsky_stamp(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def snowflake(dt: datetime) -> str:
    return str(int(dt.timestamp() * 1000) << 16)


def weeks(start: datetime, end: datetime):
    cur = start
    while cur < end:
        nxt = min(cur + timedelta(days=7), end)
        yield cur, nxt
        cur = nxt


def phase_of(created: datetime, start: datetime) -> str:
    if created < start + timedelta(days=30):
        return "early"
    if created < start + timedelta(days=60):
        return "mid"
    return "late"


def has_cjk(text: str) -> bool:
    return any("\u4e00" <= ch <= "\u9fff" for ch in text)


def score_lang(text: str) -> str:
    return "zh" if has_cjk(text) else "en"


class Client:
    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": UA, "Accept": "application/json"})
        self.left = BUDGET
        self.stopped: set[str] = set()
        self.errors: list[str] = []

    def get(self, host: str, url: str, params: dict, delay: float):
        if host in self.stopped:
            return None
        if self.left <= 0:
            self.stopped.add(host)
            self.errors.append(f"{host} budget exhausted")
            return None
        self.left -= 1
        try:
            response = self.session.get(url, params=params, timeout=45)
        except (requests.Timeout, requests.ConnectionError) as exc:
            time.sleep(3)
            try:
                self.left -= 1
                response = self.session.get(url, params=params, timeout=45)
            except (requests.Timeout, requests.ConnectionError) as again:
                self.errors.append(f"{host} {type(again).__name__}")
                time.sleep(delay)
                return None
            else:
                _ = exc
        if response.status_code == 429:
            time.sleep(20)
            try:
                self.left -= 1
                response = self.session.get(url, params=params, timeout=45)
            except (requests.Timeout, requests.ConnectionError) as again:
                self.stopped.add(host)
                self.errors.append(f"{host} HTTP 429 then {type(again).__name__}; stopped")
                return None
            if response.status_code == 429 or response.status_code == 403:
                self.stopped.add(host)
                self.errors.append(f"{host} HTTP {response.status_code} after wait; stopped")
                return None
        elif response.status_code == 403:
            self.stopped.add(host)
            self.errors.append(f"{host} HTTP 403; stopped")
            return None
        time.sleep(delay)
        return response


def slice_path(source: str, key: str, label: str) -> Path:
    return RAW / f"{source}_{key}_{label}.json"


def save_slice(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def fetch_bsky(client: Client, job: tuple, start: datetime, end: datetime, label: str) -> None:
    country, year, key, entity, side, kind, query, lang, _mode = job
    path = slice_path("bsky", f"{country}{year}_{key}", label)
    if path.exists() or "bluesky" in client.stopped:
        return
    posts = []
    cursor = None
    seen: set[str] = set()
    http = None
    pages = 0
    while len(posts) < CAP and pages < 1:
        params = {
            "q": query,
            "sort": "latest",
            "since": bsky_stamp(start),
            "until": bsky_stamp(end),
            "lang": lang,
            "limit": CAP,
        }
        if cursor:
            params["cursor"] = cursor
        response = client.get("bluesky", BSKY, params, DELAY_BSKY)
        pages += 1
        if response is None:
            break
        http = response.status_code
        if response.status_code != 200:
            client.errors.append(f"bluesky {key} {label} HTTP {response.status_code}")
            break
        data = response.json()
        for post in data.get("posts") or []:
            record = post.get("record") or {}
            created_raw = record.get("createdAt")
            uri = post.get("uri")
            text = record.get("text") or ""
            if not uri or not created_raw:
                continue
            created = parse_time(created_raw)
            if created < start or created >= end:
                continue
            if query.lower() not in text.lower():
                continue
            posts.append({
                "post_id": uri,
                "created_at": stamp(created),
                "text": text,
                "lang": (record.get("langs") or [None])[0],
            })
            if len(posts) >= CAP:
                break
        cursor = data.get("cursor")
        if not cursor or cursor in seen:
            break
        seen.add(cursor)
    save_slice(path, {
        "source": "Bluesky",
        "country": country,
        "year": year,
        "entity": entity,
        "side": side,
        "kind": kind,
        "query": query,
        "slice_start": stamp(start),
        "slice_end": stamp(end),
        "http": http,
        "posts": posts,
    })
    print(f"bsky {country}{year} {key} {label} n={len(posts)} http={http}", flush=True)


def lang_ok(language: str | None, text: str) -> bool:
    code = (language or "").lower()
    if code in KEEP_LANG:
        return True
    if code:
        return False
    return has_cjk(text) or text.isascii()


def fetch_masto(client: Client, job: tuple, start: datetime, end: datetime, label: str) -> None:
    country, year, key, entity, side, kind, tag = job
    path = slice_path("masto", f"{country}{year}_{key}", label)
    if path.exists() or "mastodon" in client.stopped:
        return
    posts = []
    max_id = snowflake(end)
    http = None
    pages = 0
    while len(posts) < CAP and pages < MAX_PAGES:
        response = client.get(
            "mastodon",
            MASTO.format(tag=requests.utils.quote(tag)),
            {"limit": CAP, "max_id": max_id},
            DELAY_MASTO,
        )
        pages += 1
        if response is None:
            break
        http = response.status_code
        if response.status_code != 200:
            client.errors.append(f"mastodon {key} {label} HTTP {response.status_code}")
            break
        rows = response.json()
        if not isinstance(rows, list) or not rows:
            break
        oldest = None
        for status in rows:
            if not status.get("created_at"):
                continue
            created = parse_time(status["created_at"])
            oldest = created
            if created >= end or created < start or status.get("reblog"):
                continue
            text = html_to_text(status.get("content") or "")
            if tag.lower() not in text.lower():
                continue
            if not lang_ok(status.get("language"), text):
                continue
            posts.append({
                "post_id": str(status.get("id")),
                "created_at": stamp(created),
                "text": text,
                "lang": status.get("language"),
            })
            if len(posts) >= CAP:
                break
        new_max = str(rows[-1].get("id"))
        if oldest is not None and oldest < start:
            break
        if new_max == max_id:
            break
        max_id = new_max
    save_slice(path, {
        "source": "Mastodon",
        "country": country,
        "year": year,
        "entity": entity,
        "side": side,
        "kind": kind,
        "query": tag,
        "slice_start": stamp(start),
        "slice_end": stamp(end),
        "http": http,
        "posts": posts,
    })
    print(f"masto {country}{year} {key} {label} n={len(posts)} http={http}", flush=True)


def fetch_all(client: Client) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for job in BSKY_JOBS:
        country, year = job[0], job[1]
        start, end = (parse_time(x) for x in WINDOWS[(country, year)])
        if job[-1] == "probe":
            fetch_bsky(client, job, start, end, "probe")
            probe_path = slice_path("bsky", f"{country}{year}_{job[2]}", "probe")
            if not probe_path.exists():
                continue
            if not json.loads(probe_path.read_text(encoding="utf-8"))["posts"]:
                continue
        for left, right in weeks(start, end):
            fetch_bsky(client, job, left, right, left.strftime("%Y%m%d"))
            if "bluesky" in client.stopped:
                break
        if "bluesky" in client.stopped:
            break
    for job in MASTO_JOBS:
        country, year = job[0], job[1]
        start, end = (parse_time(x) for x in WINDOWS[(country, year)])
        for left, right in weeks(start, end):
            fetch_masto(client, job, left, right, left.strftime("%Y%m%d"))
            if "mastodon" in client.stopped:
                break
        if "mastodon" in client.stopped:
            break


def load_posts() -> list[dict]:
    rows = []
    for path in sorted(RAW.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        window_start = parse_time(WINDOWS[(payload["country"], payload["year"])][0])
        for post in payload["posts"]:
            text = (post.get("text") or "").strip()
            if len(text) < 2:
                continue
            created = parse_time(post["created_at"])
            lang = score_lang(text)
            if lang == "zh":
                try:
                    base = 2 * load_posts.snow(text).sentiments - 1
                except Exception:
                    base = 0.0
            else:
                base = load_posts.vader.polarity_scores(text)["compound"]
            scored = score_row(text, lang, base, None)
            rows.append({
                "source": payload["source"],
                "country": payload["country"],
                "election_year": payload["year"],
                "entity": payload["entity"],
                "side": payload["side"],
                "kind": payload["kind"],
                "post_id": post["post_id"],
                "created_at": post["created_at"],
                "phase": phase_of(created, window_start),
                "text": text,
                "generic_score": round(float(base), 4),
                "cross_camp": cross_camp(text, payload["country"]),
                **scored,
            })
    return rows


def _se(values: list[float]) -> float | None:
    n = len(values)
    if n < 2:
        return None
    mean = sum(values) / n
    var = sum((v - mean) ** 2 for v in values) / (n - 1)
    return (var / n) ** 0.5


def one_gap(block: pd.DataFrame, country: str) -> dict | None:
    left = block.loc[block["side"] == LEFT[country], "score"].tolist()
    right = block.loc[block["side"] == RIGHT[country], "score"].tolist()
    if not left or not right:
        return None
    gap = sum(left) / len(left) - sum(right) / len(right)
    se_l, se_r = _se(left), _se(right)
    se_gap = None if se_l is None or se_r is None else (se_l ** 2 + se_r ** 2) ** 0.5
    usable = len(left) >= 20 and len(right) >= 20
    clears = bool(usable and se_gap is not None and abs(gap) > 1.96 * se_gap)
    return {
        "n_left": len(left),
        "n_right": len(right),
        "camp_gap": round(gap, 4),
        "se_gap": None if se_gap is None else round(se_gap, 4),
        "clears_zero_95": clears,
        "usable": usable,
    }


def gap_rows(posts: pd.DataFrame) -> pd.DataFrame:
    use = posts[posts["side"].isin(["DPP", "KMT", "DEM", "GOP"]) & ~posts["cross_camp"]].copy()
    frames = []
    for score_name, column, mask in (
        ("v2", "sentiment_v2", use.index),
        ("lexicon_only", "lexicon_score", use.index[use["n_lexicon_hits"].fillna(0).astype(float) > 0]),
    ):
        scored = use.loc[mask].copy()
        scored["score_value"] = scored[column]
        deduped = (
            scored.groupby(
                ["source", "country", "election_year", "side", "post_id", "phase"],
                as_index=False,
            )
            .agg(score=("score_value", "mean"))
        )
        pre = deduped.copy()
        pre["phase"] = "pre_election"
        both = pd.concat([deduped, pre], ignore_index=True)
        for keys, block in both.groupby(["source", "country", "election_year", "phase"]):
            source, country, year, slice_name = keys
            stats = one_gap(block.rename(columns={"score": "score"}), country)
            if stats is None:
                continue
            swing = SWING[(country, int(year))]
            frames.append({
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
    table = pd.DataFrame(frames)
    if table.empty:
        return table
    return table.sort_values(["score", "source", "country", "election_year", "time_slice"])


def delta_rows(gaps: pd.DataFrame) -> pd.DataFrame:
    rows = []
    view = gaps[(gaps["score"] == "v2") & (gaps["time_slice"] == "pre_election")]
    for (source, country), block in view.groupby(["source", "country"]):
        by_year = {int(r.election_year): r for r in block.itertuples(index=False)}
        if 2020 not in by_year or 2024 not in by_year:
            rows.append({
                "source": source,
                "country": country,
                "status": "missing_year",
                "usable_pair": False,
            })
            continue
        a, b = by_year[2020], by_year[2024]
        usable = bool(a.usable and b.usable)
        se = None
        if a.se_gap is not None and b.se_gap is not None and a.se_gap == a.se_gap and b.se_gap == b.se_gap:
            se = (float(a.se_gap) ** 2 + float(b.se_gap) ** 2) ** 0.5
        delta = float(b.camp_gap) - float(a.camp_gap)
        swing = SWING[(country, 2024)] - SWING[(country, 2020)]
        rows.append({
            "source": source,
            "country": country,
            "status": "compared" if usable else "thin_sample",
            "usable_pair": usable,
            "gap_2020": a.camp_gap,
            "gap_2024": b.camp_gap,
            "delta_gap": round(delta, 4),
            "se_delta": None if se is None else round(se, 4),
            "delta_swing": round(swing, 4),
            "delta_clears_zero": bool(usable and se is not None and abs(delta) > 1.96 * se),
            "n_2020": f"{a.n_left}/{a.n_right}",
            "n_2024": f"{b.n_left}/{b.n_right}",
        })
    return pd.DataFrame(rows)


def main() -> None:
    OUT_DATA.mkdir(parents=True, exist_ok=True)
    OUT_RES.mkdir(parents=True, exist_ok=True)
    from snownlp import SnowNLP
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    load_posts.snow = SnowNLP
    load_posts.vader = SentimentIntensityAnalyzer()
    client = Client()
    fetch_all(client)
    posts = pd.DataFrame(load_posts())
    if posts.empty:
        raise SystemExit("no posts collected")
    posts.to_csv(OUT_DATA / "posts_scored_long.csv", index=False)
    gaps = gap_rows(posts)
    gaps.to_csv(OUT_RES / "gaps.csv", index=False)
    deltas = delta_rows(gaps) if not gaps.empty else pd.DataFrame()
    deltas.to_csv(OUT_RES / "deltas.csv", index=False)
    span = posts.copy()
    span["created_at"] = pd.to_datetime(span["created_at"], utc=True, format="ISO8601")
    summary_span = (
        span.groupby(["source", "country", "election_year"])["created_at"]
        .agg(t_min="min", t_max="max", n="size")
        .reset_index()
    )
    summary_span["hours"] = (summary_span["t_max"] - summary_span["t_min"]).dt.total_seconds() / 3600
    summary_span.to_csv(OUT_RES / "time_span.csv", index=False)
    dropped = int(posts["cross_camp"].sum())
    summary = {
        "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fitted": False,
        "pooled_with_ptt_reddit_x": False,
        "family_a_unchanged": True,
        "cap_per_slice": CAP,
        "slice_days": 7,
        "mastodon_server": "mastodon.social",
        "mastodon_languages": sorted(KEEP_LANG),
        "boosts": "dropped",
        "threads": "not collected; no 2020 coverage; keyword search needs an approved token; HTML not scraped",
        "dcard": "public JSON returned 403; not bypassed",
        "x": "not retried",
        "n_posts_scored": int(len(posts)),
        "n_cross_camp": dropped,
        "errors": client.errors,
        "requests_remaining_in_budget": client.left,
        "stopped": sorted(client.stopped),
    }
    (OUT_RES / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    show = gaps[gaps["score"] == "v2"][
        ["source", "country", "election_year", "time_slice", "n_left", "n_right", "camp_gap", "se_gap", "clears_zero_95", "usable"]
    ]
    print(show.to_string(index=False))
    print(deltas.to_string(index=False))
    print(summary_span.to_string(index=False))
    print("errors", client.errors)


if __name__ == "__main__":
    main()
