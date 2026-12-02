#!/usr/bin/env python3
"""Quick smoke test: PoW + one search query."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from watcher.avito import fetch_search

cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
proxy = (cfg.get("avito_proxy") or "").strip() or None
print("proxy:", "yes" if proxy else "no")
items = fetch_search("винил пластинка", proxy=proxy)
print("count:", len(items))
for it in items[:5]:
    print(f"- {it.price} | {it.title[:70]} | {it.url}")
