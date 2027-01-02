# Change history

## 2027-01-02 — v8

Actual State Senate races use the latest available positive-vote result for each district on compatible lines. The 2022–2026 cycle labels distinguish seats not up for election from unavailable results. The 2026 archive contains 17 comparisons to 2022 and four to 2024 (SD-17, 21, 29, 31); SD-30 compares to 2022 in this archive. Fourteen seats have no 2026 race. Hover cards show the comparison year or missing-history status. No raw vote totals changed. Browser testing remains pending. Official 2026 schedule: https://www.sos.state.co.us/pubs/elections/vote/officeUpForElection.html. Cache: `2027-01-02-senate-cycles-v8`.

## 2027-01-02 — v7 legislative history

- Historical loading now checks county and district manifests before requesting slices. Actual legislative comparisons use the latest available result for each district on the 2022 baseline (including staggered Senate races); missing prior rows remain neutral in Shift and Flips. Cache identifiers updated to v7. Live browser testing remains pending.

## 2027-01-01 — Frontend refinement (v6)

- Align Tancredo winner headlines and Winner / Lead / Total Votes fields with the existing Democratic and Republican results layout.
- Pass individual candidate metadata through hover and selected-area displays; use the actual winner-versus-runner-up lead where supported.
- Reserve purple candidate styling for Tancredo (ACN); use gray (`#9ca3af`) dots for ordinary Other and residual third-party hover rows, including non-2010 contests.
- Separate residual third-party votes in the vote-share bar when Tancredo is displayed individually.
- Refresh `DATA_CACHE_BUSTER` and `APP_BUILD_ID` to `2027-01-02-tancredo-gray-other-v6`.
- No raw election votes or geographic allocations changed in this frontend revision. Live browser verification remains pending.

## 2027-01-01

### Historical margin and palette normalization

- Align county and district signed partisan margins with total votes, including third-party votes, across the available 2000–2026 contests.
- Adopt the current NC Election Atlas Democratic and Republican competitiveness palette and two-decimal classification thresholds.
- Add a dry-run-first normalization workflow that preserves raw votes and geographic allocations. The local run reported 4,696 proposed changes in 165 files; the subsequent dry run reported zero changes and one skipped 2026 state House record with ambiguous runner-up data.
- Update the certified and unofficial county builders, matched-precinct district builder, and color helper to reduce regression risk on future rebuilds. Full upstream regeneration testing remains pending.

### 2010 gubernatorial three-way display

- Retain signed R–D margins for partisan comparisons while storing actual winner-versus-runner-up margins separately when candidate data supports them.
- Distinguish Tom Tancredo (ACN) from John Hickenlooper (D), Dan Maes (R), and residual other votes.
- Revise the hover tooltip and top-right vote panel for candidate-aware presentation; introduce graduated purple frontend colors for ACN wins.
- Pending: live browser verification, conditional ACN legend, complete historical trend integration, and backend purple palette synchronization.

## 2026-10-06

- Unlock the contest selector as soon as its manifest is ready instead of waiting for optional district geometry and demographic files.
- Begin fetching the contest manifest immediately instead of waiting for map-idle and browser-idle delays.
- Automatically collapse the mobile legend after selected election results finish loading.
- Start atlas hydration as soon as the Mapbox map is ready, avoiding mobile delays caused by waiting for every window asset.
- Preserve two-decimal margin precision for close results and competitiveness thresholds (for example, 0.45%).
- Refresh application and data cache tokens, plus shared-module asset tokens where present; repair shared module loading where needed.

## March–October 2026

**Last updated:** October 4, 2026

### Consistent District Demographic Pill Sizing (October 4, 2026)

- Applied the populated Demographics-mode compact pill styling to district demographic cards before election results load.
- Preserved the original natural popup dimensions and complete highest-to-lowest demographic layout; only the pill scale and spacing are unified.

### Descending Demographic Percentages (October 4, 2026)

- Sorted demographic race/ethnicity percentages from highest to lowest across the atlas's demographic cards.
- Kept unavailable Hispanic data at the end of the list so known percentages remain easy to scan.
