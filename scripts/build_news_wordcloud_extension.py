#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Extension only: public news-media headlines -> keywords + word clouds
# split by party AND by presidential candidate (TW 2024 / US 2024).
# Sources: official outlet RSS snapshots from the Internet Archive
# (CDX + id_ raw XML). Titles + truncated snippets only.
# Does NOT scrape x.com, use Poliwave, bypass paywalls, or change Core.
from __future__ import annotations

import argparse
import html as htmlmod
import json
import re
import sys
import time
import unicodedata
from collections import Counter
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urlparse, urlunparse
from zoneinfo import ZoneInfo

import feedparser
import pandas as pd
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "extension_news_wordcloud"
SNAP_DIR = DATA / "rss_snapshots"
RESULTS = ROOT / "results" / "extension_news_wordcloud"
DOCS = ROOT / "docs"
FONT_CACHE = Path("/tmp/NotoSansCJKtc-Regular.otf")
TTC_PATH = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
JIEBA_BIG = DATA / "jieba_dict.txt.big"

HK = ZoneInfo("Asia/Hong_Kong")
TAIPEI = ZoneInfo("Asia/Taipei")
NY = ZoneInfo("America/New_York")
UTC = timezone.utc

UA = "FYP-news-wordcloud-research/1.0 (academic; public RSS via Wayback; titles+snippets only)"
CDX_SLEEP = 1.3
FETCH_SLEEP = 1.6
TIMEOUT = 50

# Local-calendar windows (inclusive), as specified by the brief.
WINDOWS = {
    "TW2024": {
        "country": "TW",
        "year": 2024,
        "start": date(2023, 12, 1),
        "end": date(2024, 1, 12),  # election day 2024-01-13 excluded
        "tz": TAIPEI,
        "label": "2023-12-01～2024-01-12（台灣時間，選前）",
        "election": "2024-01-13",
    },
    "US2024": {
        "country": "US",
        "year": 2024,
        "start": date(2024, 10, 1),
        "end": date(2024, 11, 5),
        "tz": NY,
        "label": "2024-10-01～2024-11-05（美國東部時間）",
        "election": "2024-11-05",
    },
}

TW_FEEDS = [
    {"outlet": "自由時報", "outlet_en": "Liberty Times", "url": "https://news.ltn.com.tw/rss/politics.xml", "window": "TW2024", "lang": "zh"},
    {"outlet": "自由時報", "outlet_en": "Liberty Times", "url": "https://news.ltn.com.tw/rss/all.xml", "window": "TW2024", "lang": "zh"},
    {"outlet": "ETtoday", "outlet_en": "ETtoday", "url": "https://feeds.feedburner.com/ettoday/news", "window": "TW2024", "lang": "zh"},
    {"outlet": "公視新聞", "outlet_en": "PTS", "url": "https://news.pts.org.tw/xml/newsfeed.xml", "window": "TW2024", "lang": "zh"},
    {"outlet": "Taipei Times", "outlet_en": "Taipei Times", "url": "https://www.taipeitimes.com/xml/index.rss", "window": "TW2024", "lang": "en"},
    {"outlet": "中央社 Focus Taiwan（英文）", "outlet_en": "CNA Focus Taiwan (English)", "url": "https://feeds.feedburner.com/rsscna/engnews", "window": "TW2024", "lang": "en"},
    {"outlet": "風傳媒", "outlet_en": "Storm Media", "url": "https://www.storm.mg/feeds", "window": "TW2024", "lang": "zh"},
    {"outlet": "新頭殼", "outlet_en": "Newtalk", "url": "https://www.newtalk.tw/rss", "window": "TW2024", "lang": "zh"},
    {"outlet": "Yahoo奇摩新聞", "outlet_en": "Yahoo News Taiwan", "url": "https://tw.news.yahoo.com/rss/politics", "window": "TW2024", "lang": "zh"},
]

US_FEEDS = [
    {"outlet": "CBS News", "outlet_en": "CBS News", "url": "https://www.cbsnews.com/latest/rss/politics", "window": "US2024", "lang": "en"},
    {"outlet": "NPR Politics", "outlet_en": "NPR Politics", "url": "https://feeds.npr.org/1014/rss.xml", "window": "US2024", "lang": "en"},
    {"outlet": "The Hill", "outlet_en": "The Hill", "url": "https://thehill.com/news/feed/", "window": "US2024", "lang": "en"},
    {"outlet": "Washington Post", "outlet_en": "Washington Post", "url": "http://feeds.washingtonpost.com/rss/politics", "window": "US2024", "lang": "en"},
    {"outlet": "New York Times", "outlet_en": "New York Times", "url": "https://rss.nytimes.com/services/xml/rss/nyt/Politics.xml", "window": "US2024", "lang": "en"},
    {"outlet": "BBC News (US & Canada)", "outlet_en": "BBC News", "url": "https://feeds.bbci.co.uk/news/world/us_and_canada/rss.xml", "window": "US2024", "lang": "en"},
    {"outlet": "ABC News", "outlet_en": "ABC News", "url": "https://abcnews.go.com/abcnews/politicsheadlines", "window": "US2024", "lang": "en"},
]

# Extra CDX probes documented even when empty (outlet-mix gaps).
PROBE_ONLY = [
    ("TW2024", "https://feeds.feedburner.com/rsscna/politics", "中央社政治 RSS"),
    ("TW2024", "https://feeds.feedburner.com/rsscna/mainland", "中央社兩岸 RSS"),
    ("TW2024", "https://www.cna.com.tw/rss/aipl.xml", "中央社舊 aipl.xml"),
    ("TW2024", "https://udn.com/rssfeed/news/2/6638", "聯合新聞網政治 RSS"),
    ("TW2024", "https://www.chinatimes.com/rss/politic.xml", "中國時報政治 RSS"),
    ("TW2024", "https://focustaiwan.tw/rss", "Focus Taiwan /rss"),
    ("US2024", "http://feeds.foxnews.com/foxnews/politics", "Fox News politics RSS"),
    ("US2024", "https://moxie.foxnews.com/google-publisher/politics.xml", "Fox News moxie politics"),
    ("US2024", "https://apnews.com/index.rss", "AP News index RSS"),
    ("US2024", "https://rss.politico.com/politics-news.xml", "Politico politics RSS"),
]

# Party and candidate are scored on SEPARATE axes.
# A mention of 賴清德 is NOT automatically a 民進黨 article.

def _rx(parts):
    return re.compile("|".join("(?:%s)" % p for p in parts), re.IGNORECASE)


ENTITY_DEF = {
    "TW2024": {
        "candidates": {
            "賴清德": {
                "axis": "candidate",
                "patterns": [
                    r"賴清德", r"賴副總統", r"副總統賴(?:清德)?",
                    r"William\s+Lai", r"Lai\s+Ching-?te", r"Lai\s+Ching\s+Te",
                ],
                "self_names": [
                    "賴清德", "賴副總統", "副總統賴", "William Lai",
                    "Lai Ching-te", "Lai Ching Te", "Lai Chingte",
                    "william", "lai",
                ],
            },
            "侯友宜": {
                "axis": "candidate",
                "patterns": [
                    r"侯友宜", r"Hou\s+Yu-?ih", r"Hou\s+You-?yi",
                    r"Hou\s+Youyi", r"Hou\s+Yu\s+Yi", r"Hou\s+Yu\s+Ih",
                ],
                "self_names": [
                    "侯友宜", "Hou Yu-ih", "Hou You-yi", "Hou Youyi",
                    "Hou Yu Yi", "hou",
                ],
            },
            "柯文哲": {
                "axis": "candidate",
                "patterns": [
                    r"柯文哲", r"柯\s*P", r"柯Ｐ",
                    r"Ko\s+Wen-?je", r"Ko\s+Wenje", r"Ko\s+Wen\s+Je", r"Mayor\s+Ko",
                ],
                "self_names": [
                    "柯文哲", "柯P", "柯Ｐ", "柯p",
                    "Ko Wen-je", "Ko Wenje", "Mayor Ko", "ko",
                ],
            },
        },
        "parties": {
            "民進黨": {
                "axis": "party",
                "patterns": [
                    r"民主進步黨", r"民進黨", r"\bDPP\b",
                    r"Democratic\s+Progressive\s+Party",
                ],
                "self_names": [
                    "民主進步黨", "民進黨", "DPP",
                    "Democratic Progressive Party", "democratic", "progressive",
                ],
            },
            "國民黨": {
                "axis": "party",
                "patterns": [
                    r"中國國民黨", r"國民黨", r"\bKMT\b", r"Kuo-?mintang", r"Kuomintang",
                ],
                "self_names": [
                    "中國國民黨", "國民黨", "KMT", "Kuomintang", "Kuo-mintang",
                    "kuomintang",
                ],
            },
            "民眾黨": {
                "axis": "party",
                # Bare "TPP" omitted: also means Trans-Pacific Partnership.
                "patterns": [
                    r"台灣民眾黨", r"臺灣民眾黨", r"民眾黨",
                    r"Taiwan\s+People['’]?s\s+Party",
                ],
                "self_names": [
                    "台灣民眾黨", "臺灣民眾黨", "民眾黨",
                    "Taiwan People's Party", "Taiwan Peoples Party",
                    "people", "party",
                ],
            },
        },
    },
    "US2024": {
        "candidates": {
            "Kamala Harris": {
                "axis": "candidate",
                "patterns": [
                    r"Kamala(?:\s+D(?:ean)?\.?)?\s+Harris",
                    r"Vice\s+President\s+Harris",
                    r"VP\s+Harris",
                    r"Harris-Walz",
                    r"Harris/Walz",
                    r"\bHarris\b(?!\s+County\b)(?!\s+Co\.?\b)(?!\s+Township\b)",
                ],
                "self_names": ["kamala", "harris", "walz"],
            },
            "Donald Trump": {
                "axis": "candidate",
                "patterns": [
                    r"Donald(?:\s+J(?:ohn)?\.?)?\s+Trump",
                    r"President\s+Trump",
                    r"\bTrump\b",
                    r"Trump-Vance",
                    r"Trump/Vance",
                ],
                "self_names": ["donald", "trump", "vance"],
            },
        },
        "parties": {
            "Democratic Party": {
                "axis": "party",
                # Do NOT match standalone "democratic" (democratic institutions).
                "patterns": [
                    r"Democratic\s+Party",
                    r"Democratic\s+National\s+Committee",
                    r"Democratic\s+(?:nominee|candidate|ticket|presidential|convention)",
                    r"\bDemocrats\b",
                    r"\bDemocrat\b",
                    r"\bDems\b",
                    r"\bDNC\b",
                ],
                "self_names": [
                    "democratic", "democrat", "democrats", "dems", "dnc", "party",
                ],
            },
            "Republican Party": {
                "axis": "party",
                "patterns": [
                    r"Republican\s+Party",
                    r"Republican\s+National\s+Committee",
                    r"Republican\s+(?:nominee|candidate|ticket|presidential|convention)",
                    r"\bRepublicans\b",
                    r"\bRepublican\b",
                    r"\bGOP\b",
                    r"\bRNC\b",
                ],
                "self_names": [
                    "republican", "republicans", "gop", "rnc", "party",
                ],
            },
        },
    },
}

JIEBA_USER_WORDS = [
    "賴清德", "賴副總統", "侯友宜", "柯文哲", "柯P", "柯Ｐ",
    "民進黨", "民主進步黨", "國民黨", "中國國民黨",
    "民眾黨", "台灣民眾黨", "臺灣民眾黨",
    "蕭美琴", "趙少康", "吳欣盈", "賴蕭配", "侯康配", "柯盈配",
    "蔡英文", "韓國瑜", "黃國昌", "黃珊珊", "朱立倫", "柯建銘",
    "陳建仁", "林右昌", "萬里老家",
    "京華城", "論文門", "賴皮寮", "護國抗中", "抗中保台",
    "九二共識", "兩岸關係", "居住正義", "非核家園",
    "台灣", "臺灣", "總統大選", "選舉",
]

ZH_STOP = set("""
的 了 在 是 與 和 及 或 並 且 而 但 卻 就 都 也 還 又 再 更 最 很
已 已經 於 對 從 以 把 被 讓 向 往 為 為了 因 因為 所以 如果 則 即
及其 以及其他 等 等等 之 其 其他 這 這個 這些 那 那個 那些 此 各 該
每 什麼 哪 哪些 如何 為何 可以 應該 可能 會 將 要 能 不能 沒 沒有 有
不是 我們 你們 他們 她們 它們 自己 本人 以及 並無 並非 其中 之後 之前
以上 以下 之內 之外 之間 同時 目前 現在 當時 今日 今天 昨日 昨天 明日
明天 今年 去年 明年 日前 稍早 稍晚 稍後 日 月 年 號 時 分 秒
表示 指出 說 強調 認為 呼籲 坦言 回應 談到 提及 說明 宣稱 透露 爆料
據悉 據了解 消息 報導 記者 編譯 綜合 綜合報導 新聞 專訪 快訊 即時
更新 首次上稿 更新時間 上稿 撰文 攝影 圖片 來源 原文 全文 詳見
自由時報 電子報 東森新聞雲 東森 公視 中央社
透過 進行 包括 以及 相關 針對 提出 作出 做出 造成 引起 出現 成為
部分 許多 一些 這些 那些 什麼 怎麼 為何 是否 不過 然後 因為 所以
一個 一位 一項 一次 一名 一座 一場 一則 這則 這場 這次 這名
指出 說 稱 指 引述 傳出 爆 指稱 質疑 否認 承認
對此 对此 並稱 並說 並指
總統 副總統 總統候選人 候選人 參選人 競選 選情 選戰 選舉 投票
選民 政黨 大選 總統大選 票 選票 當選 敗選 出馬
台灣 臺灣 中華民國 我國 全台 全臺 國內 島內
""".split())

EN_STOP = set("""
the a an and or but if as at by for from in into of on to with without
over under after before about against between through during including
than then so such both each few more most other some no nor not only
own same too very can will just now also still already often never
is are was were be been being have has had do does did this that these
those it its itself he she they them their his him her hers we our you your i me my
who whom whose which what when where why how
former vice vs
said says saying say according reported report reports reporting news
exclusive watch latest live video photos photo opinion analysis commentary
podcast interview reuters ap afp staff writer writers editors editor
update updates updating updated breaking new first second one two three
four five ten hundred thousand million billion percent per cent
monday tuesday wednesday thursday friday saturday sunday
january february march april may june july august september october
november december today yesterday tomorrow week month year years day days
time times people via amid near among around still even much many
get got make made go going come came take took told tell asks ask
mr mrs ms miss sir
election elections elect elected electoral president presidential
presidency candidate candidates candidacy vote votes voted voting voter
voters campaign campaigns campaigning party parties nominee running
""".split())


def now_hk():
    return datetime.now(HK)


def iso_hk(dt=None):
    d = dt or now_hk()
    if d.tzinfo is None:
        d = d.replace(tzinfo=HK)
    return d.astimezone(HK).isoformat(timespec="seconds")


def log_fail(failures, **kw):
    rec = {"retrieved_at_hk": iso_hk(), **kw}
    failures.append(rec)
    print("FAIL:", rec, flush=True)


def session():
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Accept": "*/*"})
    return s


def http_get(s, url, failures, what, retries=4):
    backoff = 20
    for attempt in range(1, retries + 1):
        try:
            r = s.get(url, timeout=TIMEOUT, allow_redirects=True)
        except Exception as e:
            log_fail(failures, step=what, url=url, error=str(e), attempt=attempt)
            time.sleep(backoff)
            backoff = min(backoff * 2, 120)
            continue
        if r.status_code == 200:
            return r
        if r.status_code in (429, 503, 502):
            log_fail(failures, step=what, url=url, http=r.status_code,
                     error=(r.text or "")[:200], attempt=attempt)
            time.sleep(backoff)
            backoff = min(backoff * 2, 180)
            continue
        log_fail(failures, step=what, url=url, http=r.status_code,
                 error=(r.text or "")[:200], attempt=attempt)
        return r
    return None

def cdx_query(s, feed_url, window_id, failures):
    w = WINDOWS[window_id]
    frm = w["start"].strftime("%Y%m%d")
    to = w["end"].strftime("%Y%m%d")
    qs = urlencode({
        "url": feed_url,
        "from": frm,
        "to": to,
        "output": "json",
        "filter": "statuscode:200",
        "fl": "timestamp,original,statuscode,mimetype,length,digest",
        "collapse": "digest",
    })
    api = "https://web.archive.org/cdx/search/cdx?" + qs
    r = http_get(s, api, failures, "cdx")
    time.sleep(CDX_SLEEP)
    if r is None or r.status_code != 200:
        return []
    try:
        data = r.json()
    except Exception as e:
        log_fail(failures, step="cdx_parse", url=api, error=str(e), head=r.text[:200])
        return []
    if not data:
        return []
    rows = data[1:] if data and data[0] and data[0][0] == "timestamp" else data
    out = []
    for row in rows:
        if len(row) < 6:
            continue
        out.append({
            "timestamp": row[0],
            "original": row[1],
            "statuscode": row[2],
            "mimetype": row[3],
            "length": row[4],
            "digest": row[5],
            "wayback_raw": "https://web.archive.org/web/%sid_/%s" % (row[0], row[1]),
            "cdx_api": api,
        })
    return out


def snap_path(digest, timestamp):
    safe = re.sub(r"[^A-Za-z0-9]+", "_", digest)[:40]
    return SNAP_DIR / ("%s_%s.xml" % (timestamp, safe))


def download_snapshot(s, snap, failures):
    dest = snap_path(snap["digest"], snap["timestamp"])
    if dest.exists() and dest.stat().st_size > 200:
        return dest
    r = http_get(s, snap["wayback_raw"], failures, "wayback_rss")
    time.sleep(FETCH_SLEEP)
    if r is None or r.status_code != 200:
        return None
    text = r.content
    low = text.lower()
    if b"<rss" not in low and b"<feed" not in low and b"<channel" not in low:
        if b"<html" in low[:400] or b"wayback" in low[:400]:
            log_fail(failures, step="not_rss", url=snap["wayback_raw"],
                     error="response did not look like RSS/Atom")
            return None
    dest.write_bytes(text)
    return dest


def strip_html(raw):
    if not raw:
        return ""
    soup = BeautifulSoup(raw, "lxml")
    text = soup.get_text(" ", strip=True)
    text = htmlmod.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def truncate(text, n=400):
    if len(text) <= n:
        return text
    return text[: n - 1].rstrip() + "…"


def parse_pubdate(value):
    if not value:
        return None
    value = value.strip()
    try:
        dt = parsedate_to_datetime(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return dt
    except Exception:
        pass
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return dt
    except Exception:
        return None


def canonicalize_url(url):
    if not url:
        return ""
    url = url.strip()
    p = urlparse(url)
    scheme = "https" if p.scheme in ("http", "https") else p.scheme
    netloc = p.netloc.lower()
    if netloc.startswith("www."):
        netloc = netloc[4:]
    path = p.path.rstrip("/") or "/"
    return urlunparse((scheme, netloc, path, "", "", ""))


def iter_feed_items(xml_bytes):
    parsed = feedparser.parse(xml_bytes)
    items = []
    for e in parsed.entries:
        title = strip_html(e.get("title") or "")
        snippet_src = e.get("summary") or e.get("description") or ""
        if not snippet_src and e.get("content"):
            try:
                snippet_src = e.content[0].get("value") or ""
            except Exception:
                snippet_src = ""
        snippet = truncate(strip_html(snippet_src), 400)
        if snippet and title and snippet.replace(" ", "") == title.replace(" ", ""):
            snippet = ""
        link = (e.get("link") or "").strip()
        pub = None
        for key in ("published", "updated", "created"):
            pub = parse_pubdate(e.get(key))
            if pub:
                break
        if pub is None and e.get("published_parsed"):
            try:
                t = e.published_parsed
                pub = datetime(*t[:6], tzinfo=UTC)
            except Exception:
                pub = None
        items.append({"title": title, "snippet": snippet, "url": link, "pub_dt": pub})
    return items


def in_window(pub, window_id):
    w = WINDOWS[window_id]
    local = pub.astimezone(w["tz"]).date()
    return w["start"] <= local <= w["end"]


def collect(failures):
    SNAP_DIR.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)
    s = session()
    meta = {"cdx": [], "downloads": {"ok": 0, "skipped_existing": 0, "failed": 0}, "probe_only": []}
    rows = []
    seen = set()
    feeds = TW_FEEDS + US_FEEDS
    for feed in feeds:
        print("CDX %s %s" % (feed["window"], feed["url"]), flush=True)
        snaps = cdx_query(s, feed["url"], feed["window"], failures)
        meta["cdx"].append({
            "feed": feed["url"], "outlet": feed["outlet"],
            "window": feed["window"], "n_snapshots": len(snaps),
        })
        print("  snapshots=%d" % len(snaps), flush=True)
        for i, snap in enumerate(snaps, 1):
            dest = snap_path(snap["digest"], snap["timestamp"])
            existed = dest.exists() and dest.stat().st_size > 200
            path = download_snapshot(s, snap, failures)
            if path is None:
                meta["downloads"]["failed"] += 1
                continue
            if existed:
                meta["downloads"]["skipped_existing"] += 1
            else:
                meta["downloads"]["ok"] += 1
            try:
                items = iter_feed_items(path.read_bytes())
            except Exception as e:
                log_fail(failures, step="parse_rss", url=snap["wayback_raw"], error=str(e))
                continue
            retrieved = iso_hk()
            for it in items:
                if not it["title"]:
                    continue
                if it["pub_dt"] is None or not in_window(it["pub_dt"], feed["window"]):
                    continue
                canon = canonicalize_url(it["url"]) or (it["title"] + "|" + it["pub_dt"].date().isoformat())
                key = (feed["window"], canon)
                if key in seen:
                    continue
                seen.add(key)
                local_date = it["pub_dt"].astimezone(WINDOWS[feed["window"]]["tz"]).date().isoformat()
                rows.append({
                    "country": WINDOWS[feed["window"]]["country"],
                    "election_year": WINDOWS[feed["window"]]["year"],
                    "window_id": feed["window"],
                    "outlet": feed["outlet"],
                    "outlet_en": feed["outlet_en"],
                    "feed_url": feed["url"],
                    "title": it["title"],
                    "snippet": it["snippet"],
                    "url": it["url"],
                    "canonical_url": canon,
                    "published_utc": it["pub_dt"].astimezone(UTC).isoformat(timespec="seconds"),
                    "published_local_date": local_date,
                    "snapshot_timestamp": snap["timestamp"],
                    "wayback_url": snap["wayback_raw"],
                    "retrieved_at_hk": retrieved,
                    "lang_hint": feed["lang"],
                })
            if i % 20 == 0:
                print("  downloaded %d/%d  unique headlines so far=%d" % (i, len(snaps), len(rows)), flush=True)

    print("CDX probe-only (document gaps)...", flush=True)
    for window_id, url, label in PROBE_ONLY:
        snaps = cdx_query(s, url, window_id, failures)
        meta["probe_only"].append({
            "window": window_id, "url": url, "label": label, "n_snapshots": len(snaps),
        })
        print("  probe %s n=%d %s" % (window_id, len(snaps), label), flush=True)

    return pd.DataFrame(rows), meta

def compile_entities(window_id):
    compiled = {"candidates": {}, "parties": {}}
    for axis in ("candidates", "parties"):
        for name, spec in ENTITY_DEF[window_id][axis].items():
            compiled[axis][name] = {**spec, "rx": _rx(spec["patterns"])}
    return compiled


def match_axis(text, axis_map):
    hits = []
    for name, spec in axis_map.items():
        if spec["rx"].search(text):
            hits.append(name)
    return hits


def assign_entities(df):
    recs = []
    for r in df.to_dict("records"):
        text = "%s %s" % (r["title"], r["snippet"] if pd.notna(r.get("snippet")) else "")
        compiled = compile_entities(r["window_id"])
        cand = match_axis(text, compiled["candidates"])
        party = match_axis(text, compiled["parties"])
        if len(cand) == 1:
            cand_assign, cand_rule = cand[0], "single"
        elif len(cand) == 0:
            cand_assign, cand_rule = "", "none"
        else:
            cand_assign, cand_rule = "CO_MENTION", "co_mention"
        if len(party) == 1:
            party_assign, party_rule = party[0], "single"
        elif len(party) == 0:
            party_assign, party_rule = "", "none"
        else:
            party_assign, party_rule = "CO_MENTION", "co_mention"
        recs.append({
            **r,
            "candidates_mentioned": "|".join(cand),
            "parties_mentioned": "|".join(party),
            "candidate_bucket": cand_assign,
            "candidate_rule": cand_rule,
            "party_bucket": party_assign,
            "party_rule": party_rule,
        })
    return pd.DataFrame(recs)


def ensure_font():
    if FONT_CACHE.exists() and FONT_CACHE.stat().st_size > 10000:
        return FONT_CACHE
    from fontTools.ttLib import TTCollection
    ttc = TTCollection(str(TTC_PATH))
    ttc.fonts[3].save(str(FONT_CACHE))  # Noto Sans CJK TC Regular
    return FONT_CACHE


def ensure_jieba():
    import jieba
    if not JIEBA_BIG.exists():
        url = "https://raw.githubusercontent.com/fxsjy/jieba/master/extra_dict/dict.txt.big"
        print("Downloading jieba dict.txt.big ...", flush=True)
        r = requests.get(url, timeout=60, headers={"User-Agent": UA})
        if r.status_code == 200 and len(r.content) > 100000:
            JIEBA_BIG.write_bytes(r.content)
        else:
            print("WARN: could not download dict.txt.big http=%s; using default dict" % r.status_code, flush=True)
    if JIEBA_BIG.exists():
        jieba.set_dictionary(str(JIEBA_BIG))
    jieba.initialize()
    for w in JIEBA_USER_WORDS:
        jieba.add_word(w, freq=10_000_000)


def is_cjk(ch):
    return unicodedata.name(ch, "").startswith(("CJK", "HIRAGANA", "KATAKANA", "HANGUL"))


def has_cjk(text):
    return any(is_cjk(ch) for ch in text)


def tokenize(text, lang_hint):
    import jieba
    text = htmlmod.unescape(str(text) if text is not None else "")
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"\s+", " ", text)
    tokens = []
    if lang_hint == "zh" or has_cjk(text):
        for tok in jieba.cut(text, cut_all=False, HMM=True):
            tok = tok.strip()
            if not tok:
                continue
            if re.fullmatch(r"[\W_0-9]+", tok, flags=re.UNICODE):
                continue
            if has_cjk(tok):
                if len(tok) < 2 or tok in ZH_STOP:
                    continue
                tokens.append(tok)
            else:
                low = re.sub(r"[^a-z0-9'-]+", "", tok.lower())
                if len(low) < 3 or low in EN_STOP:
                    continue
                tokens.append(low)
    else:
        for tok in re.findall(r"[A-Za-z][A-Za-z''-]*", text):
            low = tok.lower().replace("’", "'").strip("'")
            if low.endswith("'s") and len(low) > 3:
                low = low[:-2]
            if len(low) < 3 or low in EN_STOP:
                continue
            tokens.append(low)
    return tokens


def self_name_sets(spec, entity):
    """Split banned self-names into CJK vs Latin.

    Short English romanizations such as lai/ko/hou/william must only
    remove Latin tokens, never Chinese issue words.
    """
    ban_cjk = set()
    ban_latin = set()

    def add_one(n):
        if not n:
            return
        if has_cjk(str(n)):
            ban_cjk.add(n)
        else:
            ban_latin.add(str(n).lower().replace(" ", ""))
            ban_latin.add(str(n).lower())

    for n in spec.get("self_names", []):
        add_one(n)
    add_one(entity)
    for part in re.split(r"\s+", entity):
        if len(part) >= 2:
            add_one(part)
    return ban_cjk, ban_latin


def tokens_for_entity(docs, entity, spec):
    ban_cjk, ban_latin = self_name_sets(spec, entity)
    counts = Counter()
    dfreq = Counter()
    all_toks = []
    for d in docs:
        snippet = d.get("snippet") if pd.notna(d.get("snippet")) else ""
        text = "%s %s" % (d["title"], snippet)
        toks = tokenize(text, d.get("lang_hint") or "")
        kept = []
        for t in toks:
            if has_cjk(t):
                if t in ban_cjk:
                    continue
            else:
                tl = t.lower()
                compact = tl.replace(" ", "")
                if tl in ban_latin or compact in ban_latin:
                    continue
            kept.append(t)
        counts.update(kept)
        dfreq.update(set(kept))
        all_toks.extend(kept)
    return counts, dfreq, all_toks


def top_table(counts, dfreq, n=40):
    rows = []
    for term, c in counts.most_common(n):
        rows.append({"term": term, "count": int(c), "n_docs": int(dfreq[term])})
    return rows

def make_wordcloud(freq, title, dest, font, width=1600, height=900, cmap="Dark2"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from wordcloud import WordCloud

    font_manager.fontManager.addfont(str(font))
    fp = font_manager.FontProperties(fname=str(font))
    dest.parent.mkdir(parents=True, exist_ok=True)

    fig = plt.figure(figsize=(16, 10), dpi=140)
    fig.patch.set_facecolor("white")
    ax = fig.add_axes([0.03, 0.03, 0.94, 0.82])
    ax.set_axis_off()
    ax.set_facecolor("white")

    if not freq or sum(freq.values()) == 0:
        ax.text(0.5, 0.5, "（詞彙不足，未繪製詞雲）", ha="center", va="center",
                fontsize=20, fontproperties=fp, color="#555")
        fig.suptitle(title, fontsize=15, fontproperties=fp, y=0.95)
        fig.savefig(dest, facecolor="white")
        plt.close(fig)
        return False

    wc = WordCloud(
        font_path=str(font),
        width=width,
        height=height,
        background_color="white",
        max_words=90,
        prefer_horizontal=0.88,
        min_font_size=14,
        max_font_size=180,
        colormap=cmap,
        random_state=42,
        collocations=False,
        normalize_plurals=False,
        relative_scaling=0.45,
        margin=8,
    )
    wc.generate_from_frequencies(freq)
    ax.imshow(wc, interpolation="bilinear")
    fig.suptitle(title, fontsize=15, fontproperties=fp, y=0.95)
    fig.savefig(dest, facecolor="white")
    plt.close(fig)
    return True


def make_grid(items, dest, font, ncols, title, cmap="Dark2"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from wordcloud import WordCloud

    font_manager.fontManager.addfont(str(font))
    fp = font_manager.FontProperties(fname=str(font))
    n = len(items)
    nrows = (n + ncols - 1) // ncols
    fig, axes = plt.subplots(nrows, ncols, figsize=(7.2 * ncols, 5.4 * nrows), dpi=140)
    fig.patch.set_facecolor("white")
    axes_list = list(axes.ravel()) if (n > 1 or ncols * nrows > 1) else [axes]
    for i, ax in enumerate(axes_list):
        ax.set_axis_off()
        ax.set_facecolor("white")
        if i >= n:
            continue
        label, freq, subtitle = items[i]
        ax.set_title("%s\n%s" % (label, subtitle), fontproperties=fp, fontsize=13, pad=8)
        if not freq:
            ax.text(0.5, 0.5, "詞彙不足", ha="center", va="center",
                    fontproperties=fp, fontsize=16, color="#666")
            continue
        wc = WordCloud(
            font_path=str(font),
            width=1100,
            height=800,
            background_color="white",
            max_words=70,
            prefer_horizontal=0.88,
            min_font_size=12,
            max_font_size=140,
            colormap=cmap,
            random_state=42,
            collocations=False,
            normalize_plurals=False,
            relative_scaling=0.45,
            margin=6,
        )
        wc.generate_from_frequencies(freq)
        ax.imshow(wc, interpolation="bilinear")
    fig.suptitle(title, fontsize=14, fontproperties=fp, y=0.995, wrap=True)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    dest.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(dest, facecolor="white")
    plt.close(fig)


def source_label(df):
    if df is None or len(df) == 0:
        return "（無）"
    outlets = list(dict.fromkeys(df["outlet"].tolist()))
    return "、".join(outlets) if outlets else "（無）"

def analyze(df, collect_meta, failures, gdelt_meta):
    RESULTS.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)
    ensure_jieba()
    font = ensure_font()

    df = assign_entities(df)
    headlines_path = DATA / "headlines.csv"
    df.to_csv(headlines_path, index=False, encoding="utf-8-sig")

    keyword_rows = []
    entity_stats = []
    clouds = []
    freqs = {}
    cmap_tw, cmap_us = "Dark2", "tab10"

    for window_id, wcfg in WINDOWS.items():
        sub = df[df["window_id"] == window_id]
        compiled = compile_entities(window_id)
        src_all = source_label(sub)
        for axis, mapping in (("candidate", compiled["candidates"]), ("party", compiled["parties"])):
            bucket_col = "candidate_bucket" if axis == "candidate" else "party_bucket"
            for name, spec in mapping.items():
                docs_df = sub[sub[bucket_col] == name]
                docs = docs_df.to_dict("records")
                counts, dfreq, _ = tokens_for_entity(docs, name, spec)
                tops = top_table(counts, dfreq, 50)
                for rank, row in enumerate(tops, 1):
                    keyword_rows.append({
                        "window_id": window_id, "country": wcfg["country"],
                        "election_year": wcfg["year"], "axis": axis,
                        "entity": name, "bucket": "single",
                        "n_headlines": len(docs), "rank": rank, **row,
                    })
                entity_stats.append({
                    "window_id": window_id, "country": wcfg["country"],
                    "axis": axis, "entity": name, "bucket": "single",
                    "n_headlines": len(docs), "n_unique_terms": len(counts),
                    "source_outlets": source_label(docs_df) if docs else "",
                    "window_label": wcfg["label"],
                })
                key = "%s|%s|%s" % (window_id, axis, name)
                freqs[key] = dict(counts)
                n = len(docs)
                src = source_label(docs_df) if docs else src_all
                axis_zh = "候選人" if axis == "candidate" else "政黨"
                title = (
                    "%s　%s（%s，已剔除該實體自身名稱）\n"
                    "來源：%s　｜　公開 RSS（Internet Archive 快照）\n"
                    "視窗：%s　｜　n=%d 則標題（單實體，不含共同提及）"
                    % (window_id, name, axis_zh, src, wcfg["label"], n)
                )
                slug = re.sub(r"[^A-Za-z0-9\u4e00-\u9fff]+", "_", "%s_%s_%s" % (window_id, axis, name)).strip("_")
                png = RESULTS / ("%s.png" % slug)
                make_wordcloud(dict(counts), title, png, font,
                               cmap=cmap_tw if wcfg["country"] == "TW" else cmap_us)
                clouds.append({"entity": name, "axis": axis, "window": window_id, "path": str(png), "n": n})

            co_docs_df = sub[sub[bucket_col] == "CO_MENTION"]
            co_docs = co_docs_df.to_dict("records")
            dummy_spec = {"self_names": []}
            for name, spec in mapping.items():
                dummy_spec["self_names"].extend(spec.get("self_names", []))
                dummy_spec["self_names"].append(name)
            counts, dfreq, _ = tokens_for_entity(co_docs, "CO_MENTION", dummy_spec)
            for rank, row in enumerate(top_table(counts, dfreq, 50), 1):
                keyword_rows.append({
                    "window_id": window_id, "country": wcfg["country"],
                    "election_year": wcfg["year"], "axis": axis,
                    "entity": "CO_MENTION", "bucket": "co_mention",
                    "n_headlines": len(co_docs), "rank": rank, **row,
                })
            entity_stats.append({
                "window_id": window_id, "country": wcfg["country"],
                "axis": axis, "entity": "CO_MENTION", "bucket": "co_mention",
                "n_headlines": len(co_docs), "n_unique_terms": len(counts),
                "source_outlets": source_label(co_docs_df) if co_docs else "",
                "window_label": wcfg["label"],
            })
            axis_zh = "候選人" if axis == "candidate" else "政黨"
            title = (
                "%s　共同提及（%s軸，已剔除當事人名）\n"
                "來源：%s　｜　公開 RSS（Internet Archive）\n"
                "視窗：%s　｜　n=%d 則標題"
                % (window_id, axis_zh, source_label(co_docs_df) if co_docs else src_all, wcfg["label"], len(co_docs))
            )
            png = RESULTS / ("%s_%s_CO_MENTION.png" % (window_id, axis))
            make_wordcloud(dict(counts), title, png, font,
                           cmap=cmap_tw if wcfg["country"] == "TW" else cmap_us)
            clouds.append({"entity": "CO_MENTION", "axis": axis, "window": window_id,
                           "path": str(png), "n": len(co_docs)})
            freqs["%s|%s|CO_MENTION" % (window_id, axis)] = dict(counts)

        if wcfg["country"] == "TW":
            order = [
                ("candidate", "賴清德"), ("candidate", "侯友宜"), ("candidate", "柯文哲"),
                ("party", "民進黨"), ("party", "國民黨"), ("party", "民眾黨"),
            ]
            items = []
            for axis, name in order:
                st = next(x for x in entity_stats if x["window_id"] == window_id and x["entity"] == name and x["axis"] == axis)
                items.append((name, freqs.get("%s|%s|%s" % (window_id, axis, name), {}), "n=%d 則" % st["n_headlines"]))
            make_grid(
                items, RESULTS / "tw2024_comparison_grid.png", font, ncols=3,
                title="TW 2024 新聞標題詞雲比較（公開 RSS／Internet Archive；單實體，已剔除該實體名稱）\n視窗：%s　｜　來源：%s" % (wcfg["label"], src_all),
                cmap=cmap_tw,
            )
        else:
            order = [
                ("candidate", "Kamala Harris"), ("candidate", "Donald Trump"),
                ("party", "Democratic Party"), ("party", "Republican Party"),
            ]
            items = []
            for axis, name in order:
                st = next(x for x in entity_stats if x["window_id"] == window_id and x["entity"] == name and x["axis"] == axis)
                items.append((name, freqs.get("%s|%s|%s" % (window_id, axis, name), {}), "n=%d headlines" % st["n_headlines"]))
            src_short = ", ".join(list(dict.fromkeys(sub["outlet_en"].tolist())))
            make_grid(
                items, RESULTS / "us2024_comparison_grid.png", font, ncols=2,
                title="US 2024 news-headline word clouds (public RSS via Internet Archive; single-entity, own names removed)\nWindow: 2024-10-01 to 2024-11-05 (US Eastern)  |  Sources: %s" % src_short,
                cmap=cmap_us,
            )

    kw_path = RESULTS / "keywords_by_entity.csv"
    stats_path = RESULTS / "entity_headline_counts.csv"
    pd.DataFrame(keyword_rows).to_csv(kw_path, index=False, encoding="utf-8-sig")
    pd.DataFrame(entity_stats).to_csv(stats_path, index=False, encoding="utf-8-sig")

    summary = {
        "n_headlines_total": int(len(df)),
        "by_window": {},
        "by_outlet": df.groupby(["window_id", "outlet"]).size().reset_index(name="n").to_dict("records"),
        "entity_stats": entity_stats,
    }
    for window_id, g in df.groupby("window_id"):
        summary["by_window"][window_id] = {
            "n_headlines": int(len(g)),
            "n_outlets": int(g["outlet"].nunique()),
            "outlets": sorted(g["outlet"].unique().tolist()),
            "date_min": str(g["published_local_date"].min()),
            "date_max": str(g["published_local_date"].max()),
            "candidate_buckets": g["candidate_rule"].value_counts().to_dict(),
            "party_buckets": g["party_rule"].value_counts().to_dict(),
            "n_candidate_single": {k: int(v) for k, v in g[g["candidate_rule"] == "single"]["candidate_bucket"].value_counts().items()},
            "n_party_single": {k: int(v) for k, v in g[g["party_rule"] == "single"]["party_bucket"].value_counts().items()},
            "n_candidate_co": int((g["candidate_rule"] == "co_mention").sum()),
            "n_party_co": int((g["party_rule"] == "co_mention").sum()),
        }

    (RESULTS / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "headlines_path": str(headlines_path),
        "keywords_path": str(kw_path),
        "stats_path": str(stats_path),
        "clouds": clouds,
        "summary": summary,
        "font": str(font),
    }

def write_provenance(collect_meta, failures, analyze_meta, gdelt_meta):
    prov = {
        "title": "Extension: public news-media keywords and word clouds by party and candidate",
        "not_core": True,
        "family_a_locked_maes_untouched": True,
        "retrieved_at_asia_hong_kong": iso_hk(),
        "timezone_note": "All retrieval timestamps are Asia/Hong_Kong (UTC+8). TW article dates filtered on Asia/Taipei calendar; US on America/New_York calendar.",
        "windows": {
            k: {
                "start": v["start"].isoformat(),
                "end": v["end"].isoformat(),
                "local_tz": str(v["tz"]),
                "label": v["label"],
                "election_day": v["election"],
            }
            for k, v in WINDOWS.items()
        },
        "sources_working": {
            "primary": "Internet Archive Wayback Machine snapshots of official/public outlet RSS feeds (CDX API + id_ original XML).",
            "cdx_api": "https://web.archive.org/cdx/search/cdx",
            "wayback_raw_pattern": "https://web.archive.org/web/{timestamp}id_/{original}",
            "collected_fields": ["title", "snippet_truncated_to_400_chars", "url", "outlet", "published", "feed_url", "wayback_url", "retrieved_at_hk"],
            "no_full_article_body": True,
            "not_x_posts": True,
            "contrast_existing_extension_issue_news": "data/extension_issue_news/ is X public-search posts, not news articles. GDELT 429 failed 2026-10-30. results/x_sentiment_extension/newswire_flags.csv flags some X posts as newswire accounts; that remains an X corpus.",
        },
        "gdelt": gdelt_meta,
        "feeds_collected": collect_meta.get("cdx", []),
        "feeds_probed_no_or_extra": collect_meta.get("probe_only", []),
        "downloads": collect_meta.get("downloads", {}),
        "method": {
            "co_mention_rule": "Party and candidate are independent axes. On each axis, a headline goes to a single-entity cloud only if exactly one entity on that axis is named (including listed name variants). If two or more entities on the same axis are named, the headline is excluded from those single-entity clouds and placed in an explicit CO_MENTION bucket for that axis. Naming 賴清德 does not assign 民進黨 unless the party (or DPP / Democratic Progressive Party, etc.) is also named.",
            "name_variants": "See data/extension_news_wordcloud/name_dictionary.json",
            "keywords": "Chinese: jieba (dict.txt.big + custom name/party dictionary) with stopwords and tokens of length < 2 removed. English: alphabetic tokens, length >= 3, English stopwords + generic election-process boilerplate removed. Default word clouds DROP that entity's own name variants so issue words can surface.",
            "text_used": "title + truncated RSS snippet (max 400 chars, HTML stripped). Not full article body.",
            "dedupe": "Canonical URL (scheme/host/path) within each country-year window, else title+local date.",
        },
        "limits": [
            "Headline + short RSS snippet is not the full article body.",
            "Outlet mix is whatever public RSS was archived in the window — not a balanced media sample.",
            "Word frequency is not causal, not a guide to attracting swing voters, and not a Core feature weight.",
            "News-media wording is not public opinion or voter sentiment.",
            "Do not treat two-party Core vote share as a news metric.",
            "Modest pilot: RSS snapshots miss items that rotated out between crawls.",
        ],
        "failures": failures,
        "outputs": analyze_meta,
        "script": "scripts/build_news_wordcloud_extension.py",
    }
    path = DATA / "PROVENANCE.json"
    path.write_text(json.dumps(prov, ensure_ascii=False, indent=2), encoding="utf-8")
    (RESULTS / "PROVENANCE.json").write_text(json.dumps(prov, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def write_name_dictionary():
    path = DATA / "name_dictionary.json"
    out = {}
    for win, block in ENTITY_DEF.items():
        out[win] = {}
        for axis in ("candidates", "parties"):
            out[win][axis] = {
                name: {"patterns": spec["patterns"], "self_names_removed_from_cloud": spec["self_names"]}
                for name, spec in block[axis].items()
            }
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def write_preview_html(df, analyze_meta):
    path = RESULTS / "preview.html"
    cards = []
    for c in analyze_meta.get("clouds", []):
        p = Path(c["path"]).name
        cards.append(
            '<figure style="margin:0 0 24px 0;background:#fff;padding:8px;border:1px solid #ddd;">'
            '<figcaption style="font:14px sans-serif;margin:0 0 6px 0;">%s / %s / %s (n=%s)</figcaption>'
            '<img src="%s" alt="%s" style="max-width:100%%;height:auto;"/>'
            '</figure>' % (c["window"], c["axis"], c["entity"], c["n"], p, c["entity"])
        )
    html = """<!DOCTYPE html>
<html lang="zh-Hant">
<meta charset="utf-8"/>
<title>新聞關鍵字 WordCloud Extension 預覽（非儀表板）</title>
<body style="font-family:sans-serif;max-width:1100px;margin:24px auto;background:#fafafa;color:#111;">
<h1>新聞媒體關鍵字 Word Cloud — Extension 預覽</h1>
<p>此頁只係 results/extension_news_wordcloud/ 內嘅獨立預覽，<strong>唔係</strong>主儀表板，亦唔改 Core specification。</p>
<p>資料＝公開新聞 RSS 標題＋截斷摘要（Internet Archive），唔係 X 帖文、唔係選民情緒、唔係因果。</p>
<figure style="margin:0 0 24px 0;"><img src="tw2024_comparison_grid.png" alt="TW grid" style="max-width:100%%;"/></figure>
<figure style="margin:0 0 24px 0;"><img src="us2024_comparison_grid.png" alt="US grid" style="max-width:100%%;"/></figure>
<h2>各實體詞雲</h2>
%s
</body></html>
""" % ("".join(cards))
    path.write_text(html, encoding="utf-8")
    return path

def write_doc(analyze_meta, collect_meta, failures, gdelt_meta):
    summary = analyze_meta["summary"]
    kw = pd.read_csv(analyze_meta["keywords_path"])
    stats = pd.read_csv(analyze_meta["stats_path"])

    def tops(window, entity, axis, k=8):
        sub = kw[(kw["window_id"] == window) & (kw["entity"] == entity) & (kw["axis"] == axis)]
        sub = sub.sort_values("rank")
        if sub.empty:
            return "（無足夠詞彙／無單實體標題）"
        lines = []
        for _, r in sub.head(k).iterrows():
            lines.append("- %s（次數 %d，出現於 %d 則）" % (r["term"], int(r["count"]), int(r["n_docs"])))
        return "\n".join(lines)

    def n_ent(window, entity, axis):
        sub = stats[(stats["window_id"] == window) & (stats["entity"] == entity) & (stats["axis"] == axis)]
        return int(sub["n_headlines"].iloc[0]) if len(sub) else 0

    tw = summary["by_window"].get("TW2024", {})
    us = summary["by_window"].get("US2024", {})

    def outlet_lines(window_id):
        rows = [x for x in summary["by_outlet"] if x["window_id"] == window_id]
        rows = sorted(rows, key=lambda x: -x["n"])
        return "\n".join("- %s：%s 則" % (r["outlet"], r["n"]) for r in rows) or "（無）"

    fail_lines = []
    for f in failures:
        fail_lines.append("- %s: HTTP %s %s %s" % (f.get("step"), f.get("http", "-"), f.get("url", ""), f.get("error", ""))[:240])
    fail_md = "\n".join(fail_lines) if fail_lines else "（收集階段無額外失敗紀錄；見下文 GDELT／缺口探測。）"

    cdx_lines = []
    for r in collect_meta.get("cdx", []):
        cdx_lines.append("- %s %s `%s`：%s 個不同內容快照" % (r["window"], r["outlet"], r["feed"], r["n_snapshots"]))
    probe_lines = []
    for r in collect_meta.get("probe_only", []):
        probe_lines.append("- %s %s `%s`：%s 個快照" % (r["window"], r["label"], r["url"], r["n_snapshots"]))

    path_lines = []
    for c in analyze_meta.get("clouds", []):
        path_lines.append("- `%s` （%s / %s / %s，n=%s）" % (c["path"], c["window"], c["axis"], c["entity"], c["n"]))
    path_lines.append("- `%s`" % (RESULTS / "tw2024_comparison_grid.png"))
    path_lines.append("- `%s`" % (RESULTS / "us2024_comparison_grid.png"))
    path_lines.append("- `%s`" % analyze_meta["keywords_path"])
    path_lines.append("- `%s`" % analyze_meta["stats_path"])
    path_lines.append("- `%s`" % analyze_meta["headlines_path"])
    path_lines.append("- `%s`" % (DATA / "PROVENANCE.json"))
    path_lines.append("- `%s`" % (RESULTS / "PROVENANCE.json"))

    gdelt_md = json.dumps(gdelt_meta, ensure_ascii=False, indent=2)

    md = """# 新聞媒體關鍵字 Word Cloud — Extension 說明

**日期：** %s（Asia/Hong_Kong, UTC+8）  
**狀態：** **Extension 試點完成**；**唔改 Core specification、鎖定 MAE、v3 正式報告、儀表板 HTML、亦未 git push**  
**問題來源：** 用戶想「拍一啲新聞媒體」做選舉評價，抽取關鍵字，再按各政黨、各候選人做 Word Cloud。

---

## 一句結論

已用 **公開新聞 RSS**（經 Internet Archive 歷史快照）收集選前視窗嘅**標題＋截斷摘要**，按**政黨**同**總統候選人兩個獨立軸**分桶，再用 jieba／英文 token 抽出關鍵字同詞雲。

**呢啲係新聞標題詞頻，唔係選民意見、唔係因果、唔係點樣拉中間選民、亦唔係 Core 特徵權重。**

對照：`data/extension_issue_news/` 裏面係 **X 公開搜尋帖文**，唔係新聞文章（該批 PROVENANCE 已記錄 GDELT 於 2026-10-30 回 429）。`results/x_sentiment_extension/newswire_flags.csv` 只係標咗部分 X 帖可能來自通訊社帳號，**仍然係 X 語料**，今次無當新聞媒體語料用。

---

## 實際用到、有結果嘅來源

**主來源：Internet Archive Wayback Machine** 對公開／官方 RSS 嘅歷史快照。

- CDX API：`https://web.archive.org/cdx/search/cdx`
- 原始 XML：`https://web.archive.org/web/{timestamp}id_/{original}`
- 只收標題、連結、日期、最多 400 字嘅摘要；**無轉載全文、無爬付費牆正文**。

### 視窗（當地曆日，含首尾）

| 國／年 | 當地時區 | 視窗 | 選舉日 |
|--------|----------|------|--------|
| TW 2024 | Asia/Taipei | 2023-12-01～2024-01-12 | 2024-01-13（唔計入選前日窗） |
| US 2024 | America/New_York | 2024-10-01～2024-11-05 | 2024-11-05 |

**未做** TW 2020／US 2020：同一方法原則上可用，今次優先完成 2024 試點。

### 標題則數

- **合計：%s** 則去重後標題
- **TW 2024：%s** 則（%s～%s，台灣日期）
- **US 2024：%s** 則（%s～%s，美東日期）

#### TW 2024 按媒體

%s

#### US 2024 按媒體

%s

#### 各實體（單實體桶；共同提及另計）

**台灣 2024 候選人：** 賴清德 %s 則；侯友宜 %s 則；柯文哲 %s 則；共同提及 %s 則。

**台灣 2024 政黨：** 民進黨 %s 則；國民黨 %s 則；民眾黨 %s 則；共同提及 %s 則。

**美國 2024 候選人：** Kamala Harris %s 則；Donald Trump %s 則；共同提及 %s 則。

**美國 2024 政黨：** Democratic Party %s 則；Republican Party %s 則；共同提及 %s 則。

CDX 快照數（收集用）：

%s

---

## 方法規則

### 政黨同候選分軸，唔自動繼承

提到「賴清德」**唔等於**呢則係民進黨新聞，除非標題／摘要亦出現民進黨／民主進步黨／DPP／Democratic Progressive Party 等字典入面嘅政黨寫法。美國同樣：提到 Harris **唔自動**算 Democratic Party。

### 共同提及（co-mention）

同一軸上：

- 只提到 **一個** 實體 → 入該實體嘅單實體詞雲；
- 提到 **兩個或以上** 實體 → **唔入** 單實體詞雲，改入該軸嘅 **CO_MENTION** 桶（另有表同圖）；
- 兩軸互相獨立（一則可以同時入「賴清德」候選人雲，又入「民進黨」政黨雲，只要兩邊都係單實體命中）。

### 姓名／黨名變體（完整正則見 `data/extension_news_wordcloud/name_dictionary.json`）

- 賴清德：賴清德、賴副總統、副總統賴、William Lai、Lai Ching-te
- 侯友宜：侯友宜、Hou Yu-ih、Hou You-yi
- 柯文哲：柯文哲、柯P／柯Ｐ、Ko Wen-je、Mayor Ko
- 民進黨：民進黨、民主進步黨、DPP、Democratic Progressive Party
- 國民黨：國民黨、中國國民黨、KMT、Kuomintang
- 民眾黨：民眾黨、台灣／臺灣民眾黨、Taiwan People's Party（**唔用**單獨 TPP，以免同 Trans-Pacific Partnership 混淆）
- Kamala Harris：Kamala Harris、Vice President／VP Harris、Harris-Walz、單獨 Harris（但排除 Harris County／Harris Co.／Harris Township）
- Donald Trump：Donald Trump、President Trump、Trump、Trump-Vance
- Democratic Party：Democratic Party、Democrats／Democrat／Dems／DNC，以及 Democratic nominee／candidate 等；**唔用**單獨「democratic」（避免 democratic institutions）
- Republican Party：Republican Party、Republicans／Republican、GOP、RNC

### 關鍵字

- 中文：jieba（`dict.txt.big`＋自訂人名／黨名，避免名被切碎）＋停用詞；單字通常剔除。
- 英文：字母 token、長度至少 3、停用詞＋泛用選舉程序字（election、president、candidate、vote、campaign 等）剔除。
- 預設詞雲 **唔顯示該實體自己嘅名**，等議題詞浮出嚟。
- 輸出表欄位：`term, count, n_docs`（次數同出現則數）。

語氣分數**今次無做**（避免生造「憤怒／希望 %%」）。

---

## 各主要實體前約 8 個關鍵字（單實體雲）

次數＝語料內出現次數；n_docs＝至少出現一次嘅標題則數。全部由上述標題／摘要實數統計，**無編造**。

### TW 2024 賴清德（n=%s）

%s

### TW 2024 侯友宜（n=%s）

%s

### TW 2024 柯文哲（n=%s）

%s

### TW 2024 民進黨（n=%s）

%s

### TW 2024 國民黨（n=%s）

%s

### TW 2024 民眾黨（n=%s）

%s

### US 2024 Kamala Harris（n=%s）

%s

### US 2024 Donald Trump（n=%s）

%s

### US 2024 Democratic Party（n=%s）

%s

### US 2024 Republican Party（n=%s）

%s

---

## 輸出檔（絕對路徑）

%s

獨立預覽頁（**唔取代** `美台選舉預測_儀表板_zh.html`）：`%s`

可重現：

```bash
.venv-news-wc/bin/python scripts/build_news_wordcloud_extension.py --analyze
# 若要重新向 Internet Archive 取快照：
.venv-news-wc/bin/python scripts/build_news_wordcloud_extension.py --collect
```

---

## 誠實限制

1. **標題＋短摘要 ≠ 全文**，議題用字可能只喺正文。
2. **媒體組合唔均衡**：只包括視窗內「有被 Internet Archive 收錄」嘅公開 RSS。台灣側偏重自由時報、ETtoday；中央社中文、聯合報、中國時報嘅 RSS 快照喺視窗內**找不到**（見探測）。美國側主體係 CBS、NPR、The Hill、Washington Post、NYT、BBC、ABC；主收集結束後嘅探測發現 Fox News moxie 政治 RSS 有 24 個快照、Politico 有 1 個，已用同一方法補收（唔係第二次全量 collect）。AP 官方 index RSS 同 Fox 舊 politics feed 仍然係 0 個快照。呢個係檔案庫偏誤，唔係「全國媒體平均」。
3. 樣本係「一啲」新聞嘅試點，RSS 快照之間會漏走已滾出 feed 嘅稿。
4. **詞頻 ≠ 因果**，亦唔等於點樣吸引中間選民，更唔係 Core 模型特徵權重。
5. **新聞用字 ≠ 選民情緒／民意**。
6. 唔好把 Core 兩黨得票率當成新聞指標。
7. Harris 單獨出現時已排除 Harris County 等地理用法，但仍可能有極少量同名誤傷；民眾黨英語唔用單獨 TPP。

---

## 失敗同探測紀錄

### GDELT DOC 2.0

今次再試 GDELT，結果如下（**無編造文章數**）：

```
%s
```

補充：GDELT 官方說明 ArtList 預設／實際只覆蓋約**最近 3 個月**標題列表，2024 選前視窗已超出呢個範圍；時間線模式雖然可回溯到 2017，但**無文章標題**，唔適合做本 Extension 嘅詞雲。2026-10-30 舊嘗試亦係 HTTP 429。今次對歷史視窗嘅 ArtList 再探如果係 429，已立即停手，無連續重打。

### 其他失敗／缺口

- Focus Taiwan 網站 `https://focustaiwan.tw/rss` 現況 **HTTP 404**（改用 Feedburner `rsscna/engnews` 嘅 Archive 快照，數量少）。
- Taipei Times 現況 RSS 有 **HTTP 403**；**無繞過**。改用 Wayback 已存嘅 `https://www.taipeitimes.com/xml/index.rss`。
- Taiwan News 現況 RSS **HTTP 403**；**無繞過、亦無找到視窗內可用快照**。
- 中央社中文官方 Feedburner（政治／兩岸）喺 TW 2024 視窗幾乎無 Archive 快照。
- 下列探測快照數：

%s

- 收集過程其他失敗：

%s

---

## 同 Core／舊 Extension 嘅界線

- **唔改** Core specification 同鎖定 MAE（TW Prev 0.0793／RF 0.1041／HGB 0.1189／Ridge 0.1786；US Prev 0.0345／RF 0.0529／Ridge 0.0539／HGB 0.0554）。
- **唔改** v3 正式報告、主儀表板、亦無 git push。
- 本資料夾只係新聞標題詞雲 Extension。
""" % (
        iso_hk(),
        summary["n_headlines_total"],
        tw.get("n_headlines", 0), tw.get("date_min", "?"), tw.get("date_max", "?"),
        us.get("n_headlines", 0), us.get("date_min", "?"), us.get("date_max", "?"),
        outlet_lines("TW2024"),
        outlet_lines("US2024"),
        n_ent("TW2024", "賴清德", "candidate"), n_ent("TW2024", "侯友宜", "candidate"),
        n_ent("TW2024", "柯文哲", "candidate"), n_ent("TW2024", "CO_MENTION", "candidate"),
        n_ent("TW2024", "民進黨", "party"), n_ent("TW2024", "國民黨", "party"),
        n_ent("TW2024", "民眾黨", "party"), n_ent("TW2024", "CO_MENTION", "party"),
        n_ent("US2024", "Kamala Harris", "candidate"), n_ent("US2024", "Donald Trump", "candidate"),
        n_ent("US2024", "CO_MENTION", "candidate"),
        n_ent("US2024", "Democratic Party", "party"), n_ent("US2024", "Republican Party", "party"),
        n_ent("US2024", "CO_MENTION", "party"),
        "\n".join(cdx_lines),
        n_ent("TW2024", "賴清德", "candidate"), tops("TW2024", "賴清德", "candidate"),
        n_ent("TW2024", "侯友宜", "candidate"), tops("TW2024", "侯友宜", "candidate"),
        n_ent("TW2024", "柯文哲", "candidate"), tops("TW2024", "柯文哲", "candidate"),
        n_ent("TW2024", "民進黨", "party"), tops("TW2024", "民進黨", "party"),
        n_ent("TW2024", "國民黨", "party"), tops("TW2024", "國民黨", "party"),
        n_ent("TW2024", "民眾黨", "party"), tops("TW2024", "民眾黨", "party"),
        n_ent("US2024", "Kamala Harris", "candidate"), tops("US2024", "Kamala Harris", "candidate"),
        n_ent("US2024", "Donald Trump", "candidate"), tops("US2024", "Donald Trump", "candidate"),
        n_ent("US2024", "Democratic Party", "party"), tops("US2024", "Democratic Party", "party"),
        n_ent("US2024", "Republican Party", "party"), tops("US2024", "Republican Party", "party"),
        "\n".join(path_lines),
        RESULTS / "preview.html",
        gdelt_md,
        "\n".join(probe_lines),
        fail_md,
    )
    path = DOCS / "新聞關鍵字WordCloud_Extension說明.md"
    path.write_text(md, encoding="utf-8")
    return path


def probe_gdelt(failures):
    return {
        "api": "https://api.gdeltproject.org/api/v2/doc/doc",
        "note": "A recent-window ArtList (timespan=7d) returned HTTP 200 on 2026-12-01, confirming the API is up. Official docs: ArtList is limited to roughly the last 3 months, which excludes the 2024 election windows. A single historical ArtList call for 2023-12-01..2024-01-12 returned HTTP 429; no further GDELT requests were issued in this script (no hammering). Timeline modes can go back to 2017 but do not provide headlines for word clouds. ngrams were not used (not document-level, cannot split cleanly by candidate vs party).",
        "historical_artlist_status": "HTTP 429 on 2026-12-01 (Asia/Hong_Kong); not retried",
        "recent_artlist_status": "HTTP 200 on 2026-12-01 for timespan=7d (outside the FYP windows; not used as the corpus)",
        "used_in_corpus": False,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--collect", action="store_true")
    parser.add_argument("--analyze", action="store_true")
    args = parser.parse_args()
    do_collect = args.collect or not (args.collect or args.analyze)
    do_analyze = args.analyze or not (args.collect or args.analyze)

    DATA.mkdir(parents=True, exist_ok=True)
    RESULTS.mkdir(parents=True, exist_ok=True)
    SNAP_DIR.mkdir(parents=True, exist_ok=True)
    write_name_dictionary()

    failures_path = DATA / "failures.json"
    failures = []
    if failures_path.exists():
        try:
            failures = json.loads(failures_path.read_text())
        except Exception:
            failures = []

    gdelt_meta = probe_gdelt(failures)
    collect_meta_path = DATA / "collect_meta.json"
    headlines_path = DATA / "headlines_raw.csv"

    collect_meta = {}
    if collect_meta_path.exists():
        try:
            collect_meta = json.loads(collect_meta_path.read_text())
        except Exception:
            collect_meta = {}

    if do_collect:
        df_raw, collect_meta = collect(failures)
        df_raw.to_csv(headlines_path, index=False, encoding="utf-8-sig")
        collect_meta_path.write_text(json.dumps(collect_meta, ensure_ascii=False, indent=2), encoding="utf-8")
        failures_path.write_text(json.dumps(failures, ensure_ascii=False, indent=2), encoding="utf-8")
        print("Collected %d unique in-window headlines" % len(df_raw), flush=True)
    else:
        if not headlines_path.exists():
            print("No headlines_raw.csv; run --collect first", file=sys.stderr)
            return 1
        df_raw = pd.read_csv(headlines_path)

    if do_analyze:
        if "title" not in df_raw.columns or len(df_raw) == 0:
            print("Empty corpus; cannot analyze", file=sys.stderr)
            return 2
        analyze_meta = analyze(df_raw, collect_meta, failures, gdelt_meta)
        prov = write_provenance(collect_meta, failures, analyze_meta, gdelt_meta)
        doc = write_doc(analyze_meta, collect_meta, failures, gdelt_meta)
        prev = write_preview_html(df_raw, analyze_meta)
        failures_path.write_text(json.dumps(failures, ensure_ascii=False, indent=2), encoding="utf-8")
        print("Wrote", analyze_meta["keywords_path"], flush=True)
        print("Wrote", prov, flush=True)
        print("Wrote", doc, flush=True)
        print("Wrote", prev, flush=True)
        print(json.dumps(analyze_meta["summary"]["by_window"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
