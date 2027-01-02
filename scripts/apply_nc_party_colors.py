"""Use the NC atlas margin palette in Colorado contest JSON color fields."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DIRECTORIES = (ROOT / "data" / "contests", ROOT / "data" / "district_contests")


def color_for_row(row):
    winner = str(row.get("winner", "")).upper()
    if winner == "OTHER":
        return "#7c3aed"
    margin = float(row.get("margin_pct", 0))
    size = abs(margin)
    if size < 0.5 or winner == "TIE":
        return "#f7f7f7"
    rep = winner in {"REP", "R"}
    if size >= 40:
        return "#67000d" if rep else "#08306b"
    if size >= 30:
        return "#a50f15" if rep else "#08519c"
    if size >= 20:
        return "#cb181d" if rep else "#3182bd"
    if size >= 10:
        return "#ef3b2c" if rep else "#6baed6"
    if size >= 5.5:
        return "#fb6a4a" if rep else "#9ecae1"
    if size >= 1:
        return "#fcae91" if rep else "#c6dbef"
    return "#fee8c8" if rep else "#e1f5fe"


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
