#!/usr/bin/env python3
import html
import json
import re
import sys

sys.path.insert(0, "/root/price_bot")
from enrich_watch_from_pitergsm import fetch_url

bases = [
    "https://pitergsm.ru/catalog/watch/apple-watch/series-ultra-4/",
    "https://pitergsm.ru/catalog/watch/apple-watch/series-ultra-4/?PAGEN_2=2",
    "https://pitergsm.ru/catalog/watch/apple-watch/series-ultra-4/?PAGEN_2=3",
]
seen = set()
rows = []
for url in bases:
    page = fetch_url(url)
    blocks = re.findall(
        r'<script type="application/ld\+json"[^>]*>\s*(\{.*?\})\s*</script>',
        page,
        re.S,
    )
    print(f"PAGE {url} blocks={len(blocks)}", file=sys.stderr)
    for block in blocks:
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        if data.get("@type") != "ItemList":
            continue
        for entry in data.get("itemListElement", []):
            item = entry.get("item", {})
            name = html.unescape(item.get("name", "")).strip()
            image = item.get("image") or ""
            if isinstance(image, list):
                image = image[0] if image else ""
            if not name or "Ultra 4" not in name or name in seen:
                continue
            seen.add(name)
            rows.append({"name": name, "image": image, "url": item.get("url", "")})

print(json.dumps(rows, ensure_ascii=False, indent=2))
