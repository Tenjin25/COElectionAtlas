"""Normalize Weld's official 2026 General Election Statement of Votes Cast.

Usage: python scripts/extract_weld_2026_precincts.py INPUT.pdf
The PDF was printed December 16, 2026. Its ten-digit precinct IDs encode
congressional, state senate, and state house districts.
"""

import csv
import re
import sys
from pathlib import Path

from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "precinct_2026" / "weld_statewide.csv"
SOURCE_URL = "https://www.weld.gov/files/sharedassets/public/v/1/departments/clerk-and-recorder/documents/elections/2026-general-election-sovc-public.pdf"
# Zero-based page ranges, number of named candidates, number of write-in columns,
# party column indices, and printed county candidate totals.
CONTESTS = (
    ("us_senate", 7, 15, 6, 3, 1, 0, 68938, 73312, 149890),
    ("governor", 23, 31, 7, 0, 1, 0, 68975, 69420, 148671),
    ("secretary_of_state", 31, 39, 5, 0, 0, 1, 67208, 75014, 147672),
    ("treasurer", 39, 47, 4, 0, 0, 1, 65067, 77219, 146899),
    ("attorney_general", 47, 55, 2, 0, 1, 0, 66427, 80969, 147396),
)
ROW = re.compile(r"^(\d{10}|STATE)\s+([\d,]+)\s+\1\s+(.+)$")


def main(path: Path) -> None:
    pdf = PdfReader(path)
    if len(pdf.pages) != 349:
        raise ValueError("Unexpected Weld PDF page count; review the report layout")
    records = []
    precinct_sets = []
    for contest, first, last, candidates, write_ins, dem_idx, rep_idx, expected_dem, expected_rep, expected_total in CONTESTS:
        precincts = {}
        state_votes = None
        for page_index in range(first, last):
            text = pdf.pages[page_index].extract_text() or ""
            if not text.startswith({
                "us_senate": "United States Senator",
                "governor": "Governor / Lieutenant Governor",
                "secretary_of_state": "Secretary of State",
                "treasurer": "State Treasurer",
                "attorney_general": "Attorney General",
            }[contest]):
                raise ValueError(f"Unexpected contest on page {page_index + 1}")
            for line in text.splitlines():
                match = ROW.fullmatch(line.strip())
                if not match:
                    continue
                precinct, cast_text, cells_text = match.groups()
                cells = [int(value.replace(",", "")) for value in cells_text.split()]
                if len(cells) != candidates + 1 + write_ins:
                    raise ValueError(f"Unexpected {contest} row on page {page_index + 1}: {line}")
                votes = cells[:candidates]
                total = cells[candidates]
                if sum(votes) + sum(cells[candidates + 1:]) != total or total > int(cast_text.replace(",", "")):
                    raise ValueError(f"Vote total mismatch in {contest} {precinct}")
                dem, rep = votes[dem_idx], votes[rep_idx]
                result = (dem, rep, total - dem - rep, total)
                if precinct == "STATE":
                    if state_votes is not None:
                        raise ValueError(f"Duplicate STATE bucket in {contest}")
                    state_votes = result
                else:
                    if precinct in precincts:
                        raise ValueError(f"Duplicate {contest} precinct {precinct}")
                    precincts[precinct] = result
        if state_votes is None:
            raise ValueError(f"Missing STATE bucket in {contest}")
        precinct_sets.append(set(precincts))
        county = [sum(values[i] for values in precincts.values()) + state_votes[i] for i in range(4)]
        if county[0] != expected_dem or county[1] != expected_rep or county[3] != expected_total:
            raise ValueError(f"Printed county totals mismatch for {contest}: {county}")
        print(f"{contest}: {sum(values[3] for values in precincts.values())} precinct votes; {state_votes[3]} STATE votes excluded")
        for precinct, (dem, rep, other, total) in precincts.items():
            records.append((2026, "Weld", precinct, precinct, contest, dem, rep, other, total,
                            str(int(precinct[0])), str(int(precinct[3:5])), str(int(precinct[1:3])), SOURCE_URL))
    if any(items != precinct_sets[0] for items in precinct_sets[1:]):
        raise ValueError("Statewide contests have different precinct sets")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(("year", "county", "precinct", "precinct_id", "contest", "dem_votes", "rep_votes", "other_votes", "total_votes", "congressional", "state_house", "state_senate", "source_url"))
        writer.writerows(sorted(records, key=lambda row: (row[4], row[2])))
    print(f"Wrote {len(records)} rows from {len(precinct_sets[0])} precincts")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
