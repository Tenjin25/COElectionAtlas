"""Normalize Adams County's official 2026 precinct Statement of Votes.

Usage: python scripts/extract_adams_2026_precincts.py INPUT.xlsx
The county's three redacted precincts are merged into named recipient precincts.
When a merge crosses a House boundary, that recipient's House assignment is
marked UNASSIGNED so the aggregator does not guess from the old crosswalk.
"""

import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

import openpyxl


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "precinct_2026" / "adams_statewide.csv"
SOURCE_URL = "https://adamscountyco.gov/wp-content/uploads/2026/11/Adams-2026-General-SOVC_redacted.xlsx"
SHEETS = {
    "Senator": ("us_senate", "John Hickenlooper", "Mark Baisley"),
    "Governor": ("governor", "Phil Weiser / Lesley Dahlkemper", "Victor Marx / George Washington Markert"),
    "SOS": ("secretary_of_state", "Amanda Gonzalez", "James Wiley"),
    "Treasurer": ("treasurer", "Jeff Bridges", "Kevin Grantham"),
    "Attorney General": ("attorney_general", "Jena Griswold", "Michael J. Allen"),
}
DISTRICT_SHEETS = (("CD-", "congressional"), ("State Rep-", "state_house"), ("State Senate-", "state_senate"))


def clean(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def main(path):
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    membership = defaultdict(dict)
    for sheet in book:
        for prefix, scope in DISTRICT_SHEETS:
            if not sheet.title.startswith(prefix):
                continue
            district = sheet.title[len(prefix):]
            for row in list(sheet.values)[3:]:
                precinct = clean(row[0])
                if not re.fullmatch(r"\d{3}", precinct):
                    continue
                previous = membership[precinct].get(scope)
                if previous and previous != district:
                    raise ValueError(f"Multiple {scope} districts for {precinct}")
                membership[precinct][scope] = district

    records = []
    redactions = {}
    for sheet_name, (contest, dem_name, rep_name) in SHEETS.items():
        rows = list(book[sheet_name].values)
        headers = [clean(value).split(" (")[0] for value in rows[2]]
        total_index = headers.index("Total Votes")
        dem_index, rep_index = (next(i for i, h in enumerate(headers) if h == name)
                                for name in (dem_name, rep_name))
        actual = {"dem": 0, "rep": 0, "other": 0}
        excluded = {"dem": 0, "rep": 0, "other": 0}
        printed_total = None
        for row in rows[3:]:
            precinct = clean(row[0])
            if precinct == "Total":
                printed_total = int(row[total_index])
                continue
            if not (re.fullmatch(r"\d{3}", precinct) or precinct == "STATE"):
                continue
            if isinstance(row[3], str) and "redacted, added to" in row[3]:
                recipient = re.search(r"added to (\d{3})", row[3]).group(1)
                old = redactions.get(precinct)
                if old and old != recipient:
                    raise ValueError(f"Inconsistent redaction for {precinct}")
                redactions[precinct] = recipient
                continue
            dem = int(row[dem_index] or 0)
            rep = int(row[rep_index] or 0)
            total = int(row[total_index] or 0)
            other = total - dem - rep
            candidate_columns = [i for i in range(5, len(headers)) if i != total_index and headers[i]]
            if other < 0 or sum(int(row[i] or 0) for i in candidate_columns) != total:
                raise ValueError(f"Candidate total mismatch: {sheet_name} {precinct}")
            target = excluded if precinct == "STATE" else actual
            for party, votes in (("dem", dem), ("rep", rep), ("other", other)):
                target[party] += votes
            if precinct != "STATE":
                records.append((precinct, contest, dem, rep, other, total))
        if printed_total is None or sum(actual.values()) + sum(excluded.values()) != printed_total:
            raise ValueError(f"Printed county total mismatch: {sheet_name}")
        print(f"{contest}: {sum(actual.values())} precinct votes; {sum(excluded.values())} STATE votes excluded")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(("year", "county", "precinct", "precinct_id", "contest", "dem_votes", "rep_votes", "other_votes", "total_votes", "congressional", "state_house", "state_senate", "source_url"))
        for precinct, contest, dem, rep, other, total in sorted(records):
            districts = membership[precinct].copy()
            for donor, recipient in redactions.items():
                if recipient != precinct:
                    continue
                for scope in ("congressional", "state_house", "state_senate"):
                    if donor in membership and membership[donor].get(scope) != districts.get(scope):
                        districts[scope] = "UNASSIGNED"
            writer.writerow((2026, "Adams", precinct, f"08001001{precinct}", contest,
                             dem, rep, other, total, districts.get("congressional", ""),
                             districts.get("state_house", ""), districts.get("state_senate", ""), SOURCE_URL))
    print(f"Wrote {len(records)} rows; redactions: {redactions}")
    book.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]))
