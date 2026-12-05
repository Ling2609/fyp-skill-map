"""
Live timing (5 Dec 2026, system testing): how fast does the deployed site answer one user over the internet?

The load test (scripts/evaluation/evaluate_load.py) measures capacity on one machine, with no network delay. It is
not run against the live server: it would put test accounts in the real database, meet the per-address limits and
slow the site for real users. This script adds the missing view: one user, the real server, the real network.

Run from backend/ (Python's standard library only, no sign-in, nothing is written on the server):
  python scripts/tools/live_timing.py --site https://<site>
  python scripts/tools/live_timing.py --site https://34-126-94-25.sslip.io --repeat 10

What it does:
  - asks each public address below --repeat times (default 10), one after another, and prints the median and the
    slowest time and how many answers were not HTTP 200. The time is the whole request from this computer
    (connection, TLS, server work, transfer), which is what a student waits for
  - prints the security headers the web server sends (Caddy: CSP, HSTS, X-Frame-Options, Referrer-Policy,
    Permissions-Policy) and says if one is missing
  - writes both to ../docs/evidence/deploy/live_timing_<date>.txt
Pages that need a sign-in (Job Matches) are timed by hand in the browser (DevTools > Network, the recommend call),
with a screenshot in docs/evidence/deploy/: this script never handles passwords.
Exit code 1 if any answer was not 200 or a header is missing. Right after a redeploy the API answers 502 until the
backend has started (about a minute): wait and run again.
"""
import argparse
import os
import statistics
import time
import urllib.error
import urllib.request
from datetime import datetime

PATHS = [("web app", "/"), ("API status", "/api/"), ("job categories", "/api/jobs/subcategories"),
         ("job locations", "/api/jobs/locations"), ("job list (20)", "/api/jobs/?limit=20")]
HEADERS = ["Content-Security-Policy", "Strict-Transport-Security", "X-Frame-Options", "Referrer-Policy",
           "Permissions-Policy"]
OUT = "../docs/evidence/deploy"


def fetch(url):
    """(HTTP status, seconds, response headers) for one GET; the body is read in full, as a browser would."""
    req = urllib.request.Request(url, headers={"User-Agent": "skillmap-live-timing"})
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            r.read()
            return r.status, time.perf_counter() - start, r.headers
    except urllib.error.HTTPError as e:
        return e.code, time.perf_counter() - start, e.headers


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--site", required=True, help="the live site, e.g. https://34-126-94-25.sslip.io")
    ap.add_argument("--repeat", type=int, default=10)
    a = ap.parse_args()
    site = a.site.rstrip("/")
    lines = [f"Live timing {datetime.now():%Y-%m-%d %H:%M} from this computer over the internet; "
             f"{a.repeat} requests each, one at a time, no sign-in. Site: {site}", ""]
    ok = True
    for name, path in PATHS:
        results = [fetch(site + path) for _ in range(a.repeat)]
        times = [s for _, s, _ in results]
        bad = sum(1 for code, _, _ in results if code != 200)
        ok &= bad == 0
        lines.append(f"{name:<16} {path:<26} median {statistics.median(times):.3f} s   slowest {max(times):.3f} s"
                     f"   not 200: {bad}")
    lines += ["", "Security headers on /:"]
    _, _, h = fetch(site + "/")
    for name in HEADERS:
        value = h.get(name)
        ok &= value is not None
        lines.append(f"  {name}: {value if value else 'MISSING'}")
    lines += ["", "PASS: every answer was 200 and every header is there" if ok else "FAIL: see the lines above"]
    text = "\n".join(lines)
    print(text)
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"live_timing_{datetime.now():%Y-%m-%d}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(f"\nWritten {path}")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
