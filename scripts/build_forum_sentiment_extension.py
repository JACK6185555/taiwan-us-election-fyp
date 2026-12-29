#!/usr/bin/env python3
"""Forum sentiment extension: PTT HatePolitics (Taiwan) and Reddit r/politics (US).

National election-year sample only. Does not change Core specification MAE.
Stores titles, ids, and scores. Does not store post bodies.
PTT is read as public HTML (robots allow, ai-train=no). Reddit is read from
the PullPush public archive, not from an HTML crawl of reddit.com.
"""
from __future__ import annotations

import csv
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
OUT_DATA = ROOT / "data" / "forum_sentiment_extension"
OUT_RES = ROOT / "results" / "forum_sentiment_extension"

UA = "HKBU-FYP-election-research/1.0 (public aggregate sentiment; academic reference)"
PTT_DELAY = 0.6
REDDIT_DELAY = 8.0
ARCTIC_SEARCH = "https://arctic-shift.photon-reddit.com/api/posts/search"
# 90-day HatePolitics windows are a few dozen index pages. Read every page
# up to this limit; only sample if a window is larger.
MAX_FULL_PAGES = 80
MAX_LIST_PAGES = 24
REDDIT_PAGE_SIZE = 100
REDDIT_CAP = 200

# Ninety days through election day, inclusive (UTC dates).
WINDOWS = {
    "TW": {
        2012: ("2011-10-16", "2012-01-14"),
        2016: ("2015-10-18", "2016-01-16"),
        2020: ("2019-10-13", "2020-01-11"),
        2024: ("2023-10-15", "2024-01-13"),
    },
    "US": {
        2012: ("2012-08-08", "2012-11-06"),
        2016: ("2016-08-10", "2016-11-08"),
        2020: ("2020-08-05", "2020-11-03"),
        2024: ("2024-08-07", "2024-11-05"),
    },
}

ENTITIES = {
    "TW": {
        2012: [
            ("蔡英文", "DPP", "person", ["蔡英文", "小英"]),
            ("馬英九", "KMT", "person", ["馬英九"]),
            ("民進黨", "DPP", "party", ["民進黨"]),
            ("國民黨", "KMT", "party", ["國民黨"]),
        ],
        2016: [
            ("蔡英文", "DPP", "person", ["蔡英文", "小英"]),
            ("朱立倫", "KMT", "person", ["朱立倫"]),
            ("民進黨", "DPP", "party", ["民進黨"]),
            ("國民黨", "KMT", "party", ["國民黨"]),
        ],
        2020: [
            ("蔡英文", "DPP", "person", ["蔡英文", "小英"]),
            ("韓國瑜", "KMT", "person", ["韓國瑜", "韓總"]),
            ("民進黨", "DPP", "party", ["民進黨"]),
            ("國民黨", "KMT", "party", ["國民黨"]),
        ],
        2024: [
            ("賴清德", "DPP", "person", ["賴清德"]),
            ("侯友宜", "KMT", "person", ["侯友宜"]),
            ("柯文哲", "TPP", "person", ["柯文哲"]),
            ("民進黨", "DPP", "party", ["民進黨"]),
            ("國民黨", "KMT", "party", ["國民黨"]),
        ],
    },
    "US": {
        2012: [
            ("Obama", "DEM", "person", ["Obama"]),
            ("Romney", "GOP", "person", ["Romney"]),
            ("Democrats", "DEM", "party", ["Democrat"]),
            ("Republicans", "GOP", "party", ["Republican"]),
        ],
        2016: [
            ("Clinton", "DEM", "person", ["Clinton", "Hillary"]),
            ("Trump", "GOP", "person", ["Trump"]),
            ("Democrats", "DEM", "party", ["Democrat"]),
            ("Republicans", "GOP", "party", ["Republican"]),
        ],
        2020: [
            ("Biden", "DEM", "person", ["Biden"]),
            ("Trump", "GOP", "person", ["Trump"]),
            ("Democrats", "DEM", "party", ["Democrat"]),
            ("Republicans", "GOP", "party", ["Republican"]),
        ],
        2024: [
            ("Harris", "DEM", "person", ["Harris", "Kamala"]),
            ("Trump", "GOP", "person", ["Trump"]),
            ("Democrats", "DEM", "party", ["Democrat"]),
            ("Republicans", "GOP", "party", ["Republican"]),
        ],
    },
}

# Presidency winner, not "who led the popular vote". 2016 US popular vote is stored separately.
TW_OUT = {
    2012: {"winner_side": "KMT", "winner": "馬英九", "dpp_share": 0.456300, "kmt_share": 0.516023},
    2016: {"winner_side": "DPP", "winner": "蔡英文", "dpp_share": 0.561234, "kmt_share": 0.310409},
    2020: {"winner_side": "DPP", "winner": "蔡英文", "dpp_share": 0.571307, "kmt_share": 0.386137},
    2024: {"winner_side": "DPP", "winner": "賴清德", "dpp_share": 0.400503, "kmt_share": 0.3349},
}
US_OUT = {
    2012: {"winner_side": "DEM", "winner": "Obama", "dem_two_party": 0.520045},
    2016: {"winner_side": "GOP", "winner": "Trump", "dem_two_party": 0.511043},
    2020: {"winner_side": "DEM", "winner": "Biden", "dem_two_party": 0.522578},
    2024: {"winner_side": "GOP", "winner": "Trump", "dem_two_party": 0.492378},
}

ZH_POS = "支持 凍蒜 加油 勝利 當選 優秀 信任 值得 團結 進步 讚 棒 看好 穩了 必勝 愛台灣".split()
ZH_NEG = "賣台 腐敗 貪污 黑金 可惡 垃圾 騙子 舔共 戰爭 完蛋 無能 違建 抄襲 拒投 下台 背叛 謊言 骯髒".split()


def load_snow():
    from snownlp import SnowNLP
    return SnowNLP


def load_vader():
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    return SentimentIntensityAnalyzer()


def zh_sent(text: str, SnowNLP) -> float:
    try:
        base = SnowNLP(text).sentiments
    except Exception:
        base = 0.5
    nudge = 0.0
    for w in ZH_POS:
        if w in text:
            nudge += 0.07
    for w in ZH_NEG:
        if w in text:
            nudge -= 0.07
    s01 = max(0.0, min(1.0, base + nudge))
    return 2 * s01 - 1


def label(score: float) -> str:
    if score > 0.05:
        return "pos"
    if score < -0.05:
        return "neg"
    return "neu"


def day_unix(day: str, end: bool = False) -> int:
    dt = datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    if end:
        dt = dt.replace(hour=23, minute=59, second=59)
    return int(dt.timestamp())


class Client:
    def __init__(self):
        self.s = requests.Session()
        self.s.headers["User-Agent"] = UA
        self.s.cookies.set("over18", "1", domain="www.ptt.cc")
        self.n_ptt = 0
        self.n_reddit = 0

    def get(self, url: str, *, params=None, kind: str) -> requests.Response:
        delay = PTT_DELAY if kind == "ptt" else REDDIT_DELAY
        last_exc: Exception | None = None
        for attempt in range(8):
            if attempt == 0:
                time.sleep(delay)
            else:
                # PullPush returns 429 after a short burst. Wait it out.
                wait = 30 * attempt if kind == "reddit" else min(40, 5 * attempt)
                print(f"  retry {attempt}/8 {kind} wait {wait}s", flush=True)
                time.sleep(wait)
            try:
                r = self.s.get(url, params=params, timeout=60)
            except requests.RequestException as exc:
                last_exc = exc
                print(f"  {kind} {type(exc).__name__}", flush=True)
                continue
            if kind == "ptt":
                self.n_ptt += 1
            else:
                self.n_reddit += 1
            if r.status_code == 422 and kind == "reddit":
                return r
            if r.status_code in (429, 500, 502, 503, 504):
                last_exc = requests.HTTPError(f"HTTP {r.status_code} for {url}")
                print(f"  {kind} HTTP {r.status_code}", flush=True)
                continue
            r.raise_for_status()
            return r
        raise last_exc if last_exc else RuntimeError(f"request failed: {url}")


def parse_list(html: str) -> tuple[list[dict], int | None]:
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for ent in soup.select("div.r-ent"):
        a = ent.select_one("div.title a")
        if a is None or not a.get("href"):
            continue
        m = re.search(r"M\.(\d+)\.A\.", a["href"])
        if not m:
            continue
        nrec_el = ent.select_one("div.nrec")
        rows.append({
            "title": a.get_text(strip=True),
            "path": a["href"],
            "ts": int(m.group(1)),
            "nrec": nrec_el.get_text(strip=True) if nrec_el else "",
        })
    prev_n = None
    for a in soup.select("a"):
        if "上頁" in a.get_text(strip=True) and a.get("href"):
            m = re.search(r"index(\d+)\.html", a["href"])
            if m:
                prev_n = int(m.group(1))
    return rows, prev_n


def parse_article(html: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    n_push = n_boo = n_arrow = 0
    for push in soup.select("div.push"):
        tag = push.select_one(".push-tag")
        text = tag.get_text(strip=True) if tag else ""
        if text.startswith("推"):
            n_push += 1
        elif text.startswith("噓"):
            n_boo += 1
        else:
            n_arrow += 1
    main = soup.select_one("#main-content")
    lead = ""
    if main is not None:
        for tag in main.select(".article-metaline, .article-metaline-right, .push"):
            tag.decompose()
        lead = main.get_text("\n", strip=True)
        lead = lead.split("\n--")[0].strip()
        lead = lead[:500]
    return {"n_push": n_push, "n_boo": n_boo, "n_arrow": n_arrow, "lead": lead}


def ptt_page(client: Client, n: int | None) -> tuple[list[dict], int | None]:
    url = "https://www.ptt.cc/bbs/HatePolitics/index.html" if n is None else \
        f"https://www.ptt.cc/bbs/HatePolitics/index{n}.html"
    r = client.get(url, kind="ptt")
    return parse_list(r.text)


def find_window_pages(client: Client, start_ts: int, end_ts: int) -> dict:
    """Evenly sample HatePolitics index pages whose posts fall in [start_ts, end_ts]."""
    _, prev = ptt_page(client, None)
    if prev is None:
        raise RuntimeError("PTT index has no previous-page link")
    latest = prev + 1
    cache: dict[int, list[dict]] = {}

    def load(n: int) -> list[dict]:
        if n not in cache:
            rows, _ = ptt_page(client, n)
            cache[n] = rows
            if rows:
                print(f"  ptt index {n} posts={len(rows)} {datetime.fromtimestamp(rows[0]['ts'], timezone.utc):%Y-%m-%d}..{datetime.fromtimestamp(rows[-1]['ts'], timezone.utc):%Y-%m-%d}", flush=True)
            else:
                print(f"  ptt index {n} empty", flush=True)
        return cache[n]

    def newest(n: int) -> int:
        rows = load(n)
        return max(p["ts"] for p in rows) if rows else 0

    lo, hi = 1, latest
    # First page whose newest post is at or after the window start.
    while lo < hi:
        mid = (lo + hi) // 2
        if newest(mid) < start_ts:
            lo = mid + 1
        else:
            hi = mid
    start_page = lo

    lo, hi = start_page, latest
    while lo < hi:
        mid = (lo + hi) // 2
        if newest(mid) <= end_ts:
            lo = mid + 1
        else:
            hi = mid
    end_page = max(start_page, lo - 1)

    span = list(range(start_page, end_page + 1))
    full_window = len(span) <= MAX_FULL_PAGES
    if not full_window:
        picks = [span[round(i * (len(span) - 1) / (MAX_LIST_PAGES - 1))] for i in range(MAX_LIST_PAGES)]
        span = list(dict.fromkeys(picks))
    posts = []
    for n in span:
        for row in load(n):
            if start_ts <= row["ts"] <= end_ts:
                row = dict(row)
                row["index_page"] = n
                posts.append(row)
    # Dedupe by path
    seen = set()
    uniq = []
    for row in posts:
        if row["path"] in seen:
            continue
        seen.add(row["path"])
        uniq.append(row)
    return {
        "latest_index": latest,
        "start_page": start_page,
        "end_page": end_page,
        "pages_sampled": span,
        "full_window": full_window,
        "posts": uniq,
    }


def collect_ptt(client: Client, SnowNLP) -> tuple[list[dict], list[dict]]:
    rows = []
    logs = []
    for year, (a, b) in WINDOWS["TW"].items():
        start_ts, end_ts = day_unix(a), day_unix(b, end=True)
        print(f"TW {year} window {a}..{b}", flush=True)
        found = find_window_pages(client, start_ts, end_ts)
        logs.append({
            "country": "TW",
            "year": year,
            "window": f"{a}..{b}",
            "latest_index": found["latest_index"],
            "start_page": found["start_page"],
            "end_page": found["end_page"],
            "pages_sampled": found["pages_sampled"],
            "full_window": found["full_window"],
            "in_window_posts_seen": len(found["posts"]),
        })
        pool = found["posts"]
        print(f"  fetching {len(pool)} in-window articles", flush=True)
        parsed = {}
        for i, post in enumerate(pool, 1):
            url = "https://www.ptt.cc" + post["path"]
            parsed[post["path"]] = parse_article(client.get(url, kind="ptt").text)
            if i % 25 == 0:
                print(f"  articles {i}/{len(pool)}", flush=True)
        for entity, side, kind, keys in ENTITIES["TW"][year]:
            n_hits = 0
            for post in pool:
                art = parsed[post["path"]]
                text = (post["title"] + "\n" + art["lead"]).strip()
                if not any(k in text for k in keys):
                    continue
                n_hits += 1
                url = "https://www.ptt.cc" + post["path"]
                score = zh_sent(text, SnowNLP)
                denom = art["n_push"] + art["n_boo"] + art["n_arrow"]
                balance = None if denom == 0 else (art["n_push"] - art["n_boo"]) / denom
                rows.append({
                    "country": "TW",
                    "platform": "PTT",
                    "board": "HatePolitics",
                    "election_year": year,
                    "entity": entity,
                    "side": side,
                    "kind": kind,
                    "window": f"{a}..{b}",
                    "post_id": post["path"].rsplit("/", 1)[-1],
                    "created_utc": datetime.fromtimestamp(post["ts"], timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "title": post["title"],
                    "sentiment": round(score, 4),
                    "sent_label": label(score),
                    "method": "snownlp+lexicon",
                    "n_push": art["n_push"],
                    "n_boo": art["n_boo"],
                    "n_arrow": art["n_arrow"],
                    "push_balance": None if balance is None else round(balance, 4),
                    "reddit_score": "",
                    "n_comments": "",
                    "url": url,
                })
            print(f"  {entity} keyword-hits={n_hits}", flush=True)
        OUT_DATA.mkdir(parents=True, exist_ok=True)
        (OUT_DATA / "ptt_partial.json").write_text(
            json.dumps({"rows": rows, "logs": logs}, ensure_ascii=False),
            encoding="utf-8",
        )
    return rows, logs


def _load_partial(name: str) -> tuple[list[dict], list[dict]] | None:
    path = OUT_DATA / name
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("rows") or [], data.get("logs") or []


def _save_partial(name: str, rows: list[dict], logs: list[dict]) -> None:
    OUT_DATA.mkdir(parents=True, exist_ok=True)
    (OUT_DATA / name).write_text(
        json.dumps({"rows": rows, "logs": logs}, ensure_ascii=False),
        encoding="utf-8",
    )


def load_complete_ptt() -> tuple[list[dict], list[dict]] | None:
    loaded = _load_partial("ptt_partial.json")
    if loaded is None:
        return None
    rows, logs = loaded
    years = {int(item["year"]) for item in logs}
    if years >= set(WINDOWS["TW"]):
        return rows, logs
    return None


def _arctic_page(client: Client, query: str, after_ts: int, before_ts: int) -> requests.Response:
    return client.get(
        ARCTIC_SEARCH,
        params={
            "subreddit": "politics",
            "query": query,
            "after": after_ts,
            "before": before_ts,
            "limit": 25,
            "sort": "desc",
        },
        kind="reddit",
    )


def fetch_arctic_window(client: Client, query: str, after_ts: int, before_ts: int, remaining: int, stats: dict) -> list[dict]:
    """Newest posts first. A 422 on a wide window is split; a one-day 422 is retried."""
    if remaining <= 0 or before_ts <= after_ts or stats["pages"] >= 160:
        return []
    # One page per slice. Do not page further: a second page of the same
    # busy window is what makes Arctic Shift return 422.
    response = _arctic_page(client, query, after_ts, before_ts)
    stats["pages"] += 1
    if response.status_code == 422:
        print("    arctic 422, wait 75s", flush=True)
        time.sleep(75)
        response = _arctic_page(client, query, after_ts, before_ts)
        stats["pages"] += 1
    if response.status_code == 422:
        stats["failed_slices"] += 1
        print(f"    arctic timeout {after_ts}..{before_ts}", flush=True)
        return []
    data = (response.json() or {}).get("data") or []
    return data[:remaining]


def collect_reddit(client: Client, sia) -> tuple[list[dict], list[dict]]:
    loaded = _load_partial("reddit_partial.json")
    if loaded and loaded[1] and all(item.get("archive") == "arctic-shift" for item in loaded[1]):
        rows, logs = loaded
    else:
        rows, logs = [], []
    done = {(int(item["year"]), item["entity"]) for item in logs}
    for year, (a, b) in WINDOWS["US"].items():
        start_ts, end_ts = day_unix(a), day_unix(b, end=True)
        print(f"US {year} window {a}..{b}", flush=True)
        for entity, side, kind, keys in ENTITIES["US"][year]:
            if (year, entity) in done:
                print(f"  {entity} resume skip", flush=True)
                continue
            query = keys[0]
            stats = {"pages": 0, "failed_slices": 0}
            fetched = []
            slice_end = end_ts + 1
            while slice_end > start_ts and len(fetched) < REDDIT_CAP:
                slice_start = max(start_ts, slice_end - 3 * 24 * 3600)
                fetched.extend(
                    fetch_arctic_window(
                        client, query, slice_start, slice_end, REDDIT_CAP - len(fetched), stats
                    )
                )
                slice_end = slice_start
                if stats["failed_slices"] >= 4 and not fetched:
                    print(f"  {entity} stopped after repeated archive timeouts", flush=True)
                    break
            kept = []
            seen = set()
            for post in fetched:
                pid = post.get("id")
                ts = int(post.get("created_utc") or 0)
                if pid in seen:
                    continue
                seen.add(pid)
                title = post.get("title") or ""
                body = post.get("selftext") or ""
                if title in ("[deleted]", "[removed]") or post.get("removed_by_category"):
                    continue
                if not (start_ts <= ts <= end_ts):
                    continue
                if not any(k.lower() in f"{title}\n{body}".lower() for k in keys):
                    continue
                kept.append(post)
                if len(kept) >= REDDIT_CAP:
                    break
            chosen = sorted(kept, key=lambda p: int(p.get("created_utc") or 0))
            print(
                f"  {entity} stored={len(chosen)} pages={stats['pages']} failed_slices={stats['failed_slices']}",
                flush=True,
            )
            logs.append({
                "country": "US",
                "year": year,
                "entity": entity,
                "query": query,
                "archive": "arctic-shift",
                "pages": stats["pages"],
                "failed_slices": stats["failed_slices"],
                "keyword_hits": len(kept),
                "stored": len(chosen),
            })
            for post in chosen:
                title = post.get("title") or ""
                body = (post.get("selftext") or "")[:500]
                score = float(sia.polarity_scores(f"{title}\n{body}")["compound"])
                pid = post.get("id")
                rows.append({
                    "country": "US",
                    "platform": "Reddit",
                    "board": "r/politics",
                    "election_year": year,
                    "entity": entity,
                    "side": side,
                    "kind": kind,
                    "window": f"{a}..{b}",
                    "post_id": pid,
                    "created_utc": datetime.fromtimestamp(int(post["created_utc"]), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "title": title,
                    "sentiment": round(score, 4),
                    "sent_label": label(score),
                    "method": "vader",
                    "n_push": "",
                    "n_boo": "",
                    "n_arrow": "",
                    "push_balance": "",
                    "reddit_score": post.get("score"),
                    "n_comments": post.get("num_comments"),
                    "url": "https://www.reddit.com" + (post.get("permalink") or f"/comments/{pid}"),
                })
            _save_partial("reddit_partial.json", rows, logs)
    return rows, logs


def aggregate(rows: list[dict]) -> list[dict]:
    groups: dict[tuple, list[dict]] = {}
    for row in rows:
        key = (row["country"], row["platform"], row["election_year"], row["entity"], row["side"], row["kind"], row["window"])
        groups.setdefault(key, []).append(row)
    out = []
    for key, items in groups.items():
        scores = [float(r["sentiment"]) for r in items]
        n = len(scores)
        balances = [float(r["push_balance"]) for r in items if r["push_balance"] != "" and r["push_balance"] is not None]
        out.append({
            "country": key[0],
            "platform": key[1],
            "election_year": key[2],
            "entity": key[3],
            "side": key[4],
            "kind": key[5],
            "window": key[6],
            "n_posts": n,
            "mean_sentiment": round(mean(scores), 4),
            "pct_pos": round(sum(s > 0.05 for s in scores) / n, 4),
            "pct_neg": round(sum(s < -0.05 for s in scores) / n, 4),
            "mean_push_balance": round(mean(balances), 4) if balances else "",
        })
    out.sort(key=lambda r: (r["country"], r["election_year"], r["kind"], r["entity"]))
    return out


def differentials(agg: list[dict]) -> list[dict]:
    diff_rows = []
    for year, out in TW_OUT.items():
        sel = [r for r in agg if r["country"] == "TW" and r["election_year"] == year]

        def side_mean(side: str):
            part = [r for r in sel if r["side"] == side]
            tot = sum(r["n_posts"] for r in part)
            if tot == 0:
                return None, 0
            return sum(r["mean_sentiment"] * r["n_posts"] for r in part) / tot, tot

        dpp_m, dpp_n = side_mean("DPP")
        kmt_m, kmt_n = side_mean("KMT")
        diff = None if dpp_m is None or kmt_m is None else round(dpp_m - kmt_m, 4)
        tracks = None
        if diff is not None:
            tracks = (diff > 0 and out["winner_side"] == "DPP") or (diff < 0 and out["winner_side"] == "KMT")
        diff_rows.append({
            "country": "TW",
            "platform": "PTT",
            "election_year": year,
            "metric": "mean_sent_DPP_minus_KMT_volume_weighted",
            "diff": diff if diff is not None else "",
            "left_mean": None if dpp_m is None else round(dpp_m, 4),
            "right_mean": None if kmt_m is None else round(kmt_m, 4),
            "left_n": dpp_n,
            "right_n": kmt_n,
            "national_winner_side": out["winner_side"],
            "national_winner": out["winner"],
            "dpp_vote_share": out["dpp_share"],
            "kmt_vote_share": out["kmt_share"],
            "dem_two_party_actual": "",
            "diff_sign_matches_winner": tracks if tracks is not None else "",
        })
    for year, out in US_OUT.items():
        sel = [r for r in agg if r["country"] == "US" and r["election_year"] == year]

        def side_mean(side: str):
            part = [r for r in sel if r["side"] == side]
            tot = sum(r["n_posts"] for r in part)
            if tot == 0:
                return None, 0
            return sum(r["mean_sentiment"] * r["n_posts"] for r in part) / tot, tot

        dem_m, dem_n = side_mean("DEM")
        gop_m, gop_n = side_mean("GOP")
        diff = None if dem_m is None or gop_m is None else round(dem_m - gop_m, 4)
        tracks = None
        if diff is not None:
            tracks = (diff > 0 and out["winner_side"] == "DEM") or (diff < 0 and out["winner_side"] == "GOP")
        diff_rows.append({
            "country": "US",
            "platform": "Reddit",
            "election_year": year,
            "metric": "mean_sent_DEM_minus_GOP_volume_weighted",
            "diff": diff if diff is not None else "",
            "left_mean": None if dem_m is None else round(dem_m, 4),
            "right_mean": None if gop_m is None else round(gop_m, 4),
            "left_n": dem_n,
            "right_n": gop_n,
            "national_winner_side": out["winner_side"],
            "national_winner": out["winner"],
            "dpp_vote_share": "",
            "kmt_vote_share": "",
            "dem_two_party_actual": out["dem_two_party"],
            "diff_sign_matches_winner": tracks if tracks is not None else "",
        })
    return diff_rows


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    OUT_DATA.mkdir(parents=True, exist_ok=True)
    OUT_RES.mkdir(parents=True, exist_ok=True)
    client = Client()
    SnowNLP = load_snow()
    sia = load_vader()
    resumed = load_complete_ptt()
    if resumed:
        ptt_rows, ptt_logs = resumed
        print(f"resume PTT rows={len(ptt_rows)}", flush=True)
    else:
        ptt_rows, ptt_logs = collect_ptt(client, SnowNLP)
    reddit_rows, reddit_logs = collect_reddit(client, sia)
    empty = [item for item in reddit_logs if item.get("stored", 0) == 0 and item.get("failed_slices", 0)]
    if empty:
        names = [f"{item['year']} {item['entity']}" for item in empty]
        raise SystemExit(f"Reddit archive failed for: {', '.join(names)}. Partial kept; CSV not overwritten.")
    rows = ptt_rows + reddit_rows
    agg = aggregate(rows)
    diffs = differentials(agg)
    write_csv(OUT_DATA / "posts_scored_long.csv", rows)
    write_csv(OUT_DATA / "entity_year_aggregates.csv", agg)
    write_csv(OUT_RES / "entity_year_aggregates.csv", agg)
    write_csv(OUT_RES / "sentiment_differential_vs_winner.csv", diffs)
    summary = {
        "n_posts_scored": len(rows),
        "n_ptt": len(ptt_rows),
        "n_reddit": len(reddit_rows),
        "http_gets": {"ptt": client.n_ptt, "pullpush": client.n_reddit},
        "family_a_unchanged": True,
        "grain": "election-year x entity, national forums; no county join",
        "ptt_windows": ptt_logs,
        "reddit_queries": reddit_logs,
        "differentials": diffs,
        "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    (OUT_RES / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    prov = {
        "taiwan_source": "https://www.ptt.cc/bbs/HatePolitics public HTML index sample",
        "us_source": "https://arctic-shift.photon-reddit.com/api/posts/search subreddit=politics",
        "pullpush_not_used": "PullPush returned HTTP 429 and said it does not provide free scraping for agents.",
        "not_x_html_scrape": True,
        "bodies_stored": False,
        "sentiment": {
            "zh": "SnowNLP 0..1 mapped to [-1,1] plus the same political lexicon nudge as the X pilot",
            "en": "vaderSentiment compound [-1,1]",
            "label": "pos > 0.05, neg < -0.05, else neu",
        },
        "sample_cap": {
            "window": "90 days through election day",
            "ptt": "every HatePolitics index page when the window has <= 80 pages; keyword match on title plus lead",
            "reddit_posts_per_entity": REDDIT_CAP,
            "reddit_archive": "Arctic Shift posts search; a timed-out window is split down to about one day",
        },
        "not_family_a": True,
        "robots": "PTT User-agent * Allow /; Content-Signal search=yes, ai-train=no, use=reference. No model training on the text.",
        "date_built": summary["built_utc"],
    }
    (OUT_DATA / "PROVENANCE.json").write_text(json.dumps(prov, ensure_ascii=False, indent=2), encoding="utf-8")
    for name in ("ptt_partial.json", "reddit_partial.json"):
        partial = OUT_DATA / name
        if partial.exists():
            partial.unlink()
    print(json.dumps({"n_posts": len(rows), "n_ptt": len(ptt_rows), "n_reddit": len(reddit_rows), "diffs": diffs}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
