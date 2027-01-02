"""Download and normalize Montrose County's official 2026 precinct CSVs.

Usage: python scripts/extract_montrose_2026_precincts.py
The county ElectionStats database provides a separate precinct CSV for each
contest. Its STATE row is non-geographic and excluded from district totals.
"""

import csv
import io
import re
from pathlib import Path
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "precinct_2026" / "montrose_statewide.csv"
BASE = "https://electionstats.montrosecounty.net/eng/contests"
CONTESTS = {
    "us_senate": (1132, "John Hickenlooper", "Mark Baisley"),
    "governor": (1134, "Phil Weiser", "Victor Marx"),
    "secretary_of_state": (1135, "Amanda Gonzalez", "James Wiley"),
    "treasurer": (1136, "Jeff Bridges", "Kevin Grantham"),
    "attorney_general": (1137, "Jena Griswold", "Michael J. Allen"),
}
FIELDNAMES = ("year", "county", "precinct", "precinct_id", "contest", "dem_votes",
              "rep_votes", "other_votes", "total_votes", "congressional", "state_house",
              "state_senate", "source_url")


def number(value):
    return int(value.replace(",", ""))


def main():
    output = []
    precinct_sets = []
    for contest, (contest_id, dem_name, rep_name) in CONTESTS.items():
        page_url = f"{BASE}/view/{contest_id}"
        csv_url = f"{BASE}/download/{contest_id}/show_granularity_dt_id:7/.csv"
        with urlopen(page_url, timeout=30) as response:
            page = response.read().decode("utf-8")
        if '"is_official":"1"' not in page or '"status":"published"' not in page:
            raise ValueError(f"Contest is not marked published and official: {page_url}")
        with urlopen(csv_url, timeout=30) as response:
            reader = csv.DictReader(io.StringIO(response.read().decode("utf-8-sig")))
            fields = reader.fieldnames
            rows = list(reader)
        dem_col = next(field for field in fields if field.startswith(dem_name))
        rep_col = next(field for field in fields if field.startswith(rep_name))
        candidate_cols = fields[1:fields.index("Total Votes Cast")]
        precincts = {}
        special = {}
        for row in rows:
            code = row["Precinct"].strip()
            values = [number(row[field]) for field in candidate_cols]
            total = number(row["Total Votes Cast"])
            if sum(values) != total:
                raise ValueError(f"Candidate sum mismatch: {contest} {code}")
            votes = (number(row[dem_col]), number(row[rep_col]),
                     total - number(row[dem_col]) - number(row[rep_col]), total)
            if code in ("Totals", "STATE"):
                special[code] = votes
            elif re.fullmatch(r"\d{10}", code):
                if code in precincts:
                    raise ValueError(f"Duplicate precinct: {contest} {code}")
                precincts[code] = votes
            else:
                raise ValueError(f"Unexpected precinct: {contest} {code}")
        if len(precincts) != 21 or set(special) != {"Totals", "STATE"}:
            raise ValueError(f"Unexpected precinct layout: {contest}")
        precinct_sets.append(set(precincts))
        reconciled = tuple(sum(v[i] for v in precincts.values()) + special["STATE"][i]
                           for i in range(4))
        if reconciled != special["Totals"]:
            raise ValueError(f"County total mismatch: {contest}")
        print(f"{contest}: {sum(v[3] for v in precincts.values())} precinct votes; "
              f"{special['STATE'][3]} STATE votes excluded")
        for code, (dem, rep, other, total) in precincts.items():
            output.append((2026, "Montrose", code, code, contest, dem, rep, other, total,
                           str(int(code[0])), str(int(code[3:5])), str(int(code[1:3])),
                           page_url))
    if any(precincts != precinct_sets[0] for precincts in precinct_sets[1:]):
        raise ValueError("Statewide contests have different precinct sets")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(FIELDNAMES)
        writer.writerows(sorted(output, key=lambda row: (row[4], row[2])))
    print(f"Wrote {len(output)} rows to {OUTPUT}")


if __name__ == "__main__":
    main()
