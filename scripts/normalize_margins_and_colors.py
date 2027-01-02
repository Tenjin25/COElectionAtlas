"""Normalize Colorado county/district JSON margins and NC atlas colors.
Run from scripts/ or repository root. Dry run by default; --apply writes.
"""
import argparse
import json
import math
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PALETTE = [(40,'#67000d','#08306b'),(30,'#a50f15','#08519c'),(20,'#cb181d','#2876b5'),(10,'#e93a2d','#3f8fc9'),(5.5,'#f7634b','#5b9fd0'),(1,'#fcae91','#9ecae1'),(.5,'#f4c9c5','#c7ddf0')]

def color_for_row(row):
    winner = str(row.get('winner','')).upper()
    if winner in {'OTHER','ACN'}: return '#7c3aed'
    if winner not in {'REP','R','DEM','D'}: return '#f7f7f7'
    size = Decimal(str(abs(row['margin_pct']))).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
    for threshold, rep, dem in PALETTE:
        if size >= Decimal(str(threshold)): return rep if winner in {'REP','R'} else dem
    return '#f7f7f7'

def normalize(row, special):
    d,r,o,t = (row[k] for k in ('dem_votes','rep_votes','other_votes','total_votes'))
    if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<0 for v in (d,r,o,t)):
        raise ValueError('invalid vote totals')
    if not math.isclose(d+r+o,t,rel_tol=1e-9,abs_tol=1e-6): raise ValueError('vote totals do not reconcile')
    # Keep signed R-D fields consistent; use separate actual winning margin.
    row['margin'] = r-d
    row['margin_pct'] = (r-d)/t*100 if t else 0.0
    if special or 'other_candidate_votes' in row:
        v = row['other_candidate_votes']
        if not 0 <= v <= o: raise ValueError('invalid individual other votes')
        ranked = sorted([(d,'DEM',row.get('dem_candidate')), (r,'REP',row.get('rep_candidate')), (v,'OTHER',row.get('other_candidate'))], reverse=True, key=lambda x:x[0])
        top, second = ranked[:2]
        if o-v > second[0]: raise ValueError('remaining other votes could alter runner-up')
        winner = top[1] if top[0]>second[0] else 'TIE'
        row['winner'] = winner
        row['winner_margin_votes'] = top[0]-second[0]
        row['winner_margin_pct'] = (top[0]-second[0])/t*100 if t else 0.0
        row['winner_candidate'] = top[2] if winner!='TIE' else None
        row['winner_votes'] = top[0]
        row['winner_party'] = row.get('other_candidate_party') if winner=='OTHER' else winner
        row['color'] = color_for_row(dict(row, margin_pct=row['winner_margin_pct']))
    else:
        if str(row.get('winner','')).upper() in {'OTHER','ACN'}: raise ValueError('missing individual third-party votes')
        row['winner'] = 'REP' if r>d else 'DEM' if d>r else 'TIE'
        row['color'] = color_for_row(row)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--apply',action='store_true')
    p.add_argument('--root',type=Path,default=ROOT)
    args=p.parse_args()
    changes=files=skipped=0
    for directory in ('contests','district_contests'):
        folder=args.root/'data'/directory
        if not folder.is_dir(): raise SystemExit(f'Missing directory: {folder}; use --root PATH')
        for path in sorted(folder.glob('*.json')):
            if path.name=='manifest.json': continue
            payload=json.loads(path.read_text(encoding='utf-8'))
            rows=payload.get('rows')
            if rows is None: rows=payload.get('general',{}).get('results')
            if isinstance(rows,dict): rows=list(rows.values())
            if not isinstance(rows,list):
                print(f'SKIP {path.name}: unknown structure'); skipped+=1; continue
            special=path.stem.endswith('governor_2010')
            count=0
            for i,row in enumerate(rows):
                before=dict(row)
                try: normalize(row,special)
                except (KeyError,ValueError,TypeError,ArithmeticError) as exc:
                    row.clear(); row.update(before)
                    print(f'SKIP {path.name} row {i}: {exc}'); skipped+=1; continue
                if row!=before: count+=1
            
            if count:
                files+=1; changes+=count
                print(f'{path.name}: {count} rows changed')
                if args.apply:
                    tmp=path.with_suffix('.json.tmp')
                    tmp.write_text(json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
                    tmp.replace(path)
    print(f'{"Applied" if args.apply else "Dry run"}: {changes} rows in {files} files; {skipped} skipped.')

if __name__=='__main__': main()
