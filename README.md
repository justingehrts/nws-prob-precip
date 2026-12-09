# nws-prob-precip

Fixed addresses for the latest WPC Probabilistic Precipitation (PPP) KMZs, so a Max layer never needs editing.
An hourly GitHub Actions run (started from cron-job.org) mirrors a chosen set to GitHub Pages.

Site: https://justingehrts.github.io/nws-prob-precip/ (after the first successful deploy)

## Addresses
`<site>/co/<24hr|48hr>/<product>/12z_dayN.kmz`, where the window is the 24 (or 48) hours ending 12Z, and N is the
number of days from the cycle's date to the window's end (`12z_day1` = ends 12Z the next day). The 48 hr set has only
`12z_day2`. `status.json` gives the cycle and each window's exact end time.

Products: `snow_expected`, `snow_prob_gt_{2,4,6,8}in`, `rain_expected`, `rain_prob_gt_{0p25,0p50,1,2}in`,
`ice_expected` (freezing rain), `ice_prob_gt_{0p01,0p10,0p25}in`.

Fills are rewritten to **fully opaque** (WPC ships them at about 46%). The one setting is `FILL_ALPHA` in
`tools/mirror.py`; changing it rebuilds the site on the next run. Later cycles also carry `day3`; it is not published,
so the address list never changes. A day with no window this cycle (a late-evening cycle has no `day1`) is an empty KMZ.

A product with no file that cycle is published as an **empty valid KMZ** and listed under `missing` in `status.json`.

## How it works
`tools/mirror.py` reads WPC's `latest_cycle.txt` (newest complete cycle), selects windows ending 12Z by valid time
(the `fNNN` number changes with the cycle hour, so it is not used as a name), validates each KMZ, and writes the site.
Same cycle as the live site: nothing is deployed. Any download or validation failure ends the run red before the deploy,
so the last good site stays up.

## Scheduling (cron-job.org)
GitHub's own schedule is unreliable, so a cron-job.org job starts the workflow every 15 minutes. Most runs find the same
cycle and deploy nothing (10 to 20 s); a new cycle is deployed by the next run after WPC publishes it.

- URL: `POST https://api.github.com/repos/justingehrts/nws-prob-precip/actions/workflows/mirror.yml/dispatches`
- Body: `{"ref":"main"}`
- Headers: `Authorization: Bearer <token>`, `Accept: application/vnd.github+json`, `X-GitHub-Api-Version: 2022-11-28`,
  `Content-Type: application/json`, `User-Agent: nws-prob-precip-cron`
- Success is HTTP 204 with an empty body. Failure notifications are on in cron-job.org.
- Token: fine-grained personal access token, this repository only, **Actions: Read and write**, nothing else.
  It is set not to expire. If it is ever revoked, the updates stop and the tab shows "Outdated" after about 3 hours.
  The token lives only in cron-job.org, never in this repo.

## Verified / not verified
Verified: on GitHub, the first forced run succeeded and published 42 files (10Z cycle), which download intact.
Verified (run locally on Dec 9, 2026): 42 valid files, 52 MB, for the 10Z and 11Z cycles; every fill color is alpha `ff`.
Verified in Max: `snow_expected/12z_day1.kmz` loads (before the opacity change).
WPC's KMZ holds one `.kml` named after the file (not `doc.kml`).

Verified on GitHub (Dec 9, 2026): manual and cron-started runs; a new cycle (12Z) deployed by a scheduled run; the unchanged-cycle skip
(green run, no deploy); opaque fills load in Max.

Not verified: the Pages deploy retry, the red-run failure path, the empty placeholder for an absent product on a real cycle,
that every product loads well in Max, exact cycle timing (cycles seemed to finish 24 to 55 minutes past the hour).
