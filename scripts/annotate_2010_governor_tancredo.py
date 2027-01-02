"""Record Tancredo's actual 2010 county plurality wins without changing R-D margins."""

import csv
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path

from apply_nc_party_colors import color_for_row


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "colorado_political_data" / "2010_governor_precinct.csv.gz"
TARGET = ROOT / "data" / "contests" / "governor_2010.json"
TANCREDO = "Tom Tancredo / Pat Miller"


def main():
    by_county = defaultdict(Counter)
    with gzip.open(SOURCE, "rt", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["election_id"] != "2010-general" or row["contest"] != "Governor and Lieutenant Governor":
                raise ValueError("Unexpected source row")
            by_county[row["county"]][row["choice"]] += int(row["votes"])

    payload = json.loads(TARGET.read_text(encoding="utf-8"))
    if len(payload["rows"]) != 64 or len(by_county) != 64:
        raise ValueError("Expected all 64 counties")
    other_winners = 0
    for row in payload["rows"]:
        county = row["county"]
        candidates = by_county[county]
        tancredo = candidates[TANCREDO]
        dem = row["dem_votes"]
        rep = row["rep_votes"]
        if sum(candidates.values()) != row["total_votes"] or tancredo > row["other_votes"]:
            raise ValueError(f"Source totals do not match existing county results: {county}")
        row["other_candidate"] = "Tom Tancredo"
        row["other_candidate_party"] = "ACN"
        row["other_candidate_party_label"] = "American Constitution"
        row["other_candidate_votes"] = tancredo
        row["dem_candidate"] = "John Hickenlooper"
        row["rep_candidate"] = "Dan Maes"
        if tancredo > max(dem, rep):
            row["winner"] = "OTHER"
            row["winner_candidate"] = "Tom Tancredo"
            row["winner_party"] = "ACN"
            row["winner_party_label"] = "American Constitution"
            row["winner_votes"] = tancredo
            row["winner_margin_votes"] = tancredo - max(dem, rep)
            row["winner_margin_pct"] = (tancredo - max(dem, rep)) / row["total_votes"] * 100
            other_winners += 1
        else:
            for field in ("winner_candidate", "winner_party", "winner_party_label", "winner_votes", "winner_margin_votes", "winner_margin_pct"):
                row.pop(field, None)
            row["winner"] = "REP" if rep > dem else "DEM" if dem > rep else "TIE"
        row["color"] = color_for_row(row)
    TARGET.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Annotated {len(payload['rows'])} counties; Tancredo won {other_winners}")


if __name__ == "__main__":
    main()
