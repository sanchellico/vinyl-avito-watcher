#!/usr/bin/env python3
"""Manual: pass a Discogs sell/item URL or id as argv[1]."""
import json
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
cfg = json.loads((ROOT / "config.json").read_text())
token = cfg["discogs_token"]
raw = sys.argv[1] if len(sys.argv) > 1 else ""
import re

m = re.search(r"/sell/item/(\d+)", raw) or re.search(r"^(\d+)$", raw)
if not m:
    print("usage: test_listing_api.py <url|id>")
    sys.exit(1)
lid = m.group(1)
headers = {
    "User-Agent": "VinylAvitoWatcher/1.0",
    "Authorization": f"Discogs token={token}",
}
r = httpx.get(f"https://api.discogs.com/marketplace/listings/{lid}", headers=headers, timeout=20)
print(r.status_code)
print(r.text[:1200])
