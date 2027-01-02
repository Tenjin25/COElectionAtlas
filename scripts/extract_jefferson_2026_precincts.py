"""Normalize Jefferson County's official 2026 final precinct statement.

Usage: python scripts/extract_jefferson_2026_precincts.py INPUT.pdf
The PDF has fixed page ranges for the five statewide races. Its ten-digit
precinct codes encode the current congressional and state legislative districts.
"""

import csv
import contextlib
import io
import re
import sys
from pathlib import Path

from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "precinct_2026" / "jefferson_statewide.csv"
SOURCE_URL = "https://www.jeffco.us/DocumentCenter/View/59754/StatementOfVotesCastRPT_FinalRedacted-PDF"
# Zero-based page ranges; county vote totals are printed on the final pages.
CONTESTS = (
    ("us_senate", 9, 39, "rep", 197359, 96761, 310441),
    ("governor", 66, 86, "rep", 199897, 89161, 308428),
    ("secretary_of_state", 86, 106, "dem", 195342, 101668, 306546),
    ("treasurer", 106, 126, "dem", 187730, 107991, 304174),
    ("attorney_general", 126, 146, "rep", 188557, 117366, 305923),
)
ROW = re.compile(
    r"^(\d{10}|STATE)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+\1\s+([\d,]+)\s+([\d,]+)(?:\s+([\d,]+))?\s*$"
)


def number(value):
    return int(value.replace(",", ""))


def main(path):
    pdf = PdfReader(path)
    if len(pdf.pages) != 1115:
        raise ValueError("Unexpected Jefferson PDF page count; review the report layout")
    records = []
    precinct_sets = []
    for contest, first, last, first_party, expected_dem, expected_rep, printed_total in CONTESTS:
        precincts = {}
        state_votes = None
        for page_index in range(first, last):
            with contextlib.redirect_stderr(io.StringIO()):
                layout = pdf.pages[page_index].extract_text(extraction_mode="layout") or ""
            for line in layout.splitlines():
                if not line.startswith((*tuple("0123456789"), "STATE")):
                    continue
                match = ROW.fullmatch(line.strip())
                if not match:
                    continue
                precinct, cast, _registered, under, over, candidate_1, candidate_2, printed_row_total = match.groups()
                if precinct in precincts or (precinct == "STATE" and state_votes is not None):
                    raise ValueError(f"Duplicate {contest} precinct {precinct}")
                total = number(cast) - number(under) - number(over)
                first_votes, second_votes = number(candidate_1), number(candidate_2)
                dem, rep = (first_votes, second_votes) if first_party == "dem" else (second_votes, first_votes)
                other = total - dem - rep
                if other < 0 or (printed_row_total is not None and number(printed_row_total) != total):
                    raise ValueError(f"Candidate votes exceed total: {contest} {precinct}")
                if precinct == "STATE":
                    state_votes = (dem, rep, other, total)
                else:
                    precincts[precinct] = (dem, rep, other, total)
        if len(precincts) != 298:
            raise ValueError(f"Expected 298 precincts for {contest}; got {len(precincts)}")
        precinct_sets.append(set(precincts))
        if state_votes is None:
            raise ValueError(f"Missing STATE bucket for {contest}")
        assigned_total = sum(values[3] for values in precincts.values())
        if (assigned_total + state_votes[3] != printed_total or
                sum(values[0] for values in precincts.values()) + state_votes[0] != expected_dem or
                sum(values[1] for values in precincts.values()) + state_votes[1] != expected_rep):
            raise ValueError(f"Printed county candidate totals mismatch for {contest}")
        print(f"{contest}: {assigned_total} precinct votes; {printed_total - assigned_total} STATE votes excluded")
        for precinct, (dem, rep, other, total) in precincts.items():
            # Colorado Revised Statutes 1-5-101.5: digit 1 = congressional;
            # digits 2-3 = state senate; digits 4-5 = state house.
            records.append((2026, "Jefferson", precinct, precinct, contest,
                            dem, rep, other, total, str(int(precinct[0])),
                            str(int(precinct[3:5])), str(int(precinct[1:3])), SOURCE_URL))
    if any(precincts != precinct_sets[0] for precincts in precinct_sets[1:]):
        raise ValueError("Statewide contests have different precinct sets")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(("year", "county", "precinct", "precinct_id", "contest", "dem_votes", "rep_votes", "other_votes", "total_votes", "congressional", "state_house", "state_senate", "source_url"))
        writer.writerows(sorted(records, key=lambda row: (row[4], row[2])))
    print(f"Wrote {len(records)} rows")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
