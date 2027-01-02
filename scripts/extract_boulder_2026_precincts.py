"""Normalize Boulder County's official 2026 precinct Statement of Votes.

Usage: python scripts/extract_boulder_2026_precincts.py INPUT.xlsx
Combined precinct groups and the non-geographic STATE bucket remain unassigned.
"""

import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

import openpyxl


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "precinct_2026" / "boulder_statewide.csv"
SOURCE_URL = "https://assets.bouldercounty.gov/wp-content/uploads/2026/11/2026G-Boulder-County-Official-Statement-of-Votes.xlsx"
CONTESTS = {
    "United States Senator": ("us_senate", "John Hickenlooper", "Mark Baisley"),
    "Governor/Lieutenant Governor": ("governor", "Phil Weiser / Lesley Dahlkemper", "Victor Marx / George Washington Markert"),
    "Secretary of State": ("secretary_of_state", "Amanda Gonzalez", "James Wiley"),
    "State Treasurer": ("treasurer", "Jeff Bridges", "Kevin Grantham"),
    "Attorney General": ("attorney_general", "Jena Griswold", "Michael J. Allen"),
}
DISTRICTS = (
    (re.compile(r"^Representative to the 120th United States Congress - District (\d+)$"), "congressional"),
    (re.compile(r"^State Representative - District (\d+)$"), "state_house"),
    (re.compile(r"^State Senator - District (\d+)$"), "state_senate"),
)


def main(workbook_path: Path) -> None:
    if not workbook_path.is_file():
        raise SystemExit(f"Missing source workbook: {workbook_path}")
    book = openpyxl.load_workbook(workbook_path, read_only=True, data_only=True)
    sheet = book["Plurality Statement"]
    precincts = defaultdict(lambda: {"dem": 0, "rep": 0, "other": 0})
    membership = defaultdict(dict)
    excluded = defaultdict(lambda: {"dem": 0, "rep": 0, "other": 0})
    county_totals = defaultdict(lambda: {"dem": 0, "rep": 0, "other": 0})
    for precinct_code, _number, contest_title, choice_name, _ballots, votes, _under, _over in list(sheet.values)[1:]:
        code = str(precinct_code or "").strip()
        title = str(contest_title or "").strip()
        choice = str(choice_name or "").strip()
        count = int(votes or 0)
        single = bool(re.fullmatch(r"\d{3}", code))
        for pattern, scope in DISTRICTS:
            match = pattern.match(title)
            if match and single:
                old = membership[code].get(scope)
                if old and old != match.group(1):
                    raise ValueError(f"Precinct {code} appears in multiple {scope} districts")
                membership[code][scope] = match.group(1)
        if title not in CONTESTS:
            continue
        contest, dem_name, rep_name = CONTESTS[title]
        party = "dem" if choice == dem_name else "rep" if choice == rep_name else "other"
        county_totals[contest][party] += count
        target = precincts[(contest, code)] if single else excluded[contest]
        target[party] += count

    if set(county_totals) != {item[0] for item in CONTESTS.values()}:
        raise ValueError("Missing one or more statewide contests")
    for contest, totals in county_totals.items():
        assigned = {party: sum(row[party] for (c, _), row in precincts.items() if c == contest) for party in totals}
        if any(assigned[party] + excluded[contest][party] != totals[party] for party in totals):
            raise ValueError(f"Boulder totals do not reconcile for {contest}")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(("year", "county", "precinct", "precinct_id", "contest", "dem_votes", "rep_votes", "other_votes", "total_votes", "congressional", "state_house", "state_senate", "source_url"))
        for (contest, code), values in sorted(precincts.items()):
            districts = membership[code]
            total = sum(values.values())
            writer.writerow((2026, "Boulder", code, f"08013013{code}", contest,
                             values["dem"], values["rep"], values["other"], total,
                             districts.get("congressional", ""), districts.get("state_house", ""), districts.get("state_senate", ""), SOURCE_URL))
    book.close()
    print(f"Wrote {OUTPUT} with {len(precincts)} precinct-contest rows")
    print(f"Excluded combined precinct groups and STATE bucket: {dict(excluded)}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python scripts/extract_boulder_2026_precincts.py INPUT.xlsx")
    main(Path(sys.argv[1]))
