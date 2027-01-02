"""Build 2026 statewide race district slices from Colorado Political Data exports.

The source's district totals are sums of its 2026 precinct rows on the current
congressional and legislative plans. Countywide STATE buckets are not assigned.
"""

import csv
import gzip
import json
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

from apply_nc_party_colors import color_for_row


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "precinct_2026"
DISTRICT_ROWS = SOURCE / "cpd_2026_general_district.csv"
PRECINCT_ROWS = SOURCE / "cpd_2026_general_precinct.csv.gz"
OUTPUT = ROOT / "data" / "district_contests"
MANIFEST = OUTPUT / "manifest.json"

CONTESTS = {
    "Governor / Lieutenant Governor": ("governor", "Phil Weiser", "Victor Marx"),
    "United States Senator": ("us_senate", "John Hickenlooper", "Mark Baisley"),
    "Secretary of State": ("secretary_of_state", "Amanda Gonzalez", "James Wiley"),
    "State Treasurer": ("treasurer", "Jeff Bridges", "Kevin Grantham"),
    "Attorney General": ("attorney_general", "Jena Griswold", "Michael J. Allen"),
}
SCOPES = {"congressional": 8, "state_house": 65, "state_senate": 35}
SOURCE_URL = "https://coloradopoliticaldata.com/data/"


def votes(value):
    number = Decimal(value)
    if number < 0 or number != int(number):
        raise ValueError(f"Expected a nonnegative whole vote count: {value}")
    return int(number)


def main():
    precinct_totals = Counter()
    excluded = Counter()
    counties = defaultdict(set)
    with gzip.open(PRECINCT_ROWS, "rt", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["election_id"] != "2026-general" or row["contest"] not in CONTESTS:
                raise ValueError("Unexpected precinct source row")
            contest = CONTESTS[row["contest"]][0]
            count = votes(row["votes"])
            counties[contest].add(row["county"])
            if row["precinct"].startswith("STATE"):
                excluded[contest] += count
            else:
                precinct_totals[contest] += count

    grouped = defaultdict(lambda: defaultdict(Counter))
    with DISTRICT_ROWS.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["election_id"] != "2026-general" or row["contest"] not in CONTESTS:
                raise ValueError("Unexpected district source row")
            scope = row["chamber"]
            if scope not in SCOPES or row["party"] not in {"DEM", "REP", "OTH"}:
                raise ValueError(f"Unexpected scope or party: {row}")
            contest = CONTESTS[row["contest"]][0]
            district = str(int(row["district"]))
            grouped[(scope, contest)][district][row["party"]] += votes(row["votes"])

    expected_keys = {(scope, item[0]) for scope in SCOPES for item in CONTESTS.values()}
    if set(grouped) != expected_keys:
        raise ValueError("Missing 2026 scope/contest combinations")

    entries = []
    for (scope, contest), districts in sorted(grouped.items()):
        if len(districts) != SCOPES[scope] or set(districts) != {str(i) for i in range(1, SCOPES[scope] + 1)}:
            raise ValueError(f"Incomplete districts for {scope} {contest}")
        if len(counties[contest]) != 64:
            raise ValueError(f"Incomplete counties for {contest}")
        total = sum(sum(parties.values()) for parties in districts.values())
        if total != precinct_totals[contest]:
            raise ValueError(f"District and precinct totals differ for {scope} {contest}: {total} != {precinct_totals[contest]}")
        _, dem_candidate, rep_candidate = next(item for item in CONTESTS.values() if item[0] == contest)
        results = {}
        for district, parties in sorted(districts.items(), key=lambda item: int(item[0])):
            dem = parties["DEM"]
            rep = parties["REP"]
            other = parties["OTH"]
            cast = dem + rep + other
            margin = rep - dem
            winner = "REP" if margin > 0 else "DEM" if margin < 0 else "TIE"
            results[district] = {
                "dem_votes": dem,
                "rep_votes": rep,
                "other_votes": other,
                "total_votes": cast,
                "dem_candidate": dem_candidate,
                "rep_candidate": rep_candidate,
                "margin": margin,
                "margin_pct": margin / cast * 100 if cast else 0,
                "winner": winner,
            }
            results[district]["color"] = color_for_row(results[district])
        filename = f"{scope}_{contest}_2026.json"
        payload = {
            "year": 2026,
            "scope": scope,
            "contest_type": contest,
            "meta": {
                "source": "Colorado Political Data 2026 precinct and district exports, from Colorado Secretary of State Clarity ENR #127407",
                "source_url": SOURCE_URL,
                "district_source_url": SOURCE_URL + "district_results.csv",
                "precinct_source_url": SOURCE_URL + "results_precinct.csv.gz",
                "source_retrieved": "2026-11-25",
                "coverage": "64 counties; only votes reported in precincts are assigned to districts",
                "countywide_unassigned_votes": excluded[contest],
            },
            "general": {"results": results},
        }
        (OUTPUT / filename).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        entries.append({"year": 2026, "scope": scope, "contest_type": contest, "file": filename,
                        "rows": len(results), "major_party_contested": True})

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    manifest["files"] = [entry for entry in manifest["files"] if entry["year"] != 2026 or (entry["scope"], entry["contest_type"]) not in expected_keys]
    manifest["files"].extend(entries)
    manifest["files"].sort(key=lambda entry: (entry["scope"], entry["contest_type"], entry["year"]))
    MANIFEST.write_text(json.dumps(manifest, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"Wrote {len(entries)} district slices: 8 congressional, 65 House and 35 Senate districts per race")
    for contest in CONTESTS.values():
        print(f"{contest[0]}: {precinct_totals[contest[0]]:,} assigned; {excluded[contest[0]]:,} countywide votes unassigned")


if __name__ == "__main__":
    main()
