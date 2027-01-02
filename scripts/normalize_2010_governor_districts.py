"""Round the 2010 governor district estimates to whole votes and format JSON."""

import json
import math
from pathlib import Path

from apply_nc_party_colors import color_for_row


ROOT = Path(__file__).resolve().parents[1]
DISTRICTS = ROOT / "data" / "district_contests"
SCOPES = ("congressional", "state_house", "state_senate")
TOTALS = {"dem_votes": 915436, "rep_votes": 199792, "other_votes": 677920,
          "other_candidate_votes": 652376}


def allocate_whole_votes(rows, field, expected):
    floors = {district: math.floor(float(row.get(field, 0))) for district, row in rows.items()}
    remainder = expected - sum(floors.values())
    if not 0 <= remainder <= len(rows):
        raise ValueError(f"Cannot round {field}: remainder {remainder}")
    ranked = sorted(rows, key=lambda district: (-(float(rows[district].get(field, 0)) - floors[district]), int(district)))
    for district in ranked[:remainder]:
        floors[district] += 1
    for district, value in floors.items():
        rows[district][field] = value


def main():
    for scope in SCOPES:
        path = DISTRICTS / f"{scope}_governor_2010.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        rows = payload["general"]["results"]
        for field, total in TOTALS.items():
            allocate_whole_votes(rows, field, total)
        winner_count = 0
        for row in rows.values():
            dem, rep, other = (row[field] for field in ("dem_votes", "rep_votes", "other_votes"))
            tancredo = row["other_candidate_votes"]
            if tancredo > other:
                raise ValueError("Tancredo exceeds Other bucket")
            total = dem + rep + other
            margin = rep - dem
            other_wins = tancredo > max(dem, rep)
            row.update(total_votes=total, margin=margin,
                       margin_pct=margin / total * 100 if total else 0,
                       winner="OTHER" if other_wins else "REP" if margin > 0 else "DEM" if margin < 0 else "TIE")
            row["color"] = color_for_row(row)
            row["dem_candidate"] = "John Hickenlooper"
            row["rep_candidate"] = "Dan Maes"
            row["other_candidate"] = "Tom Tancredo"
            row["other_candidate_party"] = "ACN"
            row["other_candidate_party_label"] = "American Constitution"
            if other_wins:
                row.update(winner_candidate="Tom Tancredo", winner_party="ACN",
                           winner_party_label="American Constitution",
                           winner_votes=tancredo, winner_margin_votes=tancredo - max(dem, rep),
                           winner_margin_pct=(tancredo - max(dem, rep)) / total * 100)
                winner_count += 1
            else:
                for field in ("winner_candidate", "winner_party", "winner_party_label", "winner_votes", "winner_margin_votes", "winner_margin_pct"):
                    row.pop(field, None)
        payload["meta"]["other_candidate_method"] = "OpenElections precinct candidate votes allocated through the existing VTD crosswalk; district estimates on 2022 lines."
        payload["meta"]["whole_vote_rounding"] = "Largest remainder by party and Tancredo, preserving statewide totals."
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(scope, "Tancredo plurality districts:", winner_count)


if __name__ == "__main__":
    main()
