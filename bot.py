#!/usr/bin/env python3
"""Vinyl Avito watcher → Telegram channel.

Polls Avito (Russia-wide) for vinyl listings, filters noise, matches watchlist,
posts new lots to a Telegram channel. Admin commands manage the watchlist.
"""
from __future__ import annotations

import json
import logging
import os
import re
import signal
import sys
import threading
import time
from pathlib import Path

from watcher.avito import AvitoBlockedError, fetch_search
from watcher.db import Store
from watcher.discogs import (
    check_marketplace_listing,
    compare_tag,
    listing_url,
    lookup_price,
    parse_listing_id,
    sync_wantlist,
)
from watcher.meshok import DEFAULT_CATEGORY_ID as MESHOK_DEFAULT_CATEGORY
from watcher.meshok import SELLER_URL as MESHOK_SELLER_URL
from watcher.meshok import fetch_search as fetch_meshok_search
from watcher.meshok import fetch_seller_lots as fetch_meshok_seller_lots
from watcher.meshok import partition_vinyl as partition_meshok_vinyl
from watcher.score import evaluate, format_post, watch_match_score
from watcher.tg import Telegram

DISCOGS_SYNC_EVERY_SEC = 12 * 3600
DISCOGS_TRACK_EVERY_SEC = 24 * 3600
WANT_QUERIES_PER_CYCLE = 6
# After Avito 429/IP ban — pause Avito polls (Meshok keeps running)
AVITO_BLOCK_COOLDOWN_SEC = 45 * 60

BASE = Path(__file__).resolve().parent
CONFIG_PATH = BASE / "config.json"
WATCHLIST_SEED = BASE / "watchlist.json"
DATA = BASE / "data"
DB_PATH = DATA / "watcher.db"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("vinyl")

STOP = threading.Event()

HELP_TEXT = """\
💿 <b>Парсер пластов · Vinyl Avito Watcher</b>
Мониторю винил на <b>Avito</b> (РФ) и <b>Meshok</b>, постю в каналы.
Команды — в личку боту <b>@Vinyl_avito_bot</b> (админ).

━━━━━━━━━━━━
<b>Что делает сам</b>
• Общий поток новых пластинок → общий канал
• Совпадения с want list → want-канал (топ по цене)
• Сравнение с ценами Discogs (если токен задан)
• Кнопки под постом: <b>❌ Want</b> · <b>🚫 Продавец</b>

━━━━━━━━━━━━
<b>🔍 Разовый поиск</b>
<code>/search Pink Floyd - Dark Side | 5000</code> — Avito + Meshok
<code>/search Pink Floyd</code> — весь исполнитель
<code>/meshok Pink Floyd - Dark Side | 5000</code> — только Meshok

━━━━━━━━━━━━
<b>🎯 Want list</b>
<code>/watch Pink Floyd - Dark Side | 3500</code> — издание
<code>/watch Pink Floyd | 5000</code> — все пластинки исполнителя
<code>/list</code> — весь want (Discogs + ручные)
<code>/list floyd</code> · <code>/list discogs</code> · <code>/list manual</code> · <code>/list 2</code>
<code>/unwatch 12</code> · <code>/unwatch Pink Floyd - Dark Side</code>
<code>/unwatch Pink Floyd</code> — все записи исполнителя
(Discogs Wantlist не меняется — позиция уходит в исключения)
<code>/excluded</code> — исключения · <code>/include 3</code> — вернуть
<code>/setdiscogs TOKEN</code> — токен Discogs
<code>/syncdiscogs</code> — импорт Wantlist Discogs → бот

━━━━━━━━━━━━
<b>👁 Слежение за лотом Discogs</b>
Кинь ссылку <code>discogs.com/sell/item/…</code> в чат
или <code>/track URL</code> — проверка раз в сутки
<code>/tracked</code> · <code>/untrack 3</code> · <code>/checktracks</code>

━━━━━━━━━━━━
<b>🚫 Продавцы</b>
Кнопка <b>🚫 Продавец</b> под постом · или перешли пост + <code>/block</code>
<code>/block 236334337</code> · <code>/blocked</code> · <code>/unblock ID</code>

━━━━━━━━━━━━
<b>⚙️ Каналы и сервис</b>
<code>/setchannel @channel</code> — общий поток
<code>/setwantchannel @channel</code> — want-совпадения
<code>/status</code> — статус · <code>/scan</code> — сканировать сейчас
<code>/help</code> — эта инструкция
"""


def load_config() -> dict:
    if not CONFIG_PATH.exists():
        raise SystemExit(f"Missing {CONFIG_PATH}. Copy config.example.json → config.json")
    with CONFIG_PATH.open(encoding="utf-8") as f:
        cfg = json.load(f)
    token = (cfg.get("token") or os.environ.get("BOT_TOKEN") or "").strip()
    channel = str(cfg.get("channel_id") or "").strip()
    if not token:
        raise SystemExit("config.json: token is required")
    if channel in {"", "REPLACE_WITH_CHANNEL"}:
        channel = ""
        log.warning("channel_id not set — DM commands work, posting disabled until channel is configured")
    cfg["token"] = token
    cfg["channel_id"] = channel
    cfg["admin_ids"] = [int(x) for x in (cfg.get("admin_ids") or [])]
    cfg["poll_interval_sec"] = int(cfg.get("poll_interval_sec") or 120)
    cfg["location_id"] = int(cfg.get("location_id") or 621540)
    cfg["category_id"] = int(cfg.get("category_id") or 10)
    cfg["max_price"] = int(cfg.get("max_price") or 15000)
    cfg["min_price"] = int(cfg.get("min_price") or 200)
    cfg["queries"] = list(cfg.get("queries") or ["винил пластинка"])
    cfg["exclude_keywords"] = list(cfg.get("exclude_keywords") or [])
    cfg["require_photo"] = bool(cfg.get("require_photo", True))
    cfg["proxy"] = (cfg.get("proxy") or "").rstrip("/")
    cfg["avito_proxy"] = (cfg.get("avito_proxy") or "").strip() or None
    cfg["meshok_enabled"] = bool(cfg.get("meshok_enabled", True))
    cfg["meshok_poll_interval_sec"] = int(cfg.get("meshok_poll_interval_sec") or 180)
    cfg["meshok_category_id"] = int(
        cfg.get("meshok_category_id") or MESHOK_DEFAULT_CATEGORY
    )
    raw_cats = cfg.get("meshok_category_ids")
    if isinstance(raw_cats, list) and raw_cats:
        cfg["meshok_category_ids"] = [int(x) for x in raw_cats if x is not None]
    else:
        # parent «Пластинки» 2211 — all genres, LP carrier only
        from watcher.meshok import DEFAULT_CATEGORY_IDS as _MESHOK_CATS

        cfg["meshok_category_ids"] = list(_MESHOK_CATS)
    cfg["meshok_proxy"] = (cfg.get("meshok_proxy") or "").strip() or None
    meshok_queries = cfg.get("meshok_queries")
    if isinstance(meshok_queries, list) and meshok_queries:
        cfg["meshok_queries"] = [str(q) for q in meshok_queries if str(q).strip()]
    else:
        cfg["meshok_queries"] = list(cfg["queries"])
    want = str(cfg.get("wantlist_channel_id") or "").strip()
    if want in {"", "REPLACE_WITH_CHANNEL"}:
        want = ""
    cfg["wantlist_channel_id"] = want
    cfg["discogs_token"] = (cfg.get("discogs_token") or "").strip() or None
    cfg["wantlist_top_n"] = max(1, int(cfg.get("wantlist_top_n") or 3))
    alert = str(cfg.get("listing_alert_channel_id") or "").strip()
    if not alert:
        alert = cfg.get("wantlist_channel_id") or cfg.get("channel_id") or ""
    cfg["listing_alert_channel_id"] = alert
    return cfg


def seed_watchlist(store: Store) -> None:
    if store.list_watchlist():
        return
    path = WATCHLIST_SEED if WATCHLIST_SEED.exists() else BASE / "watchlist.example.json"
    if not path.exists():
        return
    items = json.loads(path.read_text(encoding="utf-8"))
    n = store.import_watchlist_json(items)
    log.info("Seeded watchlist with %s entries from %s", n, path.name)


def is_admin(cfg: dict, user_id: int | None) -> bool:
    if user_id is None:
        return False
    admins = cfg.get("admin_ids") or []
    if not admins:
        # bootstrap: first who writes becomes noted; still allow if empty
        return True
    return int(user_id) in admins


def parse_watch_command(text: str) -> tuple[str, str, int | None] | None:
    # /watch Artist - Album | 3500
    # /watch Artist — Album
    # /watch Artist | 5000          (все издания исполнителя)
    body = re.sub(r"^/watch(@\w+)?\s*", "", text.strip(), flags=re.I)
    return _parse_artist_album_price(body)


def parse_search_command(text: str) -> tuple[str, str, int | None] | None:
    # /search Artist - Album | 5000
    body = re.sub(r"^/search(@\w+)?\s*", "", text.strip(), flags=re.I)
    return _parse_artist_album_price(body)


def parse_meshok_command(text: str) -> tuple[str, str, int | None] | None:
    # /meshok Artist - Album | 5000
    body = re.sub(r"^/meshok(@\w+)?\s*", "", text.strip(), flags=re.I)
    return _parse_artist_album_price(body)


def _parse_artist_album_price(body: str) -> tuple[str, str, int | None] | None:
    body = (body or "").strip()
    if not body:
        return None
    max_price = None
    if "|" in body:
        body, price_s = body.rsplit("|", 1)
        digits = re.sub(r"[^\d]", "", price_s)
        if digits:
            max_price = int(digits)
    body = body.strip()
    if not body:
        return None
    parts = re.split(r"\s*[-–—]\s+", body, maxsplit=1)
    if len(parts) == 2:
        artist, album = parts[0].strip(), parts[1].strip()
        if not artist or not album:
            return None
        return artist, album, max_price
    if len(body) >= 2:
        return body, "", max_price
    return None


def post_listing(
    tg: Telegram,
    channel_id: str,
    listing,
    decision,
    store: Store,
    *,
    discogs_token: str | None = None,
) -> None:
    discogs_line = None
    quote = lookup_price(
        listing.title,
        token=discogs_token,
        watch_hit=decision.watch_hit,
    )
    if quote:
        tag = compare_tag(listing.price, quote)
        link = f'<a href="{quote.url}">{quote.label}</a>'
        discogs_line = f"{link}" + (f" · {tag}" if tag else "")

    caption = format_post(listing, decision, discogs_line=discogs_line)
    source_btn = (
        "Открыть на Meshok"
        if str(listing.item_id).startswith("meshok:") or "meshok.net" in (listing.url or "")
        else "Открыть на Avito"
    )
    row = [{"text": source_btn, "url": listing.url}]
    if quote:
        row.insert(1, {"text": "Discogs", "url": quote.url})
    watch_id = None
    if decision.watch_hit and decision.watch_hit.get("id") is not None:
        watch_id = int(decision.watch_hit["id"])
        row.append(
            {
                "text": "❌ Want",
                "callback_data": f"unwatch:{watch_id}",
            }
        )
    if listing.seller_id:
        row.append(
            {
                "text": "🚫 Продавец",
                "callback_data": f"block:{listing.seller_id}",
            }
        )
    # Telegram inline row max ~8 buttons; keep first row, wrap extras
    markup = {"inline_keyboard": [row[:3], row[3:]] if len(row) > 3 else [row]}
    try:
        if listing.image:
            data = tg.send_photo(channel_id, listing.image, caption, reply_markup=markup)
        else:
            data = tg.send_message(channel_id, caption, reply_markup=markup)
    except Exception as e:
        log.warning("photo send failed, fallback to text: %s", e)
        data = tg.send_message(channel_id, caption, reply_markup=markup)

    result = (data or {}).get("result") or {}
    mid = result.get("message_id")
    if mid:
        store.save_posted_message(
            channel_id,
            int(mid),
            item_id=listing.item_id,
            seller_id=listing.seller_id,
            seller_name=listing.seller_name,
            watch_id=watch_id,
        )


def _want_search_queries(watchlist: list[dict], store: Store, n: int) -> list[str]:
    """Rotate through wantlist entries as Avito search queries."""
    if not watchlist or n <= 0:
        return []
    try:
        offset = int(store.get_meta("want_query_offset", "0") or "0")
    except ValueError:
        offset = 0
    out: list[str] = []
    for i in range(n):
        w = watchlist[(offset + i) % len(watchlist)]
        artist = (w.get("artist") or "").strip()
        album = (w.get("album") or "").strip()
        if artist and album:
            out.append(f"{artist} {album} винил")
        elif artist:
            out.append(f"{artist} виниловая пластинка")
    store.set_meta("want_query_offset", str((offset + n) % max(len(watchlist), 1)))
    return out


def _process_listings(
    cfg: dict,
    store: Store,
    tg: Telegram,
    listings: list,
    watchlist: list[dict],
    seen_round: set[str],
    stats: dict,
    want_candidates: list,
    *,
    bootstrap_meta: str = "bootstrap_done",
) -> None:
    for listing in listings:
        if listing.item_id in seen_round:
            continue
        seen_round.add(listing.item_id)
        if store.seen(listing.item_id):
            stats["skipped"] += 1
            continue

        if listing.seller_id and store.is_seller_blocked(listing.seller_id):
            store.mark_seen(
                listing.item_id, listing.title, listing.price, listing.url, posted=False
            )
            stats["skipped"] += 1
            continue

        decision = evaluate(
            listing,
            min_price=cfg["min_price"],
            max_price=cfg["max_price"],
            exclude_keywords=cfg["exclude_keywords"],
            require_photo=cfg["require_photo"],
            watchlist=watchlist,
        )
        if not decision.keep:
            store.mark_seen(listing.item_id, listing.title, listing.price, listing.url, posted=False)
            stats["skipped"] += 1
            continue

        # First successful run: mark as seen without flooding channel history
        if store.get_meta(bootstrap_meta) != "1":
            store.mark_seen(listing.item_id, listing.title, listing.price, listing.url, posted=False)
            stats["skipped"] += 1
            continue

        # Want hits: buffer and pick cheapest later
        if decision.watch_hit:
            want_candidates.append((listing, decision))
            continue

        try:
            post_listing(
                tg,
                cfg["channel_id"],
                listing,
                decision,
                store,
                discogs_token=cfg.get("discogs_token"),
            )
            store.mark_seen(listing.item_id, listing.title, listing.price, listing.url, posted=True)
            stats["posted"] += 1
            log.info("posted %s %s", listing.item_id, listing.title[:80])
            time.sleep(0.7)
        except Exception as e:
            log.exception("post failed: %s", e)
            stats["errors"] += 1


def _post_best_want_hits(
    cfg: dict,
    store: Store,
    tg: Telegram,
    want_candidates: list,
    stats: dict,
) -> None:
    """From want matches this cycle, post only the N cheapest."""
    if not want_candidates:
        return
    top_n = int(cfg.get("wantlist_top_n") or 3)
    # unique by item_id, keep first (same listing)
    uniq: dict[str, tuple] = {}
    for listing, decision in want_candidates:
        uniq.setdefault(listing.item_id, (listing, decision))
    ranked = sorted(
        uniq.values(),
        key=lambda pair: (
            pair[0].price is None,
            pair[0].price if pair[0].price is not None else 10**12,
        ),
    )
    winners = ranked[:top_n]
    winner_ids = {listing.item_id for listing, _ in winners}
    target = cfg.get("wantlist_channel_id") or cfg["channel_id"]

    for listing, decision in ranked:
        if listing.item_id not in winner_ids:
            store.mark_seen(
                listing.item_id, listing.title, listing.price, listing.url, posted=False
            )
            stats["skipped"] += 1
            continue
        try:
            post_listing(
                tg,
                target,
                listing,
                decision,
                store,
                discogs_token=cfg.get("discogs_token"),
            )
            store.mark_seen(listing.item_id, listing.title, listing.price, listing.url, posted=True)
            stats["posted"] += 1
            log.info(
                "posted [want top] price=%s %s %s",
                listing.price,
                listing.item_id,
                listing.title[:80],
            )
            time.sleep(0.7)
        except Exception as e:
            log.exception("want post failed: %s", e)
            stats["errors"] += 1

    log.info(
        "want candidates=%s posted_top=%s (limit %s)",
        len(ranked),
        len(winners),
        top_n,
    )


def _avito_cooldown_left(store: Store) -> float:
    raw = store.get_meta("avito_blocked_until", "0") or "0"
    try:
        until = float(raw)
    except ValueError:
        until = 0.0
    return max(0.0, until - time.time())


def _set_avito_cooldown(store: Store, seconds: int = AVITO_BLOCK_COOLDOWN_SEC) -> None:
    until = time.time() + max(60, int(seconds))
    store.set_meta("avito_blocked_until", str(until))
    store.set_meta(
        "avito_blocked_at",
        time.strftime("%Y-%m-%d %H:%M", time.localtime()),
    )
    log.warning("Avito cooldown %ss until %s", seconds, time.strftime("%H:%M", time.localtime(until)))


def poll_avito_once(cfg: dict, store: Store, tg: Telegram) -> dict:
    stats = {
        "fetched": 0,
        "posted": 0,
        "skipped": 0,
        "errors": 0,
        "blocked": False,
        "cooldown": False,
    }
    if not cfg.get("channel_id"):
        stats["errors"] += 1
        log.warning("skip poll: channel_id is empty")
        return stats

    left = _avito_cooldown_left(store)
    if left > 0:
        stats["cooldown"] = True
        log.info("skip Avito poll — cooldown %.0fs left", left)
        return stats

    watchlist = store.list_watchlist()
    seen_round: set[str] = set()
    want_candidates: list = []

    queries = list(cfg["queries"]) + _want_search_queries(
        watchlist, store, WANT_QUERIES_PER_CYCLE
    )

    for query in queries:
        if STOP.is_set():
            break
        try:
            listings = fetch_search(
                query,
                location_id=cfg["location_id"],
                category_id=cfg["category_id"],
                page=1,
                proxy=cfg["avito_proxy"],
            )
        except AvitoBlockedError as e:
            log.error("Avito blocked: %s", e)
            stats["blocked"] = True
            stats["errors"] += 1
            _set_avito_cooldown(store)
            break
        except Exception as e:
            log.exception("fetch failed for %r: %s", query, e)
            stats["errors"] += 1
            # "Avito fetch failed: …429…" fallback if somehow wrapped
            msg = str(e).lower()
            if "429" in msg or "hard-blocked" in msg or "too-many-requests" in msg:
                stats["blocked"] = True
                _set_avito_cooldown(store)
                break
            time.sleep(2)
            continue

        stats["fetched"] += len(listings)
        _process_listings(
            cfg, store, tg, listings, watchlist, seen_round, stats, want_candidates
        )
        time.sleep(1.5)

    if store.get_meta("bootstrap_done") == "1":
        _post_best_want_hits(cfg, store, tg, want_candidates, stats)

    if store.get_meta("bootstrap_done") != "1":
        store.set_meta("bootstrap_done", "1")
        log.info("Bootstrap complete — next cycle will post new lots only")
        try:
            tg.send_message(
                cfg["channel_id"],
                "✅ <b>Vinyl watcher запущен</b>\n"
                "Мониторю винил по всей России.\n"
                "Новые лоты будут появляться здесь.\n"
                "Watchlist: /watch Artist - Album | цена",
            )
        except Exception as e:
            log.warning("bootstrap notify failed: %s", e)

    return stats


def _want_meshok_queries(watchlist: list[dict], store: Store, n: int) -> list[str]:
    """Rotate wantlist into Meshok search queries (no Avito-specific suffixes)."""
    if not watchlist or n <= 0:
        return []
    try:
        offset = int(store.get_meta("meshok_want_query_offset", "0") or "0")
    except ValueError:
        offset = 0
    out: list[str] = []
    for i in range(n):
        w = watchlist[(offset + i) % len(watchlist)]
        artist = (w.get("artist") or "").strip()
        album = (w.get("album") or "").strip()
        if artist and album:
            out.append(f"{artist} {album}")
        elif artist:
            out.append(artist)
    store.set_meta(
        "meshok_want_query_offset",
        str((offset + n) % max(len(watchlist), 1)),
    )
    return out


def poll_meshok_once(cfg: dict, store: Store, tg: Telegram) -> dict:
    stats = {"fetched": 0, "posted": 0, "skipped": 0, "errors": 0}
    if not cfg.get("meshok_enabled"):
        return stats
    if not cfg.get("channel_id"):
        stats["errors"] += 1
        log.warning("skip meshok poll: channel_id is empty")
        return stats

    watchlist = store.list_watchlist()
    seen_round: set[str] = set()
    want_candidates: list = []
    queries = list(cfg.get("meshok_queries") or []) + _want_meshok_queries(
        watchlist, store, min(WANT_QUERIES_PER_CYCLE, 4)
    )

    for query in queries:
        if STOP.is_set():
            break
        try:
            listings = fetch_meshok_search(
                query,
                category_id=cfg.get("meshok_category_id") or MESHOK_DEFAULT_CATEGORY,
                category_ids=cfg.get("meshok_category_ids"),
                page=1,
                proxy=cfg.get("meshok_proxy"),
            )
        except Exception as e:
            log.exception("meshok fetch failed for %r: %s", query, e)
            stats["errors"] += 1
            time.sleep(2)
            continue

        stats["fetched"] += len(listings)
        _process_listings(
            cfg,
            store,
            tg,
            listings,
            watchlist,
            seen_round,
            stats,
            want_candidates,
            bootstrap_meta="meshok_bootstrap_done",
        )
        time.sleep(1.2)

    boot_key = "meshok_bootstrap_done"
    if store.get_meta(boot_key) == "1":
        _post_best_want_hits(cfg, store, tg, want_candidates, stats)
    else:
        store.set_meta(boot_key, "1")
        log.info("Meshok bootstrap complete — next cycle will post new Meshok lots")

    return stats


def search_album_once(
    cfg: dict,
    artist: str,
    album: str,
    *,
    max_price: int | None = None,
    limit: int = 12,
    sources: tuple[str, ...] = ("avito", "meshok"),
) -> str:
    """One-shot search; returns HTML report for DM (no channel post)."""
    want = {"artist": artist, "album": album or "", "max_price": max_price}
    query = f"{artist} {album}".strip() if album else artist
    avito_q = f"{query} винил" if album else f"{artist} виниловая пластинка"
    use_avito = "avito" in sources
    use_meshok = "meshok" in sources

    hits: list[tuple[int, object, str]] = []  # score, listing, source
    notes: list[str] = []

    def _collect_meshok() -> None:
        if not cfg.get("meshok_enabled", True):
            notes.append("Meshok выключен в config")
            return
        try:
            listings = fetch_meshok_search(
                query,
                category_id=cfg.get("meshok_category_id") or MESHOK_DEFAULT_CATEGORY,
                category_ids=cfg.get("meshok_category_ids"),
                page=1,
                page_size=30,
                proxy=cfg.get("meshok_proxy"),
            )
            raw_n = len(listings)
            matched = 0
            for listing in listings:
                score = watch_match_score(listing.title, want)
                if score <= 0:
                    continue
                if (
                    max_price is not None
                    and listing.price is not None
                    and listing.price > max_price
                ):
                    continue
                matched += 1
                hits.append((score, listing, "Meshok"))
            if raw_n and not matched:
                notes.append(
                    f"Meshok: {raw_n} лотов в выдаче, 0 подошли по исполнителю/альбому/цене"
                )
            elif not raw_n:
                notes.append("Meshok: пустая выдача (попробуйте короче запрос или /meshok Artist - Album)")
        except Exception as e:
            notes.append(f"Meshok: {e}")

    def _collect_avito() -> None:
        try:
            for listing in fetch_search(
                avito_q,
                location_id=cfg["location_id"],
                category_id=cfg["category_id"],
                page=1,
                proxy=cfg.get("avito_proxy"),
            ):
                score = watch_match_score(listing.title, want)
                if score <= 0:
                    continue
                if (
                    max_price is not None
                    and listing.price is not None
                    and listing.price > max_price
                ):
                    continue
                hits.append((score, listing, "Avito"))
        except AvitoBlockedError as e:
            notes.append(f"Avito: блок ({e})")
        except Exception as e:
            notes.append(f"Avito: {e}")

    # Meshok first — Avito proxy часто висит минутами
    if use_meshok:
        _collect_meshok()
    if use_avito:
        _collect_avito()

    # dedupe by item_id, keep best score
    best: dict[str, tuple[int, object, str]] = {}
    for score, listing, src in hits:
        prev = best.get(listing.item_id)
        if prev is None or score > prev[0]:
            best[listing.item_id] = (score, listing, src)

    ranked = sorted(
        best.values(),
        key=lambda row: (
            row[1].price is None,
            row[1].price if row[1].price is not None else 10**12,
            -row[0],
        ),
    )[:limit]

    label = f"{artist} — {album}" if album else artist
    price_note = f" ≤ {max_price} ₽" if max_price else ""
    if use_avito and use_meshok:
        scope = "Avito+Meshok"
    elif use_meshok:
        scope = "Meshok"
    else:
        scope = "Avito"
    lines = [
        f"🔎 <b>{_esc_html(label)}</b> · {scope}{price_note}",
        f"Найдено: {len(best)}" + (f", показ {len(ranked)}" if len(best) > limit else ""),
        "",
    ]
    if not ranked:
        lines.append("Ничего подходящего.")
    else:
        for i, (_score, listing, src) in enumerate(ranked, 1):
            price = (
                f"{listing.price:,} ₽".replace(",", " ")
                if listing.price is not None
                else "цена ?"
            )
            loc = listing.location or ""
            loc_s = f" · {_esc_html(loc)}" if loc else ""
            lines.append(
                f"{i}. <b>{price}</b> · {src}{loc_s}\n"
                f"   {_esc_html(listing.title[:90])}\n"
                f'   <a href="{_esc_html(listing.url)}">открыть</a>'
            )

        # After interesting Meshok hits — peek sellers' profiles, vinyl first.
        if use_meshok:
            shown_ids = {row[1].item_id for row in ranked}
            sellers: list[tuple[str, str]] = []  # id, name
            seen_sellers: set[str] = set()
            for _score, listing, src in ranked:
                if src != "Meshok" or not listing.seller_id:
                    continue
                sid = str(listing.seller_id)
                if sid in seen_sellers:
                    continue
                seen_sellers.add(sid)
                sellers.append((sid, listing.seller_name or f"#{sid}"))
                if len(sellers) >= 2:
                    break
            for sid, sname in sellers:
                try:
                    profile = fetch_meshok_seller_lots(
                        sid,
                        page_size=50,
                        proxy=cfg.get("meshok_proxy"),
                    )
                except Exception as e:
                    notes.append(f"Meshok продавец {sname}: {e}")
                    continue
                vinyl, other = partition_meshok_vinyl(
                    profile, exclude_ids=shown_ids
                )
                profile_url = MESHOK_SELLER_URL.format(id=sid)
                lines.append("")
                lines.append(
                    f"👤 <b>{_esc_html(sname)}</b> · "
                    f'<a href="{_esc_html(profile_url)}">витрина</a>'
                )
                if vinyl:
                    lines.append(f"💿 Винил ({len(vinyl)}):")
                    for listing in vinyl[:6]:
                        price = (
                            f"{listing.price:,} ₽".replace(",", " ")
                            if listing.price is not None
                            else "цена ?"
                        )
                        lines.append(
                            f"· <b>{price}</b> {_esc_html(listing.title[:70])}\n"
                            f'  <a href="{_esc_html(listing.url)}">открыть</a>'
                        )
                    if len(vinyl) > 6:
                        lines.append(f"… ещё {len(vinyl) - 6} винил на витрине")
                else:
                    lines.append("💿 Другого винила на витрине не вижу.")
                if other:
                    lines.append(f"📦 Не винил: {len(other)} лот(ов) — пропускаю")

    if notes:
        lines.append("")
        lines.extend(f"⚠️ {_esc_html(n)}" for n in notes)
    return "\n".join(lines)


def bind_from_forward(cfg: dict, tg: Telegram, message: dict, reply_chat_id) -> bool:
    """If user forwards a post from the target channel, bind that channel id."""
    fwd_chat = message.get("forward_from_chat") or message.get("sender_chat")
    # Telegram Bot API 7+: forward_origin
    origin = message.get("forward_origin") or {}
    if not fwd_chat and origin.get("type") == "channel":
        fwd_chat = origin.get("chat")
    if not fwd_chat or fwd_chat.get("type") not in {"channel", "supergroup"}:
        return False
    ch_id = str(fwd_chat.get("id"))
    title = fwd_chat.get("title") or ch_id
    cfg["channel_id"] = ch_id
    raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    raw["channel_id"] = ch_id
    CONFIG_PATH.write_text(json.dumps(raw, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    log.info("bound channel via forward %s (%s)", ch_id, title)
    try:
        tg.send_message(ch_id, f"✅ Канал <b>{title}</b> подключён к Vinyl Avito Watcher")
        tg.send_message(reply_chat_id, f"Готово: привязал <b>{title}</b> (<code>{ch_id}</code>)")
    except Exception as e:
        tg.send_message(
            reply_chat_id,
            f"Сохранил <code>{ch_id}</code> ({title}), но не смог написать в канал.\n"
            "Проверьте, что бот админ с правом публикации.\n"
            f"{e}",
        )
    return True


def handle_command(cfg: dict, store: Store, tg: Telegram, message: dict) -> None:
    chat = message.get("chat") or {}
    user = message.get("from") or {}
    text = (message.get("text") or "").strip()
    chat_id = chat.get("id")

    # Forward from channel = bind
    if bind_from_forward(cfg, tg, message, chat_id):
        return

    uid = user.get("id")
    chat_id = chat.get("id")

    # Plain Discogs sell/item link → start tracking (admin)
    if text and not text.startswith("/") and is_admin(cfg, uid):
        if parse_listing_id(text):
            _track_listing_from_text(cfg, store, tg, chat_id, uid, text)
            return
        return

    if not text.startswith("/"):
        return

    cmd = text.split()[0].split("@")[0].lower()

    if cmd in {"/start", "/help"}:
        tg.send_message(chat_id, HELP_TEXT)
        return

    if cmd == "/whoami":
        uname = user.get("username") or "—"
        admins = cfg.get("admin_ids") or []
        tg.send_message(
            chat_id,
            f"Ваш Telegram id: <code>{uid}</code>\n"
            f"@{_esc_html(uname)}\n"
            f"admin_ids в боте: <code>{admins}</code>\n"
            + (
                "Доступ: да ✅"
                if is_admin(cfg, uid)
                else "Доступ: нет — попросите добавить id в config admin_ids"
            ),
        )
        return

    if not is_admin(cfg, uid):
        tg.send_message(
            chat_id,
            "Нет доступа.\n"
            f"Ваш id: <code>{uid}</code> — добавьте в <code>admin_ids</code> в config "
            "(или /whoami для проверки).",
        )
        return

    # Remember first admin if list empty
    if not cfg.get("admin_ids") and uid:
        cfg["admin_ids"] = [int(uid)]
        raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        raw["admin_ids"] = cfg["admin_ids"]
        CONFIG_PATH.write_text(json.dumps(raw, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        log.info("Bootstrapped admin_ids=%s", cfg["admin_ids"])

    if cmd == "/list":
        raw_q = re.sub(r"^/list(@\w+)?\s*", "", text.strip(), flags=re.I).strip()
        _send_want_list(tg, chat_id, store, raw_q)
        return

    if cmd == "/watch":
        parsed = parse_watch_command(text)
        if not parsed:
            tg.send_message(
                chat_id,
                "Формат:\n"
                "<code>/watch Pink Floyd - Dark Side | 5000</code>\n"
                "<code>/watch Pink Floyd | 5000</code> — весь исполнитель",
            )
            return
        artist, album, max_price = parsed
        if album:
            keywords = [f"{artist} {album}".lower(), album.lower(), artist.lower()]
        else:
            keywords = [artist.lower()]
        wid = store.add_watch(artist, album, max_price, keywords)
        price_s = f"≤ {max_price} ₽" if max_price else "без лимита"
        label = f"<b>{artist}</b> — {album}" if album else f"<b>{artist}</b> (все издания)"
        dest = cfg.get("wantlist_channel_id") or cfg.get("channel_id") or "канал не задан"
        tg.send_message(chat_id, f"✅ Want #{wid}: {label} ({price_s})\nПостинг → <code>{dest}</code>")
        return

    if cmd == "/unwatch":
        body = re.sub(r"^/unwatch(@\w+)?\s*", "", text.strip(), flags=re.I).strip()
        if not body:
            tg.send_message(
                chat_id,
                "Формат:\n"
                "<code>/unwatch 12</code>\n"
                "<code>/unwatch Pink Floyd - Dark Side</code>\n"
                "<code>/unwatch Pink Floyd</code> — все записи исполнителя\n"
                "или кнопка <b>❌ Want</b> под постом\n"
                "Discogs Wantlist не меняется — позиция попадает в /excluded",
            )
            return
        removed = _unwatch_parse(store, body)
        if not removed:
            tg.send_message(chat_id, "Не найдено в want list.")
            return
        notes = []
        for row in removed:
            note = _finish_unwatch(store, row)
            label = f"{row['artist']} — {row.get('album') or 'все'}"
            notes.append(f"#{row['id']} {_esc_html(label)}{note}")
        tg.send_message(
            chat_id,
            "🗑 Убрано из want бота (Discogs без изменений):\n" + "\n".join(notes),
        )
        return

    if cmd == "/excluded":
        rows = store.list_want_exclusions()
        if not rows:
            tg.send_message(chat_id, "Исключений нет.")
            return
        lines = ["🚫 <b>Исключения want</b> (не импортируются с Discogs)"]
        for r in rows[:50]:
            dg = f" · dg:{r['discogs_id']}" if r.get("discogs_id") else ""
            lines.append(
                f"#{r['id']} <b>{_esc_html(r['artist'])}</b> — {_esc_html(r.get('album') or '')}{dg}"
            )
        lines.append("\nВернуть: <code>/include 3</code>")
        tg.send_message(chat_id, "\n".join(lines))
        return

    if cmd == "/include":
        m = re.search(r"(\d+)", text)
        if not m:
            tg.send_message(chat_id, "Формат: <code>/include 3</code> (id из /excluded)")
            return
        eid = int(m.group(1))
        ok = store.remove_want_exclusion(eid)
        if not ok:
            tg.send_message(chat_id, "Не найдено.")
            return
        tg.send_message(
            chat_id,
            f"✅ Исключение #{eid} снято. Запусти <code>/syncdiscogs</code>, чтобы вернуть в want.",
        )
        return

    if cmd == "/setchannel":
        # /setchannel @name   or  /setchannel -100...
        parts = text.split(maxsplit=1)
        if len(parts) < 2:
            tg.send_message(chat_id, "Формат: <code>/setchannel @my_channel</code> или <code>/setchannel -100…</code>")
            return
        ch = parts[1].strip()
        cfg["channel_id"] = ch
        raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        raw["channel_id"] = ch
        CONFIG_PATH.write_text(json.dumps(raw, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        try:
            tg.send_message(ch, "✅ Общий канал подключён к Vinyl Avito Watcher")
            tg.send_message(chat_id, f"Общий канал: <code>{ch}</code>")
        except Exception as e:
            tg.send_message(
                chat_id,
                f"Сохранил <code>{ch}</code>, но не смог написать в канал.\n"
                "Добавьте @Vinyl_avito_bot админом с правом постить.\n"
                f"Ошибка: {e}",
            )
        return

    if cmd == "/setwantchannel":
        parts = text.split(maxsplit=1)
        if len(parts) < 2:
            tg.send_message(
                chat_id,
                "Формат: <code>/setwantchannel @want_channel</code> или <code>/setwantchannel -100…</code>",
            )
            return
        ch = parts[1].strip()
        cfg["wantlist_channel_id"] = ch
        raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        raw["wantlist_channel_id"] = ch
        CONFIG_PATH.write_text(json.dumps(raw, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        try:
            tg.send_message(ch, "✅ Want list канал подключён к Vinyl Avito Watcher")
            tg.send_message(chat_id, f"Want list канал: <code>{ch}</code>")
        except Exception as e:
            tg.send_message(
                chat_id,
                f"Сохранил <code>{ch}</code>, но не смог написать в канал.\n"
                "Добавьте @Vinyl_avito_bot админом с правом постить.\n"
                f"Ошибка: {e}",
            )
        return

    if cmd == "/status":
        rows = store.list_watchlist()
        boot = store.get_meta("bootstrap_done") == "1"
        tg.send_message(
            chat_id,
            "📊 <b>Статус</b>\n"
            f"Общий канал: <code>{cfg['channel_id'] or 'не задан'}</code>\n"
            f"Want list: <code>{cfg.get('wantlist_channel_id') or 'тот же / не задан'}</code>\n"
            f"Интервал: {cfg['poll_interval_sec']} сек\n"
            f"Цена общего потока: {cfg['min_price']}–{cfg['max_price']} ₽\n"
            f"Запросов: {len(cfg['queries'])}\n"
            f"Want list записей: {len(rows)} "
            f"(discogs: {sum(1 for r in rows if r.get('source')=='discogs')})\n"
            f"Want exclusions: {len(store.list_want_exclusions())}\n"
            f"Want top-N по цене: {cfg.get('wantlist_top_n', 3)}\n"
            f"Discogs tracks: {len(store.list_discogs_tracks(active_only=True))} active "
            f"/ {len(store.list_discogs_tracks())} all\n"
            f"Alert channel: <code>{cfg.get('listing_alert_channel_id') or '—'}</code>\n"
            f"Blocked sellers: {len(store.list_blocked_sellers())}\n"
            f"Discogs: {'yes' if cfg.get('discogs_token') else 'no'}\n"
            f"Discogs sync: {store.get_meta('discogs_sync_at') or 'never'}\n"
            f"Bootstrap: {'done' if boot else 'pending'}\n"
            f"Avito proxy: {'yes' if cfg.get('avito_proxy') else 'no'}\n"
            f"Avito cooldown: "
            + (
                f"{int(_avito_cooldown_left(store))}s left"
                if _avito_cooldown_left(store) > 0
                else "нет"
            )
            + "\n"
            f"Meshok: {'on' if cfg.get('meshok_enabled') else 'off'} · "
            f"interval {cfg.get('meshok_poll_interval_sec')}с · "
            f"cat {cfg.get('meshok_category_id')} · "
            f"queries {len(cfg.get('meshok_queries') or [])} · "
            f"bootstrap {'done' if store.get_meta('meshok_bootstrap_done')=='1' else 'pending'}",
        )
        return

    if cmd == "/setdiscogs":
        parts = text.split(maxsplit=1)
        if len(parts) < 2:
            tg.send_message(
                chat_id,
                "Токен: discogs.com → Settings → Developers → Generate new token\n"
                "Затем: <code>/setdiscogs ваш_токен</code>",
            )
            return
        tok = parts[1].strip()
        cfg["discogs_token"] = tok
        raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        raw["discogs_token"] = tok
        CONFIG_PATH.write_text(json.dumps(raw, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        # quick ping
        try:
            import httpx
            from watcher.discogs import _headers, API

            with httpx.Client(timeout=15.0) as client:
                r = client.get(f"{API}/oauth/identity", headers=_headers(tok))
            if r.status_code == 200:
                uname = (r.json() or {}).get("username") or "?"
                tg.send_message(chat_id, f"✅ Discogs OK, user <b>{uname}</b>")
            else:
                tg.send_message(chat_id, f"Токен сохранён, но проверка: HTTP {r.status_code}")
        except Exception as e:
            tg.send_message(chat_id, f"Токен сохранён. Проверка не удалась: {e}")
        return

    if cmd == "/syncdiscogs":
        if not cfg.get("discogs_token"):
            tg.send_message(chat_id, "Сначала /setdiscogs TOKEN")
            return
        tg.send_message(chat_id, "⏳ Синхронизирую Discogs Wantlist…")
        try:
            stats = maybe_sync_discogs(cfg, store, force=True)
            tg.send_message(
                chat_id,
                "✅ Discogs Wantlist → бот\n"
                f"всего {stats['total']}, добавлено {stats['added']}, "
                f"уже было {stats['skipped']}, исключено {stats.get('excluded', 0)}, "
                f"убрано устаревших {stats['removed']}",
            )
        except Exception as e:
            log.exception("syncdiscogs failed")
            tg.send_message(chat_id, f"Ошибка sync: {e}")
        return

    if cmd == "/scan":
        tg.send_message(chat_id, "⏳ Сканирую Avito + Meshok…")
        stats = poll_avito_once(cfg, store, tg)
        mstats = poll_meshok_once(cfg, store, tg)
        tg.send_message(
            chat_id,
            "Готово.\n"
            f"Avito: fetched={stats['fetched']} posted={stats['posted']} "
            f"skipped={stats['skipped']} errors={stats['errors']}"
            + ("\n⚠️ Avito firewall/captcha — нужен avito_proxy" if stats["blocked"] else "")
            + "\n"
            f"Meshok: fetched={mstats['fetched']} posted={mstats['posted']} "
            f"skipped={mstats['skipped']} errors={mstats['errors']}",
        )
        return

    if cmd == "/search":
        parsed = parse_search_command(text)
        if not parsed:
            tg.send_message(
                chat_id,
                "Формат:\n"
                "<code>/search Pink Floyd - Dark Side | 5000</code>\n"
                "<code>/search Pink Floyd</code> — по исполнителю\n"
                "Только Meshok: <code>/meshok …</code>",
            )
            return
        artist, album, max_price = parsed
        label = f"{artist} — {album}" if album else artist
        tg.send_message(chat_id, f"⏳ Ищу: <b>{_esc_html(label)}</b>…")
        try:
            report = search_album_once(cfg, artist, album, max_price=max_price)
            tg.send_message(chat_id, report, disable_preview=True)
        except Exception as e:
            log.exception("search failed")
            tg.send_message(chat_id, f"Ошибка поиска: {e}")
        return

    if cmd == "/meshok":
        parsed = parse_meshok_command(text)
        if not parsed:
            tg.send_message(
                chat_id,
                "Формат:\n"
                "<code>/meshok Pink Floyd - Dark Side | 5000</code>\n"
                "<code>/meshok Pink Floyd</code> — по исполнителю",
            )
            return
        artist, album, max_price = parsed
        label = f"{artist} — {album}" if album else artist
        tg.send_message(chat_id, f"⏳ Meshok: <b>{_esc_html(label)}</b>…")
        try:
            report = search_album_once(
                cfg,
                artist,
                album,
                max_price=max_price,
                sources=("meshok",),
            )
            tg.send_message(chat_id, report, disable_preview=True)
        except Exception as e:
            log.exception("meshok search failed")
            tg.send_message(chat_id, f"Ошибка поиска: {e}")
        return

    if cmd == "/track":
        body = re.sub(r"^/track(@\w+)?\s*", "", text.strip(), flags=re.I).strip()
        if not body:
            tg.send_message(
                chat_id,
                "Кинь ссылку вида\n"
                "<code>https://www.discogs.com/sell/item/1234567890</code>\n"
                "или <code>/track https://www.discogs.com/sell/item/…</code>",
            )
            return
        _track_listing_from_text(cfg, store, tg, chat_id, uid, body)
        return

    if cmd == "/tracked":
        rows = store.list_discogs_tracks()
        if not rows:
            tg.send_message(chat_id, "Нет лотов под слежением. Кинь ссылку sell/item.")
            return
        lines = ["👁 <b>Discogs лоты под слежением</b>"]
        for r in rows[:40]:
            st = r.get("status") or "?"
            mark = "🟢" if st == "active" else ("🔴" if st == "sold" else "⚪")
            title = _esc_html((r.get("title") or r.get("listing_id") or "")[:60])
            lines.append(f"{mark} #{r['id']} {title}\n   {r.get('url')}")
        lines.append("\nСнять: <code>/untrack 3</code>")
        tg.send_message(chat_id, "\n".join(lines), disable_preview=True)
        return

    if cmd == "/untrack":
        m = re.search(r"(\d+)", text)
        if not m:
            tg.send_message(chat_id, "Формат: <code>/untrack 3</code>")
            return
        ok = store.remove_discogs_track(int(m.group(1)))
        tg.send_message(chat_id, "Снято." if ok else "Не найдено.")
        return

    if cmd == "/checktracks":
        if not cfg.get("discogs_token"):
            tg.send_message(chat_id, "Нужен Discogs token (/setdiscogs)")
            return
        tg.send_message(chat_id, "⏳ Проверяю лоты Discogs…")
        stats = check_tracked_listings(cfg, store, tg, force=True)
        tg.send_message(
            chat_id,
            f"Готово: checked={stats['checked']} sold={stats['sold']} "
            f"errors={stats['errors']}",
        )
        return

    if cmd == "/blocked":
        rows = store.list_blocked_sellers()
        if not rows:
            tg.send_message(chat_id, "Заблокированных продавцов нет.")
            return
        lines = ["🚫 <b>Заблокированные продавцы</b>"]
        for r in rows[:40]:
            name = r.get("seller_name") or "без имени"
            lines.append(f"• {_esc_html(name)} · <code>{r['seller_id']}</code>")
        tg.send_message(chat_id, "\n".join(lines))
        return

    if cmd == "/unblock":
        m = re.search(r"(\d+)", text)
        if not m:
            tg.send_message(chat_id, "Формат: <code>/unblock 236334337</code>")
            return
        sid = m.group(1)
        ok = store.unblock_seller(sid)
        tg.send_message(chat_id, f"Разблокирован <code>{sid}</code>." if ok else "Не найден в списке.")
        return

    if cmd == "/block":
        seller = _seller_from_forward(store, message)
        if not seller:
            # /block 236334337 optional
            m = re.search(r"(\d{5,})", text)
            if m:
                seller = {"seller_id": m.group(1), "seller_name": None}
        if not seller or not seller.get("seller_id"):
            tg.send_message(
                chat_id,
                "Перешлите пост из канала и напишите /block\n"
                "или нажмите 🚫 Продавец под постом\n"
                "или <code>/block 236334337</code>",
            )
            return
        _apply_block(cfg, store, tg, chat_id, seller["seller_id"], seller.get("seller_name"))
        return


def _esc_html(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _seller_from_forward(store: Store, message: dict) -> dict | None:
    """Resolve seller from a forwarded channel post."""
    chat = None
    mid = None
    fwd_chat = message.get("forward_from_chat")
    if fwd_chat:
        chat = fwd_chat
        mid = message.get("forward_from_message_id")
    origin = message.get("forward_origin") or {}
    if not chat and origin.get("type") == "channel":
        chat = origin.get("chat")
        mid = origin.get("message_id")
    # reply to a forwarded post inside DM
    reply = message.get("reply_to_message") or {}
    if not chat and reply:
        return _seller_from_forward(store, reply)
    if not chat or mid is None:
        return None
    row = store.get_posted_message(chat.get("id"), int(mid))
    if not row or not row.get("seller_id"):
        return None
    return {"seller_id": row["seller_id"], "seller_name": row.get("seller_name")}


def _apply_block(
    cfg: dict,
    store: Store,
    tg: Telegram,
    notify_chat_id,
    seller_id: str,
    seller_name: str | None,
) -> None:
    name = seller_name or "продавец"
    created = store.block_seller(seller_id, seller_name, reason="manual")
    if created:
        tg.send_message(
            notify_chat_id,
            f"🚫 Больше не присылаю лоты от <b>{_esc_html(name)}</b>\n"
            f"id <code>{seller_id}</code>\n"
            f"Снять: <code>/unblock {seller_id}</code>",
        )
        log.info("blocked seller %s (%s)", seller_id, name)
    else:
        tg.send_message(
            notify_chat_id,
            f"Уже в чёрном списке: <b>{_esc_html(name)}</b> · <code>{seller_id}</code>",
        )


def _send_want_list(tg: Telegram, chat_id, store: Store, raw_q: str) -> None:
    """Show full bot want list (Discogs-synced + manual), with filter/page."""
    all_rows = store.list_watchlist()
    if not all_rows:
        tg.send_message(chat_id, "Want list пуст. /watch … или /syncdiscogs")
        return

    source_filter = None  # None | discogs | manual
    page = 1
    per_page = 40
    search = ""
    for part in re.split(r"\s+", raw_q) if raw_q else []:
        low = part.lower()
        if low in {"discogs", "dg", "d"}:
            source_filter = "discogs"
        elif low in {"manual", "man", "m", "ручные", "ручной"}:
            source_filter = "manual"
        elif low.isdigit():
            page = max(1, int(low))
        elif low.startswith("page=") and low[5:].isdigit():
            page = max(1, int(low[5:]))
        else:
            search = f"{search} {part}".strip()

    rows = all_rows
    if source_filter == "discogs":
        rows = [r for r in rows if r.get("source") == "discogs"]
    elif source_filter == "manual":
        rows = [r for r in rows if r.get("source") != "discogs"]
    if search:
        rows = store.find_watches(search, limit=500)
        if source_filter == "discogs":
            rows = [r for r in rows if r.get("source") == "discogs"]
        elif source_filter == "manual":
            rows = [r for r in rows if r.get("source") != "discogs"]

    n_dg = sum(1 for r in all_rows if r.get("source") == "discogs")
    n_man = len(all_rows) - n_dg
    total = len(rows)
    pages = max(1, (total + per_page - 1) // per_page)
    if page > pages:
        page = pages
    start = (page - 1) * per_page
    chunk = rows[start : start + per_page]

    if not chunk:
        tg.send_message(chat_id, "Ничего не найдено.")
        return

    head = (
        f"📋 <b>Want list бота</b> · всего {len(all_rows)} "
        f"(Discogs {n_dg} · ручные {n_man})\n"
        f"Показано {start + 1}–{start + len(chunk)} из {total} · стр. {page}/{pages}"
    )
    if search:
        head += f"\n🔍 <code>{_esc_html(search)}</code>"
    if source_filter:
        head += f"\nФильтр: <code>{source_filter}</code>"

    lines = [head, ""]
    for r in chunk:
        album = r.get("album") or ""
        label = (
            f"<b>{_esc_html(r['artist'])}</b> — {_esc_html(album)}"
            if album
            else f"<b>{_esc_html(r['artist'])}</b>"
        )
        src = "📀" if r.get("source") == "discogs" else "✍️"
        lines.append(f"{src} #{r['id']} {label}")

    lines.append("")
    lines.append("📀 Discogs · ✍️ вручную")
    lines.append("Дальше: <code>/list 2</code> · <code>/list discogs</code> · <code>/list manual</code>")
    lines.append("Удалить из бота: <code>/unwatch 12</code>")
    tg.send_message(chat_id, "\n".join(lines))


def _unwatch_parse(store: Store, body: str) -> list[dict]:
    if re.fullmatch(r"\d+", body):
        row = store.remove_watch(int(body))
        return [row] if row else []
    parts = re.split(r"\s*[-–—]\s+", body, maxsplit=1)
    if len(parts) == 2 and parts[0].strip() and parts[1].strip():
        return store.remove_watches_matching(parts[0].strip(), parts[1].strip())
    return store.remove_watches_matching(body.strip(), None)


def _finish_unwatch(store: Store, row: dict) -> str:
    """After DB delete: add exclusion so Discogs sync won't re-add. Discogs untouched."""
    did = row.get("discogs_id")
    eid = store.add_want_exclusion(
        row.get("artist") or "",
        row.get("album") or "",
        discogs_id=int(did) if did is not None else None,
    )
    return f" · excl #{eid}"


def handle_callback(cfg: dict, store: Store, tg: Telegram, cq: dict) -> None:
    data = (cq.get("data") or "").strip()
    user = cq.get("from") or {}
    uid = user.get("id")
    cq_id = cq.get("id")
    msg = cq.get("message") or {}
    chat = msg.get("chat") or {}
    mid = msg.get("message_id")

    if not is_admin(cfg, uid):
        tg.answer_callback_query(cq_id, "Нет доступа", show_alert=True)
        return

    if data.startswith("unwatch:"):
        wid_s = data.split(":", 1)[1].strip()
        if not wid_s.isdigit():
            tg.answer_callback_query(cq_id, "Нет id", show_alert=True)
            return
        row = store.remove_watch(int(wid_s))
        if not row:
            tg.answer_callback_query(cq_id, "Уже удалено", show_alert=True)
            return
        note = _finish_unwatch(store, row)
        label = f"{row['artist']} — {row.get('album') or ''}".strip(" —")
        tg.answer_callback_query(cq_id, f"Убрано из want бота: {label}", show_alert=True)
        try:
            if uid:
                tg.send_message(
                    uid,
                    f"🗑 Want удалён: <b>{_esc_html(label)}</b> #{row['id']}{note}",
                )
        except Exception:
            pass
        log.info("unwatch via button #%s %s", row["id"], label)
        return

    if not data.startswith("block:"):
        tg.answer_callback_query(cq_id)
        return

    seller_id = data.split(":", 1)[1].strip()
    if not seller_id:
        tg.answer_callback_query(cq_id, "Нет id продавца", show_alert=True)
        return

    seller_name = None
    if chat.get("id") is not None and mid is not None:
        row = store.get_posted_message(chat["id"], int(mid))
        if row and row.get("seller_id") == seller_id:
            seller_name = row.get("seller_name")

    created = store.block_seller(seller_id, seller_name, reason="button")
    name = seller_name or "продавец"
    if created:
        tg.answer_callback_query(cq_id, f"Заблокирован: {name}", show_alert=True)
        try:
            if uid:
                tg.send_message(
                    uid,
                    f"🚫 Заблокирован продавец <b>{_esc_html(name)}</b>\n"
                    f"<code>{seller_id}</code> · /unblock {seller_id}",
                )
        except Exception:
            pass
        log.info("blocked seller via button %s (%s)", seller_id, name)
    else:
        tg.answer_callback_query(cq_id, "Уже заблокирован", show_alert=True)


def _save_channel(cfg: dict, tg: Telegram, chat: dict) -> None:
    """Bind a newly administered channel.

    First channel → general stream. Next distinct channel → want list
    (does not overwrite an already configured general channel).
    """
    ch_id = str(chat.get("id"))
    title = chat.get("title") or ch_id
    main = (cfg.get("channel_id") or "").strip()
    want = (cfg.get("wantlist_channel_id") or "").strip()

    if ch_id in {main, want}:
        return

    raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    if not main:
        cfg["channel_id"] = ch_id
        raw["channel_id"] = ch_id
        role = "общий"
    elif not want:
        cfg["wantlist_channel_id"] = ch_id
        raw["wantlist_channel_id"] = ch_id
        role = "want list"
    else:
        log.info("ignore extra channel %s (%s) — both slots filled", ch_id, title)
        return

    CONFIG_PATH.write_text(json.dumps(raw, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    log.info("bound %s channel %s (%s)", role, ch_id, title)
    try:
        tg.send_message(ch_id, f"✅ Канал <b>{title}</b> подключён как <b>{role}</b>")
    except Exception as e:
        log.warning("notify channel failed: %s", e)


def maybe_bind_channel(cfg: dict, tg: Telegram, update: dict) -> None:
    """Auto-save channel_id from admin event or any channel_post."""
    mcm = update.get("my_chat_member")
    if mcm:
        chat = mcm.get("chat") or {}
        if chat.get("type") in {"channel", "supergroup"}:
            status = (mcm.get("new_chat_member") or {}).get("status")
            if status in {"administrator", "creator"}:
                _save_channel(cfg, tg, chat)
                return

    if not cfg.get("channel_id"):
        post = update.get("channel_post")
        if post:
            chat = post.get("chat") or {}
            if chat.get("type") == "channel":
                _save_channel(cfg, tg, chat)


def command_loop(cfg: dict, store: Store, tg: Telegram) -> None:
    log.info("Command loop started")
    while not STOP.is_set():
        try:
            updates = tg.get_updates(timeout=25)
            for u in updates:
                maybe_bind_channel(cfg, tg, u)
                cq = u.get("callback_query")
                if cq:
                    handle_callback(cfg, store, tg, cq)
                    continue
                msg = u.get("message")
                if msg:
                    handle_command(cfg, store, tg, msg)
        except Exception as e:
            log.warning("getUpdates error: %s", e)
            time.sleep(3)


def _track_listing_from_text(
    cfg: dict,
    store: Store,
    tg: Telegram,
    chat_id,
    uid: int | None,
    text: str,
) -> None:
    lid = parse_listing_id(text)
    if not lid:
        tg.send_message(chat_id, "Не вижу ссылку Discogs <code>/sell/item/…</code>")
        return
    token = cfg.get("discogs_token")
    if not token:
        tg.send_message(chat_id, "Сначала /setdiscogs TOKEN")
        return
    url = listing_url(lid)
    st = check_marketplace_listing(token, lid)
    if st.status == "sold":
        tg.send_message(
            chat_id,
            f"🔴 Лот уже недоступен (продан/удалён):\n{url}",
            disable_preview=True,
        )
        return
    if not st.ok:
        tg.send_message(chat_id, f"Не удалось проверить лот: {st.message}")
        return
    tid, created = store.add_discogs_track(
        lid,
        url,
        title=st.title,
        price_label=st.price_label,
        seller=st.seller,
        added_by=int(uid) if uid else None,
    )
    if not created:
        tg.send_message(chat_id, f"Уже слежу: #{tid}\n{url}", disable_preview=True)
        return
    title = _esc_html(st.title or lid)
    price = _esc_html(st.price_label or "—")
    seller = _esc_html(st.seller or "—")
    alert = cfg.get("listing_alert_channel_id") or "—"
    tg.send_message(
        chat_id,
        f"👁 Слежу за лотом <b>#{tid}</b>\n"
        f"{title}\n"
        f"💰 {price} · 👤 {seller}\n"
        f"{url}\n"
        f"Проверка раз в сутки → алерт в <code>{alert}</code> если продан.",
        disable_preview=True,
    )
    log.info("track discogs listing #%s %s", tid, lid)


def check_tracked_listings(
    cfg: dict,
    store: Store,
    tg: Telegram,
    *,
    force: bool = False,
) -> dict[str, int]:
    token = cfg.get("discogs_token")
    stats = {"checked": 0, "sold": 0, "errors": 0, "skipped": 0}
    if not token:
        return stats
    last = store.get_meta("discogs_track_ts", "0")
    try:
        last_ts = float(last or 0)
    except ValueError:
        last_ts = 0.0
    now = time.time()
    if not force and last_ts and now - last_ts < DISCOGS_TRACK_EVERY_SEC:
        stats["skipped"] = 1
        return stats

    alert_chat = cfg.get("listing_alert_channel_id") or cfg.get("wantlist_channel_id") or cfg.get(
        "channel_id"
    )
    for row in store.list_discogs_tracks(active_only=True):
        if STOP.is_set():
            break
        stats["checked"] += 1
        st = check_marketplace_listing(token, row["listing_id"])
        if not st.ok:
            stats["errors"] += 1
            log.warning("track check error #%s: %s", row["id"], st.message)
            time.sleep(0.4)
            continue
        if st.status == "active":
            store.update_discogs_track_check(
                int(row["id"]),
                status="active",
                title=st.title,
                price_label=st.price_label,
                seller=st.seller,
            )
        else:
            store.update_discogs_track_check(
                int(row["id"]),
                status="sold",
                title=st.title or row.get("title"),
                price_label=st.price_label or row.get("price_label"),
                seller=st.seller or row.get("seller"),
                sold_notified=True,
            )
            stats["sold"] += 1
            if alert_chat:
                title = _esc_html(row.get("title") or st.title or row["listing_id"])
                price = _esc_html(row.get("price_label") or st.price_label or "—")
                seller = _esc_html(row.get("seller") or st.seller or "—")
                text = (
                    "‼️ <b>ВАЖНО</b> · Discogs лот продан / снят\n"
                    f"<b>{title}</b>\n"
                    f"💰 {price} · 👤 {seller}\n"
                    f'<a href="{_esc_html(row["url"])}">Открыть лот</a>\n'
                    f"track #{row['id']}"
                )
                try:
                    data = tg.send_message(
                        alert_chat,
                        text,
                        disable_preview=False,
                        disable_notification=False,
                    )
                    mid = ((data or {}).get("result") or {}).get("message_id")
                    if mid:
                        try:
                            tg.pin_chat_message(alert_chat, int(mid), disable_notification=False)
                        except Exception as e:
                            log.warning("pin failed: %s", e)
                except Exception as e:
                    log.warning("sold alert failed: %s", e)
            log.info("discogs listing sold track #%s %s", row["id"], row["listing_id"])
        time.sleep(0.5)

    store.set_meta("discogs_track_ts", str(now))
    store.set_meta(
        "discogs_track_at",
        time.strftime("%Y-%m-%d %H:%M", time.localtime(now)),
    )
    log.info("Discogs track check %s", stats)
    return stats


def maybe_sync_discogs(cfg: dict, store: Store, *, force: bool = False) -> dict[str, int]:
    token = cfg.get("discogs_token")
    if not token:
        return {"total": 0, "added": 0, "skipped": 0, "removed": 0}
    last = store.get_meta("discogs_sync_ts", "0")
    try:
        last_ts = float(last or 0)
    except ValueError:
        last_ts = 0.0
    now = time.time()
    if not force and last_ts and now - last_ts < DISCOGS_SYNC_EVERY_SEC:
        return {"total": 0, "added": 0, "skipped": 0, "removed": 0}
    stats = sync_wantlist(store, token)
    store.set_meta("discogs_sync_ts", str(now))
    store.set_meta(
        "discogs_sync_at",
        time.strftime("%Y-%m-%d %H:%M", time.localtime(now)),
    )
    log.info("Discogs wantlist sync %s", stats)
    return stats


def poll_loop(cfg: dict, store: Store, tg: Telegram) -> None:
    log.info("Poll loop started (every %ss)", cfg["poll_interval_sec"])
    # small delay so commands bind first
    time.sleep(2)
    try:
        maybe_sync_discogs(cfg, store, force=True)
    except Exception as e:
        log.warning("initial Discogs sync failed: %s", e)
    last_meshok = 0.0
    while not STOP.is_set():
        try:
            try:
                maybe_sync_discogs(cfg, store, force=False)
            except Exception as e:
                log.warning("Discogs sync failed: %s", e)
            try:
                check_tracked_listings(cfg, store, tg, force=False)
            except Exception as e:
                log.warning("Discogs track check failed: %s", e)
            stats = poll_avito_once(cfg, store, tg)
            log.info("avito cycle %s", stats)

            now = time.time()
            meshok_every = int(cfg.get("meshok_poll_interval_sec") or 180)
            if cfg.get("meshok_enabled") and now - last_meshok >= meshok_every:
                try:
                    mstats = poll_meshok_once(cfg, store, tg)
                    log.info("meshok cycle %s", mstats)
                except Exception as e:
                    log.exception("meshok poll error: %s", e)
                last_meshok = now

            # Keep Meshok cadence; Avito cooldown is handled inside poll_avito_once
            STOP.wait(cfg["poll_interval_sec"])
        except Exception as e:
            log.exception("poll loop error: %s", e)
            STOP.wait(30)


def main() -> None:
    cfg = load_config()
    store = Store(DB_PATH)
    seed_watchlist(store)
    tg = Telegram(cfg["token"], cfg.get("proxy") or None)

    me = tg.get_me()
    log.info("Bot @%s id=%s", me.get("username"), me.get("id"))

    def _stop(*_a):
        log.info("Stopping…")
        STOP.set()

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    t_cmd = threading.Thread(target=command_loop, args=(cfg, store, tg), daemon=True)
    t_poll = threading.Thread(target=poll_loop, args=(cfg, store, tg), daemon=True)
    t_cmd.start()
    t_poll.start()

    while not STOP.is_set():
        time.sleep(0.5)
    t_cmd.join(timeout=2)
    t_poll.join(timeout=2)


if __name__ == "__main__":
    main()
