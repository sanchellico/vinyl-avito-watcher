#!/usr/bin/env python3
"""Patch price_bot for Apple Watch Series 12 + modern TOP/BIGBAG parsers."""
from pathlib import Path
import re

ROOT = Path("/root/price_bot")


def replace_once(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise SystemExit(f"MISSING: {label}")
    return text.replace(old, new, 1)


# ---------- merge_aw_ap.py ----------
merge = (ROOT / "merge_aw_ap.py").read_text()

old_bb = r'''def parse_watch_bb(text):
    items = []
    lines = text.split('\n')
    in_sec = False
    for line in lines:
        s = line.strip().replace('**', '')
        if not s: continue
        if 'apple watch' in s.lower() or s.lower().startswith('se2') or s.lower().startswith('se3'):
            in_sec = True
        if re.match(r'^(AirPods|iPhone|iPad|Mac)', s, re.IGNORECASE):
            in_sec = False
        if not in_sec: continue
        m = re.search(r'([\d.]+)\s*$', s)
        if not m: continue
        p = m.group(1).replace('.','')
        try: price = int(p)
        except: continue
        if price < 5000: continue
        model = s[:m.start()].strip()
        new_p = mkup(price, 0.05, 1600)
        fmt = f'{new_p:,}'.replace(',','.')
        disp = clean(f'{model} {fmt}')
        if disp:
            items.append((disp, normalize(model), new_p))
    return items'''

new_bb = r'''def parse_watch_bb(text):
    items = []
    lines = text.split('\n')
    in_sec = False
    for line in lines:
        s = line.strip().replace('**', '').strip('`').strip()
        if not s: continue
        if 'apple watch' in s.lower() or re.match(r'^(se[23]|s\d{1,2}|u[1-4]|ultra)\b', s, re.I):
            in_sec = True
        if re.match(r'^(AirPods|iPhone|iPad|Mac)\b', s, re.IGNORECASE) and 'watch' not in s.lower():
            in_sec = False
            continue
        if not in_sec: continue
        # section headers without prices
        if re.match(r'^Apple Watch\b', s, re.I) and not re.search(r'\d{4,6}|\d+\.\d{3}', s):
            continue
        m = re.search(r'([\d.]+)\s*$', s)
        if not m: continue
        p = m.group(1).replace('.','')
        try: price = int(p)
        except: continue
        if price < 5000: continue
        model = s[:m.start()].strip()
        model = re.sub(r'[\U0001F1E0-\U0001F1FF]+', '', model).strip()
        new_p = mkup(price, 0.05, 1600)
        fmt = f'{new_p:,}'.replace(',','.')
        disp = clean(f'{model} {fmt}')
        if disp:
            items.append((disp, normalize(model), new_p))
    return items'''

old_tp = r'''def parse_watch_tp(text):
    items = []
    lines = text.split('\n')
    in_sec = False
    for line in lines:
        s = line.strip().replace('**','')
        if not s: continue
        if 'Apple Watch' in s and s.startswith('➖'):
            in_sec = True; continue
        if s.startswith('➖') and 'Watch' not in s and 'SE' not in s and 'Ultra' not in s and 'S8' not in s and 'S10' not in s and 'S11' not in s:
            in_sec = False; continue
        if s.startswith('➖'):
            continue  # sub-section header like ➖➖➖➖SE 3 2025
        if not in_sec: continue
        nums = list(re.finditer(r'\b(\d{4,6})\b', s))
        if not nums: continue
        last = nums[-1]
        try: price = int(last.group(1))
        except: continue
        if price < 5000: continue
        model = s[:last.start()].strip()
        new_p = mkup(price, 0.05, 1600)
        fmt = f'{new_p:,}'.replace(',','.')
        disp = clean(f'{model} {fmt}')
        if disp:
            items.append((disp, normalize(model), new_p))
    return items'''

new_tp = r'''def parse_watch_tp(text):
    """Parse Top Price Apple Watch block (legacy minus headers or new ЧАСЫ / — Apple —)."""
    items = []
    lines = text.split('\n')
    in_sec = False
    for line in lines:
        raw = line.strip()
        s = raw.replace('**', '').strip('`').strip()
        if not s: continue
        # New TOP format
        if re.search(r'ЧАСЫ|Apple Watch', s, re.I) and (raw.startswith('**') or s.startswith('➖') or s.startswith('—')):
            if re.search(r'Samsung|Garmin|Galaxy|Huawei|Xiaomi', s, re.I):
                in_sec = False
                continue
            in_sec = True
            continue
        if re.match(r'^—\s*Apple\s*—', s, re.I) or re.match(r'^➖+.*Apple', s, re.I):
            in_sec = True
            continue
        if re.match(r'^—\s*Samsung', s, re.I) or (s.startswith('➖') and re.search(r'Samsung|Garmin|Galaxy', s, re.I)):
            in_sec = False
            continue
        # Legacy: Apple Watch header
        if 'Apple Watch' in s and s.startswith('➖'):
            in_sec = True
            continue
        if s.startswith('➖') and not re.search(r'Watch|\bSE\b|Ultra|\bS\d{1,2}\b', s, re.I):
            in_sec = False
            continue
        if s.startswith('➖') or re.match(r'^—\s*.+\s*—$', s):
            continue
        if not in_sec: continue
        if re.match(r'^Watch\s*[89]\b', s, re.I):
            continue
        nums = list(re.finditer(r'\b(\d{4,6})\b', s))
        if not nums: continue
        last = nums[-1]
        try: price = int(last.group(1))
        except: continue
        if price < 5000: continue
        model = s[:last.start()].strip()
        model = re.sub(r'[\U0001F1E0-\U0001F1FF]+', '', model).strip()
        if not re.search(r'\b(SE\s*[23]?|S\d{1,2}|Ultra|U[1-4])\b', model, re.I):
            continue
        new_p = mkup(price, 0.05, 1600)
        fmt = f'{new_p:,}'.replace(',','.')
        disp = clean(f'{model} {fmt}')
        if disp:
            items.append((disp, normalize(model), new_p))
    return items'''

merge = replace_once(merge, old_bb, new_bb, "parse_watch_bb")
merge = replace_once(merge, old_tp, new_tp, "parse_watch_tp")

old_groups = """        elif 's10 ' in dl:
            g = 'Apple Watch S10'
        elif 's11 ' in dl:
            g = 'Apple Watch S11'
        elif 'ultra 3' in dl:"""
new_groups = """        elif 's10 ' in dl:
            g = 'Apple Watch S10'
        elif 's11 ' in dl:
            g = 'Apple Watch S11'
        elif 's12 ' in dl:
            g = 'Apple Watch S12'
        elif 'ultra 3' in dl:"""
merge = replace_once(merge, old_groups, new_groups, "merge_watch groups")

old_order = """    order = ['Apple Watch SE 2', 'Apple Watch SE 3 (2025)', 'Apple Watch S8',
             'Apple Watch S9', 'Apple Watch S10', 'Apple Watch S11',
             'Apple Watch Ultra', 'Apple Watch Ultra 2', 'Apple Watch Ultra 3',
             'Apple Watch']"""
new_order = """    order = ['Apple Watch SE 2', 'Apple Watch SE 3 (2025)', 'Apple Watch S8',
             'Apple Watch S9', 'Apple Watch S10', 'Apple Watch S11', 'Apple Watch S12',
             'Apple Watch Ultra', 'Apple Watch Ultra 2', 'Apple Watch Ultra 3',
             'Apple Watch']"""
merge = replace_once(merge, old_order, new_order, "merge_watch order")

needle = "t = t.replace('type c', 'usb-c').replace('type-c', 'usb-c')"
repl = (
    "t = t.replace('type c', 'usb-c').replace('type-c', 'usb-c')\n"
    "    t = re.sub(r'^aw\\s+', '', t)\n"
    "    t = re.sub(r'\\bbronze\\b', 'dark bronze', t)\n"
    "    t = re.sub(r'\\b(?<!light )gold\\b', 'light gold', t)\n"
    "    t = re.sub(r'\\bgrey\\b', 'space gray', t)\n"
    "    t = re.sub(r'\\bgray\\b', 'space gray', t)"
)
merge = replace_once(merge, needle, repl, "normalize aliases")

(ROOT / "merge_aw_ap.py").write_text(merge)
print("patched merge_aw_ap.py")

# ---------- product_taxonomy.py ----------
tax = (ROOT / "product_taxonomy.py").read_text()
tax = replace_once(
    tax,
    '''WATCH_MODEL_SLUGS = {
    "Apple Watch Ultra": "watch-ultra",
    "Apple Watch Ultra 2": "watch-ultra",
    "Apple Watch Ultra 3": "watch-ultra",
    "Apple Watch Series 10": "watch-series-10",
    "Apple Watch Series 11": "watch-series-11",
    "Apple Watch SE": "watch-se",
    "Apple Watch SE 2": "watch-se",
    "Apple Watch SE 3": "watch-se",
}''',
    '''WATCH_MODEL_SLUGS = {
    "Apple Watch Ultra": "watch-ultra",
    "Apple Watch Ultra 2": "watch-ultra",
    "Apple Watch Ultra 3": "watch-ultra",
    "Apple Watch Series 12": "watch-series-12",
    "Apple Watch Series 11": "watch-series-11",
    "Apple Watch Series 10": "watch-series-10",
    "Apple Watch SE": "watch-se",
    "Apple Watch SE 2": "watch-se",
    "Apple Watch SE 3": "watch-se",
}''',
    "WATCH_MODEL_SLUGS",
)
tax = replace_once(
    tax,
    '''WATCH_SUB_ORDER = {
    "watch-ultra": 10,
    "watch-series-11": 20,
    "watch-series-10": 30,
    "watch-se": 40,
}''',
    '''WATCH_SUB_ORDER = {
    "watch-ultra": 10,
    "watch-series-12": 20,
    "watch-series-11": 30,
    "watch-series-10": 40,
    "watch-se": 50,
}''',
    "WATCH_SUB_ORDER",
)
tax = replace_once(
    tax,
    '''    if re.search(r"\\bseries\\s*11\\b|\\bs11\\b", low):
        return "Apple Watch Series 11"
    if re.search(r"\\bseries\\s*10\\b|\\bs10\\b", low):
        return "Apple Watch Series 10"''',
    '''    if re.search(r"\\bseries\\s*12\\b|\\bs12\\b", low):
        return "Apple Watch Series 12"
    if re.search(r"\\bseries\\s*11\\b|\\bs11\\b", low):
        return "Apple Watch Series 11"
    if re.search(r"\\bseries\\s*10\\b|\\bs10\\b", low):
        return "Apple Watch Series 10"''',
    "_detect_watch_model",
)
(ROOT / "product_taxonomy.py").write_text(tax)
print("patched product_taxonomy.py")

# ---------- sync_watch_products.py ----------
sync = (ROOT / "sync_watch_products.py").read_text()
sync = replace_once(
    sync,
    '''def is_managed_watch(name: str) -> bool:
    low = name.lower()
    if not low.startswith("apple watch"):
        return False
    return bool(
        re.search(
            r"\\b(ultra|series|se\\s*[23]?|se2|se3|s[89]|s10|s11)\\b",
            low,
        )
    )''',
    '''def is_managed_watch(name: str) -> bool:
    low = name.lower()
    if not low.startswith("apple watch"):
        return False
    return bool(
        re.search(
            r"\\b(ultra|series|se\\s*[23]?|se2|se3|s[89]|s10|s11|s12)\\b",
            low,
        )
    )''',
    "is_managed_watch",
)

old_fetch = '''async def fetch_watch_catalog():
    client = TelegramClient(SESSION_PATH, API_ID, API_HASH)
    await client.connect()

    bb_aw = ""
    async for msg in client.iter_messages(BIGBAG_ID, limit=30):
        txt = msg.text or ""
        if "Apple Watch" in txt:
            bb_aw = txt
            break

    tp_aw = (await client.get_messages(TOP_PRICE_ID, ids=1161)).text or ""

    amt_aw = ""
    async for msg in client.iter_messages(AMT_ID, limit=100):
        txt = msg.text or ""
        if "⌚" in txt and "apple watch" in txt.lower():
            amt_aw = txt
            break'''

new_fetch = '''async def fetch_watch_catalog():
    try:
        from tg_client import make_client
        client = make_client(SESSION_PATH, API_ID, API_HASH)
    except Exception:
        client = TelegramClient(SESSION_PATH, API_ID, API_HASH)
    await client.connect()

    bb_aw = ""
    async for msg in client.iter_messages(BIGBAG_ID, limit=40):
        txt = msg.text or ""
        if "Apple Watch" in txt or re.search(r"\\bS1[0-2]\\b", txt or ""):
            bb_aw = txt
            break

    tp_aw = ""
    async for msg in client.iter_messages(TOP_PRICE_ID, limit=80):
        txt = msg.text or ""
        head = (txt.split("\\n")[0] if txt else "")
        if "ЧАСЫ" in head or ("Apple Watch" in txt[:300] and "S12" in txt):
            tp_aw = txt
            break
        if "Apple Watch" in txt and txt.strip().startswith("➖"):
            tp_aw = txt
            break

    amt_aw = ""
    async for msg in client.iter_messages(AMT_ID, limit=120):
        txt = msg.text or ""
        if "⌚" in txt and "apple watch" in txt.lower():
            amt_aw = txt
            break'''

sync = replace_once(sync, old_fetch, new_fetch, "fetch_watch_catalog")
(ROOT / "sync_watch_products.py").write_text(sync)
print("patched sync_watch_products.py")

# ---------- wp_subcategory_map.php ----------
mp = (ROOT / "wp_subcategory_map.php").read_text()
mp = replace_once(
    mp,
    "'watch-ultra', 'watch-series-10', 'watch-series-11', 'watch-se',",
    "'watch-ultra', 'watch-series-12', 'watch-series-11', 'watch-series-10', 'watch-se',",
    "wp_subcategory_map",
)
(ROOT / "wp_subcategory_map.php").write_text(mp)
print("patched wp_subcategory_map.php")

# ---------- enrich_watch_from_pitergsm.py ----------
en = (ROOT / "enrich_watch_from_pitergsm.py").read_text()
if "series-12" not in en:
    en = replace_once(
        en,
        'PITERGSM_CATALOG = "https://pitergsm.ru/catalog/watch/apple-watch/"',
        'PITERGSM_CATALOG = "https://pitergsm.ru/catalog/watch/apple-watch/"\n'
        "PITERGSM_SERIES_URLS = [\n"
        '    "https://pitergsm.ru/catalog/watch/apple-watch/",\n'
        '    "https://pitergsm.ru/catalog/watch/apple-watch/series-12/",\n'
        '    "https://pitergsm.ru/catalog/watch/apple-watch/series-11/",\n'
        "]",
        "PITERGSM_SERIES_URLS",
    )
    en = replace_once(
        en,
        "    page = fetch_url(PITERGSM_CATALOG)\n    page_urls = [PITERGSM_CATALOG]",
        "    page_urls = []\n"
        "    for base in PITERGSM_SERIES_URLS:\n"
        "        try:\n"
        "            page = fetch_url(base)\n"
        "        except Exception as e:\n"
        '            log.error("Failed %s: %s", base, e)\n'
        "            continue\n"
        "        page_urls.append(base)\n"
        "        for rel in sorted(set(re.findall("
        "r'href=\"(/catalog/watch/apple-watch/[^\"]*\\?PAGEN[^\"]+)\"', page))):\n"
        '            page_urls.append(f"https://pitergsm.ru{rel}")\n'
        "    seen_u = set()\n"
        "    page_urls = [u for u in page_urls if not (u in seen_u or seen_u.add(u))]",
        "scrape page_urls",
    )
    (ROOT / "enrich_watch_from_pitergsm.py").write_text(en)
    print("patched enrich_watch_from_pitergsm.py")
else:
    print("enrich already has series-12")

print("ALL_OK")
