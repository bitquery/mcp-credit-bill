#!/usr/bin/env python3
"""Prints the MCP points used in the current billing period, from account.bitquery.io/api/usage.

Reads BITQUERY_ACCOUNT_TOKEN from .env and never prints it. Takes about a second.
  python3 usage.py            one reading
  python3 usage.py --label t1 one reading, appended to results/usage-log.csv with a label
"""
import csv, json, os, sys, time, urllib.request
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))

def token():
    for line in open(os.path.join(HERE, ".env")):
        k, _, v = line.strip().partition("=")
        if k == "BITQUERY_ACCOUNT_TOKEN":
            return v
    sys.exit("BITQUERY_ACCOUNT_TOKEN missing from .env")

def mcp_points():
    req = urllib.request.Request("https://account.bitquery.io/api/usage",
                                 headers={"Authorization": f"Bearer {token()}", "User-Agent": "mcp-credit-bill/1.0"})
    d = json.load(urllib.request.urlopen(req, timeout=20))
    return d["billing_period"]["usage"]["mcp_points_usage"]

def wait_for_change(start, settle=90, timeout=600, every=30):
    """Polls until the counter moves off `start`, then until it holds still for `settle` seconds."""
    t0 = time.time(); last = start; changed_at = None
    while time.time() - t0 < timeout:
        time.sleep(every)
        v = mcp_points()
        ts = datetime.now(timezone.utc).strftime("%H:%M:%S")
        print(f"  {ts} UTC  {v:,}", flush=True)
        if v != last:
            last, changed_at = v, time.time()
        elif changed_at and time.time() - changed_at >= settle:
            return last
    return last


if __name__ == "__main__":
    label = sys.argv[sys.argv.index("--label") + 1] if "--label" in sys.argv else ""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    pts = mcp_points()
    if "--wait" in sys.argv:
        print(f"{now} UTC  start {pts:,}; waiting for the counter to move and settle (about 4-6 minutes)", flush=True)
        pts = wait_for_change(pts)
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    print(f"{now} UTC  MCP points used this period: {pts:,}" + (f"  [{label}]" if label else ""))
    if label:
        os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
        path = os.path.join(HERE, "results", "usage-log.csv")
        new = not os.path.exists(path)
        with open(path, "a", newline="") as f:
            w = csv.writer(f)
            if new: w.writerow(["time_utc", "label", "mcp_points_used"])
            w.writerow([now, label, pts])

