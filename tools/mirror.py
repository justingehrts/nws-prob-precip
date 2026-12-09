#!/usr/bin/env python3
"""Mirror a chosen set of WPC Probabilistic Precipitation (PPP) KMZs to fixed names.

Usage: mirror.py OUTDIR [--live-base URL] [--force]

Reads WPC's latest_cycle.txt (the newest COMPLETE cycle), picks the 24-hour-accumulation windows that end at
12Z, downloads the chosen products, validates each KMZ, and writes OUTDIR/<region>/<accum>hr/<name>/12z_dayN.kmz
plus OUTDIR/status.json.  Exit codes: 0 = site built (or nothing new, see GITHUB_OUTPUT changed=false),
1 = failed (do NOT deploy).  Anything fetched from outside is untrusted: each file must be a zip with one .kml.
"""
import xml.etree.ElementTree as ET
import argparse, datetime as dt, io, json, os, re, shutil, sys, time, urllib.error, urllib.request, zipfile

BASE = "https://ftp-wpc.ncep.noaa.gov/prob_precip_portal"
UA = "nws-prob-precip/1.0 (+https://github.com/justingehrts/nws-prob-precip; hourly mirror of WPC PPP KMZs)"
REGION = "co"
ACCUMS = (24, 48)
# fixed name -> WPC product token (the part of the file name between "<accum>hr_" and "_<cycle>")
PRODUCTS = {
    "snow_expected": "expected_sn_in",
    "snow_prob_gt_2in": "prob_sn_exceeding_2p00_in",
    "snow_prob_gt_4in": "prob_sn_exceeding_4p00_in",
    "snow_prob_gt_6in": "prob_sn_exceeding_6p00_in",
    "snow_prob_gt_8in": "prob_sn_exceeding_8p00_in",
    "rain_expected": "expected_qpf_in",
    "rain_prob_gt_0p25in": "prob_qpf_exceeding_0p25_in",
    "rain_prob_gt_0p50in": "prob_qpf_exceeding_0p50_in",
    "rain_prob_gt_1in": "prob_qpf_exceeding_1p00_in",
    "rain_prob_gt_2in": "prob_qpf_exceeding_2p00_in",
    "ice_expected": "expected_zr_in",
    "ice_prob_gt_0p01in": "prob_zr_exceeding_0p01_in",
    "ice_prob_gt_0p10in": "prob_zr_exceeding_0p10_in",
    "ice_prob_gt_0p25in": "prob_zr_exceeding_0p25_in",
}
# The published addresses are fixed: accumulation hours -> day numbers (days from the cycle date to the 12Z window end).
# Later cycles also have day3; it is ignored so the address list never changes. A wanted day with no window this
# cycle (e.g. a late-evening cycle has no day1) is published as an empty KMZ.
WANTED = {24: (1, 2), 48: (2,)}
MAX_BYTES = 15_000_000
# WPC ships its fills at alpha 0x75 (~46% opaque). Every <color> is rewritten to this alpha (hex 00-ff; "ff" = opaque).
FILL_ALPHA = "ff"
EMPTY_KML = ('<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
             '<name>No data this cycle</name></Document></kml>')


def get(url, tries=3, pause=5, binary=True):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                raise ValueError("too large")
            return data if binary else data.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise
            last = e
        except Exception as e:
            last = e
        time.sleep(pause * (i + 1))
    raise last


def valid_kmz(data):
    """A zip holding exactly one safe-named .kml entry that parses as XML (WPC names it after the file, not doc.kml)."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if z.testzip() is not None:
                return False
            kmls = [i for i in z.infolist() if i.filename.lower().endswith(".kml")]
            if len(kmls) != 1:
                return False
            i = kmls[0]
            if "/" in i.filename or ".." in i.filename or i.file_size > 100_000_000:
                return False
            root = ET.fromstring(z.read(i))
            return root.tag.endswith("kml")
    except Exception:
        return False


def set_alpha(data):
    """Return a KMZ whose every <color>aabbggrr</color> has alpha FILL_ALPHA; everything else is untouched."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        i = [x for x in z.infolist() if x.filename.lower().endswith(".kml")][0]
        text = z.read(i).decode("utf-8")
    text, n = re.subn(r"(<color>)[0-9a-fA-F]{2}(?=[0-9a-fA-F]{6}</color>)", r"\g<1>" + FILL_ALPHA, text)
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(i.filename, text.encode("utf-8"))
    return b.getvalue()


def empty_kmz():
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("doc.kml", EMPTY_KML)
    return b.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--live-base", default="https://justingehrts.github.io/nws-prob-precip")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    gis = f"{BASE}/{REGION}/gis"
    line = get(f"{gis}/latest_cycle.txt", binary=False).split()
    cycle = line[0]
    if not re.fullmatch(r"\d{10}", cycle):
        sys.exit(f"bad latest_cycle.txt: {line!r}")
    finished = None
    if len(line) > 1:
        m = re.fullmatch(r"\d{10}_(\d{4})", line[1])
        finished = line[1] if m else None
    cyc = dt.datetime.strptime(cycle, "%Y%m%d%H").replace(tzinfo=dt.timezone.utc)

    live = None
    try:
        live = json.loads(get(f"{a.live_base}/status.json", tries=1, binary=False))
    except Exception:
        pass
    if live and live.get("cycle") == cycle and live.get("fillAlpha") == FILL_ALPHA and not a.force:
        print(f"cycle {cycle} already published; nothing to do")
        set_output("changed", "false")
        return

    if os.path.isdir(a.out):
        shutil.rmtree(a.out)
    os.makedirs(a.out)
    files, missing, failures, windows = [], [], [], {}

    for acc in ACCUMS:
        folder = f"{gis}/ppp_gis_{REGION}_{acc}hr_{cycle}/"
        try:
            listing = get(folder, binary=False)
        except Exception as e:
            failures.append(f"{acc}hr folder listing: {e}")
            continue
        present = set(re.findall(r'href="(ppp_[^"]+\.kmz)"', listing))
        # fhours (from any product) whose window ends at 12Z
        fh_all = {int(m) for m in re.findall(rf"_{cycle}f(\d{{3}})\.kmz", " ".join(present))}
        ends = {}
        for fh in fh_all:
            end = cyc + dt.timedelta(hours=fh)
            if end.hour == 12:
                ends[fh] = end
        by_day = {(e.date() - cyc.date()).days: (fh, e) for fh, e in ends.items()}
        for day in WANTED[acc]:
            if day in by_day:
                fh, e = by_day[day]
                windows.setdefault(f"{acc}hr", {})[f"12z_day{day}"] = {
                    "fhour": fh, "endsUtc": e.strftime("%Y-%m-%dT%H:%MZ")}
            else:
                fh = None
                windows.setdefault(f"{acc}hr", {})[f"12z_day{day}"] = None
            for name, token in PRODUCTS.items():
                rel = f"{REGION}/{acc}hr/{name}/12z_day{day}.kmz"
                fname = f"ppp_{REGION}_{acc}hr_{token}_{cycle}f{fh:03d}.kmz" if fh is not None else None
                dest = os.path.join(a.out, rel)
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                if fname not in present:
                    open(dest, "wb").write(empty_kmz())
                    missing.append(rel)
                    continue
                try:
                    data = get(folder + fname)
                    if not valid_kmz(data):
                        raise ValueError("not a valid KMZ (zip with one .kml)")
                    data = set_alpha(data)
                    if not valid_kmz(data):
                        raise ValueError("alpha rewrite produced an invalid KMZ")
                    open(dest, "wb").write(data)
                    files.append(rel)
                except Exception as e:
                    failures.append(f"{rel}: {e}")
                time.sleep(0.3)

    if failures:
        # Never replace the last good site with a partial one: any failure ends the run red BEFORE the deploy.
        print("FAILURES:\n  " + "\n  ".join(failures), file=sys.stderr)
        sys.exit(1)

    status = {
        "generatedUtc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "cycle": cycle,
        "cycleUtc": cyc.strftime("%Y-%m-%dT%H:%MZ"),
        "cycleFinishedUtc": finished,
        "region": REGION,
        "fillAlpha": FILL_ALPHA,
        "files": sorted(files),
        "missing": sorted(missing),
        "windows": windows,
        "source": gis,
    }
    json.dump(status, open(os.path.join(a.out, "status.json"), "w"), indent=2)
    open(os.path.join(a.out, ".nojekyll"), "w").close()
    total = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(a.out) for f in fs)
    print(f"cycle {cycle}: {len(files)} files, {len(missing)} empty placeholders, {total/1e6:.1f} MB")
    set_output("changed", "true")


def set_output(k, v):
    p = os.environ.get("GITHUB_OUTPUT")
    if p:
        open(p, "a").write(f"{k}={v}\n")


if __name__ == "__main__":
    main()
