"""Aggregate available official 2026 county precinct returns by district.

The outputs are explicitly partial and are not added to the atlas's complete
district contest manifest. Districts identified by 2026 county ballot contests
or encoded in official ten-digit precinct numbers are assigned.
"""

import csv
import json
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "data" / "precinct_2026"
REPORTS = ROOT / "data" / "reports"
SCOPES = ("congressional", "state_house", "state_senate")


def main():
    paths = sorted(SOURCES.glob("*_statewide.csv"))
    if not paths:
        raise SystemExit("No normalized county precinct files found")
    records = []
    for path in paths:
        with path.open(newline="", encoding="utf-8-sig") as handle:
            records.extend(csv.DictReader(handle))
    unique = {(row["county"], row["precinct"], row["contest"]) for row in records}
    if len(unique) != len(records):
        raise ValueError("Duplicate county, precinct, contest rows")

    aggregates = defaultdict(lambda: {"dem": 0.0, "rep": 0.0, "other": 0.0, "source_precincts": set(), "counties": set(), "methods": set()})
    coverage = defaultdict(lambda: {"source_votes": 0, "assigned_votes": 0.0, "unassigned_votes": 0, "direct_votes": 0, "source_precincts": set(), "assigned_precincts": set(), "unassigned_precincts": set()})
    for row in records:
        values = {party: int(row[f"{party}_votes"]) for party in ("dem", "rep", "other")}
        total = sum(values.values())
        if total != int(row["total_votes"]):
            raise ValueError(f"Vote sum mismatch in {row['county']} {row['precinct']} {row['contest']}")
        for scope in SCOPES:
            key = (scope, row["contest"])
            cov = coverage[key]
            precinct_key = (row["county"], row["precinct"])
            cov["source_votes"] += total
            cov["source_precincts"].add(precinct_key)
            direct = row[scope].strip()
            if direct and direct != "UNASSIGNED":
                targets = [(str(int(direct)), 1.0)]
                method = "precinct_code" if row["county"] in ("El Paso", "Jefferson", "Larimer", "Montrose", "Weld") else "ballot_contest"
                cov["direct_votes"] += total
            else:
                targets = []
                method = "unassigned"
            if not targets:
                cov["unassigned_votes"] += total
                cov["unassigned_precincts"].add(precinct_key)
                continue
            cov["assigned_votes"] += total
            cov["assigned_precincts"].add(precinct_key)
            for district, weight in targets:
                agg = aggregates[(scope, row["contest"], district)]
                for party in values:
                    agg[party] += values[party] * weight
                agg["source_precincts"].add(precinct_key)
                agg["counties"].add(row["county"])
                agg["methods"].add(method)

    REPORTS.mkdir(parents=True, exist_ok=True)
    output = REPORTS / "2026_district_partial_aggregates.csv"
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(("year", "scope", "contest", "district", "dem_votes", "rep_votes", "other_votes", "total_votes", "source_counties", "source_precincts", "assignment_methods", "coverage_status"))
        for (scope, contest, district), agg in sorted(aggregates.items()):
            votes = [round(agg[party], 3) for party in ("dem", "rep", "other")]
            writer.writerow((2026, scope, contest, district, *votes, round(sum(votes), 3),
                             ";".join(sorted(agg["counties"])), len(agg["source_precincts"]),
                             ";".join(sorted(agg["methods"])), "PARTIAL_COUNTY_COVERAGE"))

    summary = {
        "year": 2026,
        "status": "partial_county_coverage",
        "source_counties": sorted({row["county"] for row in records}),
        "source_files": [str(path.relative_to(ROOT)).replace("\\", "/") for path in paths],
        "method": "Current district labels from 2026 county ballot contests or official ten-digit precinct numbers.",
        "limitations": [
            "Only counties with normalized official precinct files are included.",
            "Countywide STATE and combined precinct buckets are excluded from district assignment.",
            "Precincts without a current district label or ten-digit precinct code remain unassigned.",
            "Adams County merges three redacted precincts into nearby precincts; two merges cross state House districts and remain unassigned for that scope.",
            "Larimer County suppresses candidate counts in five small precincts; those precincts are excluded from all district totals.",
        ],
        "coverage": [
            {"scope": scope, "contest": contest, "source_votes": data["source_votes"],
             "assigned_votes": round(data["assigned_votes"], 3), "unassigned_votes": data["unassigned_votes"],
             "direct_votes": data["direct_votes"],
             "source_precincts": len(data["source_precincts"]), "assigned_precincts": len(data["assigned_precincts"]),
             "unassigned_precincts": sorted(f"{county} {precinct}" for county, precinct in data["unassigned_precincts"])}
            for (scope, contest), data in sorted(coverage.items())
        ],
    }
    (REPORTS / "2026_district_partial_coverage.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {output} ({len(aggregates)} district-contest rows) from {len(records)} precinct-contest rows")
    for item in summary["coverage"]:
        if item["contest"] == "us_senate":
            print(item["scope"], "assigned", item["assigned_votes"], "of", item["source_votes"], "source votes")


if __name__ == "__main__":
    main()
