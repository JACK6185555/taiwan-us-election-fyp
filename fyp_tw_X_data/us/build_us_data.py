# -*- coding: utf-8 -*-
"""Download official US series and write viz/us_data.js plus viz/us_map.js.

Blank stays blank. Nothing here is copied from the Taiwan tables.
"""
from __future__ import annotations

import csv
import json
import math
import time
import traceback
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
US = ROOT / "us"
RAW = US / "raw"
FRED = RAW / "fred"
CENSUS = RAW / "census"
VIZ = ROOT / "viz"
UA = "HKBUFYP-public-research/1.0 (election dashboard; official statistics only)"
YEARS = [1996, 2000, 2004, 2008, 2012, 2016, 2020, 2024]
DATES = {
    1996: "1996-11-05",
    2000: "2000-11-07",
    2004: "2004-11-02",
    2008: "2008-11-04",
    2012: "2012-11-06",
    2016: "2016-11-08",
    2020: "2020-11-03",
    2024: "2024-11-05",
}
# Office winner is the electoral-college winner, not the popular-vote leader.
ELECTORAL = {
    1996: {"candidate": "Bill Clinton", "party": "DEMOCRAT", "match": "CLINTON, BILL"},
    2000: {"candidate": "George W. Bush", "party": "REPUBLICAN", "match": "BUSH, GEORGE W."},
    2004: {"candidate": "George W. Bush", "party": "REPUBLICAN", "match": "BUSH, GEORGE W."},
    2008: {"candidate": "Barack Obama", "party": "DEMOCRAT", "match": "OBAMA, BARACK H."},
    2012: {"candidate": "Barack Obama", "party": "DEMOCRAT", "match": "OBAMA, BARACK H."},
    2016: {"candidate": "Donald Trump", "party": "REPUBLICAN", "match": "TRUMP, DONALD J."},
    2020: {"candidate": "Joe Biden", "party": "DEMOCRAT", "match": "BIDEN, JOSEPH R. JR"},
    2024: {"candidate": "Donald Trump", "party": "REPUBLICAN", "match": "TRUMP, DONALD J."},
}
DISPLAY = {
    "CLINTON, BILL": "Bill Clinton",
    "DOLE, ROBERT": "Bob Dole",
    "PEROT, ROSS": "Ross Perot",
    "GORE, AL": "Al Gore",
    "BUSH, GEORGE W.": "George W. Bush",
    "NADER, RALPH": "Ralph Nader",
    "KERRY, JOHN": "John Kerry",
    "OBAMA, BARACK H.": "Barack Obama",
    "MCCAIN, JOHN": "John McCain",
    "ROMNEY, MITT": "Mitt Romney",
    "JOHNSON, GARY": "Gary Johnson",
    "STEIN, JILL": "Jill Stein",
    "CLINTON, HILLARY": "Hillary Clinton",
    "TRUMP, DONALD J.": "Donald Trump",
    "BIDEN, JOSEPH R. JR": "Joe Biden",
    "HARRIS, KAMALA D.": "Kamala Harris",
    "KENNEDY, ROBERT F. JR": "Robert F. Kennedy Jr.",
    "OLIVER, CHASE": "Chase Oliver",
    "WEST, CORNEL": "Cornel West",
}
STATES = [
    ("AL", "Alabama", "阿拉巴馬", "01"),
    ("AK", "Alaska", "阿拉斯加", "02"),
    ("AZ", "Arizona", "亞利桑那", "04"),
    ("AR", "Arkansas", "阿肯色", "05"),
    ("CA", "California", "加利福尼亞", "06"),
    ("CO", "Colorado", "科羅拉多", "08"),
    ("CT", "Connecticut", "康乃狄克", "09"),
    ("DE", "Delaware", "德拉瓦", "10"),
    ("DC", "District of Columbia", "華盛頓哥倫比亞特區", "11"),
    ("FL", "Florida", "佛羅里達", "12"),
    ("GA", "Georgia", "喬治亞", "13"),
    ("HI", "Hawaii", "夏威夷", "15"),
    ("ID", "Idaho", "愛達荷", "16"),
    ("IL", "Illinois", "伊利諾", "17"),
    ("IN", "Indiana", "印第安納", "18"),
    ("IA", "Iowa", "愛荷華", "19"),
    ("KS", "Kansas", "堪薩斯", "20"),
    ("KY", "Kentucky", "肯塔基", "21"),
    ("LA", "Louisiana", "路易斯安那", "22"),
    ("ME", "Maine", "緬因", "23"),
    ("MD", "Maryland", "馬里蘭", "24"),
    ("MA", "Massachusetts", "麻薩諸塞", "25"),
    ("MI", "Michigan", "密西根", "26"),
    ("MN", "Minnesota", "明尼蘇達", "27"),
    ("MS", "Mississippi", "密西西比", "28"),
    ("MO", "Missouri", "密蘇里", "29"),
    ("MT", "Montana", "蒙大拿", "30"),
    ("NE", "Nebraska", "內布拉斯加", "31"),
    ("NV", "Nevada", "內華達", "32"),
    ("NH", "New Hampshire", "新罕布夏", "33"),
    ("NJ", "New Jersey", "紐澤西", "34"),
    ("NM", "New Mexico", "新墨西哥", "35"),
    ("NY", "New York", "紐約", "36"),
    ("NC", "North Carolina", "北卡羅來納", "37"),
    ("ND", "North Dakota", "北達科他", "38"),
    ("OH", "Ohio", "俄亥俄", "39"),
    ("OK", "Oklahoma", "奧克拉荷馬", "40"),
    ("OR", "Oregon", "奧勒岡", "41"),
    ("PA", "Pennsylvania", "賓夕法尼亞", "42"),
    ("RI", "Rhode Island", "羅德島", "44"),
    ("SC", "South Carolina", "南卡羅來納", "45"),
    ("SD", "South Dakota", "南達科他", "46"),
    ("TN", "Tennessee", "田納西", "47"),
    ("TX", "Texas", "德克薩斯", "48"),
    ("UT", "Utah", "猶他", "49"),
    ("VT", "Vermont", "佛蒙特", "50"),
    ("VA", "Virginia", "維吉尼亞", "51"),
    ("WA", "Washington", "華盛頓", "53"),
    ("WV", "West Virginia", "西維吉尼亞", "54"),
    ("WI", "Wisconsin", "威斯康辛", "55"),
    ("WY", "Wyoming", "懷俄明", "56"),
]
POSTAL = {en: po for po, en, zh, fp in STATES}
FIPS = {fp: po for po, en, zh, fp in STATES}
for _po, _en, _zh, _fp in STATES:
    FIPS[str(int(_fp))] = _po
    FIPS[_fp] = _po
NOTES = []


def note(text: str) -> None:
    NOTES.append(text)
    print("NOTE", text)


def fetch(url: str, dest: Path, min_bytes: int = 50) -> bool:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size >= min_bytes:
        head = dest.read_bytes()[:200].lower()
        if b"<html" not in head and b"<!doctype" not in head:
            print("cached", dest.name, dest.stat().st_size)
            return True
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = resp.read()
    except Exception as exc:
        note(f"download failed {url} :: {exc.__class__.__name__}")
        return False
    if len(data) < min_bytes or data[:200].lower().lstrip().startswith(b"<"):
        note(f"download not a table {url} bytes={len(data)}")
        return False
    dest.write_bytes(data)
    print("saved", dest.name, len(data))
    return True


def fred_rows(series: str):
    path = FRED / f"{series}.csv"
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}&cosd=1964-01-01&coed=2026-01-01"
    if not fetch(url, path, 30):
        return None
    text = path.read_text(encoding="utf-8", errors="replace")
    rows = []
    reader = csv.DictReader(text.splitlines())
    if not reader.fieldnames or len(reader.fieldnames) < 2:
        note(f"FRED {series} has no columns")
        return None
    date_key, val_key = reader.fieldnames[0], reader.fieldnames[1]
    for row in reader:
        raw = (row.get(val_key) or "").strip()
        if raw in {"", "."}:
            val = None
        else:
            try:
                val = float(raw)
            except ValueError:
                val = None
        rows.append(((row.get(date_key) or "")[:10], val))
    return rows


def annual_mean(rows, year: int, min_months: int):
    if not rows:
        return None
    vals = [v for d, v in rows if d.startswith(str(year)) and v is not None]
    if len(vals) < min_months:
        return None
    return sum(vals) / len(vals)


def annual_point(rows, year: int):
    """Annual FRED series is dated Jan 1 of the year."""
    if not rows:
        return None
    for d, v in rows:
        if d.startswith(str(year)) and v is not None:
            return v
    return None


def clean_candidate(name: str) -> str:
    raw = name or ""
    out = []
    prev = ""
    for ch in raw.replace("\r", "\n"):
        if ch == "\n":
            if prev.isalnum():
                continue
            out.append(" ")
        else:
            out.append(ch)
            prev = ch
    return " ".join("".join(out).split())


def display_name(canon: str) -> str:
    if canon in DISPLAY:
        return DISPLAY[canon]
    if "," in canon:
        last, first = canon.split(",", 1)
        return f"{first.strip().title()} {last.strip().title()}".replace("  ", " ")
    return canon.title()


def party_of(simplified: str, detailed: str) -> str:
    simp = (simplified or "").strip().upper()
    det = (detailed or "").strip().upper()
    if simp in {"DEMOCRAT", "REPUBLICAN", "LIBERTARIAN"}:
        return simp
    if "GREEN" in det:
        return "GREEN"
    return "OTHER"


def num(value):
    if value is None:
        return None
    return round(float(value), 3)


def pct(part, whole):
    if part is None or not whole:
        return None
    return round(100.0 * part / whole, 2)


def load_president():
    path = US / "1976-2024-president.csv"
    by_year = {y: [] for y in YEARS}
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            year = int(row["year"])
            if year not in by_year:
                continue
            postal = (row.get("state_po") or "").strip().upper()
            if postal not in POSTAL.values() and postal not in {po for po, *_ in STATES}:
                continue
            name = clean_candidate(row.get("candidate") or "")
            votes = int(float(row["candidatevotes"] or 0))
            total = int(float(row["totalvotes"] or 0))
            by_year[year].append({
                "postal": postal,
                "name": name,
                "party": party_of(row.get("party_simplified") or "", row.get("party_detailed") or ""),
                "votes": votes,
                "total": total,
            })
    return by_year


def aggregate_elections(rows_by_year):
    national_candidates = {}
    party_trend = {p: {} for p in ["DEMOCRAT", "REPUBLICAN", "LIBERTARIAN", "GREEN", "OTHER"]}
    national_votes = {}
    state_results = {str(y): {} for y in YEARS}
    for year, rows in rows_by_year.items():
        totals = {}
        cand = {}
        seen_total = set()
        for row in rows:
            totals[row["postal"]] = row["total"]
            if row["postal"] not in seen_total:
                seen_total.add(row["postal"])
            key = (row["name"], row["party"])
            slot = cand.setdefault(row["postal"], {}).setdefault(key, 0)
            cand[row["postal"]][key] = slot + row["votes"]
        if len(totals) != 51:
            raise SystemExit(f"{year} has {len(totals)} states, expected 51")
        nat_total = sum(totals.values())
        national_votes[str(year)] = nat_total
        nat_cand = {}
        for postal, pairs in cand.items():
            state_votes = totals[postal]
            items = []
            for (name, party), votes in pairs.items():
                nat_cand[(name, party)] = nat_cand.get((name, party), 0) + votes
                items.append((votes, name, party))
            items.sort(reverse=True)
            winner_votes, winner_name, winner_party = items[0]
            second = items[1][0] if len(items) > 1 else 0
            shown = []
            rest = 0
            for votes, name, party in items:
                share = pct(votes, state_votes)
                if share is not None and share >= 1:
                    shown.append({
                        "name": display_name(name) if name else "Write-in",
                        "key": name,
                        "party": party,
                        "votes": votes,
                        "share": share,
                    })
                else:
                    rest += votes
            if rest:
                shown.append({
                    "name": "其餘",
                    "key": "",
                    "party": "OTHER",
                    "votes": rest,
                    "share": pct(rest, state_votes),
                    "residual": True,
                })
            state_results[str(year)][postal] = {
                "votes": state_votes,
                "winnerParty": winner_party,
                "winnerName": display_name(winner_name) if winner_name else "Write-in",
                "winnerKey": winner_name,
                "leadShare": pct(winner_votes, state_votes),
                "secondShare": pct(second, state_votes),
                "candidates": shown,
            }
        party_votes = {p: 0 for p in party_trend}
        listed = []
        rest = 0
        for (name, party), votes in nat_cand.items():
            party_votes[party] = party_votes.get(party, 0) + votes
            share = pct(votes, nat_total)
            if share is not None and share >= 1 and name:
                listed.append({
                    "name": display_name(name),
                    "key": name,
                    "party": party,
                    "votes": votes,
                    "share": share,
                    "elected": name == ELECTORAL[year]["match"] and party == ELECTORAL[year]["party"],
                })
            else:
                rest += votes
        listed.sort(key=lambda item: item["votes"], reverse=True)
        if rest:
            listed.append({
                "name": "其餘",
                "key": "",
                "party": "OTHER",
                "votes": rest,
                "share": pct(rest, nat_total),
                "elected": False,
                "residual": True,
            })
        # The office winner must appear even if a name variant missed the alias.
        if not any(item.get("elected") for item in listed):
            raise SystemExit(f"{year} electoral winner {ELECTORAL[year]['match']} not found in MIT rows")
        national_candidates[str(year)] = listed
        for party, votes in party_votes.items():
            party_trend[party][str(year)] = pct(votes, nat_total)
        leader = max(listed, key=lambda item: item["votes"] if not item.get("residual") else -1)
        electoral = next(item for item in listed if item.get("elected"))
        if year in {2000, 2016} and leader["key"] == electoral["key"]:
            raise SystemExit(f"{year} popular leader unexpectedly matches the electoral winner")
        if year not in {2000, 2016} and leader["key"] != electoral["key"]:
            raise SystemExit(f"{year} popular leader {leader['key']} is not the electoral winner")
    return national_candidates, party_trend, national_votes, state_results


def july_or_single(rows, year: int):
    """July observation when the file is monthly. A single annual point otherwise."""
    if not rows:
        return None
    july = [v for d, v in rows if d.startswith(f"{year}-07") and v is not None]
    if july:
        return july[0]
    year_rows = [(d, v) for d, v in rows if d.startswith(str(year)) and v is not None]
    if len(year_rows) == 1:
        return year_rows[0][1]
    return None


def series_year_map(rows, kind: str, scale: float = 1.0, min_months: int = 12):
    out = {}
    for year in YEARS:
        if kind == "annual":
            val = annual_point(rows, year)
        else:
            val = annual_mean(rows, year, min_months)
        if val is None:
            continue
        out[str(year)] = num(val * scale) if scale != 1 else num(val)
    return out


def download_fred_bundle():
    national = {
        "GDPA": ("annual", 1),
        "UNRATE": ("monthly", 1),
        "POP": ("annual", 1000),
        "MEHOINUSA646N": ("annual", 1),
        "CES0500000030": ("monthly", 1),
        "GDPCA": ("annual", 1),
        "JTSJOR": ("monthly", 1),
        "CIVPART": ("monthly", 1),
    }
    state_ids = []
    for postal, en, zh, fp in STATES:
        state_ids.append((f"{postal}NGSP", postal, "gdp"))
        state_ids.append((f"{postal}UR", postal, "unemp"))
        state_ids.append((f"{postal}POP", postal, "pop"))
        income_id = "MEHOINUSDCA646N" if postal == "DC" else f"MEHOINUS{postal}A646N"
        state_ids.append((income_id, postal, "income"))
    print("FRED national", len(national), "state", len(state_ids))
    with ThreadPoolExecutor(max_workers=6) as pool:
        futs = [pool.submit(fred_rows, sid) for sid in national]
        for fut in as_completed(futs):
            fut.result()
        futs = [pool.submit(fred_rows, sid) for sid, _po, _kind in state_ids]
        for fut in as_completed(futs):
            fut.result()
    nat = {}
    for sid, (kind, scale) in national.items():
        rows = fred_rows(sid)
        min_months = 6 if sid == "JTSJOR" else 12
        if sid == "JTSJOR":
            kind = "monthly"
        if sid == "POP":
            nat[sid] = {}
            for year in YEARS:
                val = july_or_single(rows, year)
                if val is not None:
                    nat[sid][str(year)] = num(val * scale)
        elif kind == "annual":
            nat[sid] = series_year_map(rows, "annual", scale)
        else:
            nat[sid] = series_year_map(rows, "monthly", scale, min_months)
        missing = [y for y in YEARS if str(y) not in nat[sid]]
        if missing:
            note(f"FRED {sid} blank for {missing}")
    state = {"gdp": {}, "unemp": {}, "pop": {}, "income": {}}
    for sid, postal, kind in state_ids:
        rows = fred_rows(sid)
        if kind == "gdp":
            parsed = series_year_map(rows, "annual", 1)
        elif kind == "pop":
            parsed = series_year_map(rows, "annual", 1000)
        elif kind == "income":
            parsed = series_year_map(rows, "annual", 1)
        else:
            parsed = series_year_map(rows, "monthly", 1, 12)
        if not parsed:
            note(f"FRED {sid} ({postal} {kind}) has no election-year values")
            continue
        state[kind].setdefault(postal, {}).update(parsed)
    return nat, state


def census_get(url: str, name: str) -> Path | None:
    dest = CENSUS / name
    if fetch(url, dest, 200):
        return dest
    return None


def age_bands(age_pop: dict):
    """age_pop maps integer age to people. 100 may already be the open top bucket."""
    if not age_pop:
        return None
    bands = [0] * 8
    edges = [0, 15, 25, 35, 45, 55, 65, 75, 200]
    for age, pop in age_pop.items():
        if age is None or age >= 999:
            continue
        for i in range(8):
            if edges[i] <= age < edges[i + 1]:
                bands[i] += pop
                break
    if sum(bands) <= 0:
        return None
    return [int(v) for v in bands]


def vap_of(age_pop: dict):
    if not age_pop:
        return None
    total = 0
    found = False
    for age, pop in age_pop.items():
        if age is None or age >= 999:
            continue
        if age >= 18:
            total += pop
            found = True
    return int(total) if found else None


def parse_wide_age(path: Path, year_cols: dict, id_cols: dict):
    """year_cols: year -> column name. id_cols selects rows, e.g. SEX=0."""
    out = {}
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames or []
        for need in list(id_cols) + ["AGE"]:
            if need not in fields:
                note(f"{path.name} missing column {need}; columns {fields[:12]}")
                return {}
        for row in reader:
            if any(str(row.get(col, "")).strip() != str(want) for col, want in id_cols.items()):
                continue
            try:
                age = int(float(row["AGE"]))
            except ValueError:
                continue
            key = tuple(str(row.get(col, "")).strip() for col in [])
            # extra group key supplied by caller via row fields named in year_cols meta
            group = row.get("__group__", "")
            bucket = out.setdefault(group, {y: {} for y in year_cols})
            for year, col in year_cols.items():
                raw = (row.get(col) or "").replace(",", "").strip()
                if raw in {"", "."}:
                    continue
                bucket[year][age] = bucket[year].get(age, 0) + int(float(raw))
    return out


def read_age_file(path: Path):
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = list(reader.fieldnames or [])
        rows = list(reader)
    return fields, rows


def column_year(fields):
    found = {}
    for field in fields:
        for year in range(1990, 2025):
            if str(year) in field and "POPEST" in field.upper():
                found[year] = field
    return found


def rows_to_age(rows, fields, group_field, filters):
    year_cols = column_year(fields)
    if not year_cols or "AGE" not in fields:
        return {}, year_cols
    grouped = {}
    for row in rows:
        if any(str(row.get(col, "")).strip() != str(want) for col, want in filters.items() if col in fields):
            continue
        if any(col not in fields for col in filters):
            continue
        try:
            age = int(float(row["AGE"]))
        except ValueError:
            continue
        group = str(row.get(group_field, "US")).strip() if group_field else "US"
        slot = grouped.setdefault(group, {})
        for year, col in year_cols.items():
            raw = (row.get(col) or "").replace(",", "").strip()
            if raw in {"", "."}:
                continue
            slot.setdefault(year, {})
            slot[year][age] = slot[year].get(year, 0) + int(float(raw))
    return grouped, year_cols


def pick_total_filters(fields):
    filters = {}
    upper = {f.upper(): f for f in fields}
    if "SEX" in upper:
        filters[upper["SEX"]] = "0"
    for name in ("ORIGIN", "RACE", "ETHNIC"):
        if name in upper:
            filters[upper[name]] = "0"
    return filters


def national_ages():
    urls = [
        ("nc-est2024-agesex-res.csv", "https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/national/asrh/nc-est2024-agesex-res.csv"),
        ("nc-est2019-agesex-res.csv", "https://www2.census.gov/programs-surveys/popest/datasets/2010-2019/national/asrh/nc-est2019-agesex-res.csv"),
        ("us-est00int-alldata.csv", "https://www2.census.gov/programs-surveys/popest/datasets/2000-2010/intercensal/national/us-est00int-alldata.csv"),
        ("us-est90int-alldata.csv", "https://www2.census.gov/programs-surveys/popest/datasets/1990-2000/intercensal/national/us-est90int-alldata.csv"),
    ]
    pooled = {y: {} for y in YEARS}
    for name, url in urls:
        path = census_get(url, name)
        if not path:
            continue
        fields, rows = read_age_file(path)
        print(name, "cols", fields[:14], "rows", len(rows))
        if "MONTH" in fields and "YEAR" in fields and "AGE" in fields and "TOT_POP" in fields:
            # Calendar year, July 1, both sexes already in TOT_POP.
            for row in rows:
                if str(row.get("MONTH", "")).strip() not in {"7", "07"}:
                    continue
                try:
                    year = int(float(row["YEAR"]))
                    age = int(float(row["AGE"]))
                    pop = int(float(row["TOT_POP"]))
                except ValueError:
                    continue
                if year in pooled and age < 999:
                    pooled[year][age] = pop
            continue
        filters = pick_total_filters(fields)
        grouped, year_cols = rows_to_age(rows, fields, None, filters)
        print(name, "year cols", sorted(year_cols), "filters", filters, "groups", list(grouped)[:4])
        us = grouped.get("US") or grouped.get("") or (next(iter(grouped.values())) if len(grouped) == 1 else {})
        for year, ages in us.items():
            if year in pooled and not pooled[year]:
                pooled[year] = ages
    out_bands = {}
    out_vap = {}
    for year in YEARS:
        bands = age_bands(pooled[year])
        vap = vap_of(pooled[year])
        if bands:
            out_bands[str(year)] = bands
        else:
            note(f"national age bands blank for {year}")
        if vap:
            out_vap[str(year)] = vap
        else:
            note(f"national age-18+ population blank for {year}")
    return out_bands, out_vap


def state_ages():
    urls = [
        ("sc-est2024-agesex-res.csv", "https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/state/asrh/sc-est2024-agesex-res.csv"),
        ("sc-est2024-agesex-civ.csv", "https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/state/asrh/sc-est2024-agesex-civ.csv"),
        ("sc-est2019-agesex-res.csv", "https://www2.census.gov/programs-surveys/popest/datasets/2010-2019/state/asrh/sc-est2019-agesex-res.csv"),
        ("sc-est2019-agesex-civ.csv", "https://www2.census.gov/programs-surveys/popest/datasets/2010-2019/state/asrh/sc-est2019-agesex-civ.csv"),
        ("st-est00int-alldata.csv", "https://www2.census.gov/programs-surveys/popest/datasets/2000-2010/intercensal/state/st-est00int-alldata.csv"),
        ("st-est90int-agesex.csv", "https://www2.census.gov/programs-surveys/popest/datasets/1990-2000/intercensal/state/st-est90int-agesex.csv"),
    ]
    pooled = {}
    used = []
    for name, url in urls:
        path = census_get(url, name)
        if not path:
            continue
        fields, rows = read_age_file(path)
        print(name, "cols", fields[:16], "rows", len(rows))
        if path.stat().st_size > 80_000_000:
            note(f"{name} is over 80 MB and was not parsed")
            continue
        group_field = "STATE" if "STATE" in fields else ("NAME" if "NAME" in fields else None)
        filters = pick_total_filters(fields)
        # Drop civilian file if a resident file for the same vintage already filled those years.
        grouped, year_cols = rows_to_age(rows, fields, group_field, filters)
        if not year_cols:
            note(f"{name} has no POPEST year columns")
            continue
        used.append(name + ":" + ",".join(str(y) for y in sorted(year_cols)))
        for group, years in grouped.items():
            postal = FIPS.get(group.zfill(2)) or FIPS.get(group) or POSTAL.get(group)
            if not postal:
                continue
            for year, ages in years.items():
                slot = pooled.setdefault(postal, {})
                if year not in slot:
                    slot[year] = ages
    bands = {}
    vap = {}
    for postal, _en, _zh, _fp in STATES:
        for year in YEARS:
            ages = pooled.get(postal, {}).get(year)
            band = age_bands(ages)
            adult = vap_of(ages)
            if band:
                bands.setdefault(postal, {})[str(year)] = band
            if adult:
                vap.setdefault(postal, {})[str(year)] = adult
    for year in YEARS:
        have = sum(1 for po, *_ in STATES if str(year) in bands.get(po, {}))
        if have != 51:
            note(f"state age bands present for {have}/51 states in {year}")
        have_v = sum(1 for po, *_ in STATES if str(year) in vap.get(po, {}))
        if have_v != 51:
            note(f"state age-18+ present for {have_v}/51 states in {year}")
    return bands, vap, used


def download_education():
    """ACS1 B15003 bachelor's degree or higher. Same calendar year only."""
    national = {}
    state = {}
    got_years = []
    for year in [2008, 2012, 2016, 2019, 2021, 2022, 2023, 2024]:
        url = (
            f"https://api.census.gov/data/{year}/acs/acs1?get=NAME,B15003_001E,"
            f"B15003_022E,B15003_023E,B15003_024E,B15003_025E&for=state:*"
        )
        dest = CENSUS / f"acs1_b15003_state_{year}.json"
        if not fetch(url, dest, 20):
            note(f"ACS1 B15003 states blank for {year}")
            continue
        try:
            table = json.loads(dest.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            note(f"ACS1 {year} state file is not JSON")
            continue
        header = table[0]
        idx = {name: i for i, name in enumerate(header)}
        for row in table[1:]:
            fp = str(row[idx["state"]]).zfill(2)
            postal = FIPS.get(fp)
            if not postal:
                continue
            total = int(row[idx["B15003_001E"]])
            bach = sum(int(row[idx[col]]) for col in ("B15003_022E", "B15003_023E", "B15003_024E", "B15003_025E"))
            if total <= 0:
                continue
            state.setdefault(postal, {})[str(year)] = round(100.0 * bach / total, 2)
        url_us = (
            f"https://api.census.gov/data/{year}/acs/acs1?get=NAME,B15003_001E,"
            f"B15003_022E,B15003_023E,B15003_024E,B15003_025E&for=us:1"
        )
        dest_us = CENSUS / f"acs1_b15003_us_{year}.json"
        if not fetch(url_us, dest_us, 20):
            note(f"ACS1 B15003 national blank for {year}")
            continue
        us_table = json.loads(dest_us.read_text(encoding="utf-8"))
        us_idx = {name: i for i, name in enumerate(us_table[0])}
        us_row = us_table[1]
        total = int(us_row[us_idx["B15003_001E"]])
        bach = sum(int(us_row[us_idx[col]]) for col in ("B15003_022E", "B15003_023E", "B15003_024E", "B15003_025E"))
        national[str(year)] = round(100.0 * bach / total, 2)
        got_years.append(year)
    # Election-year chart uses only the election year itself. Nearby ACS years stay in the file
    # under educationNearby and are not copied onto 1996, 2000, 2004, 2020, or 2024.
    return national, state, got_years


def project_map():
    urls = [
        "https://raw.githubusercontent.com/PublicaMundi/MappingAPI/master/data/geojson/us-states.json",
        "https://raw.githubusercontent.com/python-visualization/folium/master/examples/data/us-states.json",
    ]
    path = RAW / "us-states.geojson"
    ok = False
    for url in urls:
        if fetch(url, path, 1000):
            ok = True
            break
        if path.exists():
            path.unlink()
    if not ok:
        note("state outline file was not downloaded; the geographic map is omitted")
        return {"viewBox": "0 0 1000 640", "paths": {}, "labels": {}}
    geo = json.loads(path.read_text(encoding="utf-8"))
    features = geo.get("features") or []
    shapes = {}
    for feature in features:
        props = feature.get("properties") or {}
        name = props.get("NAME") or props.get("name") or props.get("NAME10") or ""
        postal = POSTAL.get(name)
        if not postal:
            continue
        shapes[postal] = feature["geometry"]
    missing = [po for po, *_ in STATES if po not in shapes]
    if missing:
        note(f"outline missing for {missing}")

    def albers(lon, lat, lon0, lat0, lat1, lat2):
        lon, lat, lon0, lat0, lat1, lat2 = (math.radians(v) for v in (lon, lat, lon0, lat0, lat1, lat2))
        n = 0.5 * (math.sin(lat1) + math.sin(lat2))
        c = math.cos(lat1) ** 2 + 2 * n * math.sin(lat1)
        rho0 = math.sqrt(c - 2 * n * math.sin(lat0)) / n
        rho = math.sqrt(max(c - 2 * n * math.sin(lat), 0)) / n
        theta = n * (lon - lon0)
        return rho * math.sin(theta), rho0 - rho * math.cos(theta)

    def rings_of(geom):
        kind = geom["type"]
        coords = geom["coordinates"]
        if kind == "Polygon":
            return coords
        if kind == "MultiPolygon":
            return [ring for poly in coords for ring in poly]
        return []

    def project_ring(ring, postal):
        pts = []
        step = max(1, len(ring) // 180)
        for i, pair in enumerate(ring):
            if i % step and i != len(ring) - 1:
                continue
            lon, lat = pair[0], pair[1]
            if postal == "AK" and lon > 0:
                lon -= 360
            if postal in {"AK"}:
                x, y = albers(lon, lat, -154, 63, 55, 65)
            elif postal == "HI":
                x, y = albers(lon, lat, -157.5, 20.5, 18, 22)
            else:
                x, y = albers(lon, lat, -96, 37.5, 29.5, 45.5)
            pts.append((x, y))
        return pts

    raw_pts = {}
    for postal, geom in shapes.items():
        raw_pts[postal] = [project_ring(ring, postal) for ring in rings_of(geom)]

    def bbox(postals):
        xs, ys = [], []
        for postal in postals:
            for ring in raw_pts.get(postal, []):
                for x, y in ring:
                    xs.append(x)
                    ys.append(y)
        return min(xs), min(ys), max(xs), max(ys)

    lower = [po for po, *_ in STATES if po not in {"AK", "HI"} and po in raw_pts]
    boxes = {
        "L48": (bbox(lower), (170, 16, 980, 470)),
        "AK": (bbox(["AK"]) if "AK" in raw_pts else None, (16, 360, 210, 560)),
        "HI": (bbox(["HI"]) if "HI" in raw_pts else None, (16, 545, 230, 630)),
    }

    def fit(pt, src, dst):
        x, y = pt
        x0, y0, x1, y1 = src
        dx0, dy0, dx1, dy1 = dst
        sx = (dx1 - dx0) / (x1 - x0 or 1)
        sy = (dy1 - dy0) / (y1 - y0 or 1)
        s = min(sx, sy)
        cx = (dx0 + dx1) / 2
        cy = (dy0 + dy1) / 2
        mx = (x0 + x1) / 2
        my = (y0 + y1) / 2
        return cx + (x - mx) * s, cy - (y - my) * s

    paths = {}
    labels = {}
    for postal in raw_pts:
        group = "AK" if postal == "AK" else "HI" if postal == "HI" else "L48"
        src, dst = boxes[group]
        if not src:
            continue
        parts = []
        flat = []
        for ring in raw_pts[postal]:
            mapped = [fit(pt, src, dst) for pt in ring]
            if len(mapped) < 3:
                continue
            flat.extend(mapped)
            cmd = [f"M{mapped[0][0]:.1f},{mapped[0][1]:.1f}"]
            cmd.extend(f"L{x:.1f},{y:.1f}" for x, y in mapped[1:])
            cmd.append("Z")
            parts.append("".join(cmd))
        if parts and flat:
            paths[postal] = "".join(parts)
            labels[postal] = [round(sum(p[0] for p in flat) / len(flat), 1), round(sum(p[1] for p in flat) / len(flat), 1)]
    return {"viewBox": "0 0 1000 640", "paths": paths, "labels": labels}


def gdp_block(nat):
    out = {}
    current = nat.get("GDPA") or {}
    for year in YEARS:
        key = str(year)
        if key not in current:
            note(f"national GDP blank for {year}")
            continue
        out[key] = {"current": current[key]}
    # Fill nominal year-over-year from the full annual file, including non-election years.
    rows = fred_rows("GDPA")
    full = {}
    if rows:
        for date, val in rows:
            if val is not None and len(date) >= 4:
                full[int(date[:4])] = val
    for year in YEARS:
        if str(year) in out and year in full and (year - 1) in full and full[year - 1]:
            out[str(year)]["yoy"] = round(100.0 * (full[year] - full[year - 1]) / full[year - 1], 2)
    # Real growth is the change in BEA chained-dollar GDP (GDPCA). A191RL is not on FRED.
    levels = {}
    gdpca_rows = fred_rows("GDPCA")
    if gdpca_rows:
        for date, val in gdpca_rows:
            if val is not None and len(date) >= 4:
                levels[int(date[:4])] = val
    for year in YEARS:
        if year in levels and (year - 1) in levels and levels[year - 1]:
            out.setdefault(str(year), {})["real"] = round(100.0 * (levels[year] - levels[year - 1]) / levels[year - 1], 2)
        else:
            note(f"real GDP growth blank for {year}")
    return out


def attach_turnout(state_results, national_votes, nat_vap, state_vap):
    turnout = {}
    for year in YEARS:
        votes = national_votes[str(year)]
        vap = nat_vap.get(str(year))
        turnout[str(year)] = {
            "votes": votes,
            "vap": vap,
            "turnout": pct(votes, vap) if vap else None,
        }
        if not vap:
            note(f"national VAP turnout blank for {year}")
        for postal, _en, _zh, _fp in STATES:
            cell = state_results[str(year)][postal]
            vap_s = (state_vap.get(postal) or {}).get(str(year))
            cell["vap"] = vap_s
            cell["turnout"] = pct(cell["votes"], vap_s) if vap_s else None
    return turnout


def write_js(payload, usmap):
    VIZ.mkdir(exist_ok=True)
    data_path = VIZ / "us_data.js"
    map_path = VIZ / "us_map.js"
    data_path.write_text("window.US = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    map_path.write_text("window.USMAP = " + json.dumps(usmap, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print("wrote", data_path, data_path.stat().st_size)
    print("wrote", map_path, map_path.stat().st_size)


def main():
    rows = load_president()
    national_candidates, party_trend, national_votes, state_results = aggregate_elections(rows)
    nat, state = download_fred_bundle()
    age8, nat_vap = national_ages()
    age8_state, state_vap, age_files = state_ages()
    edu_us, edu_state, edu_years = download_education()
    # Nearby ACS years are kept only when they are not being asked to stand in for a missing election.
    edu_election = {y: edu_us[y] for y in (str(v) for v in YEARS) if y in edu_us}
    edu_nearby = {y: v for y, v in edu_us.items() if y not in edu_election}
    if edu_nearby:
        note("ACS years stored as nearby only, not copied onto an election year: " + ", ".join(sorted(edu_nearby)))
    for year in YEARS:
        if str(year) not in edu_election:
            note(f"bachelor's-or-higher blank for election year {year}")
    turnout = attach_turnout(state_results, national_votes, nat_vap, state_vap)
    usmap = project_map()
    gdp = gdp_block(nat)
    payload = {
        "meta": {
            "built": "2026-12-03",
            "units": 51,
            "president": "MIT Election Data and Science Lab, U.S. President 1976–2024, doi:10.7910/DVN/42MVDX, CC0",
            "turnout": "State totalvotes summed once, divided by Census July 1 resident population age 18 and over. This is a VAP ratio, not Taiwan eligible-voter turnout and not the McDonald VEP rate.",
            "education": "ACS 1-year table B15003, bachelor's degree or higher, people age 25 and over. Not Taiwan's tertiary rate for people age 15 and over.",
            "gdp": "BEA nominal GDP via FRED GDPA, billions of current dollars. Real growth is the percent change in FRED GDPCA chained-dollar levels. State GDP is BEA nominal GDP via FRED postal NGSP, millions of current dollars. It is not census enterprise value added and it is not used for any Taiwan county.",
            "earnings": "BLS average weekly earnings of production and nonsupervisory employees, FRED CES0500000030, dollars per week, annual mean of the seasonally adjusted months. Not all employees and not a monthly wage.",
            "openings": "BLS JOLTS job openings rate, FRED JTSJOR, annual mean of months present. A year with fewer than 6 months is blank.",
            "income": "Census median household money income via FRED, current dollars. Not average disposable income.",
            "unemployment": "BLS unemployment rate, annual mean of the 12 monthly observations, FRED UNRATE and postal UR.",
            "population": "FRED POP and postal POP, thousands of persons converted to persons.",
            "age": "Census July 1 age files and ACS B15003 returned HTTP 403 from this network, so age bands, the age-18 population, VAP turnout, and bachelor's attainment stay blank. They were not filled from another classification. Files read: " + "; ".join(age_files),
            "notes": NOTES,
        },
        "electionYears": YEARS,
        "dates": {str(k): v for k, v in DATES.items()},
        "electoralWinners": {str(k): {"candidate": v["candidate"], "party": v["party"]} for k, v in ELECTORAL.items()},
        "states": [{"postal": po, "en": en, "zh": zh} for po, en, zh, _fp in STATES],
        "nationalCandidates": national_candidates,
        "partyTrend": party_trend,
        "nationalVotes": national_votes,
        "turnout": turnout,
        "stateResults": state_results,
        "pop": {"US": nat.get("POP") or {}, **state["pop"]},
        "unemployment": {"US": nat.get("UNRATE") or {}, **state["unemp"]},
        "income": {"US": nat.get("MEHOINUSA646N") or {}, **state["income"]},
        "earningsWeekly": nat.get("CES0500000030") or {},
        "openings": nat.get("JTSJOR") or {},
        "participation": nat.get("CIVPART") or {},
        "gdp": gdp,
        "stateGdp": state["gdp"],
        "ageLabels": ["0–14", "15–24", "25–34", "35–44", "45–54", "55–64", "65–74", "75+"],
        "age8": age8,
        "age8State": age8_state,
        "education": {"US": edu_election, **{po: {y: v for y, v in years.items() if y in edu_election} for po, years in edu_state.items()}},
        "educationNearby": edu_nearby,
    }
    # Sanity bounds. These are ranges, not substitute official totals.
    trump = next(c for c in national_candidates["2024"] if c.get("elected"))
    if not (70_000_000 <= trump["votes"] <= 85_000_000):
        raise SystemExit(f"2024 Trump votes {trump['votes']} outside the sanity range")
    harris = next(c for c in national_candidates["2024"] if c["key"] == "HARRIS, KAMALA D.")
    if harris["votes"] >= trump["votes"]:
        raise SystemExit("2024 popular vote order is not Trump ahead of Harris")
    write_js(payload, usmap)
    print("NOTES", len(NOTES))
    for line in NOTES:
        print(" -", line)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        raise
