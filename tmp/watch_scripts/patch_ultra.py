#!/usr/bin/env python3
from pathlib import Path

# --- patch sync_watch_products.py ---
p = Path("/root/price_bot/sync_watch_products.py")
text = p.read_text()
old = '''def format_watch_product_name(display: str) -> str:
    t = strip_price_and_flags(display)
    t = re.sub(r"^⚫️\\s*", "", t)
    t = re.sub(r"^AW\\s+", "Apple Watch ", t, flags=re.I)
    if not t.lower().startswith("apple watch"):
        t = "Apple Watch " + t
    t = re.sub(r"\\bSE2\\b", "SE 2", t, flags=re.I)
    t = re.sub(r"\\bSE3\\b", "SE 3", t, flags=re.I)
    t = re.sub(r"\\bS(\\d{1,2})\\b", r"Series \\1", t)'''
new = '''def format_watch_product_name(display: str) -> str:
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
if old not in text:
    raise SystemExit("format_watch_product_name block not found")
text = text.replace(old, new, 1)

old2 = '''def detect_section(name: str, dedup_key: str) -> str:
    low = (name + " " + dedup_key).lower()
    if "ultra" in low:
        return "ultra"'''
new2 = '''def detect_section(name: str, dedup_key: str) -> str:
    low = (name + " " + dedup_key).lower()
    if "ultra" in low or re.search(r"\\bu[1-4]\\b", low):
        return "ultra"'''
if old2 not in text:
    raise SystemExit("detect_section block not found")
text = text.replace(old2, new2, 1)

old3 = '''    return bool(
        re.search(
            r"\\b(ultra|series|se\\s*[23]?|se2|se3|s[89]|s10|s11|s12)\\b",
            low,
        )
    )'''
new3 = '''    return bool(
        re.search(
            r"\\b(ultra|u[1-4]|series|se\\s*[23]?|se2|se3|s[89]|s10|s11|s12)\\b",
            low,
        )
    )'''
if old3 not in text:
    raise SystemExit("is_managed_watch block not found")
text = text.replace(old3, new3, 1)
p.write_text(text)
print("patched sync_watch_products.py")

# --- patch product_taxonomy.py ---
p = Path("/root/price_bot/product_taxonomy.py")
text = p.read_text()
old = '''WATCH_MODEL_SLUGS = {
    "Apple Watch Ultra": "watch-ultra",
    "Apple Watch Ultra 2": "watch-ultra",
    "Apple Watch Ultra 3": "watch-ultra",'''
new = '''WATCH_MODEL_SLUGS = {
    "Apple Watch Ultra": "watch-ultra",
    "Apple Watch Ultra 2": "watch-ultra",
    "Apple Watch Ultra 3": "watch-ultra",
    "Apple Watch Ultra 4": "watch-ultra",'''
if old not in text:
    raise SystemExit("WATCH_MODEL_SLUGS not found")
text = text.replace(old, new, 1)

old = '''    if "ultra" in low:
        if "ultra 3" in low:
            return "Apple Watch Ultra 3"
        if "ultra 2" in low:
            return "Apple Watch Ultra 2"
        return "Apple Watch Ultra"'''
new = '''    if "ultra" in low or re.search(r"\\bu[1-4]\\b", low):
        if "ultra 4" in low or re.search(r"\\bu4\\b", low):
            return "Apple Watch Ultra 4"
        if "ultra 3" in low or re.search(r"\\bu3\\b", low):
            return "Apple Watch Ultra 3"
        if "ultra 2" in low or re.search(r"\\bu2\\b", low):
            return "Apple Watch Ultra 2"
        return "Apple Watch Ultra"'''
if old not in text:
    raise SystemExit("_detect_watch_model ultra block not found")
text = text.replace(old, new, 1)
p.write_text(text)
print("patched product_taxonomy.py")

# --- patch enrich_watch_from_pitergsm.py ---
p = Path("/root/price_bot/enrich_watch_from_pitergsm.py")
text = p.read_text()
old = '''PITERGSM_SERIES_URLS = [
    "https://pitergsm.ru/catalog/watch/apple-watch/",
    "https://pitergsm.ru/catalog/watch/apple-watch/series-12/",
    "https://pitergsm.ru/catalog/watch/apple-watch/series-11/",
]'''
new = '''PITERGSM_SERIES_URLS = [
    "https://pitergsm.ru/catalog/watch/apple-watch/",
    "https://pitergsm.ru/catalog/watch/apple-watch/series-12/",
    "https://pitergsm.ru/catalog/watch/apple-watch/series-11/",
    "https://pitergsm.ru/catalog/watch/apple-watch/series-ultra-2/",
    "https://pitergsm.ru/catalog/watch/apple-watch/series-ultra-2-2024/",
    "https://pitergsm.ru/catalog/watch/apple-watch/series-ultra-3-2025/",
    "https://pitergsm.ru/catalog/watch/apple-watch/series-ultra-4/",
]'''
if old not in text:
    raise SystemExit("PITERGSM_SERIES_URLS not found")
text = text.replace(old, new, 1)

old = '''def detect_section(name: str) -> str:
    low = name.lower()
    if "ultra" in low:
        return "ultra"'''
new = '''def detect_section(name: str) -> str:
    low = name.lower()
    if "ultra" in low or re.search(r"\\bu[1-4]\\b", low):
        return "ultra"'''
if old not in text:
    raise SystemExit("enrich detect_section not found")
text = text.replace(old, new, 1)
p.write_text(text)
print("patched enrich_watch_from_pitergsm.py")
print("OK")
