# nws-prob-precip: hand-off for the first session

Written Dec 9, 2026 by the "Max data sharing and distribution" session (repo `justingehrts/max-tools`). Owner: Justin (broadcast
meteorologist; comfortable with PowerShell, Python and GitHub). He likes questions asked with the "card" UI when it fits.
Read this file first. Nothing has been built here yet.

## The problem
WPC publishes **Probabilistic Precipitation (PPP)** forecasts as ready-made KMZ files, but the file addresses change every cycle (the
cycle time is in the folder name and the file name), so nobody can put one in a Max layer and leave it. Goal: **a fixed address for
"the latest" version of each product we choose**, so Max layers never need editing. A colleague shared the format guide
(`PPP_GRIB2_and_Geotiff_Information.pdf` on the WPC site, "Guide to PPP GIS, GRIB2 and Geotiff files").

## Why its own repo
It takes one outside feed and publishes files plus a status file, and nothing else depends on it. The same pattern as
`river-flood-dots` and `daily-record-dots` (own repo, own GitHub Pages site, own `status.json`, hourly run started from
cron-job.org). `max-tools` only links to such repos from its public page. Keep this repo public.

## What the data is (checked on Dec 9, 2026)
- **Where:** `https://ftp-wpc.ncep.noaa.gov/prob_precip_portal/<region>/gis/` (plain HTTPS, with Apache directory listings).
  Regions: `co` CONUS, `ak` Alaska, `pr` Puerto Rico, `hi` Hawaii. GRIB2 is in `.../<region>/` and GeoTIFFs are on a different WPC host
  (see the guide); we only need the KMZs for now.
- **Folders:** `ppp_gis_<region>_<accum>hr_<cycle>/`, accumulation 24, 36, 48, 66 or 72 hours, `<cycle>` = `YYYYMMDDHH` (UTC).
  **A new cycle appears every hour** (folders for 07, 08, 09 and 10Z all existed on the morning of Dec 9).
- **Files:** `ppp_<region>_<accum>hr_<product>_<cycle>f<fhour>.kmz` (and a `.zip` shapefile with the same name).
  `fhour` is the hour **after the cycle start at which the accumulation window ends**, so `f021` means "the 24 hours ending 21 hours
  after the cycle". For the 24-hour set the windows are `f021, f027, f033, f039, f045, f051, f057, f063` (every 6 hours, 8 windows).
- **Products** (the `<product>` part): `expected_{qpf,sn,zr}_in` (the official NWS forecast amount; qpf = rain/liquid, sn = snow,
  zr = freezing rain), `<NN>th_percentile_{qpf,sn,zr}_in` (5, 10, 25, 50, 75, 90, 95), and `prob_{qpf,sn,zr}_exceeding_<amount>_in`
  (probability of exceeding an amount, e.g. `0p50` = 0.50 in, `12p0` = 12.0 in). The set of amounts differs by hazard.
- **`latest_cycle.txt`** sits in `.../<region>/gis/` (and `.../<region>/` for the GRIB2): one line like `2026120909 2026120909_2336`
  = the newest **complete** cycle, then when it finished. **Use it, not the newest folder:** on Dec 9 the `...10` folders already
  existed while `gis/latest_cycle.txt` still said `09`, so the newest folder can be half written.
- **Size (important):** one CONUS 24-hour folder for one cycle held **307 KMZs, about 415 MB** (rain probability files up to 5 MB each,
  snow up to 5 MB, freezing-rain files near 1 KB). So **do not mirror everything**: choose a small set.
- **Files can be missing or tiny:** some hazards only have files when that hazard is forecast (freezing rain on Dec 9 had a few
  1 to 33 KB files and some products had fewer than 8 windows). A fixed address that returns 404 on some cycles would break a Max layer,
  so decide what the mirror publishes when a product is absent (an empty valid KMZ is the likely answer).
- The Dec 9 numbers above are one sample; **re-measure** (counts, sizes, how long after the hour `latest_cycle.txt` updates, whether all
  five accumulation periods share a cycle) before fixing a schedule.

## Proposed design (open to change)
1. **Mirror a chosen set** to GitHub Pages under fixed names, for example
   `co/24hr/expected_sn/w1.kmz` ... `w8.kmz` (window number, not the cycle), or by what is most useful in Max. Pick names a person can read.
2. **Hourly workflow** (`workflow_dispatch`, started from cron-job.org like the other repos; GitHub's own schedule is unreliable; see
   `docs/CRON.md` in max-tools for the exact call): read `latest_cycle.txt`; if the cycle is unchanged, publish nothing new; otherwise
   download the chosen files for that cycle, check each is a valid KMZ (zip with a `doc.kml`), write the fixed names and `status.json`,
   deploy.
3. **Never deploy a partial or failed run over the last good site.** A Pages deploy replaces the whole site, so either fail before the deploy
   or restore any missing file from the live site first (max-tools `tools/carry_over.py` does this; copy the idea), and end the run red so
   Justin gets the failure email. Retry the Pages deploy once after about 45 s (a known "Found 0 artifact(s)" flake; see max-tools build.yml).
4. **`status.json`** with at least: `generatedUtc`, `cycle` (`YYYYMMDDHH`), `cycleFinishedUtc` if available, `files` published, `missing`
   (names), and for each window its valid end time (cycle + fhour). Same idea as `record-dots` and `river-flood-dots`.
5. **Page:** max-tools adds a tab for it (Layers for Max group): the fixed addresses with Copy buttons, a freshness line that flags
   data older than about 3 hours (cycles are hourly), and what each product means. The max-tools chat builds that, **after** this repo's
   Pages site is live. Tell the max-tools session (`session_016pS5E4S9xH4jjAaWseSpug`) with the final address list and status.json fields.
6. **Later options:** the same PPP data is available as GeoTIFF; Justin's GeoTIFF to KMZ colorizer could give each station its own colors.
   Not for the first version.

## Decisions to get from Justin (ask with the card UI; he checks with a colleague who uses these)
- Hazards: rain (qpf), snow (sn), freezing rain (zr)? Which products: expected amount, probability of exceeding which amounts, percentiles?
- Accumulation periods (24, 36, 48, 66, 72 h) and regions (CONUS only, or also ak, hi, pr).
- Which forecast windows (all 8, or the first few) and how to name them.
- What to publish when a product has no file that cycle.
Keep the total small (a few tens of files; tens of MB per deploy at most).

## Rules that apply (from max-tools CLAUDE.md)
- Public repo; **never put a token in code**; anything fetched from outside is untrusted (validate each file before publishing it).
- A failed or partial run must not replace the last good site; the run ends red so he hears about it.
- Don't claim something works on GitHub unless it was run there; keep a verified/unverified list in the README.
- Be polite to WPC: one request per file, a clear `User-Agent` naming the repo, no hammering, retries with a pause.
- Justin tracks work in his project manager (https://justin-project-manager.fly.dev). This repo has no `CLAUDE.md` yet: copy the "Project manager"
  section from the max-tools `CLAUDE.md` (change the repo name to `justingehrts/nws-prob-precip`), read open follow-ups at the start of each
  session, and log loose ends there.

## Not verified yet
- That Max loads these WPC KMZs well (size, styling, refresh). Test one with Justin before building a big set.
- How long after the hour each cycle's files and `latest_cycle.txt` become available, and whether the accumulation periods lag differently.
- Bandwidth: Pages allows about 100 GB a month; many stations refreshing a few-MB KMZ hourly can add up. Prefer small files.
- Whether the hosted site stays under Pages' size limit (about 1 GB) with the chosen set.
- An alternative without a repo (a redirect on Justin's web host to the newest file) was considered; it is untested with Max and ties Max to a
  private server, so a mirror is preferred.

## First steps
1. Read the guide PDF and this file; confirm the facts above with a quick look at the WPC listings.
2. Ask Justin the decisions above.
3. Build a small mirror for one product, run it on GitHub, and have Justin test the fixed address in Max.
4. Add the hourly cron-job.org trigger (token with Actions: Read and write on this repo only) and the status file.
5. Message the max-tools session when the Pages site is live so the tab can be added.
