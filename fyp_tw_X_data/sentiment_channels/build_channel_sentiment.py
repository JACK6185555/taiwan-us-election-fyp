# -*- coding: utf-8 -*-
"""Public-channel sentiment for Taiwan presidential tickets.

PTT: HatePolitics web index inside each campaign window. No login, no over-18 cookie.
News: Liberty Times public search. Its open archive starts 2004-12-01, so 1996-2004
      stay empty rather than using later retrospectives.
X: not fetched here. This script does not open x.com.
Does not write Core files or the dashboard.
"""
from __future__ import annotations

import csv
import json
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from snownlp import SnowNLP

OUT = Path(__file__).resolve().parent
TZ = timezone(timedelta(hours=8))
UA = {"User-Agent": "HKBUFYP-public-research/1.0 (election-window sample; reference only)"}
SLEEP = 0.55
ZH_POS = "支持 凍蒜 加油 勝利 當選 優秀 信任 值得 團結 進步 讚 棒 看好 穩了 必勝 愛台灣".split()
ZH_NEG = "賣台 腐敗 貪污 黑金 可惡 垃圾 騙子 舔共 戰爭 完蛋 無能 違建 抄襲 拒投 下台 背叛 謊言 骯髒".split()

# channel: news = Liberty Times only; ptt = HatePolitics; both = 2008 transition
YEARS = [
    dict(year=1996, vote="1996-03-23", channel="gap", start="1996-02-11", end="1996-03-23",
         entities=[("李登輝", "person", "中國國民黨"), ("彭明敏", "person", "民主進步黨"),
                   ("林洋港", "person", "連署"), ("陳履安", "person", "連署"),
                   ("國民黨", "party", "中國國民黨"), ("民進黨", "party", "民主進步黨")]),
    dict(year=2000, vote="2000-03-18", channel="gap", start="2000-02-05", end="2000-03-18",
         entities=[("陳水扁", "person", "民主進步黨"), ("宋楚瑜", "person", "連署"),
                   ("連戰", "person", "中國國民黨"), ("李敖", "person", "新黨"),
                   ("許信良", "person", "連署"), ("民進黨", "party", "民主進步黨"),
                   ("國民黨", "party", "中國國民黨"), ("新黨", "party", "新黨")]),
    dict(year=2004, vote="2004-03-20", channel="gap", start="2004-02-07", end="2004-03-20",
         entities=[("陳水扁", "person", "民主進步黨"), ("連戰", "person", "中國國民黨"),
                   ("民進黨", "party", "民主進步黨"), ("國民黨", "party", "中國國民黨")]),
    dict(year=2008, vote="2008-03-22", channel="both", start="2008-02-09", end="2008-03-22",
         entities=[("馬英九", "person", "中國國民黨"), ("謝長廷", "person", "民主進步黨"),
                   ("國民黨", "party", "中國國民黨"), ("民進黨", "party", "民主進步黨")]),
    dict(year=2012, vote="2012-01-14", channel="ptt", start="2011-12-01", end="2012-01-14",
         entities=[("馬英九", "person", "中國國民黨"), ("蔡英文", "person", "民主進步黨"),
                   ("宋楚瑜", "person", "無黨籍及未經政黨推薦"),
                   ("國民黨", "party", "中國國民黨"), ("民進黨", "party", "民主進步黨")]),
    dict(year=2016, vote="2016-01-16", channel="ptt", start="2015-12-01", end="2016-01-16",
         entities=[("蔡英文", "person", "民主進步黨"), ("朱立倫", "person", "中國國民黨"),
                   ("宋楚瑜", "person", "親民黨"), ("民進黨", "party", "民主進步黨"),
                   ("國民黨", "party", "中國國民黨"), ("親民黨", "party", "親民黨")]),
    dict(year=2020, vote="2020-01-11", channel="ptt", start="2019-12-01", end="2020-01-11",
         entities=[("蔡英文", "person", "民主進步黨"), ("韓國瑜", "person", "中國國民黨"),
                   ("宋楚瑜", "person", "親民黨"), ("民進黨", "party", "民主進步黨"),
                   ("國民黨", "party", "中國國民黨"), ("親民黨", "party", "親民黨")]),
    dict(year=2024, vote="2024-01-13", channel="ptt", start="2023-12-01", end="2024-01-13",
         entities=[("賴清德", "person", "民主進步黨"), ("侯友宜", "person", "中國國民黨"),
                   ("柯文哲", "person", "台灣民眾黨"), ("民進黨", "party", "民主進步黨"),
                   ("國民黨", "party", "中國國民黨"), ("民眾黨", "party", "台灣民眾黨")]),
]

ALIASES = {
    "國民黨": ["國民黨", "中國國民黨"],
    "民進黨": ["民進黨", "民主進步黨"],
    "親民黨": ["親民黨"],
    "民眾黨": ["民眾黨", "台灣民眾黨"],
    "新黨": ["新黨"],
}


def aliases(name: str) -> list[str]:
    return ALIASES.get(name, [name])


def ts(day: str, end: bool = False) -> int:
    hh = "23:59:59" if end else "00:00:00"
    return int(datetime.strptime(day + " " + hh, "%Y-%m-%d %H:%M:%S").replace(tzinfo=TZ).timestamp())


def zh_sent(text: str) -> float:
    sample = re.sub(r"\s+", " ", text)[:1500]
    try:
        base = float(SnowNLP(sample).sentiments) if sample.strip() else 0.5
    except Exception:
        base = 0.5
    nudge = 0.0
    for w in ZH_POS:
        if w in sample:
            nudge += 0.07
    for w in ZH_NEG:
        if w in sample:
            nudge -= 0.07
    s01 = max(0.0, min(1.0, base + nudge))
    return round(2 * s01 - 1, 4)


def label_of(score: float) -> str:
    if score > 0.05:
        return "pos"
    if score < -0.05:
        return "neg"
    return "neu"


def get(url: str) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw = resp.read()
    time.sleep(SLEEP)
    return raw.decode("utf-8", "replace")


def ptt_bounds(html: str) -> tuple[int, int] | None:
    ids = [int(x) for x in re.findall(r"/bbs/HatePolitics/M\.(\d+)\.", html)]
    if not ids:
        return None
    return min(ids), max(ids)


PAGE_CACHE: dict[int, str] = {}


def ptt_page(n: int) -> str:
    if n not in PAGE_CACHE:
        PAGE_CACHE[n] = get(f"https://www.ptt.cc/bbs/HatePolitics/index{n}.html")
    return PAGE_CACHE[n]


def find_start_page(start_ts: int) -> int:
    lo, hi, ans = 1, 4630, 4630
    while lo <= hi:
        mid = (lo + hi) // 2
        bounds = ptt_bounds(ptt_page(mid))
        if bounds and bounds[1] >= start_ts:
            ans = mid
            hi = mid - 1
        else:
            lo = mid + 1
    return max(1, ans - 1)


def ptt_titles(html: str) -> list[tuple[int, str, str]]:
    rows = []
    for href, title in re.findall(r'<div class="title">.*?<a href="([^"]+)">([^<]*)</a>', html, re.S):
        m = re.search(r"M\.(\d+)\.", href)
        if not m:
            continue
        rows.append((int(m.group(1)), re.sub(r"\s+", " ", title).strip(), "https://www.ptt.cc" + href))
    return rows


def strip_tags(html: str) -> str:
    html = re.sub(r"<[^>]+>", " ", html)
    html = html.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&").replace("&nbsp;", " ")
    return re.sub(r"\s+", " ", html).strip()


def parse_ptt(html: str) -> tuple[str, int, int]:
    if "over18" in html[:800] and "main-content" not in html:
        return "", 0, 0
    m = re.search(r'id="main-content"[^>]*>(.*)', html, re.S)
    if not m:
        return "", 0, 0
    chunk = m.group(1)
    pushes = re.findall(r'<span class="[^"]*push-tag">\s*([^<]*?)\s*</span>', chunk)
    n_push = sum(1 for p in pushes if p.strip() == "推")
    n_boo = sum(1 for p in pushes if p.strip() == "噓")
    body_html = re.split(r'<span class="[^"]*push-tag">', chunk, maxsplit=1)[0]
    body = re.split(r"※ 發信站", strip_tags(body_html))[0]
    body = re.sub(r"作者\s+\S+\s+看板\s+\S+\s+標題\s+", "", body)
    body = re.sub(r"時間\s+\w{3}\s+\w{3}\s+\d+\s+\d+:\d+:\d+\s+\d{4}", "", body)
    return body.strip(), n_push, n_boo


def collect_ptt(spec: dict) -> list[dict]:
    start_ts, end_ts = ts(spec["start"]), ts(spec["end"], end=True)
    begin = find_start_page(start_ts)
    hits: dict[str, list] = {e[0]: [] for e in spec["entities"]}
    pages = 0
    n = begin
    while n <= 4630 and pages < 80:
        html = ptt_page(n)
        bounds = ptt_bounds(html)
        pages += 1
        if not bounds:
            n += 1
            continue
        if bounds[0] > end_ts:
            break
        for stamp, title, url in ptt_titles(html):
            if stamp < start_ts or stamp > end_ts:
                continue
            for name, _kind, _party in spec["entities"]:
                if any(a in title for a in aliases(name)):
                    hits[name].append((stamp, title, url))
        n += 1
    print(f"PTT {spec['year']} pages {begin}..{n - 1} ({pages}) " +
          " ".join(f"{k}:{len(v)}" for k, v in hits.items()), flush=True)
    rows = []
    for name, kind, party in spec["entities"]:
        chosen = spread(hits[name], 8)
        for stamp, title, url in chosen:
            try:
                body, n_push, n_boo = parse_ptt(get(url))
            except Exception as exc:
                print("ptt article fail", url, exc, flush=True)
                continue
            if len(body) < 20:
                continue
            score = zh_sent(title + " " + body)
            when = datetime.fromtimestamp(stamp, TZ).strftime("%Y-%m-%d")
            rows.append(row(spec, name, kind, party, "ptt_hatepolitics", when, url, title, body[:160], score, n_push, n_boo))
    return rows


def spread(items: list, k: int) -> list:
    items = sorted(set(items))
    if len(items) <= k:
        return items
    idx = [round(i * (len(items) - 1) / (k - 1)) for i in range(k)]
    out, seen = [], set()
    for i in idx:
        if i not in seen:
            seen.add(i)
            out.append(items[i])
    return out


def row(spec, name, kind, party, source, when, url, title, excerpt, score, n_push, n_boo):
    return {
        "year": spec["year"], "vote_date": spec["vote"], "entity": name, "kind": kind,
        "party": party, "source": source, "published": when, "url": url,
        "title": title[:120], "excerpt": excerpt, "score": score, "label": label_of(score),
        "pushes": n_push, "boos": n_boo,
        "window": spec["start"] + ".." + spec["end"],
    }


def ltn_search(keyword: str, start: str, end: str) -> list[str]:
    q = urllib.parse.urlencode({
        "keyword": keyword, "sort": "date",
        "start_time": start.replace("-", ""), "end_time": end.replace("-", ""),
        "type": "all",
    })
    html = get("https://search.ltn.com.tw/list?" + q)
    links = re.findall(r"https://news\.ltn\.com\.tw/news/[a-z0-9]+/(?:breakingnews|paper)/\d+", html)
    # unique, keep order
    out = []
    for link in links:
        if link not in out:
            out.append(link)
    return out[:12]


def ltn_article(url: str) -> tuple[str, str, str]:
    html = get(url)
    title_m = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
    title = strip_tags(title_m.group(1)) if title_m else ""
    date_m = re.search(r"(20\d{2}|19\d{2})[/-](\d{2})[/-](\d{2})", html)
    when = ""
    if date_m:
        when = f"{date_m.group(1)}-{date_m.group(2)}-{date_m.group(3)}"
    paras = re.findall(r'<p[^>]*class="[^"]*text[^"]*"[^>]*>(.*?)</p>', html, re.S)
    if not paras:
        paras = re.findall(r"<p>(.*?)</p>", html, re.S)
    body = " ".join(strip_tags(p) for p in paras[:6])
    return when, title, body


def collect_news(spec: dict) -> tuple[list[dict], str]:
    rows = []
    note = ""
    for name, kind, party in spec["entities"]:
        try:
            links = ltn_search(name, spec["start"], spec["end"])
        except Exception as exc:
            print("ltn search fail", spec["year"], name, exc, flush=True)
            note = "ltn_search_failed"
            continue
        kept = 0
        for url in links:
            if kept >= 6:
                break
            try:
                when, title, body = ltn_article(url)
            except Exception as exc:
                print("ltn article fail", url, exc, flush=True)
                continue
            if when < spec["start"] or when > spec["end"]:
                continue
            if not any(a in (title + body[:200]) for a in aliases(name)):
                continue
            if len(title) + len(body) < 30:
                continue
            score = zh_sent(title + " " + body)
            rows.append(row(spec, name, kind, party, "ltn", when, url, title, (title + " " + body)[:160], score, "", ""))
            kept += 1
        print(f"LTN {spec['year']} {name} links {len(links)} kept {kept}", flush=True)
    if spec["year"] <= 2004 and not rows:
        note = "ltn_public_search_has_no_in_window_pages_before_2004-12"
    return rows, note


def summarize(texts: list[dict]) -> list[dict]:
    groups: dict[tuple, list] = {}
    for t in texts:
        groups.setdefault((t["year"], t["entity"], t["kind"], t["party"], t["source"], t["window"]), []).append(t)
    out = []
    for key, items in groups.items():
        scores = [i["score"] for i in items]
        pos = sum(1 for s in scores if s > 0.05)
        neg = sum(1 for s in scores if s < -0.05)
        balances = []
        for i in items:
            if i["pushes"] == "" or i["boos"] == "":
                continue
            den = i["pushes"] + i["boos"]
            if den:
                balances.append((i["pushes"] - i["boos"]) / den)
        out.append({
            "year": key[0], "entity": key[1], "kind": key[2], "party": key[3],
            "source": key[4], "window": key[5], "n": len(items),
            "mean_sentiment": round(sum(scores) / len(scores), 4),
            "pct_pos": round(pos / len(items), 4),
            "pct_neg": round(neg / len(items), 4),
            "mean_push_balance": round(sum(balances) / len(balances), 4) if balances else "",
        })
    return sorted(out, key=lambda r: (r["year"], r["kind"], r["entity"], r["source"]))


def main():
    texts: list[dict] = []
    notes = []
    for spec in YEARS:
        if spec["channel"] in ("ptt", "both"):
            try:
                texts.extend(collect_ptt(spec))
            except Exception as exc:
                notes.append(f"ptt {spec['year']} failed: {exc}")
                print("PTT FAIL", spec["year"], exc, flush=True)
        if spec["channel"] == "gap":
            notes.append(
                f"{spec['year']}: Liberty Times public search returns no article dated inside "
                f"{spec['start']}..{spec['end']}. The open archive floor is 2004-12-01. "
                "Later retrospectives were not scored."
            )
            print(f"NEWS {spec['year']} gap, no in-window pages", flush=True)
        if spec["channel"] in ("news", "both"):
            try:
                got, note = collect_news(spec)
                texts.extend(got)
                if note:
                    notes.append(f"{spec['year']}: {note}")
            except Exception as exc:
                notes.append(f"news {spec['year']} failed: {exc}")
                print("NEWS FAIL", spec["year"], exc, flush=True)
    summary = summarize(texts)
    (OUT / "texts_scored.csv").write_text("", encoding="utf-8")
    if texts:
        with (OUT / "texts_scored.csv").open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(texts[0].keys()))
            w.writeheader()
            w.writerows(texts)
    with (OUT / "entity_summary.csv").open("w", encoding="utf-8-sig", newline="") as f:
        fields = ["year", "entity", "kind", "party", "source", "window", "n",
                  "mean_sentiment", "pct_pos", "pct_neg", "mean_push_balance"]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(summary)
    (OUT / "run_notes.json").write_text(json.dumps({"notes": notes, "n_texts": len(texts)}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("DONE", len(texts), "texts", len(summary), "rows", flush=True)


if __name__ == "__main__":
    main()
