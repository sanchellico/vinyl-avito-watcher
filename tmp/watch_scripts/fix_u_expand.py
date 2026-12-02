#!/usr/bin/env python3
from pathlib import Path

p = Path("/root/price_bot/sync_watch_products.py")
text = p.read_text()

old = '''def format_watch_product_name(display: str) -> str:
    t = strip_price_and_flags(display)
    t = re.sub(r"^[⚫️🔘]\\s*", "", t)
    t = re.sub(r"^AW\\s+", "Apple Watch ", t, flags=re.I)
    if not t.lower().startswith("apple watch"):
        t = "Apple Watch " + t
    t = re.sub(r"\\bSE2\\b", "SE 2", t, flags=re.I)
    t = re.sub(r"\\bSE3\\b", "SE 3", t, flags=re.I)
    t = re.sub(r"\\bUltra(\\d)\\b", r"Ultra \\1", t, flags=re.I)
    t = re.sub(r"\\bU([1-4])\\b", r"Ultra \\1", t)
    t = re.sub(r"\\bS(\\d{1,2})\\b", r"Series \\1", t)'''

new = '''def format_watch_product_name(display: str) -> str:
    t = strip_price_and_flags(display)
    t = re.sub(r"^[⚫️🔘\\ufe0f]+\\s*", "", t)
    t = re.sub(r"^AW\\s+", "Apple Watch ", t, flags=re.I)
    if not t.lower().startswith("apple watch"):
        t = "Apple Watch " + t
    t = re.sub(r"\\bSE2\\b", "SE 2", t, flags=re.I)
    t = re.sub(r"\\bSE3\\b", "SE 3", t, flags=re.I)
    t = re.sub(r"\\bUltra(\\d)\\b", r"Ultra \\1", t, flags=re.I)
    t = re.sub(r"\\bU([1-4])\\b", r"Ultra \\1", t, flags=re.I)
    t = re.sub(r"\\bS(\\d{1,2})\\b", r"Series \\1", t)'''

if old not in text:
    # Show nearby lines for debugging
    for i, line in enumerate(text.splitlines(), 1):
        if 111 <= i <= 125:
            print(f"{i}: {repr(line)}")
    raise SystemExit("old block not found")

p.write_text(text.replace(old, new, 1))
print("patched OK")

import sys
sys.path.insert(0, "/root/price_bot")
import importlib
import sync_watch_products as sw
importlib.reload(sw)
for s in [
    "u2 Black Ocean",
    "u3 Black Ti Alpine Loop M",
    "u4 Natural / Gray Ocean Band",
    "⚫️AW Ultra 3 (2025) 49 black titanium case with black ocean band 🇺🇸 - 55.500",
    "🔘AW Ultra 3 (2025) 49 natural titanium case with anchor blue ocean band 🇺🇸 - 55.500",
]:
    print(sw.format_watch_product_name(s))
