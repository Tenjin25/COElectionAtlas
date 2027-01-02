"""Replace election-night county slices with canvassed 2026 candidate totals.

The filtered Colorado Political Data precinct export mirrors county Clarity
results retrieved November 25, after county canvasses. Colorado certified the
statewide election November 27. Both precinct and STATE buckets are included.
"""

import csv
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path

from apply_nc_party_colors import color_for_row
from build_2026_statewide_district_contests import CONTESTS


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "precinct_2026" / "cpd_2026_general_precinct.csv.gz"
OUTPUT = ROOT / "data" / "contests"
MANIFEST = OUTPUT / "manifest.json"
CERTIFICATION_URL = "https://www.sos.state.co.us/pubs/newsRoom/pressReleases/2026/PR20261127GeneralCertified.html"
SOURCE_URL = "https://coloradopoliticaldata.com/data/results_precinct.csv.gz"


def main():
    grouped = defaultdict(lambda: defaultdict(Counter))
    with gzip.open(SOURCE, "rt", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["election_id"] != "2026-general" or row["contest"] not in CONTESTS:
                raise ValueError(f"Unexpected source row: {row}")
            contest, _, _ = CONTESTS[row["contest"]]
            count = int(row["votes"])
            if count < 0:
                raise ValueError(f"Negative vote count: {row}")
            grouped[contest][row["county"]][(row["choice"], row["party"].upper())] += count

    if set(grouped) != {entry[0] for entry in CONTESTS.values()}:
        raise ValueError("Missing statewide contest")
    entries = []
    for source_contest, (contest, dem_name, rep_name) in CONTESTS.items():
        counties = grouped[contest]
        if len(counties) != 64:
            raise ValueError(f"{contest}: expected 64 counties, found {len(counties)}")
        rows = []
        for county, candidates in sorted(counties.items()):
            party_votes = Counter()
            for (name, party), count in candidates.items():
                party_votes[party if party in {"DEM", "REP"} else "OTHER"] += count
            dem, rep, other = (party_votes[party] for party in ("DEM", "REP", "OTHER"))
            total = dem + rep + other
            margin = rep - dem
            row = {
                "county": county,
                "dem_votes": dem,
                "rep_votes": rep,
                "other_votes": other,
                "total_votes": total,
                "dem_candidate": dem_name,
                "rep_candidate": rep_name,
                "margin": margin,
                "margin_pct": margin / (dem + rep) * 100 if dem + rep else 0,
                "winner": "REP" if margin > 0 else "DEM" if margin < 0 else "TIE",
            }
            row["color"] = color_for_row(row)
            rows.append(row)
        filename = f"{contest}_2026.json"
        payload = {
            "meta": {
                "year": 2026,
                "contest_type": contest,
                "geography": "county",
                "status": "certified",
                "certification_date": "2026-11-27",
                "source": "Colorado Political Data precinct export of Colorado Secretary of State county Clarity results",
                "source_url": SOURCE_URL,
                "source_retrieved": "2026-11-25",
                "certification_url": CERTIFICATION_URL,
                "includes_countywide_buckets": True,
            },
            "rows": rows,
        }
        (OUTPUT / filename).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        entries.append({
            "year": 2026,
            "contest_type": contest,
            "file": filename,
            "rows": 64,
            "major_party_contested": True,
            "geography": "county",
            "status": "certified",
            "certification_date": "2026-11-27",
        })
        print(contest, sum(row["total_votes"] for row in rows))

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    keys = {entry["contest_type"] for entry in entries}
    manifest["files"] = [entry for entry in manifest["files"]
                         if entry["year"] != 2026 or entry["contest_type"] not in keys] + entries
    manifest["files"].sort(key=lambda entry: (entry["contest_type"], entry["year"]))
    MANIFEST.write_text(json.dumps(manifest, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
