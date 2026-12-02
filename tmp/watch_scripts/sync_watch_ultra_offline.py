#!/usr/bin/env python3
"""Offline Apple Watch Ultra sync from AMT/TOP/BIGBAG dumps (local docker, no sshpass)."""
from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import sys

sys.path.insert(0, "/root/price_bot")

from merge_aw_ap import parse_watch_amt, parse_watch_bb, parse_watch_tp
from sync_watch_products import (
    WATCH_CATEGORY_ID,
    WP_DOCKER,
    build_sync_plan,
    format_watch_product_name,
    make_sku,
    short_description,
    detect_section,
    DESC,
)
from wp_pricing import channel_to_site_price
from taxonomy_sync import enrich_sync_items

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("sync_watch_ultra")

AMT_FILE = os.environ.get("WATCH_AMT_FILE", "/tmp/amt_watch_42.txt")
TOP_FILE = os.environ.get("WATCH_TOP_FILE", "/tmp/top_watch_1394.txt")
BB_FILE = os.environ.get("WATCH_BB_FILE", "/tmp/bigbag_watch_108.txt")


def _is_ultra(item: dict) -> bool:
    mk = (item.get("match_key") or "").lower()
    name = (item.get("name") or "").lower()
    sku = (item.get("sku") or "").lower()
    blob = f"{mk} {name} {sku}"
    if re.search(r"\bsm-l\d", blob) or "galaxy" in blob:
        return False
    return bool(
        "ultra" in blob
        or re.search(r"\bu[1-4]\b", blob)
        or re.search(r"(^|[^a-z])u[1-4]([^a-z0-9]|$)", blob)
    )


def _read(path: str) -> str:
    if not path or not os.path.exists(path):
        return ""
    return open(path, encoding="utf-8").read()


def build_catalog_from_dumps() -> list:
    items = []
    items.extend(parse_watch_bb(_read(BB_FILE)))
    items.extend(parse_watch_tp(_read(TOP_FILE)))
    items.extend(parse_watch_amt(_read(AMT_FILE)))
    log.info("Parsed raw: bb+tp+amt = %d rows", len(items))

    catalog = {}
    for display, dedup, channel_price in items:
        site_price = channel_to_site_price(channel_price)
        if dedup not in catalog or site_price < catalog[dedup]["price"]:
            name = format_watch_product_name(display)
            section = detect_section(name, dedup)
            catalog[dedup] = {
                "match_key": dedup,
                "dedup_key": dedup,
                "price": site_price,
                "channel_price": channel_price,
                "name": name,
                "sku": make_sku(dedup),
                "short_description": short_description(name, site_price),
                "description": DESC.get(section, DESC["series"]),
            }
    return list(catalog.values())


def get_wp_watch_products() -> list:
    subprocess.run(
        ["docker", "cp", "/root/price_bot/wp_products_watch.php", f"{WP_DOCKER}:/tmp/wp_products_watch.php"],
        check=True,
        timeout=30,
    )
    r = subprocess.run(
        ["docker", "exec", WP_DOCKER, "wp", "eval-file", "/tmp/wp_products_watch.php", "--allow-root"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    out = (r.stdout or "").strip()
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        log.error("Bad WP JSON: %s", (out or r.stderr or "")[:300])
        return []


def get_subcat_map_local() -> dict:
    subprocess.run(
        ["docker", "cp", "/root/price_bot/wp_subcategory_map.php", f"{WP_DOCKER}:/tmp/wp_subcategory_map.php"],
        check=True,
        timeout=30,
    )
    r = subprocess.run(
        ["docker", "exec", WP_DOCKER, "wp", "eval-file", "/tmp/wp_subcategory_map.php", "--allow-root"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    return json.loads((r.stdout or "").strip())


def apply_sync_local(payload: dict, dry_run: bool) -> dict:
    payload_path = "/tmp/watch_sync_payload.json"
    with open(payload_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    subprocess.run(
        ["docker", "cp", payload_path, f"{WP_DOCKER}:{payload_path}"],
        check=True,
        timeout=30,
    )
    subprocess.run(
        ["docker", "cp", "/root/price_bot/wp_apply_product_sync.php",
         f"{WP_DOCKER}:/tmp/wp_apply_product_sync.php"],
        check=True,
        timeout=30,
    )
    r = subprocess.run(
        [
            "docker", "exec",
            "-e", f"SYNC_PAYLOAD_FILE={payload_path}",
            "-e", f"SYNC_DRY_RUN={1 if dry_run else 0}",
            WP_DOCKER, "wp", "eval-file",
            "/tmp/wp_apply_product_sync.php", "--allow-root",
        ],
        capture_output=True,
        text=True,
        timeout=300,
    )
    out = (r.stdout or "").strip()
    if r.returncode != 0 and not out:
        return {"error": (r.stderr or "")[:500]}
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return {"error": out[:500]}


def main() -> None:
    dry_run = "--dry-run" in sys.argv

    catalog = build_catalog_from_dumps()
    log.info("Merged catalog: %d", len(catalog))
    ultra = [c for c in catalog if _is_ultra(c)]
    log.info("Ultra in catalog: %d", len(ultra))
    for c in ultra[:10]:
        if "Apple Watch Ultra" in c["description"]:
            desc_kind = "ultra"
        elif "Apple Watch SE" in c["description"]:
            desc_kind = "SE"
        else:
            desc_kind = "series"
        log.info(
            "  Ultra %s | %d | %s | desc=%s",
            c["name"][:60], c["price"], c["sku"], desc_kind,
        )

    wp_products = get_wp_watch_products()
    log.info("WP Watch products: %d", len(wp_products))

    create, update, outofstock = build_sync_plan(catalog, wp_products)

    create = [c for c in create if _is_ultra(c)]
    update = [u for u in update if _is_ultra(u)]
    outofstock = []  # do not mark non-ultra OOS in filtered run
    log.info("Filtered to Ultra: create=%d update=%d", len(create), len(update))

    subcat_map = get_subcat_map_local()
    log.info("subcat watch-ultra -> %s", subcat_map.get("watch-ultra"))
    enrich_sync_items(create, update, "watch", WATCH_CATEGORY_ID, subcat_map)

    log.info("Plan: create=%d update=%d outofstock=%d", len(create), len(update), len(outofstock))
    for item in create[:15]:
        log.info("  NEW  %s | %d | cats=%s", item["name"][:58], item["price"], item.get("category_ids"))
    if len(create) > 15:
        log.info("  ... and %d more", len(create) - 15)
    for item in update[:10]:
        log.info(
            "  UPD  #%s %s | %d | cats=%s",
            item.get("id"), item["name"][:50], item["price"], item.get("category_ids"),
        )

    payload = {
        "category_id": WATCH_CATEGORY_ID,
        "create": create,
        "update": update,
        "outofstock": outofstock,
    }
    result = apply_sync_local(payload, dry_run=dry_run)
    log.info("Result: %s", json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
