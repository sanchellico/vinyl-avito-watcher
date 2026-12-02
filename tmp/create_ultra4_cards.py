#!/usr/bin/env python3
"""Create missing Apple Watch Ultra 4 cards from Top re:sale prices and Piter GSM photos."""
from __future__ import annotations

import asyncio
import json
import re
import subprocess
import sys

sys.path.insert(0, "/root/price_bot")

from merge_aw_ap import API_HASH, API_ID, mkup, normalize
from product_image_edit import prepare_product_image
from product_taxonomy import enrich_catalog_item
from sync_watch_products import DESC, WATCH_CATEGORY_ID, make_sku, short_description
from tg_client import make_client
from wp_pricing import channel_to_site_price

TOP_RESALE = -1001963407298
WATCH_MSG = 13
WP_DOCKER = "deviceme-wp"

# Price-line key -> official Piter GSM title. None = do not publish.
ROUTES = {
    ("black", "ocean", ""): "Apple Watch Ultra 4 (2026) 49mm Black Titanium Case with Translucent Black Ocean Band",
    ("black", "alpine", "s"): "Apple Watch Ultra 4 (2026) 49mm Black Titanium Case with Burgundy Alpine Loop Small",
    ("black", "alpine", "m"): "Apple Watch Ultra 4 (2026) 49mm Black Titanium Case with Burgundy Alpine Loop Medium",
    ("black", "alpine", "l"): "Apple Watch Ultra 4 (2026) 49mm Black Titanium Case with Burgundy Alpine Loop Large",
    ("black", "trail", "sm"): "Apple Watch Ultra 4 (2026) 49mm Black Titanium Case with Burgundy Trail Loop (S/M)",
    ("black", "trail", "ml"): "Apple Watch Ultra 4 (2026) 49mm Black Titanium Case with Burgundy Trail Loop (M/L)",
    ("black", "trail", "s"): None,  # Gray Trail Loop at a broken price
    ("natural", "trail", "ml"): "Apple Watch Ultra 4 (2026) 49mm Natural Titanium Case with Sand Trail Loop (M/L)",
    ("natural", "alpine", "m"): "Apple Watch Ultra 4 (2026) 49mm Natural Titanium Case with Desert Alpine Loop Medium",
    ("natural", "alpine", "l"): "Apple Watch Ultra 4 (2026) 49mm Natural Titanium Case with Desert Alpine Loop Large",
    ("natural", "sport", "m"): None,  # no matching photo on Piter GSM
    ("natural", "ocean", ""): "Apple Watch Ultra 4 (2026) 49mm Natural Titanium Case with Translucent Gray Ocean Band",
}

PITER_IMAGES = {
    "Apple Watch Ultra 4 (2026) 49mm Black Titanium Case with Translucent Black Ocean Band": "https://pitergsm.ru/upload/iblock/9b8/33scb4j7djaic0oxq3q02w86paoufgbv.jpg",
    "Apple Watch Ultra 4 (2026) 49mm Black Titanium Case with Burgundy Alpine Loop Small": "https://pitergsm.ru/upload/iblock/7b1/1743oragnsk8aon93xahozrfxjbrswma.jpg",
    "Apple Watch Ultra 4 (2026) 49mm Black Titanium Case with Burgundy Alpine Loop Medium": "https://pitergsm.ru/upload/iblock/de9/9j6425mh6u570f6emtjgty2fjbw077h1.jpg",
    "Apple Watch Ultra 4 (2026) 49mm Black Titanium Case with Burgundy Alpine Loop Large": "https://pitergsm.ru/upload/iblock/a59/bjz0o0ek62hry80a97xfek5q2wb4mmx5.jpg",
    "Apple Watch Ultra 4 (2026) 49mm Black Titanium Case with Burgundy Trail Loop (S/M)": "https://pitergsm.ru/upload/iblock/d62/5od5izcaqyg2tpgy3i72s6vcpnnz6fyv.jpg",
    "Apple Watch Ultra 4 (2026) 49mm Black Titanium Case with Burgundy Trail Loop (M/L)": "https://pitergsm.ru/upload/iblock/5b3/fkcb7pbtofh5h54px8o49p29erivv6vy.jpg",
    "Apple Watch Ultra 4 (2026) 49mm Natural Titanium Case with Sand Trail Loop (M/L)": "https://pitergsm.ru/upload/iblock/7e8/rzj0cwk697fh79qoq08xn1vkif67o1vp.jpg",
    "Apple Watch Ultra 4 (2026) 49mm Natural Titanium Case with Desert Alpine Loop Medium": "https://pitergsm.ru/upload/iblock/5bf/fo9g5bybqn7152666mo68ypmng75ws5p.jpg",
    "Apple Watch Ultra 4 (2026) 49mm Natural Titanium Case with Desert Alpine Loop Large": "https://pitergsm.ru/upload/iblock/c81/ce4yg35a27a15o42b4dvrzkjn0f0vfso.jpg",
    "Apple Watch Ultra 4 (2026) 49mm Natural Titanium Case with Translucent Gray Ocean Band": "https://pitergsm.ru/upload/iblock/4d8/n3lkvpknzpeg1ln9nm34kwpdf8rupedp.jpg",
}


def site_price(raw: int) -> int:
    return channel_to_site_price(mkup(raw, 0.05, 1600))


def signature(text: str):
    t = text.lower().replace("alp lp", "alpine loop").replace("titanium", "ti")
    if "natural ti case" in t or "natural /" in t or "natural desert" in t or "natural gray" in t or "natural trail" in t or "natural sand" in t or "natural ti" in t:
        case = "natural"
    elif "black" in t:
        case = "black"
    else:
        case = "natural"
    band = ""
    for name in ("ocean", "alpine", "trail", "sport", "milanese"):
        if name in t:
            band = name
            break
    color = ""
    for name in ("burgundy", "desert", "sand", "gray", "grey", "kelp", "olive", "umber"):
        if name in t:
            color = "gray" if name == "grey" else name
            break
    if not color and band == "ocean" and "black" in t:
        color = "black"
    if re.search(r"s/m", t):
        size = "sm"
    elif re.search(r"m/l|l/m", t):
        size = "ml"
    elif re.search(r"\bsmall\b|\(s\)|\bloop\s+s\b", t):
        size = "s"
    elif re.search(r"\bmedium\b|\(m\)|\bloop\s+m\b", t):
        size = "m"
    elif re.search(r"\blarge\b|\(l\)|\bloop\s+l\b", t):
        size = "l"
    else:
        size = ""
    return (case, band, color, size)


def price_key(line: str):
    t = line.lower()
    case = "black" if "black" in t else "natural"
    if "ocean" in t:
        band = "ocean"
    elif "alpine" in t:
        band = "alpine"
    elif "trail" in t:
        band = "trail"
    elif "sport" in t:
        band = "sport"
    else:
        band = ""
    m = re.search(r"\((s/m|l/m|m/l|s|m|l)\)", t)
    size = ""
    if m:
        size = m.group(1)
        if size == "l/m":
            size = "ml"
        elif size == "m/l":
            size = "ml"
        elif size == "s/m":
            size = "sm"
    return (case, band, size)


def wp_json(code: str) -> str:
    r = subprocess.run(
        ["docker", "exec", WP_DOCKER, "wp", "eval", code, "--allow-root"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if r.returncode != 0:
        raise SystemExit(r.stderr[-500:] or r.stdout[-500:])
    return r.stdout


def load_wp_ultra4():
    raw = wp_json(
        r'''
$q = new WP_Query(array(
  "post_type" => "product",
  "post_status" => "publish",
  "posts_per_page" => 200,
  "s" => "Ultra 4",
));
$out = array();
foreach ($q->posts as $p) {
  if (stripos($p->post_title, "Ultra 4") === false) continue;
  $prod = wc_get_product($p->ID);
  $out[] = array(
    "id" => $p->ID,
    "name" => $p->post_title,
    "price" => (int) $prod->get_price(),
    "thumb" => (int) $prod->get_image_id(),
    "sku" => (string) $prod->get_sku(),
  );
}
echo json_encode($out, JSON_UNESCAPED_UNICODE);
'''
    )
    return json.loads(raw.strip() or "[]")


def subcat_map():
    raw = wp_json(
        r'''
$map = array();
$terms = get_terms(array("taxonomy" => "product_cat", "hide_empty" => false));
foreach ($terms as $t) {
  $map[$t->slug] = (int) $t->term_id;
}
echo json_encode($map);
'''
    )
    return json.loads(raw)


async def fetch_ultra4_lines():
    client = make_client("/root/price_bot/price_updater_session", API_ID, API_HASH)
    await client.connect()
    msg = await client.get_messages(TOP_RESALE, ids=WATCH_MSG)
    await client.disconnect()
    txt = msg.message or ""
    lines = []
    grab = False
    for line in txt.splitlines():
        if "Apple Watch Ultra 4" in line and "Ultra 4 " not in line:
            grab = True
            continue
        if grab and line.startswith("Apple Watch"):
            break
        if grab and "Ultra 4" in line:
            lines.append(line.strip())
    if len(lines) < 8:
        raise SystemExit(f"Ultra 4 block too short: {len(lines)}")
    return lines


def build_item(name: str, raw: int, subcats: dict) -> dict:
    price = site_price(raw)
    item = {
        "name": name,
        "price": price,
        "channel_raw": raw,
        "sku": make_sku(normalize(name)),
        "short_description": short_description(name, price),
        "description": DESC["ultra"],
        "stock_status": "instock",
    }
    enrich_catalog_item(item, "watch", WATCH_CATEGORY_ID, subcats)
    return item


def apply_sync(payload: dict) -> dict:
    path = "/tmp/ultra4_sync_payload.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    subprocess.run(["docker", "cp", path, f"{WP_DOCKER}:{path}"], check=True, timeout=30)
    subprocess.run(
        ["docker", "cp", "/root/price_bot/wp_apply_product_sync.php", f"{WP_DOCKER}:/tmp/wp_apply_product_sync.php"],
        check=True,
        timeout=30,
    )
    r = subprocess.run(
        [
            "docker", "exec",
            "-e", f"SYNC_PAYLOAD_FILE={path}",
            "-e", "SYNC_DRY_RUN=0",
            WP_DOCKER, "wp", "eval-file", "/tmp/wp_apply_product_sync.php", "--allow-root",
        ],
        capture_output=True,
        text=True,
        timeout=180,
    )
    out = (r.stdout or "").strip()
    if not out:
        raise SystemExit(r.stderr[-800:])
    return json.loads(out)


def attach_images(pairs: list[tuple[int, str, str]]) -> dict:
    work = "/tmp/ultra4_images"
    subprocess.run(["mkdir", "-p", work], check=True)
    items = []
    for pid, name, url in pairs:
        dest = f"{work}/{pid}.png"
        prepare_product_image(url, dest)
        items.append({
            "id": pid,
            "name": name,
            "image_local": f"/tmp/enrich_images/{pid}.png",
            "force_image": False,
        })
    subprocess.run(["docker", "exec", WP_DOCKER, "mkdir", "-p", "/tmp/enrich_images"], check=True)
    subprocess.run(["docker", "cp", f"{work}/.", f"{WP_DOCKER}:/tmp/enrich_images/"], check=True)
    path = "/tmp/ultra4_enrich_payload.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"items": items}, f, ensure_ascii=False)
    subprocess.run(["docker", "cp", path, f"{WP_DOCKER}:{path}"], check=True)
    subprocess.run(
        ["docker", "cp", "/root/price_bot/wp_enrich_watch.php", f"{WP_DOCKER}:/tmp/wp_enrich_watch.php"],
        check=True,
    )
    r = subprocess.run(
        [
            "docker", "exec",
            "-e", f"ENRICH_PAYLOAD_FILE={path}",
            "-e", "ENRICH_DRY_RUN=0",
            WP_DOCKER, "wp", "eval-file", "/tmp/wp_enrich_watch.php", "--allow-root",
        ],
        capture_output=True,
        text=True,
        timeout=180,
    )
    out = (r.stdout or "").strip()
    if not out:
        raise SystemExit(r.stderr[-800:])
    return json.loads(out)


async def main():
    lines = await fetch_ultra4_lines()
    print("TOP LINES", len(lines))
    for line in lines:
        print(" ", line)

    products = load_wp_ultra4()
    by_sig = {}
    for p in products:
        by_sig.setdefault(signature(p["name"]), []).append(p)
    subcats = subcat_map()

    create = []
    update = []
    skipped = []
    image_for_new_name = {}

    for line in lines:
        m = re.search(r"(\d{4,6})\s*₽", line)
        if not m:
            skipped.append((line, "no price"))
            continue
        raw = int(m.group(1))
        key = price_key(line)
        if key not in ROUTES:
            skipped.append((line, f"unknown {key}"))
            continue
        name = ROUTES[key]
        if name is None or raw < 55000:
            skipped.append((line, f"skipped {key} raw={raw}"))
            continue
        item = build_item(name, raw, subcats)
        matches = by_sig.get(signature(name), [])
        if len(matches) > 1:
            print("MULTI", signature(name), [p["id"] for p in matches])
        if matches:
            current = min(matches, key=lambda p: p["id"])
            update.append({
                "id": current["id"],
                "name": name,
                "price": item["price"],
                "short_description": item["short_description"],
                "description": item["description"],
                "stock_status": "instock",
                "category_ids": item["category_ids"],
                "attributes": item["attributes"],
                "menu_order": item["menu_order"],
                "was": current["price"],
                "raw": raw,
            })
        else:
            create.append(item)
            image_for_new_name[name] = PITER_IMAGES[name]

    print("\nCREATE")
    for item in create:
        print(f"  {item['price']} <= {item['channel_raw']} | {item['name']}")
    print("UPDATE")
    for item in update:
        print(f"  #{item['id']} {item['was']} -> {item['price']} <= {item['raw']} | {item['name']}")
    print("SKIP")
    for line, why in skipped:
        print(f"  {why} | {line}")

    payload = {
        "category_id": WATCH_CATEGORY_ID,
        "create": [{k: v for k, v in item.items() if k != "channel_raw"} for item in create],
        "update": [{k: v for k, v in item.items() if k not in ("was", "raw")} for item in update],
        "outofstock": [],
    }
    result = apply_sync(payload)
    print("SYNC", json.dumps(result, ensure_ascii=False))

    created_ids = result.get("created_ids") or []
    pairs = []
    for pid, item in zip(created_ids, create):
        url = image_for_new_name.get(item["name"])
        if url:
            pairs.append((pid, item["name"], url))
    if pairs:
        enriched = attach_images(pairs)
        print("IMAGES", json.dumps(enriched, ensure_ascii=False))
    else:
        print("IMAGES none")


if __name__ == "__main__":
    asyncio.run(main())
