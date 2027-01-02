"""Extract the five statewide races from Douglas County's official precinct PDF.

Usage: python scripts/extract_douglas_2026_precincts.py INPUT.pdf
The output is an intermediate precinct file for district aggregation, not a
complete statewide election result.
"""

import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

import pdfplumber


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "precinct_2026" / "douglas_statewide.csv"
SOURCE_URL = "https://www.douglasco.gov/documents/2026-general-election-official-results-by-precinct.pdf/"

# The PDF lays wide candidate tables across consecutive page groups. These
# headers identify the candidate columns on each half of a race's table.
GROUPS = {
    "United States Senator": (
        ("Mark Baisley", "us_senate", ("rep", "dem", "other", "other", "other")),
        ("Adam Withrow", "us_senate", ("other", "other")),
    ),
    "Governor": (
        ("Victor Marx", "governor", ("rep", "dem", "other", "other", "other")),
        ("Erik Underwood", "governor", ("other", "other")),
    ),
    "Secretary of State": (
        ("James Wiley", "secretary_of_state", ("dem", "rep", "other", "other", "other")),
    ),
    "State Treasurer": (
        ("Jeff Bridges", "treasurer", ("dem", "rep", "other", "other")),
    ),
    "Attorney General": (
        ("Michael J. Allen", "attorney_general", ("rep", "dem")),
    ),
}
ROW = re.compile(r"^Precinct\s+(\d+|STATE)\s+(\d+)\s+(.+)$")
PAIR = re.compile(r"(\d+)\s+\d+(?:\.\d+)?%")
TOTAL = re.compile(r"^Total\s+(\d+)\s+(.+)$")
DISTRICT_RACES = (
    (re.compile(r"^Representative to the United States Congress - District (\d+) \(Vote for 1\)"), "congressional"),
    (re.compile(r"^State Representative - District (\d+) \(Vote for 1\)"), "state_house"),
    (re.compile(r"^State Senator - District (\d+) \(Vote for 1\)"), "state_senate"),
)


def main(pdf_path: Path) -> None:
    if not pdf_path.is_file():
        raise SystemExit(f"Missing source PDF: {pdf_path}")
    precincts = defaultdict(lambda: {"dem": 0, "rep": 0, "other": 0})
    reported = {}
    seen = set()
    district_membership = defaultdict(dict)
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            lines = text.splitlines()
            for pattern, scope in DISTRICT_RACES:
                district = next((m.group(1) for line in lines[:10] if (m := pattern.match(line))), None)
                if district:
                    for line in lines:
                        row = ROW.match(line)
                        if not row or row.group(1) == "STATE":
                            continue
                        precinct = row.group(1)
                        old = district_membership[precinct].get(scope)
                        if old and old != district:
                            raise ValueError(f"Precinct {precinct} appears in multiple {scope} districts: {old}, {district}")
                        district_membership[precinct][scope] = district
            title = next((name for name in GROUPS if f"{name} (Vote for 1)" in text), None)
            if not title:
                continue
            header = " ".join(lines[:10])
            group = next((g for g in GROUPS[title] if g[0] in header), None)
            if not group:
                continue  # The continuation contains only over/under votes.
            marker, contest, parties = group
            for line in lines:
                match = ROW.match(line)
                total = TOTAL.match(line)
                if not match and not total:
                    continue
                precinct = match.group(1) if match else "TOTAL"
                vote_count = int(match.group(2) if match else total.group(1))
                remainder = match.group(3) if match else total.group(2)
                votes = [int(x) for x in PAIR.findall(remainder)]
                if len(votes) != len(parties):
                    raise ValueError(f"Unexpected columns on PDF page {page.page_number}: {line}")
                key = (contest, precinct, marker)
                if key in seen:
                    raise ValueError(f"Duplicate precinct/group: {key}")
                seen.add(key)
                if precinct == "TOTAL":
                    reported[(contest, marker)] = (vote_count, votes)
                    continue
                bucket = precincts[(contest, precinct)]
                for party, value in zip(parties, votes):
                    bucket[party] += value
                bucket.setdefault("group_votes", {})[marker] = votes
                bucket.setdefault("group_total", {})[marker] = vote_count

    for title, groups in GROUPS.items():
        contest = groups[0][1]
        ids = {precinct for race, precinct in precincts if race == contest}
        if not ids or "STATE" not in ids:
            raise ValueError(f"Incomplete precinct coverage for {contest}")
        for marker, _, parties in groups:
            rows = [precincts[(contest, precinct)] for precinct in ids]
            if any(marker not in row["group_votes"] for row in rows):
                raise ValueError(f"Missing {marker} page group for {contest}")
            expected = reported.get((contest, marker))
            if not expected:
                raise ValueError(f"Missing official total for {contest} / {marker}")
            actual = [sum(row["group_votes"][marker][i] for row in rows) for i in range(len(parties))]
            if actual != expected[1]:
                raise ValueError(f"Official totals do not reconcile for {contest} / {marker}: {actual} != {expected[1]}")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(("year", "county", "precinct", "precinct_id", "contest", "dem_votes", "rep_votes", "other_votes", "total_votes", "congressional", "state_house", "state_senate", "source_url"))
        for (contest, precinct), values in sorted(precincts.items()):
            if precinct == "STATE":
                continue  # Countywide-only bucket cannot be placed in a district.
            total = values["dem"] + values["rep"] + values["other"]
            districts = district_membership[precinct]
            writer.writerow((2026, "Douglas", precinct, f"08035035{int(precinct):03d}", contest,
                             values["dem"], values["rep"], values["other"], total,
                             districts.get("congressional", ""), districts.get("state_house", ""), districts.get("state_senate", ""), SOURCE_URL))
    print(f"Wrote {OUTPUT} with {sum(p != 'STATE' for _, p in precincts)} precinct-contest rows")
    print("Excluded the PDF's non-geographic STATE bucket from district assignment")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python scripts/extract_douglas_2026_precincts.py INPUT.pdf")
    main(Path(sys.argv[1]))
