"""Meshok.net catalog search → Listing (same shape as Avito).

Uses the SPA command API:
  POST https://meshok.net/api/command/lots/get-items
"""
from __future__ import annotations

import json
import logging
import random
import re
import time
from typing import Any
from urllib.parse import quote

from watcher.avito import Listing

log = logging.getLogger("vinyl.meshok")

# Meshok «Музыка → Пластинки» (2211) = носитель LP/vinyl.
# Жанры (рок, эстрада, метал…) — дочерние листья; в поиске их НЕ указываем,
# иначе API сужает выдачу до одного жанра (типичный баг: Floyd в «Рэп» = 0).
DEFAULT_CATEGORY_ID = 2211
DEFAULT_CATEGORY_IDS = (2211,)
# 78 оборотов — шеллак, не LP; остальное в 2211 оставляем без жанровых фильтров.
EXCLUDED_CATEGORY_IDS = (13301,)
# Leaf + nested ids under Пластинки — for seller-catalogue classification only.
VINYL_CATEGORY_IDS = frozenset(
    {
        2211,
        2226,
        2227,
        2228,
        2229,
        2230,
        2231,
        2241,
        13032,
        13034,
        13035,
        13036,
        13037,
        13038,
        13040,
        13041,
        13042,
        13043,
        13044,
        13045,
        13283,
        13290,
        13291,
        13301,
        16365,
        16438,
        16541,
        16783,
        16784,
        16785,
        16786,
        16787,
    }
)
_VINYL_TITLE_RE = re.compile(
    r"винил|пластин|грампластин|\blp\b|миньон|vinyl",
    re.IGNORECASE,
)
SELLER_URL = "https://meshok.net/sellers/{id}"
API_URL = "https://meshok.net/api/command/lots/get-items"
ITEM_URL = "https://meshok.net/item/{id}"
ORIGIN = "https://meshok.net"

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

# Meshok jd enum: New=0, Used=1, NotAvailable=2
_COND_NEW = 0
_COND_USED = 1


def _proxy_kwargs(proxy: str | None) -> dict[str, Any]:
    if not proxy:
        return {}
    return {"proxies": {"http": proxy, "https": proxy}}


def _default_filter(
    *,
    search: str | None,
    category_id: int | None,
    page: int,
    page_size: int,
    price_start: int | None = None,
    price_end: int | None = None,
    excluded_category_ids: list[int] | tuple[int, ...] | None = None,
) -> dict[str, Any]:
    # Full filter object — API validates every key (null vs missing).
    # No genre / condition / format properties — only carrier category (2211).
    excl = (
        list(excluded_category_ids)
        if excluded_category_ids is not None
        else list(EXCLUDED_CATEGORY_IDS)
    )
    return {
        "availability": None,
        "categoryId": category_id,
        "excludedCategoryIds": excl or None,
        "searchString": (search or "")[:200] or None,
        "status": "active",
        "showOnly": None,
        "timeline": None,
        "location": {
            "cityId": None,
            "option": None,
            "freeDelivery": False,
            "pickup": False,
        },
        "condition": None,
        "type": None,
        "priceStart": price_start,
        "priceEnd": price_end,
        "quantity": None,
        "properties": None,
        "tags": None,
        "excludedSellers": None,
        "sellerId": None,
        "bidderId": None,
        "related": None,
        "soldStatus": None,
        "fromT": None,
        "tillT": None,
        "endsFromT": None,
        "endsTillT": None,
        "fromD": None,
        "tillD": None,
        "endsFromD": None,
        "endsTillD": None,
        "standardDescriptionId": None,
        "page": max(1, int(page)),
        "pageSize": max(20, min(200, int(page_size))),
        # beginDate Descending = newest first
        "sort": {"field": "beginDate", "direction": 1},
    }


def _picture_url(pictures: Any) -> str | None:
    if not isinstance(pictures, list) or not pictures:
        return None
    first = pictures[0]
    if isinstance(first, str):
        path = first
    elif isinstance(first, dict):
        path = first.get("url") or ""
        if not path:
            thumb = first.get("thumbnail") or {}
            if isinstance(thumb, dict):
                path = thumb.get("x2") or thumb.get("x1") or ""
    else:
        return None
    path = str(path).strip()
    if not path:
        return None
    if path.startswith("http"):
        return path
    if path.startswith("/"):
        return ORIGIN + path
    return f"{ORIGIN}/{path}"


def _normalize_lot(raw: dict) -> Listing | None:
    lot_id = raw.get("id")
    if lot_id is None:
        return None
    item_id = f"meshok:{lot_id}"

    title = str(raw.get("title") or "").strip()
    if not title:
        return None

    price = raw.get("price")
    try:
        price_i = int(price) if price is not None else None
    except (TypeError, ValueError):
        price_i = None

    city = raw.get("city") or {}
    location = ""
    if isinstance(city, dict):
        location = str(city.get("name") or "").strip()
        region = str(city.get("region") or "").strip()
        if region and region != location:
            location = f"{location}, {region}" if location else region

    seller = raw.get("seller") or {}
    seller_id = None
    seller_name = None
    if isinstance(seller, dict):
        if seller.get("id") is not None:
            seller_id = str(seller["id"])
        seller_name = (seller.get("displayName") or "").strip() or None

    cond = raw.get("condition")
    is_new: bool | None = None
    if cond == _COND_NEW:
        is_new = True
    elif cond == _COND_USED:
        is_new = False

    return Listing(
        item_id=item_id,
        title=title,
        price=price_i,
        url=ITEM_URL.format(id=lot_id),
        location=location,
        image=_picture_url(raw.get("pictures")),
        is_new=is_new,
        seller_id=seller_id,
        seller_name=seller_name,
        raw=raw,
    )


def is_vinyl_listing(listing: Listing) -> bool:
    """True if lot looks like a record / LP (category or title)."""
    raw = listing.raw if isinstance(listing.raw, dict) else {}
    cat = raw.get("categoryId")
    try:
        if cat is not None and int(cat) in VINYL_CATEGORY_IDS:
            return True
    except (TypeError, ValueError):
        pass
    return bool(_VINYL_TITLE_RE.search(listing.title or ""))


def partition_vinyl(
    listings: list[Listing],
    *,
    exclude_ids: set[str] | None = None,
) -> tuple[list[Listing], list[Listing]]:
    """Split seller catalogue: vinyl first, everything else second."""
    skip = exclude_ids or set()
    vinyl: list[Listing] = []
    other: list[Listing] = []
    for listing in listings:
        if listing.item_id in skip:
            continue
        if is_vinyl_listing(listing):
            vinyl.append(listing)
        else:
            other.append(listing)
    vinyl.sort(
        key=lambda x: (x.price is None, x.price if x.price is not None else 10**12)
    )
    other.sort(
        key=lambda x: (x.price is None, x.price if x.price is not None else 10**12)
    )
    return vinyl, other


def _post_json(
    body: dict[str, Any],
    *,
    headers: dict[str, str],
    proxy: str | None,
) -> tuple[int, dict | None, str]:
    payload_text = json.dumps(body, ensure_ascii=False)
    try:
        from curl_cffi import requests as crequests

        last_err: Exception | None = None
        for attempt in range(1, 4):
            try:
                r = crequests.post(
                    API_URL,
                    impersonate="chrome131",
                    timeout=45,
                    headers=headers,
                    data=payload_text,
                    **_proxy_kwargs(proxy),
                )
                text = r.text or ""
                if r.status_code == 200:
                    try:
                        return r.status_code, r.json(), text
                    except json.JSONDecodeError:
                        last_err = RuntimeError(f"bad json: {text[:200]}")
                else:
                    last_err = RuntimeError(f"HTTP {r.status_code}: {text[:200]}")
                log.warning("Meshok attempt %s HTTP %s", attempt, r.status_code)
                time.sleep(0.8 + random.random())
            except Exception as e:
                last_err = e
                log.warning("Meshok attempt %s failed: %s", attempt, e)
                time.sleep(0.8 + random.random())
        raise RuntimeError(f"Meshok fetch failed: {last_err}")
    except ImportError:
        pass

    # Fallback: stdlib requests (нет curl_cffi в окружении)
    import requests as pyrequests

    last_err: Exception | None = None
    for attempt in range(1, 4):
        try:
            r = pyrequests.post(
                API_URL,
                timeout=45,
                headers=headers,
                data=payload_text.encode("utf-8"),
                **_proxy_kwargs(proxy),
            )
            text = r.text or ""
            if r.status_code == 200:
                try:
                    return r.status_code, r.json(), text
                except json.JSONDecodeError:
                    last_err = RuntimeError(f"bad json: {text[:200]}")
            else:
                last_err = RuntimeError(f"HTTP {r.status_code}: {text[:200]}")
            log.warning("Meshok requests attempt %s HTTP %s", attempt, r.status_code)
            time.sleep(0.8 + random.random())
        except Exception as e:
            last_err = e
            log.warning("Meshok requests attempt %s failed: %s", attempt, e)
            time.sleep(0.8 + random.random())
    raise RuntimeError(f"Meshok fetch failed: {last_err}")


def _post_get_items(
    filt: dict[str, Any],
    *,
    referer: str,
    proxy: str | None,
) -> list[Listing]:
    body = {
        "sellerMode": False,
        "filter": filt,
        "includes": {"lots": True, "stats": False},
        "saveSearchRequest": False,
        "featuredLotsFirst": False,
        "onlyWithPicture": False,
        "searchAfter": None,
    }
    headers = {
        "Accept": "application/json, text/plain, */*",
        "Content-Type": "application/json",
        "Origin": ORIGIN,
        "Referer": referer,
        "User-Agent": UA,
        "meshok-locale": "ru",
    }

    _status, payload, _raw = _post_json(body, headers=headers, proxy=proxy)

    if not isinstance(payload, dict):
        raise RuntimeError("Meshok returned non-object JSON")
    if payload.get("error"):
        raise RuntimeError(f"Meshok error: {payload['error']!r}"[:400])

    result = payload.get("result") if "result" in payload else payload
    lots = (result or {}).get("lots") if isinstance(result, dict) else None
    if not isinstance(lots, list):
        lots = []

    out: list[Listing] = []
    for raw in lots:
        if not isinstance(raw, dict):
            continue
        listing = _normalize_lot(raw)
        if listing:
            out.append(listing)
    return out


def _fetch_one_category(
    query: str,
    *,
    category_id: int | None,
    page: int,
    page_size: int,
    proxy: str | None,
    price_start: int | None,
    price_end: int | None,
    excluded_category_ids: list[int] | tuple[int, ...] | None = None,
) -> list[Listing]:
    filt = _default_filter(
        search=query,
        category_id=category_id,
        page=page,
        page_size=page_size,
        price_start=price_start,
        price_end=price_end,
        excluded_category_ids=excluded_category_ids,
    )
    return _post_get_items(
        filt,
        referer=f"{ORIGIN}/listing?good={category_id or ''}&search={quote(query or '')}",
        proxy=proxy,
    )


def fetch_seller_lots(
    seller_id: str | int,
    *,
    page: int = 1,
    page_size: int = 50,
    proxy: str | None = None,
    category_id: int | None = None,
) -> list[Listing]:
    """Active lots from a Meshok seller profile (mixed categories)."""
    sid = int(seller_id)
    filt = _default_filter(
        search=None,
        category_id=category_id,
        page=page,
        page_size=page_size,
    )
    filt["sellerId"] = sid
    out = _post_get_items(
        filt,
        referer=SELLER_URL.format(id=sid),
        proxy=proxy,
    )
    log.info("meshok seller=%s -> %s items", sid, len(out))
    return out


def fetch_search(
    query: str,
    *,
    category_id: int | None = DEFAULT_CATEGORY_ID,
    category_ids: list[int] | tuple[int, ...] | None = None,
    page: int = 1,
    page_size: int = 20,
    proxy: str | None = None,
    price_start: int | None = None,
    price_end: int | None = None,
    excluded_category_ids: list[int] | tuple[int, ...] | None = None,
) -> list[Listing]:
    """Fetch newest active Meshok lots for a query under Пластинки (LP).

    Default: one parent category 2211 — all genres, no leaf genre filters.
    """
    if category_ids:
        cats: list[int | None] = [int(c) for c in category_ids if c is not None]
    elif category_id is None:
        cats = list(DEFAULT_CATEGORY_IDS)
    else:
        cats = [int(category_id)]

    # Ignore stale genre leaf lists from old configs (2241/13041/…).
    genre_leaves = VINYL_CATEGORY_IDS - {DEFAULT_CATEGORY_ID}
    if cats and all(c in genre_leaves for c in cats if c is not None):
        log.warning(
            "meshok ignoring genre leaf cats %s → parent %s (LP only)",
            cats,
            DEFAULT_CATEGORY_ID,
        )
        cats = [DEFAULT_CATEGORY_ID]

    excl = (
        excluded_category_ids
        if excluded_category_ids is not None
        else EXCLUDED_CATEGORY_IDS
    )

    by_id: dict[str, Listing] = {}
    for cat in cats:
        try:
            batch = _fetch_one_category(
                query,
                category_id=cat,
                page=page,
                page_size=page_size,
                proxy=proxy,
                price_start=price_start,
                price_end=price_end,
                excluded_category_ids=excl,
            )
        except Exception as e:
            log.warning("Meshok category %s failed for %r: %s", cat, query, e)
            continue
        for listing in batch:
            by_id.setdefault(listing.item_id, listing)

    out = list(by_id.values())

    q = (query or "").strip()
    if not out and q:
        try:
            broad = _fetch_one_category(
                q,
                category_id=None,
                page=page,
                page_size=page_size,
                proxy=proxy,
                price_start=price_start,
                price_end=price_end,
                excluded_category_ids=excl,
            )
            vinyl_only = [x for x in broad if is_vinyl_listing(x)]
            for listing in vinyl_only:
                by_id.setdefault(listing.item_id, listing)
            if vinyl_only:
                out = list(by_id.values())
                log.info(
                    "meshok query=%r broad search -> %s vinyl (was 0 in cat %s)",
                    q,
                    len(vinyl_only),
                    cats,
                )
        except Exception as e:
            log.warning("meshok broad fallback failed for %r: %s", q, e)

    log.info(
        "meshok query=%r page=%s cats=%s excl=%s -> %s items",
        query,
        page,
        cats,
        list(excl) if excl else None,
        len(out),
    )
    return out
