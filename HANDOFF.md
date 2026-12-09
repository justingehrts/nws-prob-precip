# nws-prob-precip: hand-off

Updated Dec 9, 2026, after the first build session. Supersedes the original brief written by the "Max data sharing and
distribution" session (`justingehrts/max-tools`). Owner: Justin (broadcast meteorologist; comfortable with PowerShell, Python and
GitHub; likes questions asked with the "card" UI when it fits). See `README.md` for addresses and the verified list, and
`CLAUDE.md` for rules.

## Status: built and running
- Site: https://justingehrts.github.io/nws-prob-precip/ (GitHub Pages, deployed from Actions).
- `tools/mirror.py` + `.github/workflows/mirror.yml` mirror 42 CONUS KMZs (14 products x windows) with fixed names.
- cron-job.org starts the workflow every 15 minutes (see README, "Scheduling"). Most runs find the same cycle and deploy nothing.
  The token is a fine-grained PAT (this repo only, Actions: Read and write) set to **not expire**; it lives only in cron-job.org.
- The max-tools tab ("Probabilistic precip", `#prob-precip`) is live, with a Leaflet preview that fetches and draws each KMZ.
- Verified on GitHub: manual and cron-started runs, a new cycle deployed by a scheduled run, the unchanged-cycle skip,
  opaque fills in Max. Not verified: see the README list and the project manager follow-ups.

## Decisions made (Justin)
- Hazards: snow, rain (qpf), freezing rain (zr, named `ice_*`). Products: expected amount and probability of exceeding.
  Snow >2, 4, 6, 8 in; rain >0.25, 0.50, 1, 2 in; freezing rain >0.01, 0.10, 0.25 in. No percentiles.
- CONUS only; 24 hr and 48 hr accumulation. Windows are the **12Z-to-12Z** ones: 24 hr `12z_day1`, `12z_day2`; 48 hr `12z_day2`.
- A day or product with no file is published as an **empty valid KMZ**, listed in `status.json` `missing`.
- Fills are rewritten fully opaque (`FILL_ALPHA = "ff"` in `tools/mirror.py`); WPC ships them at about 46%.

## Corrections to the original brief
- Window selection is by **valid end time**, not `fNNN`: the `f` number shifts with the cycle hour (`f021` for 09Z, `f020` for 10Z,
  `f025` for 11Z). Windows always end at 00, 06, 12, 18Z. Later cycles also have a third 12Z window (`day3`), which is ignored so
  the address list stays fixed. "Day N" = days from the cycle date to the window end.
- WPC's KMZ holds one `.kml` named after the file, **not `doc.kml`**. Validation accepts exactly one safe `.kml` that parses as XML.
- Product file names are `expected_{qpf,sn,zr}_in` and `prob_{qpf,sn,zr}_exceeding_<amt>_in` (amount like `0p50`, `2p00`, `12p0`).
- The 48 hr set has only 2 files per product (e.g. `f050`, `f062` for 10Z), so only one 12Z window; 24 hr has 8.
- Sizes: the published set is about 52 MB per deploy (42 files), well under Pages limits.
- `latest_cycle.txt` carries a second field, e.g. `2026120913_2711`: minutes and seconds past the hour when the cycle finished
  (verified: the file's Last-Modified was 13:27:11). Dec 9 samples: 10Z finished :54, 11Z :24, 12Z :25, 13Z :27. The KMZ files
  themselves are written from about :14 to :52 past; WPC keeps only about 4 cycles online.
- Our lag from WPC publishing to the site was 5 to 7 minutes on the 15-minute schedule (worst case about 18 minutes).
  Justin decided that is fine: **keep the 15-minute schedule**, no need to tighten it. Later-day cycles (00Z, 06Z, 12Z, 18Z)
  were not yet measured.

## Contract with the max-tools tab
It hardcodes the 14 product names, the three windows and the `status.json` keys `generatedUtc`, `cycle`, `cycleUtc`, `windows`,
`missing`, `files`. Message the max-tools session (`session_016pS5E4S9xH4jjAaWseSpug`) before changing any of them. It flags
data older than 3 hours from `generatedUtc`.

## Open items
Tracked in the project manager (https://justin-project-manager.fly.dev, repo `justingehrts/nws-prob-precip`):
- Verify the red-run failure path, the Pages deploy retry and the empty-placeholder path on GitHub; test other products in Max.

## Later options
- More regions (`ak`, `hi`, `pr`), more periods (36, 66, 72 hr), percentiles, more amounts. Each changes the address list: tell
  the max-tools session first.
- GeoTIFF to KMZ colorizer for custom colors per station.
- Pre-rendered PNG previews (option B) if the browser preview is slow.
- Rain probability files are the largest (about 1.5 to 5 MB); Pages bandwidth is about 100 GB a month.
