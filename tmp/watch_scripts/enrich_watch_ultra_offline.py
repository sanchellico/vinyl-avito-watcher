#!/usr/bin/env python3
"""Offline PiterGSM enrich for Apple Watch Ultra (local docker, no sshpass)."""
from __future__ import annotations

import json
import logging
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, "/root/price_bot")

from enrich_watch_from_pitergsm import build_enrich_plan, process_plan_images, scrape_pitergsm
from product_image_edit import CANVAS_SIZE, MARGIN_RATIO
from sync_watch_products import WP_DOCKER

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("enrich_watch_ultra")


def _is_ultra(p: dict) -> bool:
    name = (p.get("name") or "").lower()
    sku = (p.get("sku") or "").lower()
    mk = (p.get("match_key") or "").lower()
    blob = f"{name} {sku} {mk}"
    if re.search(r"\bsm-l\d", blob) or "galaxy" in blob:
        return False
    return bool("ultra" in blob or re.search(r"\bu[1-4]\b", blob))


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
    return json.loads((r.stdout or "").strip())


def docker_cp_images(work_dir: Path) -> None:
    """Copy processed PNGs into the WP container at /tmp/enrich_images/."""
    remote_host_dir = Path("/tmp/enrich_images")
    remote_host_dir.mkdir(parents=True, exist_ok=True)
    pngs = list(work_dir.glob("*.png"))
    for img in pngs:
        shutil.copy2(img, remote_host_dir / img.name)
    subprocess.run(
        ["docker", "exec", WP_DOCKER, "mkdir", "-p", "/tmp/enrich_images"],
        check=True,
        timeout=30,
    )
    subprocess.run(
        ["docker", "cp", f"{remote_host_dir}/.", f"{WP_DOCKER}:/tmp/enrich_images/"],
        check=True,
        timeout=120,
    )
    log.info("Copied %d PNGs into container /tmp/enrich_images/", len(pngs))


def apply_enrich_local(plan: list, dry_run: bool) -> dict:
    payload_path = "/tmp/watch_enrich_payload.json"
    with open(payload_path, "w", encoding="utf-8") as f:
        json.dump({"items": plan}, f, ensure_ascii=False)
    subprocess.run(
        ["docker", "cp", payload_path, f"{WP_DOCKER}:{payload_path}"],
        check=True,
        timeout=30,
    )
    subprocess.run(
        ["docker", "cp", "/root/price_bot/wp_enrich_watch.php", f"{WP_DOCKER}:/tmp/wp_enrich_watch.php"],
        check=True,
        timeout=30,
    )
    r = subprocess.run(
        [
            "docker", "exec",
            "-e", f"ENRICH_PAYLOAD_FILE={payload_path}",
            "-e", f"ENRICH_DRY_RUN={1 if dry_run else 0}",
            WP_DOCKER, "wp", "eval-file", "/tmp/wp_enrich_watch.php", "--allow-root",
        ],
        capture_output=True,
        text=True,
        timeout=900,
    )
    out = (r.stdout or "").strip()
    if r.returncode != 0 and not out:
        return {"error": (r.stderr or "")[:800]}
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return {"error": out[:800]}


def main() -> None:
    dry_run = "--dry-run" in sys.argv
    force = "--no-force" not in sys.argv

    log.info("Scraping PiterGSM (force=%s dry_run=%s)...", force, dry_run)
    pg = scrape_pitergsm()
    ultra_pg = [p for p in pg if _is_ultra(p)]
    log.info("PiterGSM total=%d Ultra-ish=%d", len(pg), len(ultra_pg))
    for p in ultra_pg[:8]:
        log.info("  PG %s | %s", p["name"][:70], p["match_key"][:50])

    wp = get_wp_watch_products()
    ultra_wp = [p for p in wp if _is_ultra(p)]
    log.info("WP watch=%d Ultra=%d", len(wp), len(ultra_wp))

    plan = build_enrich_plan(pg, ultra_wp, force=force)
    log.info("Enrich plan Ultra: %d", len(plan))
    for item in plan[:8]:
        log.info("  #%s %s -> %s", item["id"], item["name"][:50], item.get("image_url", "")[:60])
    if len(plan) > 8:
        log.info("  ... and %d more", len(plan) - 8)

    work_dir = Path(tempfile.mkdtemp(prefix="enrich_watch_ultra_"))
    try:
        if plan:
            log.info(
                "Processing images (remove white bg + fit on transparent %dx%d)...",
                CANVAS_SIZE,
                CANVAS_SIZE,
            )
            process_plan_images(plan, work_dir, canvas_size=CANVAS_SIZE, margin_ratio=MARGIN_RATIO)
            for item in plan:
                item["force_image"] = True
                item.pop("image_url", None)
                pid = item["id"]
                item["image_local"] = f"/tmp/enrich_images/{pid}.png"
            if not dry_run:
                docker_cp_images(work_dir)

        chunk_size = 15
        totals = {"enriched": 0, "skipped": 0, "errors": []}
        for i in range(0, len(plan), chunk_size):
            chunk = plan[i:i + chunk_size]
            log.info("Applying chunk %d-%d (%d items)", i + 1, i + len(chunk), len(chunk))
            result = apply_enrich_local(chunk, dry_run=dry_run)
            log.info("Chunk result: %s", json.dumps(result, ensure_ascii=False)[:500])
            if isinstance(result, dict) and "error" not in result:
                totals["enriched"] += int(result.get("enriched") or 0)
                totals["skipped"] += int(result.get("skipped") or 0)
                totals["errors"].extend(result.get("errors") or [])
            else:
                totals["errors"].append(str(result)[:300])

        log.info("TOTAL: %s", json.dumps(totals, ensure_ascii=False))
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
