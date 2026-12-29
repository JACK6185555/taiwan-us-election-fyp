# Fill age bands, resident age-18 population, VAP turnout, and ACS B15003
# from Census files already parsed into us/raw/census/. Does not download,
# and does not touch votes, FRED series, or the map.
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CENSUS = ROOT / "raw" / "census"
VIZ = ROOT.parent / "viz" / "us_data.js"
YEARS = ["1996", "2000", "2004", "2008", "2012", "2016", "2020", "2024"]


def pct(part, whole):
    if part is None or not whole:
        return None
    return round(100.0 * part / whole, 2)


def load_js():
    text = VIZ.read_text(encoding="utf-8")
    payload = text[text.find("{") :].rstrip()
    if payload.endswith(";"):
        payload = payload[:-1]
    return json.loads(payload)


def load_json(name):
    path = CENSUS / name
    if not path.exists():
        print("missing", name)
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def cell_ok(cell, label):
    bands = cell.get("bands")
    total = cell.get("total")
    vap = cell.get("vap")
    if not isinstance(bands, list) or len(bands) != 8:
        print("reject", label, "bands")
        return False
    if any((not isinstance(v, int)) or v < 0 for v in bands):
        print("reject", label, "band values")
        return False
    if not isinstance(total, int) or not isinstance(vap, int):
        print("reject", label, "totals")
        return False
    if sum(bands) != total:
        print("reject", label, "sum", sum(bands), "total", total)
        return False
    if not (0 < vap < total):
        print("reject", label, "vap", vap, "total", total)
        return False
    return True


def take_states(doc, allowed_years):
    out = {}
    if not doc:
        return out
    for postal, years in (doc.get("states") or {}).items():
        for year, cell in years.items():
            if year not in allowed_years:
                continue
            if cell_ok(cell, postal + " " + year):
                out.setdefault(postal, {})[year] = cell
    return out


def main():
    us = load_js()
    problems = []
    nat = load_json("nat_age.json") or {}
    # July 1 1996 single-year rows already checked: ages 0–100+ sum to 269,394,284.
    fallback_1996 = load_json("nat_1996.json") or {}
    nat_us = nat.setdefault("US", {})
    if "1996" not in nat_us and "1996" in (fallback_1996.get("US") or {}):
        nat_us["1996"] = fallback_1996["US"]["1996"]
        nat_us["1996"]["source"] = fallback_1996.get("source", "")
        nat_us["1996"]["vintage"] = fallback_1996.get("vintage", "")
    state_cells = {}
    state_cells.update(take_states(load_json("state_1996_age.json"), {"1996"}))
    # later files must not overwrite a year owned by an earlier vintage
    for name, years in (
        ("state_intercensal_age.json", {"2000", "2004", "2008"}),
        ("state_v2020_age.json", {"2012", "2016", "2020"}),
        ("state_v2020_b.json", {"2012", "2016", "2020"}),
        ("state_v2020_c.json", {"2012", "2016", "2020"}),
        ("state_2024_age.json", {"2024"}),
    ):
        incoming = take_states(load_json(name), years)
        for postal, ymap in incoming.items():
            slot = state_cells.setdefault(postal, {})
            for year, cell in ymap.items():
                if year in slot:
                    problems.append(f"duplicate {postal} {year}")
                    continue
                slot[year] = cell

    age8 = {}
    vap_us = {}
    for year, cell in (nat.get("US") or {}).items():
        if year not in YEARS:
            continue
        if cell_ok(cell, "US " + year):
            age8[year] = cell["bands"]
            vap_us[year] = cell["vap"]

    # Vintage locks. A national 2020 total from the 2024 revision is 331577720.
    if vap_us.get("2024") and vap_us["2024"] != 266978268:
        problems.append(f"2024 national vap {vap_us['2024']}")
    if age8.get("2020") and sum(age8["2020"]) != 329484123:
        problems.append(f"2020 national total {sum(age8['2020'])}")
    if age8.get("1996") and sum(age8["1996"]) != 269394284:
        problems.append(f"1996 national total {sum(age8['1996'])}")

    age8_state = {}
    for postal, ymap in state_cells.items():
        for year, cell in ymap.items():
            age8_state.setdefault(postal, {})[year] = cell["bands"]
            block = us["stateResults"].get(year, {}).get(postal)
            if not block:
                problems.append(f"no results {postal} {year}")
                continue
            block["vap"] = cell["vap"]
            block["turnout"] = pct(block.get("votes"), cell["vap"])

    for year in YEARS:
        row = us["turnout"][year]
        vap = vap_us.get(year)
        row["vap"] = vap
        row["turnout"] = pct(row.get("votes"), vap) if vap else None
        n_states = sum(1 for po in us["states"] if year in (age8_state.get(po["postal"]) or {}))
        print(
            year,
            "nat",
            row["turnout"],
            "vap",
            vap,
            "states",
            n_states,
        )

    edu = load_json("education.json") or {}
    education = {"US": {}}
    for year, value in (edu.get("US") or {}).items():
        if year in YEARS and isinstance(value, (int, float)):
            education["US"][year] = value
    for postal, ymap in (edu.get("states") or {}).items():
        for year, value in ymap.items():
            if year in YEARS and isinstance(value, (int, float)):
                education.setdefault(postal, {})[year] = value
    print("education US", education["US"])
    print("education states 2024", sum(1 for po in us["states"] if "2024" in (education.get(po["postal"]) or {})))

    notes = [
        "FRED JTSJOR blank for 1996 and 2000.",
        "Age bands and the age-18 population are Census July 1 resident estimates. Turnout is presidential totalvotes divided by that age-18 population. It is not a VEP rate.",
        "National 1996 is the 1990-2000 intercensal resident series, July 1 (us-est90int-07-1996).",
        "State 1996 is ST-99-40 (sasrh96), the August 2000 estimates release, not that intercensal revision. State 1996 figures are not forced to add up to the national 1996 total.",
        "National and state 2000, 2004, and 2008 are the 2000-2010 intercensal resident file st-est00int-agesex, both sexes.",
        "National and state 2012, 2016, and 2020 are Vintage 2020 resident estimates on the 2010 census base. They do not use the Vintage 2024 revision of 2020.",
        "National and state 2024 are Vintage 2024 resident estimates. State 2024 age groups are SC-EST2024-AGESEX. The age-18 count is the 18-and-over row, not a sum of 15-19.",
        "Bachelor's attainment is ACS 1-year table B15003, people age 25 and over, same calendar year only. It is not Taiwan's tertiary rate for people age 15 and over.",
    ]
    filled_edu = [y for y in YEARS if y in education["US"]]
    blank_edu = [y for y in YEARS if y not in education["US"]]
    notes.append("ACS 1-year B15003 is filled for " + ", ".join(filled_edu or ["no election year"]) + ".")
    if blank_edu:
        notes.append(
            "Bachelor's attainment stays blank for "
            + ", ".join(blank_edu)
            + ". Those years have no same-year ACS 1-year B15003 in this build. 2020 is blank because the 2020 ACS 1-year was not the standard release. Nearby ACS years are not copied in."
        )
    blank_age = [y for y in YEARS if y not in age8]
    if blank_age:
        notes.append("National age and VAP turnout stay blank for " + ", ".join(blank_age) + ".")
    for line in edu.get("problems") or []:
        notes.append("Education source: " + str(line))
    if problems:
        print("PROBLEMS")
        for line in problems:
            print(" ", line)
        raise SystemExit(1)

    us["age8"] = {y: age8[y] for y in YEARS if y in age8}
    us["age8State"] = age8_state
    us["education"] = education
    us["educationNearby"] = {}
    us["meta"]["notes"] = notes
    us["meta"]["turnout"] = (
        "State totalvotes summed once, divided by the Census July 1 resident population age 18 and over. "
        "This is a VAP ratio, not Taiwan eligible-voter turnout and not the McDonald VEP rate. "
        "1996 states use the August 2000 estimates release (ST-99-40); the 1996 national total uses the later intercensal series."
    )
    us["meta"]["education"] = (
        "ACS 1-year table B15003, bachelor's degree or higher, people age 25 and over, election year only. "
        "Not Taiwan's tertiary rate for people age 15 and over. A year without a same-year 1-year table stays blank."
    )
    VIZ.write_text(
        "window.US = " + json.dumps(us, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8",
    )
    print("wrote", VIZ, VIZ.stat().st_size)


if __name__ == "__main__":
    main()
