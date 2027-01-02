"""Use the NC atlas margin palette in Colorado contest JSON color fields."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DIRECTORIES = (ROOT / "data" / "contests", ROOT / "data" / "district_contests")


from decimal import Decimal, ROUND_HALF_UP

PALETTE = [(40,'#67000d','#08306b'),(30,'#a50f15','#08519c'),(20,'#cb181d','#2876b5'),(10,'#e93a2d','#3f8fc9'),(5.5,'#f7634b','#5b9fd0'),(1,'#fcae91','#9ecae1'),(.5,'#f4c9c5','#c7ddf0')]

def color_for_row(row):
    winner = str(row.get('winner','')).upper()
    if winner in {'OTHER','ACN'}: return '#7c3aed'
    if winner not in {'REP','R','DEM','D'}: return '#f7f7f7'
    size = Decimal(str(abs(row.get('winner_margin_pct', row.get('margin_pct', 0))))).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
    for threshold, rep, dem in PALETTE:
        if size >= Decimal(str(threshold)): return rep if winner in {'REP','R'} else dem
    return '#f7f7f7'


def main():
    files = rows_changed = 0
    for directory in DIRECTORIES:
        for path in sorted(directory.glob("*.json")):
            if path.name == "manifest.json":
                continue
            payload = json.loads(path.read_text(encoding="utf-8"))
            rows = payload.get("rows")
            if rows is None:
                rows = payload.get("general", {}).get("results")
            if isinstance(rows, dict):
                rows = rows.values()
            if not rows:
                continue
            changed = 0
            for row in rows:
                color = color_for_row(row)
                if row.get("color") != color:
                    row["color"] = color
                    changed += 1
            if changed:
                path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
                files += 1
                rows_changed += changed
    print(f"Updated {rows_changed} result colors in {files} JSON files")


if __name__ == "__main__":
    main()
