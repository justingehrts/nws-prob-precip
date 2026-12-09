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

A product with no file that cycle is published as an **empty valid KMZ** and listed under `missing` in `status.json`.

## How it works
`tools/mirror.py` reads WPC's `latest_cycle.txt` (newest complete cycle), selects windows ending 12Z by valid time
(the `fNNN` number changes with the cycle hour, so it is not used as a name), validates each KMZ, and writes the site.
Same cycle as the live site: nothing is deployed. Any download or validation failure ends the run red before the deploy,
so the last good site stays up.

## Verified / not verified
Verified (run locally on Dec 9, 2026): mirror script builds 42 valid files, 52 MB, from the 10Z cycle.
WPC's KMZ holds one `.kml` named after the file (not `doc.kml`).

Not verified: the workflow on GitHub, Pages deploy and its retry, the cron-job.org trigger, that Max loads these files,
how long after the hour a new cycle appears, behaviour with absent products (empty placeholder path is untested live).
