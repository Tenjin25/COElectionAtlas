# CO Election Atlas

Interactive Colorado election atlas (2000–2026) with county, congressional, state house, and state senate views.

## Features

- Contest explorer for statewide and district-level elections
- County and district map views with margins, winners, and trend context
- District contest slices in `data/district_contests`
- Crosswalk-based district aggregation workflow scripts in `scripts/`
- Total-vote partisan margins and NC-aligned competitiveness colors
- Candidate-aware results for the 2010 three-way gubernatorial race

## Local Run

1. Start a local server from the project root:
   - `python -m http.server 8000`
2. Open:
   - `http://localhost:8000/index.html`

Note: Use `http://localhost` (not `file://`) so JSON/CSV fetches work correctly.

## Key Paths

- `index.html` - app UI and map logic
- `data/contests/` - county-level contest slices + manifest
- `data/district_contests/` - district-level contest slices + manifest
- `data/crosswalks_cd118_from_2008/` - district crosswalk inputs
- `scripts/` - build and aggregation scripts

## Data Build Scripts

- `scripts/build_co_elections_aggregated.py`
- `scripts/build_2026_certified_county_contests.py` - rebuilds the five certified statewide county slices from the canvassed precinct export
- `scripts/build_2026_unofficial_county_contests.py` - preserves the older November 6 election-night snapshot workflow for comparison
- `scripts/build_2026_statewide_district_contests.py` - builds 2026 district slices for the five statewide partisan races from statewide precinct and district exports
- `scripts/build_crosswalks_co.py`
- `scripts/build_district_contests_from_dra_vtd.mjs` - builds district slices from DRA's VTD election data instead of the weak precinct-ID bridge
- `scripts/build_district_contests_from_matched_precincts.mjs` - fills non-DRA years by matching local precinct IDs to 2020 VTDs and using the same VTD-to-district allocation; older years with partial exact matches use a clearly-labeled county/district fallback for unmatched precinct rows
- `scripts/build_district_statewide_from_crosswalks.mjs`
- `scripts/build_precinct_id_bridge_report.mjs`
- `scripts/validate_contest_manifests.mjs`
- `scripts/normalize_margins_and_colors.py` - dry-run-first historical margin and palette normalization

## 2026 precinct-to-district pilot

Official county precinct files can be normalized and aggregated without treating
partial county coverage as a complete district result. The current pilot includes
Douglas and Jefferson counties' official results-by-precinct PDFs; Boulder,
Adams, El Paso, and Larimer counties' official Statement of Votes workbooks;
Weld County's official Statement of Votes Cast PDF; and Montrose County's
official precinct CSV exports. The pilot covers U.S. Senate, governor,
secretary of state, treasurer, and attorney general.

1. Download the [Douglas PDF](https://www.douglasco.gov/documents/2026-general-election-official-results-by-precinct.pdf/), [Jefferson PDF](https://www.jeffco.us/DocumentCenter/View/59754/StatementOfVotesCastRPT_FinalRedacted-PDF), [Boulder workbook](https://assets.bouldercounty.gov/wp-content/uploads/2026/11/2026G-Boulder-County-Official-Statement-of-Votes.xlsx), [Adams workbook](https://adamscountyco.gov/wp-content/uploads/2026/11/Adams-2026-General-SOVC_redacted.xlsx), [El Paso workbook](https://docs.google.com/spreadsheets/d/121olmWH32V3_L5fwXYXX-gk5I8hiqaYR/edit), and [Larimer workbook](https://www.larimer.gov/sites/default/files/2026gestatement-votes-castfinal-official.xlsx) to local paths.
2. Run the corresponding `scripts/extract_{douglas,jefferson,boulder,adams,el_paso,larimer}_2026_precincts.py` command with each downloaded path. Download [Weld's PDF](https://www.weld.gov/files/sharedassets/public/v/1/departments/clerk-and-recorder/documents/elections/2026-general-election-sovc-public.pdf) and run `python scripts/extract_weld_2026_precincts.py INPUT.pdf`.
3. Run `python scripts/extract_montrose_2026_precincts.py` to retrieve Montrose's five [official contest exports](https://electionstats.montrosecounty.net/eng/contests/view/1132).
4. Run `python scripts/build_2026_partial_district_aggregates.py`.

The generated precinct files live in `data/precinct_2026/`. The district report
and coverage audit live in `data/reports/2026_district_partial_aggregates.csv`
and `data/reports/2026_district_partial_coverage.json`. District assignments use
2026 county ballot contest labels or, for Jefferson, El Paso, Larimer, Montrose,
and Weld, district numbers encoded in the counties' ten-digit precinct IDs.
Precincts without a current district
label remain unassigned. Adams merges three redacted precincts into other
precincts; two of those merges cross House districts and their House assignment
is withheld. Larimer suppresses five small precincts; their votes are excluded
from district totals. Non-geographic and grouped precinct buckets are excluded. These
partial results are intentionally outside the main district
contest manifest until county coverage and reconciliation are sufficient.

## 2026 statewide district results

[Colorado Political Data's downloads](https://coloradopoliticaldata.com/data/) now
include 2026 general election precinct results for all 64 counties and district
aggregates on the current congressional, State House and State Senate plans. Its
2026 precinct votes come from the Colorado Secretary of State's county Clarity
results pages (ENR #127407); its data page says the source was retrieved on
November 25, 2026. The site's district aggregates exclude votes counties
reported outside a precinct. For the five statewide partisan races, the
district totals exactly match the downloadable precinct rows after excluding
those countywide buckets (about 4,000 votes per race).

Colorado certified the 2026 general election on November 27. The five
statewide county slices now use the later county canvass export, including
countywide `STATE` buckets, and are marked certified. Run
`python scripts/build_2026_certified_county_contests.py` to rebuild them.
The older election-night builder requires `--allow-overwrite-certified` before
it can replace these live slices.

The filtered source exports are `data/precinct_2026/cpd_2026_general_precinct.csv.gz`
and `data/precinct_2026/cpd_2026_general_district.csv`. Run
`python scripts/build_2026_statewide_district_contests.py` to validate and
rebuild the 15 district contest slices and their manifest entries. The five
races are governor, U.S. Senate, secretary of state, treasurer and attorney
general. The governor candidate labels show Phil Weiser and Victor Marx
without their running mates. The earlier eight-county pilot above remains a
separate audit, not a source for these complete district slices.

`python scripts/build_2026_district_races.py` builds the 2026 U.S. House,
State House, and State Senate district races from the same statewide precinct
export. There are 8 congressional, 65 House, and 21 Senate races. These
contests are available only in the corresponding district views. The six
2022 and 2024 U.S. House and legislative county slices have been removed.

## Historical margins and 2010 governor

County and district JSONs use signed Republican-minus-Democratic margins:
`margin_pct = 100 * (rep_votes - dem_votes) / total_votes`, with zero for
zero-vote rows. Total votes include third-party votes. The signed margin is
retained for partisan shift comparisons. Where individual third-party candidate
votes are available, `winner_margin_pct` records the actual winner's lead over
the runner-up as a percentage of all votes.

For 2010 governor, `python scripts/annotate_2010_governor_tancredo.py`
adds Tom Tancredo's American Constitution Party (ACN) votes to the exact county
results. Tancredo is distinct from Dan Maes (R) and John Hickenlooper (D);
his votes remain included in `other_votes` and must be subtracted from that
aggregate when displaying remaining candidates. The updated frontend is intended
to show individual candidate rows and actual winning margins in hover results
and the top-right vote panel, using the existing partisan layout: selected
geography, total votes, candidate surname and lead, and Winner / Lead / Total
Votes fields. Tancredo uses the ACN label and purple (`#7c3aed`); ordinary
Other and residual third-party hover dots use gray (`#9ca3af`), including
non-2010 contests. Remaining third-party votes have a separate gray bar
segment when Tancredo is shown individually.
The three district slices are crosswalk estimates on current district lines,
not official 2010 district totals. Whole-vote rounding is handled by
`python scripts/normalize_2010_governor_districts.py`. Flip comparisons use
individual winners where available; older precinct rows lacking Tancredo votes
do not support reliable three-way flip labels.

### Normalize existing contest JSONs

```sh
python scripts/normalize_margins_and_colors.py
python scripts/normalize_margins_and_colors.py --apply
python scripts/normalize_margins_and_colors.py
```

The first and last commands are dry runs. The normalizer updates margins and
colors without rebuilding geographic allocations or changing raw votes. The
January 2027 local run reported 4,696 proposed row changes across 165 files;
a subsequent dry run reported zero changes and one skipped record in
`state_house_state_house_2026.json` because remaining other votes could alter
the runner-up. Review skipped rows rather than guessing candidate totals.

### Competitiveness colors

The standard palette follows the NC Election Atlas category colors, with
classification at two-decimal precision.

| Category | Margin (%) | Democratic | Republican |
| --- | --- | --- | --- |
| Annihilation | 40+ | `#08306b` | `#67000d` |
| Dominant | 30–39.99 | `#08519c` | `#a50f15` |
| Stronghold | 20–29.99 | `#2876b5` | `#cb181d` |
| Safe | 10–19.99 | `#3f8fc9` | `#e93a2d` |
| Likely | 5.50–9.99 | `#5b9fd0` | `#f7634b` |
| Lean | 1–5.49 | `#9ecae1` | `#fcae91` |
| Tilt | 0.50–0.99 | `#c7ddf0` | `#f4c9c5` |
| Tossup | Below 0.50 | `#f7f7f7` | `#f7f7f7` |

The revised frontend introduces a graduated purple scale for ACN wins;
the current JSON normalizer still uses `#7c3aed` for those winners. Full purple
palette synchronization, conditional ACN legend, trend integration and browser
verification remain follow-up work. Use the updated `apply_nc_party_colors.py`
only; older versions can restore legacy colors. Recheck normalization after
running any upstream builder.

### Frontend cache identifiers

Both `DATA_CACHE_BUSTER` and `APP_BUILD_ID` in `index.html` are set to
`2027-01-02-tancredo-gray-other-v6`. Refresh the deployed page with Ctrl+F5
after GitHub Pages finishes publishing. Live browser testing of the hover
card, selected-area panel and switching between 2010 and other years remains
pending.

The same [downloads page](https://coloradopoliticaldata.com/data/) offers
precinct results for general elections back to 2004 and district aggregates
back to 2004. Its methods page documents election-specific gaps and estimated
historical precinct boundaries; check those before replacing earlier year data.
The 2008 and 2010 district aggregates have not been replaced with the site's
historical estimates.

The DRA-backed district build expects `data/dra_election_co_v07/election_data_CO.v07.csv`, from DRA's public Colorado VTD election archive.

## Quick Data Check

- Run: `node scripts/validate_contest_manifests.mjs`
- Purpose: verifies every file listed in `data/contests/manifest.json` and `data/district_contests/manifest.json` actually exists.

## License

Project data/code usage follows the source dataset licensing and attribution requirements.

## CVAP data attribution

Citizen Voting Age Population (CVAP) totals use the U.S. Census Bureau's 2020-2024 American Community Survey five-year CVAP Special Tabulation. Precinct and legacy-boundary aggregates use the Redistricting Data Hub's **2024 CVAP Data Disaggregated to 2020 Census Blocks**.

Demographic-mode county race/ethnicity shares use the Census Bureau's 2020 Colorado P.L. 94-171 P2/P3 counts. Precinct and district race/ethnicity shares use the Redistricting Data Hub's block-disaggregated CVAP assigned to the map's 2020 voting districts and configured 2022 district lines by Census block interior point. County population shares and CVAP shares measure different populations.

- Census source: https://www.census.gov/programs-surveys/decennial-census/about/voting-rights/cvap/2020-2024-CVAP.html
- Block-level source and processing: https://redistrictingdatahub.org/
- 2020 Census Colorado county source: https://www2.census.gov/programs-surveys/decennial/2020/data/01-Redistricting_File--PL_94-171/Colorado/

Credit: **U.S. Census Bureau; Redistricting Data Hub.**

## Legend layout (September 2026)

The map key now uses the same expandable, scrollable category-row layout as Margin Categories for Winners, Flips, Shift, and Demographics. Each row pairs a named category with its map color and a short range or interpretation. Population Change uses the same layout where that mode is available.

Shift retains its 15-step diverging spectrum and separates Democratic and Republican movement at 0.5, 1, 5, 10, 15, 20, and 25 percentage points. Movement below 0.5 points is near-white; the 25-point-and-higher category is named **Extreme**. The blue/orange colorblind palette follows the same directional bins.

## Change history

See [CHANGELOG.md](CHANGELOG.md) for dated interface and data updates.

## Legislative historical comparisons (v7)

Historical loading now checks county and district manifests before requesting slices. Actual legislative comparisons use the latest available result for each district on the 2022 baseline (including staggered Senate races); missing prior rows remain neutral in Shift and Flips. Cache identifiers updated to v7. Live browser testing remains pending.


## State Senate election cycles (v8)

Actual State Senate races use the latest available positive-vote result for each district on compatible lines. The 2022–2026 cycle labels distinguish seats not up for election from unavailable results. The 2026 archive contains 17 comparisons to 2022 and four to 2024 (SD-17, 21, 29, 31); SD-30 compares to 2022 in this archive. Fourteen seats have no 2026 race. Hover cards show the comparison year or missing-history status. No raw vote totals changed. Browser testing remains pending. Official 2026 schedule: https://www.sos.state.co.us/pubs/elections/vote/officeUpForElection.html. Cache: `2027-01-02-senate-cycles-v8`.
