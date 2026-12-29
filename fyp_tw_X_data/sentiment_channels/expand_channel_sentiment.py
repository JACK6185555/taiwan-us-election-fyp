# -*- coding: utf-8 -*-
"""Add more public texts for the same election windows.

PTT HatePolitics: title or body match, more articles, push comments kept separate.
Liberty Times: one public search page per week (plus page 2), 2008-2024.
Taipei Times: sitemap URLs inside the window, English scores use VADER.
1996: one Internet Archive query for the old Liberty Times host. Empty stays empty.
Does not open x.com, does not set an over-18 cookie, does not touch Core or the dashboard.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import time
import traceback
import urllib.parse
import urllib.request
from datetime import datetime, timedelta

import build_channel_sentiment as base
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

OUT = base.OUT
UA = base.UA
SLEEP = 0.45
VADER = SentimentIntensityAnalyzer()
EN = {
    "李登輝": ["Lee Teng-hui", "Teng-hui"],
    "彭明敏": ["Peng Ming-min"],
    "林洋港": ["Lin Yang-kang"],
    "陳履安": ["Chen Li-an"],
    "陳水扁": ["Chen Shui-bian", "Shui-bian", "A-bian"],
    "宋楚瑜": ["James Soong", "Soong"],
    "連戰": ["Lien Chan"],
    "李敖": ["Li Ao"],
    "許信良": ["Hsu Hsin-liang"],
    "馬英九": ["Ma Ying-jeou", "Ying-jeou"],
    "謝長廷": ["Frank Hsieh", "Hsieh Chang-ting"],
    "蔡英文": ["Tsai Ing-wen", "Ing-wen"],
    "朱立倫": ["Eric Chu", "Chu Li-lun"],
    "韓國瑜": ["Han Kuo-yu", "Kuo-yu"],
    "賴清德": ["Lai Ching-te", "William Lai"],
    "侯友宜": ["Hou Yu-ih"],
    "柯文哲": ["Ko Wen-je", "Wen-je"],
    "國民黨": [r"\bKMT\b", "Kuomintang"],
    "民進黨": [r"\bDPP\b", "Democratic Progressive"],
    "親民黨": ["People First Party", r"\bPFP\b"],
    "民眾黨": ["Taiwan People's Party"],
    "新黨": ["New Party"],
}
BOILER = (
    "為達最佳瀏覽效果，建議使用 Chrome、Firefox 或 Microsoft Edge 的瀏覽器。",
    "建議使用 Chrome、Firefox 或 Microsoft Edge",
)
FIELDS = ["year", "vote_date", "entity", "kind", "party", "source", "published", "url",
          "title", "excerpt", "score", "label", "pushes", "boos", "window"]


def log(msg: str) -> None:
    print(msg, flush=True)
    with (OUT / "expand_run.log").open("a", encoding="utf-8") as fh:
        fh.write(msg + "\n")


def spread_seq(items: list, k: int) -> list:
    if k <= 0 or not items:
        return []
    if len(items) <= k:
        return list(items)
    if k == 1:
        return [items[len(items) // 2]]
    picked, seen = [], set()
    for i in range(k):
        j = round(i * (len(items) - 1) / (k - 1))
        if j not in seen:
            seen.add(j)
            picked.append(items[j])
    return picked


def cjk_count(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text or ""))


def mentions(name: str, text: str) -> bool:
    if not text:
        return False
    return any(a in text for a in base.aliases(name))


def mentions_en(name: str, text: str) -> bool:
    if mentions(name, text):
        return True
    low = text.lower()
    for pat in EN.get(name, []):
        if r"\b" in pat:
            if re.search(pat, text, re.I):
                return True
        elif pat.lower() in low:
            return True
    return False


def en_sent(text: str) -> float:
    sample = re.sub(r"\s+", " ", text)[:1500]
    if not sample.strip():
        return 0.0
    return round(float(VADER.polarity_scores(sample)["compound"]), 4)


def get(url: str, limit: int | None = None) -> str:
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read() if limit is None else resp.read(limit)
            time.sleep(SLEEP)
            return raw.decode("utf-8", "replace")
        except Exception as exc:
            last = exc
            time.sleep(2 + attempt * 4)
    raise last


def latest_index() -> int:
    html = get("https://www.ptt.cc/bbs/HatePolitics/index.html")
    nums = [int(x) for x in re.findall(r"/bbs/HatePolitics/index(\d+)\.html", html)]
    return max(nums) if nums else 4630


def ptt_page_bounds(html: str):
    ids = [int(x) for x in re.findall(r"/bbs/HatePolitics/M\.(\d+)\.", html)]
    if not ids:
        return None
    return min(ids), max(ids)


def find_start_page(start_ts: int, hi: int, cache: dict) -> int:
    lo, ans = 1, hi
    while lo <= hi:
        mid = (lo + hi) // 2
        if mid not in cache:
            cache[mid] = get(f"https://www.ptt.cc/bbs/HatePolitics/index{mid}.html")
        bounds = ptt_page_bounds(cache[mid])
        if bounds and bounds[1] >= start_ts:
            ans = mid
            hi = mid - 1
        else:
            lo = mid + 1
    return max(1, ans - 1)


def ptt_titles(html: str):
    rows = []
    for href, title in re.findall(r'<div class="title">.*?<a href="([^"]+)">([^<]*)</a>', html, re.S):
        m = re.search(r"M\.(\d+)\.", href)
        if not m:
            continue
        rows.append((int(m.group(1)), re.sub(r"\s+", " ", title).strip(), "https://www.ptt.cc" + href))
    return rows


def parse_ptt(html: str):
    if "over18" in html[:800] and "main-content" not in html:
        return "", 0, 0, []
    m = re.search(r'id="main-content"[^>]*>(.*)', html, re.S)
    if not m:
        return "", 0, 0, []
    chunk = m.group(1)
    pushes = re.findall(r'<span class="[^"]*push-tag">\s*([^<]*?)\s*</span>', chunk)
    n_push = sum(1 for p in pushes if p.strip() == "推")
    n_boo = sum(1 for p in pushes if p.strip() == "噓")
    body_html = re.split(r'<span class="[^"]*push-tag">', chunk, maxsplit=1)[0]
    body = re.split(r"※ 發信站", base.strip_tags(body_html))[0]
    body = re.sub(r"作者\s+\S+\s+看板\s+\S+\s+標題\s+", "", body)
    body = re.sub(r"時間\s+\w{3}\s+\w{3}\s+\d+\s+\d+:\d+:\d+\s+\d{4}", "", body)
    comments = []
    for tag, content in re.findall(
        r'<span class="[^"]*push-tag">\s*([^<]*?)\s*</span>.*?<span class="[^"]*push-content">(.*?)</span>',
        chunk, re.S,
    ):
        text = base.strip_tags(content)
        text = re.sub(r"^[\s:：]+", "", text)
        text = re.sub(r"\s+", " ", text).strip()
        if cjk_count(text) >= 4:
            comments.append((tag.strip(), text))
    return body.strip(), n_push, n_boo, comments


def collect_ptt(spec: dict, hi: int, cache: dict, fetch_limit: int) -> list[dict]:
    start_ts, end_ts = base.ts(spec["start"]), base.ts(spec["end"], end=True)
    begin = find_start_page(start_ts, hi, cache)
    metas = []
    n = begin
    pages = 0
    while n <= hi and pages < 200:
        if n not in cache:
            try:
                cache[n] = get(f"https://www.ptt.cc/bbs/HatePolitics/index{n}.html")
            except Exception as exc:
                log(f"PTT page fail {n} {exc}")
                n += 1
                pages += 1
                continue
        html = cache[n]
        pages += 1
        bounds = ptt_page_bounds(html)
        if bounds and bounds[0] > end_ts:
            break
        for stamp, title, url in ptt_titles(html):
            if start_ts <= stamp <= end_ts:
                metas.append({"stamp": stamp, "title": title, "url": url})
        n += 1
    # unique urls, keep earliest title
    by_url = {}
    for meta in metas:
        by_url.setdefault(meta["url"], meta)
    metas = sorted(by_url.values(), key=lambda a: a["stamp"])
    if fetch_limit:
        metas = spread_seq(metas, fetch_limit)
    log(f"PTT {spec['year']} pages {begin}..{n - 1} ({pages}) articles {len(metas)}")
    parsed = []
    for i, meta in enumerate(metas, 1):
        try:
            body, n_push, n_boo, comments = parse_ptt(get(meta["url"]))
        except Exception as exc:
            log(f"PTT article fail {meta['url']} {exc}")
            continue
        meta = dict(meta)
        meta.update(body=body, n_push=n_push, n_boo=n_boo, comments=comments)
        parsed.append(meta)
        if i % 25 == 0:
            log(f"PTT {spec['year']} fetched {i}/{len(metas)}")
    log(f"PTT {spec['year']} parsed {len(parsed)}")
    return parsed


def rows_from_ptt(spec, parsed, have: set, article_cap: int, push_cap: int) -> tuple[list[dict], dict]:
    fresh = []
    by_url = {a["url"]: a for a in parsed}
    for name, kind, party in spec["entities"]:
        matched = []
        for art in parsed:
            blob = art["title"] + " " + art["body"][:2500]
            if mentions(name, blob) and len(art["body"]) >= 20:
                matched.append(art)
        matched.sort(key=lambda a: a["stamp"])
        primary = spread_seq(matched, article_cap)
        primary_urls = {a["url"] for a in primary}
        extra = [a for a in matched if a["url"] not in primary_urls and ("ptt_hatepolitics", a["url"], name) not in have]
        picked = [a for a in primary if ("ptt_hatepolitics", a["url"], name) not in have]
        need = article_cap - len(picked)
        if need > 0:
            picked.extend(spread_seq(extra, need))
        for art in picked:
            when = datetime.fromtimestamp(art["stamp"], base.TZ).strftime("%Y-%m-%d")
            score = base.zh_sent(art["title"] + " " + art["body"])
            fresh.append(base.row(
                spec, name, kind, party, "ptt_hatepolitics", when, art["url"], art["title"],
                (art["title"] + " " + art["body"])[:160], score, art["n_push"], art["n_boo"],
            ))
            have.add(("ptt_hatepolitics", art["url"], name))
        titled = [a for a in matched if mentions(name, a["title"])]
        comments = []
        for art in spread_seq(titled, max(push_cap, 1)):
            for _tag, text in spread_seq(art["comments"], 8):
                comments.append((art, text))
        for art, text in spread_seq(comments, push_cap):
            key = ("ptt_push", art["url"], name, text[:50])
            if key in have:
                continue
            when = datetime.fromtimestamp(art["stamp"], base.TZ).strftime("%Y-%m-%d")
            score = base.zh_sent(text)
            fresh.append(base.row(
                spec, name, kind, party, "ptt_push", when, art["url"], art["title"],
                text[:160], score, "", "",
            ))
            have.add(key)
    return fresh, by_url


def rescore_old_ptt(old_rows: list[dict], by_year_url: dict) -> int:
    changed = 0
    for row in old_rows:
        if row.get("source") != "ptt_hatepolitics":
            continue
        art = by_year_url.get((int(row["year"]), row["url"]))
        if not art or len(art["body"]) < 20:
            continue
        score = base.zh_sent(art["title"] + " " + art["body"])
        row["score"] = score
        row["label"] = base.label_of(score)
        row["excerpt"] = (art["title"] + " " + art["body"])[:160]
        row["pushes"] = art["n_push"]
        row["boos"] = art["n_boo"]
        if not row.get("title"):
            row["title"] = art["title"][:120]
        changed += 1
    return changed


def week_slices(start: str, end: str):
    cur = datetime.strptime(start, "%Y-%m-%d")
    last = datetime.strptime(end, "%Y-%m-%d")
    while cur <= last:
        nxt = min(cur + timedelta(days=6), last)
        yield cur.strftime("%Y-%m-%d"), nxt.strftime("%Y-%m-%d")
        cur = nxt + timedelta(days=1)


def ltn_links(keyword: str, start: str, end: str, page: int) -> list[str]:
    q = urllib.parse.urlencode({
        "keyword": keyword, "sort": "date",
        "start_time": start.replace("-", ""), "end_time": end.replace("-", ""),
        "type": "all", "page": page,
    })
    html = get("https://search.ltn.com.tw/list?" + q)
    out = []
    for link in re.findall(r"https://news\.ltn\.com\.tw/news/[a-z0-9]+/(?:breakingnews|paper)/\d+", html):
        if link not in out:
            out.append(link)
    return out[:12]


def ltn_article(url: str) -> tuple[str, str, str]:
    html = get(url)
    title_m = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
    title = base.strip_tags(title_m.group(1)) if title_m else ""
    date_m = re.search(r'article:published_time" content="(\d{4}-\d{2}-\d{2})', html)
    when = date_m.group(1) if date_m else ""
    paras = re.findall(r'<p[^>]*class="[^"]*text[^"]*"[^>]*>(.*?)</p>', html, re.S)
    if not paras:
        paras = re.findall(r"<p>(.*?)</p>", html, re.S)
    body = " ".join(base.strip_tags(p) for p in paras[:6])
    for bit in BOILER:
        body = body.replace(bit, " ")
    body = re.sub(r"\s+", " ", body).strip()
    return when, title, body


def collect_ltn(spec: dict, have: set, per_entity: int, cache: dict) -> list[dict]:
    rows = []
    for name, kind, party in spec["entities"]:
        kept_urls = []
        for start, end in week_slices(spec["start"], spec["end"]):
            if len(kept_urls) >= per_entity:
                break
            week_got = 0
            links = []
            for page in (1, 2):
                try:
                    links.extend(ltn_links(name, start, end, page))
                except Exception as exc:
                    log(f"LTN search fail {spec['year']} {name} {start} p{page} {exc}")
            seen = set()
            for url in links:
                if url in seen or len(kept_urls) >= per_entity or week_got >= 3:
                    continue
                seen.add(url)
                if ("ltn", url, name) in have:
                    continue
                try:
                    when, title, body = cache[url] if url in cache else ltn_article(url)
                    cache[url] = (when, title, body)
                except Exception as exc:
                    log(f"LTN article fail {url} {exc}")
                    continue
                if not when or when < spec["start"] or when > spec["end"]:
                    continue
                if not mentions(name, title + " " + body[:400]):
                    continue
                if len(title) + len(body) < 30:
                    continue
                score = base.zh_sent(title + " " + body)
                rows.append(base.row(
                    spec, name, kind, party, "ltn", when, url, title,
                    (title + " " + body)[:160], score, "", "",
                ))
                have.add(("ltn", url, name))
                kept_urls.append(url)
                week_got += 1
        log(f"LTN {spec['year']} {name} new {len(kept_urls)}")
    return rows


def iso_weeks(start: str, end: str) -> list[str]:
    cur = datetime.strptime(start, "%Y-%m-%d").date()
    last = datetime.strptime(end, "%Y-%m-%d").date()
    keys = []
    while cur <= last:
        y, w, _ = cur.isocalendar()
        key = f"{y}W{w:02d}"
        if key not in keys:
            keys.append(key)
        cur += timedelta(days=1)
    return keys


def tt_urls(spec: dict) -> list[str]:
    found = []
    for key in iso_weeks(spec["start"], spec["end"]):
        try:
            xml = get(f"https://www.taipeitimes.com/sitemap/{key}.xml")
        except Exception as exc:
            log(f"TT sitemap fail {key} {exc}")
            continue
        for url in re.findall(r"<loc>(.*?)</loc>", xml):
            if not any(sec in url for sec in ("/News/front/", "/News/taiwan/", "/News/editorials/")):
                continue
            m = re.search(r"/archives/(\d{4})/(\d{2})/(\d{2})/", url)
            if not m:
                continue
            day = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
            if spec["start"] <= day <= spec["end"]:
                found.append((day, url))
    found.sort()
    uniq, seen = [], set()
    for day, url in found:
        if url not in seen:
            seen.add(url)
            uniq.append((day, url))
    return uniq


def tt_article(url: str) -> tuple[str, str]:
    html = get(url, limit=40000)
    title_m = re.search(r'property="og:title" content="([^"]+)"', html)
    if not title_m:
        title_m = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
    title = base.strip_tags(title_m.group(1)) if title_m else ""
    title = re.sub(r"\s+-\s+Taipei Times\s*$", "", title).strip()
    paras = re.findall(r"<p[^>]*>(.*?)</p>", html, re.S)
    body = " ".join(base.strip_tags(p) for p in paras[:8])
    if len(body) < 40:
        desc = re.search(r'property="og:description" content="([^"]+)"', html)
        body = base.strip_tags(desc.group(1)) if desc else body
    return title, re.sub(r"\s+", " ", body).strip()


def collect_tt(spec: dict, have: set, sample_n: int, per_entity: int) -> list[dict]:
    urls = tt_urls(spec)
    chosen = spread_seq(urls, sample_n)
    log(f"TT {spec['year']} sitemap {len(urls)} fetching {len(chosen)}")
    arts = []
    for i, (day, url) in enumerate(chosen, 1):
        try:
            title, body = tt_article(url)
        except Exception as exc:
            log(f"TT article fail {url} {exc}")
            continue
        if len(title) + len(body) < 40:
            continue
        arts.append((day, url, title, body))
        if i % 20 == 0:
            log(f"TT {spec['year']} fetched {i}/{len(chosen)}")
    rows = []
    for name, kind, party in spec["entities"]:
        matched = [a for a in arts if mentions_en(name, a[2] + " " + a[3][:800])]
        kept = 0
        for day, url, title, body in spread_seq(matched, per_entity):
            if ("taipeitimes", url, name) in have:
                continue
            score = en_sent(title + ". " + body)
            rows.append(base.row(
                spec, name, kind, party, "taipeitimes", day, url, title,
                (title + " " + body)[:160], score, "", "",
            ))
            have.add(("taipeitimes", url, name))
            kept += 1
        log(f"TT {spec['year']} {name} matched {len(matched)} new {kept}")
    return rows


def collect_wayback_1996(spec: dict, have: set) -> tuple[list[dict], str]:
    q = (
        "https://web.archive.org/cdx/search/cdx?url=libertytimes.com.tw"
        "&from=19960211&to=19960323&output=json&filter=statuscode:200"
        "&filter=mimetype:text/html&fl=timestamp,original&limit=12"
    )
    try:
        req = urllib.request.Request(q, headers=UA)
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = resp.read().decode("utf-8", "replace")
    except Exception as exc:
        return [], f"1996 archive query failed: {exc}"
    try:
        data = json.loads(payload)
    except Exception as exc:
        return [], f"1996 archive query was not a capture list: {exc}"
    if not data or len(data) <= 1:
        return [], "1996 archive query returned no Liberty Times captures inside the window."
    rows = []
    fetched = 0
    for rec in data[1:]:
        if fetched >= 6 or len(rows) >= 16:
            break
        if len(rec) < 2:
            continue
        stamp, original = rec[0], rec[1]
        day = f"{stamp[:4]}-{stamp[4:6]}-{stamp[6:8]}"
        if day < spec["start"] or day > spec["end"]:
            continue
        url = f"https://web.archive.org/web/{stamp}/{original}"
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=25) as resp:
                raw = resp.read(80000)
            time.sleep(SLEEP)
        except Exception as exc:
            log(f"wayback fail {url} {exc}")
            continue
        fetched += 1
        html = raw.decode("utf-8", "replace")
        if cjk_count(html) < 40:
            for enc in ("big5", "gb18030"):
                try:
                    alt = raw.decode(enc)
                except Exception:
                    continue
                if cjk_count(alt) > cjk_count(html):
                    html = alt
        title_m = re.search(r"<title>(.*?)</title>", html, re.S)
        title = base.strip_tags(title_m.group(1)) if title_m else ""
        paras = re.findall(r"<p[^>]*>(.*?)</p>", html, re.S)
        body = " ".join(base.strip_tags(p) for p in paras[:8])
        if cjk_count(body) < 80:
            continue
        for name, kind, party in spec["entities"]:
            if not mentions(name, title + " " + body[:500]):
                continue
            if ("wayback_ltn", url, name) in have:
                continue
            score = base.zh_sent(title + " " + body)
            rows.append(base.row(
                spec, name, kind, party, "wayback_ltn", day, url, title,
                (title + " " + body)[:160], score, "", "",
            ))
            have.add(("wayback_ltn", url, name))
    note = f"1996 wayback kept {len(rows)} from {fetched} captures."
    if not rows:
        note = "1996 archive captures had no in-window article text that names a candidate."
    return rows, note


def as_float(v):
    return float(v)


def as_int(v):
    if v is None or v == "":
        return None
    return int(v)


def summarize(texts: list[dict]) -> list[dict]:
    groups = {}
    for t in texts:
        key = (t["year"], t["entity"], t["kind"], t["party"], t["source"], t["window"])
        groups.setdefault(key, []).append(t)
    out = []
    for key, items in groups.items():
        scores = [as_float(i["score"]) for i in items]
        pos = sum(1 for s in scores if s > 0.05)
        neg = sum(1 for s in scores if s < -0.05)
        balances = []
        for i in items:
            pushes, boos = as_int(i.get("pushes")), as_int(i.get("boos"))
            if pushes is None or boos is None:
                continue
            den = pushes + boos
            if den:
                balances.append((pushes - boos) / den)
        out.append({
            "year": key[0], "entity": key[1], "kind": key[2], "party": key[3],
            "source": key[4], "window": key[5], "n": len(items),
            "mean_sentiment": round(sum(scores) / len(scores), 4),
            "pct_pos": round(pos / len(items), 4),
            "pct_neg": round(neg / len(items), 4),
            "mean_push_balance": round(sum(balances) / len(balances), 4) if balances else "",
        })
    return sorted(out, key=lambda r: (int(r["year"]), r["source"], r["kind"], r["entity"]))


def write_csv(path, rows, fields):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow({k: row.get(k, "") for k in fields})


def load_old() -> list[dict]:
    path = OUT / "texts_scored.csv"
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def have_keys(rows: list[dict]) -> set:
    keys = set()
    for r in rows:
        if r["source"] == "ptt_push":
            keys.add((r["source"], r["url"], r["entity"], r["excerpt"][:50]))
        else:
            keys.add((r["source"], r["url"], r["entity"]))
    return keys


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", default="1996,2000,2004,2008,2012,2016,2020,2024")
    ap.add_argument("--commit", action="store_true")
    ap.add_argument("--ptt-cap", type=int, default=24)
    ap.add_argument("--push-cap", type=int, default=40)
    ap.add_argument("--ptt-fetch-limit", type=int, default=0)
    ap.add_argument("--ltn-per-entity", type=int, default=18)
    ap.add_argument("--tt-sample", type=int, default=70)
    ap.add_argument("--tt-per-entity", type=int, default=12)
    args = ap.parse_args()
    wanted = {int(x) for x in args.years.split(",") if x}
    (OUT / "expand_run.log").write_text("", encoding="utf-8")
    old = load_old()
    have = have_keys(old)
    notes = []
    fresh: list[dict] = []
    page_cache = {}
    ltn_cache = {}
    ptt_by_key = {}
    hi = 0
    if any(y >= 2008 for y in wanted):
        hi = latest_index()
        log(f"PTT latest index {hi}")
    for spec in base.YEARS:
        if spec["year"] not in wanted:
            continue
        if spec["year"] >= 2008:
            try:
                parsed = collect_ptt(spec, hi, page_cache, args.ptt_fetch_limit)
            except Exception as exc:
                notes.append(f"ptt {spec['year']} failed: {exc}")
                log(f"PTT FAIL {spec['year']} {exc}")
                parsed = []
            for art in parsed:
                ptt_by_key[(spec["year"], art["url"])] = art
            got, _ = rows_from_ptt(spec, parsed, have, args.ptt_cap, args.push_cap)
            fresh.extend(got)
            log(f"PTT {spec['year']} new rows {len(got)}")
        if spec["year"] >= 2008:
            try:
                got = collect_ltn(spec, have, args.ltn_per_entity, ltn_cache)
                fresh.extend(got)
            except Exception as exc:
                notes.append(f"ltn {spec['year']} failed: {exc}")
                log(f"LTN FAIL {spec['year']} {exc}")
        if spec["year"] >= 2000:
            sample_n = args.tt_sample if spec["year"] >= 2008 else max(args.tt_sample, 120)
            per_ent = args.tt_per_entity if spec["year"] >= 2008 else max(args.tt_per_entity, 15)
            try:
                got = collect_tt(spec, have, sample_n, per_ent)
                fresh.extend(got)
            except Exception as exc:
                notes.append(f"tt {spec['year']} failed: {exc}")
                log(f"TT FAIL {spec['year']} {exc}")
        write_csv(OUT / "texts_more_partial.csv", fresh, FIELDS)
        log(f"checkpoint {spec['year']} rows {len(fresh)}")
        if spec["year"] == 1996:
            got, note = collect_wayback_1996(spec, have)
            fresh.extend(got)
            notes.append(note)
            log(note)
    rescored = rescore_old_ptt(old, ptt_by_key) if args.commit or ptt_by_key else 0
    log(f"new rows {len(fresh)} old ptt rescored {rescored}")
    write_csv(OUT / "texts_more.csv", fresh, FIELDS)
    if args.commit:
        bak = OUT / "texts_round1.csv"
        if not bak.exists():
            shutil.copyfile(OUT / "texts_scored.csv", bak)
        merged = old + fresh
        tmp = OUT / "texts_scored.tmp.csv"
        write_csv(tmp, merged, FIELDS)
        tmp.replace(OUT / "texts_scored.csv")
        summary = summarize(merged)
        write_csv(OUT / "entity_summary.csv", summary, list(summary[0].keys()) if summary else [
            "year", "entity", "kind", "party", "source", "window", "n",
            "mean_sentiment", "pct_pos", "pct_neg", "mean_push_balance",
        ])
        (OUT / "run_notes_more.json").write_text(
            json.dumps({"notes": notes, "n_new": len(fresh), "n_merged": len(merged),
                        "ptt_rescored": rescored}, ensure_ascii=False, indent=2),
            encoding="utf-8")
        log(f"COMMIT merged {len(merged)} summary {len(summary)}")
    else:
        log("preview only, texts_scored.csv not changed")
    log(f"EXPAND_DONE {len(fresh)}")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        log("EXPAND_FAIL")
        raise
