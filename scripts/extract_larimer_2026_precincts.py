"""Normalize Larimer County's official 2026 precinct workbook.

Usage: python scripts/extract_larimer_2026_precincts.py INPUT.xlsx
Five privacy-suppressed precincts and the non-geographic STATE row are excluded.
"""

import csv
import re
import sys
from pathlib import Path

import openpyxl


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "precinct_2026" / "larimer_statewide.csv"
SOURCE_URL = "https://www.larimer.gov/sites/default/files/2026gestatement-votes-castfinal-official.xlsx"
SHEETS = {
    "US Senate": "us_senate",
    "Governor": "governor",
    "SOS": "secretary_of_state",
    "State Treasurer": "treasurer",
    "AG": "attorney_general",
}
HEADER = ("year", "county", "precinct", "precinct_id", "contest", "dem_votes",
          "rep_votes", "other_votes", "total_votes", "congressional", "state_house",
          "state_senate", "source_url")


def main(path):
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    records = []
    precinct_sets = []
    suppressed_sets = []
    for sheet_name, contest in SHEETS.items():
        rows = book[sheet_name].values
        next(rows)  # Report metadata
        next(rows)  # Contest title
        columns = next(rows)
        total_col = columns.index("Total Votes")
        dem_col = next(i for i, value in enumerate(columns[:total_col])
                       if value and "(DEM)" in value)
        rep_col = next(i for i, value in enumerate(columns[:total_col])
                       if value and "(REP)" in value)
        precincts = {}
        suppressed = set()
        state = county_total = None
        for row in rows:
            code = str(row[0] or "").strip()
            if not (re.fullmatch(r"\d{10}", code) or code in ("STATE", "County - Total")):
                continue
            if row[3] == "****":
                if not re.fullmatch(r"\d{10}", code):
                    raise ValueError(f"Unexpected suppression: {sheet_name} {code}")
                suppressed.add(code)
                continue
            values = [int(value or 0) for value in row[3:total_col]]
            write_ins = sum(int(row[i] or 0) for i, name in enumerate(columns)
                            if i > total_col and name and "Qualified Write In" in name)
            total = int(row[total_col] or 0)
            if sum(values) + write_ins != total:
                raise ValueError(f"Candidate sum mismatch: {sheet_name} {code}")
            dem, rep = int(row[dem_col] or 0), int(row[rep_col] or 0)
            votes = (dem, rep, total - dem - rep, total)
            if code == "STATE":
                state = votes
            elif code == "County - Total":
                county_total = votes
            else:
                if code in precincts:
                    raise ValueError(f"Duplicate precinct: {sheet_name} {code}")
                precincts[code] = votes
        if len(precincts) != 155 or len(suppressed) != 5 or state is None or county_total is None:
            raise ValueError(f"Unexpected precinct layout: {sheet_name}")
        precinct_sets.append(set(precincts))
        suppressed_sets.append(suppressed)
        visible_total = sum(v[3] for v in precincts.values())
        withheld = county_total[3] - state[3] - visible_total
        if not 0 <= withheld <= 10 * len(suppressed):
            raise ValueError(f"Suppressed vote total out of range: {sheet_name}: {withheld}")
        print(f"{contest}: {visible_total} precinct votes; {state[3]} STATE and "
              f"{withheld} suppressed precinct votes excluded")
        for code, (dem, rep, other, total) in precincts.items():
            records.append((2026, "Larimer", code, code, contest, dem, rep, other, total,
                            str(int(code[0])), str(int(code[3:5])), str(int(code[1:3])),
                            SOURCE_URL))
    if any(codes != precinct_sets[0] for codes in precinct_sets[1:]) or any(
            codes != suppressed_sets[0] for codes in suppressed_sets[1:]):
        raise ValueError("Statewide contests have inconsistent precinct sets")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(HEADER)
        writer.writerows(sorted(records, key=lambda row: (row[4], row[2])))
    print(f"Wrote {len(records)} rows to {OUTPUT}")
    book.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]))
