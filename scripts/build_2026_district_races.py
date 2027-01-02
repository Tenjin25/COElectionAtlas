"""Build 2026 U.S. House and legislative races from precinct candidate rows."""

import csv
import gzip
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from apply_nc_party_colors import color_for_row


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "colorado_political_data" / "2026_district_races_precinct.csv.gz"
OUTPUT = ROOT / "data" / "district_contests"
MANIFEST = OUTPUT / "manifest.json"
CONTESTS = {
    "Representative to the 120th United States Congress": ("congressional", "us_house"),
    "State Representative": ("state_house", "state_house"),
    "State Senator": ("state_senate", "state_senate"),
}
EXPECTED_DISTRICTS = {"congressional": 8, "state_house": 65, "state_senate": 21}
PATTERN = re.compile(r"^(.+) - District (\d+)$")


def main():
    votes_by_race = defaultdict(lambda: defaultdict(Counter))
    precincts = defaultdict(set)
    with gzip.open(SOURCE, "rt", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            match = PATTERN.fullmatch(row["contest"])
            if row["election_id"] != "2026-general" or not match or match.group(1) not in CONTESTS:
                raise ValueError(f"Unexpected source row: {row}")
            scope, contest = CONTESTS[match.group(1)]
            district = str(int(match.group(2)))
            party = row["party"].strip().upper()
            candidate = row["choice"].strip()
            count = int(row["votes"])
            if count < 0 or not candidate:
                raise ValueError(f"Invalid candidate vote row: {row}")
            votes_by_race[(scope, contest)][district][(candidate, party)] += count
            precincts[(scope, contest, district)].add((row["county"], row["precinct"]))

    entries = []
    for (scope, contest), districts in sorted(votes_by_race.items()):
        if len(districts) != EXPECTED_DISTRICTS[scope]:
            raise ValueError(f"Expected {EXPECTED_DISTRICTS[scope]} {scope} races, found {len(districts)}")
        results = {}
        for district, candidates in sorted(districts.items(), key=lambda item: int(item[0])):
            by_party = Counter()
            for (name, party), count in candidates.items():
                by_party["DEM" if party == "DEM" else "REP" if party == "REP" else "OTH"] += count
            dem, rep, other = (by_party[p] for p in ("DEM", "REP", "OTH"))
            total = dem + rep + other
            if not total:
                raise ValueError(f"Empty result in {scope} {district}")
            major = {party: max(((name, count) for (name, p), count in candidates.items() if p == party),
                                key=lambda item: item[1], default=("", 0)) for party in ("DEM", "REP")}
            top_other = max(((name, party, count) for (name, party), count in candidates.items()
                             if party not in ("DEM", "REP")), key=lambda item: item[2], default=("", "", 0))
            lead_major = max(major["DEM"][1], major["REP"][1])
            other_wins = top_other[2] > lead_major
            margin = rep - dem
            winner = "OTHER" if other_wins else "REP" if margin > 0 else "DEM" if margin < 0 else "TIE"
            result = {
                "dem_votes": dem, "rep_votes": rep, "other_votes": other, "total_votes": total,
                "dem_candidate": major["DEM"][0], "rep_candidate": major["REP"][0],
                "margin": margin, "margin_pct": margin / total * 100,
                "winner": winner,
            }
            if top_other[2]:
                result.update(other_candidate=top_other[0], other_candidate_party=top_other[1],
                              other_candidate_votes=top_other[2])
            if other_wins:
                result.update(winner_candidate=top_other[0], winner_party=top_other[1],
                              winner_votes=top_other[2], winner_margin_votes=top_other[2] - lead_major,
                              winner_margin_pct=(top_other[2] - lead_major) / total * 100)
            result["color"] = color_for_row(result)
            results[district] = result
        filename = f"{scope}_{contest}_2026.json"
        payload = {"year": 2026, "scope": scope, "contest_type": contest,
                   "meta": {"source": "Colorado Political Data 2026 precinct export, from Colorado Secretary of State Clarity ENR #127407",
                            "source_url": "https://coloradopoliticaldata.com/data/results_precinct.csv.gz",
                            "method": "Candidate votes summed within each named district race; includes countywide STATE rows for that district contest.",
                            "districts_reporting": len(results)},
                   "general": {"results": results}}
        (OUTPUT / filename).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        entries.append({"year": 2026, "scope": scope, "contest_type": contest,
                        "file": filename, "rows": len(results), "major_party_contested": True})
        print(scope, contest, len(results), "races", sum(x["winner"] == "OTHER" for x in results.values()), "other winners")

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    keys = {(entry["scope"], entry["contest_type"], entry["year"]) for entry in entries}
    manifest["files"] = [entry for entry in manifest["files"] if (entry["scope"], entry["contest_type"], entry["year"]) not in keys] + entries
    manifest["files"].sort(key=lambda entry: (entry["scope"], entry["contest_type"], entry["year"]))
    MANIFEST.write_text(json.dumps(manifest, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
