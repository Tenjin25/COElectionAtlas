"""Normalize El Paso County's final official 2026 precinct workbook.

Usage: python scripts/extract_el_paso_2026_precincts.py INPUT.xlsx
The source's ten-digit precinct numbers encode the current federal and state
legislative districts. The non-geographic STATE row is excluded.
"""

import csv
import re
import sys
from pathlib import Path

import openpyxl


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "precinct_2026" / "el_paso_statewide.csv"
SOURCE_URL = "https://docs.google.com/spreadsheets/d/121olmWH32V3_L5fwXYXX-gk5I8hiqaYR/edit"
SHEETS = {
    "US Senator": ("us_senate", 8, 6),
    "Governor": ("governor", 8, 6),
    "SOS": ("secretary_of_state", 6, 8),
    "State Treasurer": ("treasurer", 6, 8),
    "Attorney General": ("attorney_general", 8, 6),
}


def main(path):
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    records = []
    precinct_sets = []
    for sheet_name, (contest, dem_col, rep_col) in SHEETS.items():
        rows = list(book[sheet_name].values)
        total_col = next(i for i, value in enumerate(rows[1]) if str(value or "").strip() == "Total Votes")
        precincts = {}
        state_votes = None
        printed = None
        for row in rows[2:]:
            precinct = str(row[0] or "").strip()
            if not (re.fullmatch(r"\d{10}", precinct) or precinct in ("STATE", "County - Total")):
                continue
            dem, rep, total = (int(row[i] or 0) for i in (dem_col, rep_col, total_col))
            cast, under, over = (int(row[i] or 0) for i in (1, 4, 5))
            other = total - dem - rep
            if other < 0 or cast - under - over != total:
                raise ValueError(f"Vote total mismatch: {sheet_name} {precinct}")
            values = (dem, rep, other, total)
            if precinct == "STATE":
                state_votes = values
            elif precinct == "County - Total":
                printed = values
            else:
                if precinct in precincts:
                    raise ValueError(f"Duplicate {contest} precinct {precinct}")
                precincts[precinct] = values
        if len(precincts) != 334 or state_votes is None or printed is None:
            raise ValueError(f"Unexpected report layout for {sheet_name}: {len(precincts)} precincts")
        precinct_sets.append(set(precincts))
        totals = tuple(sum(values[i] for values in precincts.values()) + state_votes[i] for i in range(4))
        if totals != printed:
            raise ValueError(f"Printed county totals do not reconcile for {sheet_name}: {totals} != {printed}")
        print(f"{contest}: {totals[3] - state_votes[3]} precinct votes; {state_votes[3]} STATE votes excluded")
        for precinct, (dem, rep, other, total) in precincts.items():
            records.append((2026, "El Paso", precinct, precinct, contest, dem, rep, other, total,
                            str(int(precinct[0])), str(int(precinct[3:5])), str(int(precinct[1:3])), SOURCE_URL))
    if any(precincts != precinct_sets[0] for precincts in precinct_sets[1:]):
        raise ValueError("Statewide contests have different precinct sets")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(("year", "county", "precinct", "precinct_id", "contest", "dem_votes", "rep_votes", "other_votes", "total_votes", "congressional", "state_house", "state_senate", "source_url"))
        writer.writerows(sorted(records, key=lambda row: (row[4], row[2])))
    print(f"Wrote {len(records)} rows")
    book.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]))
