from __future__ import annotations

import base64
import hashlib
import json
import logging
import random
import re
import time
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote, urlparse

log = logging.getLogger("vinyl.avito")

# Россия (вся страна) на Avito
DEFAULT_LOCATION_ID = 621540
# «Хобби и отдых → Коллекционирование» (корневая ветка грампластинок)
DEFAULT_CATEGORY_ID = 10
# Фильтр «Грампластинки» (из URL …/gramplastinki-ASgBAgICAUQcjkw)
DEFAULT_PARAMS = "ASgBAgICAUQcjkw"

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

# Shared session cookies after PoW (per process)
_SESSION_COOKIES: dict[str, str] = {}
_SESSION_PROXY: str | None = None
_SESSION_OK_UNTIL = 0.0


@dataclass
class Listing:
    item_id: str
    title: str
    price: int | None
    url: str
    location: str
    image: str | None
    is_new: bool | None
    seller_id: str | None
    seller_name: str | None
    raw: dict


class AvitoBlockedError(RuntimeError):
    pass


def _parse_price(value: Any) -> int | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return int(value)
    text = str(value)
    digits = re.sub(r"[^\d]", "", text)
    return int(digits) if digits else None


def _normalize_item(item: dict) -> Listing | None:
    item_id = str(item.get("id") or item.get("itemId") or "").strip()
    if not item_id:
        return None

    title = (
        item.get("title")
        or item.get("name")
        or (item.get("titleGenerated") and item.get("title"))
        or ""
    )
    title = str(title).strip()
    if not title:
        return None

    price = None
    for key in ("priceDetailed", "price", "priceString"):
        block = item.get(key)
        if isinstance(block, dict):
            price = _parse_price(block.get("value") or block.get("fullString") or block.get("string"))
            if price is not None:
                break
        elif block is not None:
            price = _parse_price(block)
            if price is not None:
                break

    url = item.get("urlPath") or item.get("url") or ""
    if url and url.startswith("/"):
        url = "https://www.avito.ru" + url
    if not url:
        url = f"https://www.avito.ru/item/{item_id}"

    location = ""
    geo = item.get("geo") or item.get("location") or {}
    if isinstance(geo, dict):
        location = (
            geo.get("formattedAddress")
            or geo.get("address")
            or (geo.get("city") or {}).get("name")
            or geo.get("name")
            or ""
        )
    if not location and item.get("locationName"):
        location = str(item["locationName"])

    image = None
    images = item.get("images") or item.get("gallery") or []
    if isinstance(images, list) and images:
        first = images[0]
        if isinstance(first, str):
            image = first
        elif isinstance(first, dict):
            image = (
                first.get("640x480")
                or first.get("432x324")
                or first.get("url")
                or next((v for v in first.values() if isinstance(v, str) and v.startswith("http")), None)
            )

    is_new = _detect_is_new(item, title)
    seller_id, seller_name = _extract_seller(item)

    return Listing(
        item_id=item_id,
        title=title,
        price=price,
        url=url,
        location=str(location or "").strip(),
        image=image,
        is_new=is_new,
        seller_id=seller_id,
        seller_name=seller_name,
        raw=item,
    )


def _extract_seller(item: dict) -> tuple[str | None, str | None]:
    """Stable seller id + display name from card / IVA payload."""
    seller_id: str | None = None
    seller_name: str | None = None

    logo = item.get("userLogo") or {}
    if isinstance(logo, dict):
        link = str(logo.get("link") or "")
        m = re.search(r"/brands/i(\d+)", link) or re.search(r"/user/(?:id)?(\d+)", link)
        if m:
            seller_id = m.group(1)

    iva = item.get("iva")
    if isinstance(iva, str):
        try:
            iva = json.loads(iva)
        except json.JSONDecodeError:
            iva = {}
    blob = json.dumps(iva or {}, ensure_ascii=False)

    if not seller_id:
        m = re.search(r"/brands/i(\d+)", blob) or re.search(r'"userId"\s*:\s*(\d+)', blob)
        if m:
            seller_id = m.group(1)

    m = re.search(
        r'"profile"\s*:\s*\{[^{}]*?"title"\s*:\s*"([^"]+)"',
        blob,
    )
    if m:
        seller_name = m.group(1)
    if not seller_name:
        m = re.search(
            r'"seller-info"[^{}]*?"profile"[^{}]*?"title"\s*:\s*"([^"]+)"',
            blob,
        )
        if m:
            seller_name = m.group(1)

    if seller_name:
        seller_name = seller_name.strip() or None
    return seller_id, seller_name


def _detect_is_new(item: dict, title: str) -> bool | None:
    """Avito condition: True=новое, False=б/у, None=неизвестно."""
    raw = item.get("isNew")
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, (int, float)):
        return bool(raw)
    if isinstance(raw, str) and raw.strip():
        low = raw.strip().lower()
        if low in {"true", "1", "yes", "new"}:
            return True
        if low in {"false", "0", "no", "used"}:
            return False

    title_n = title.lower().replace("ё", "е")
    new_hints = (
        "новая запаян",
        "новое запаян",
        "запаянная",
        "запаяна",
        "sealed",
        "factory sealed",
        "mint sealed",
        "не распечатан",
        "в пленке",
        "новая в упаковке",
        "новое в упаковке",
    )
    if any(h in title_n for h in new_hints):
        return True
    used_hints = ("б/у", "бу ", "состояние", "играла", "слушал", "винил б у")
    if any(h in title_n for h in used_hints):
        return False
    return None


def _extract_items(payload: Any) -> list[dict]:
    if not isinstance(payload, dict):
        return []
    if payload.get("too-many-requests") or payload.get("firewall"):
        raise AvitoBlockedError(str(payload.get("too-many-requests") or payload))

    candidates = []
    for key in ("items", "catalog", "result", "data"):
        node = payload.get(key)
        if isinstance(node, list):
            candidates = node
            break
        if isinstance(node, dict):
            for sub in ("items", "list", "catalog"):
                if isinstance(node.get(sub), list):
                    candidates = node[sub]
                    break
            if candidates:
                break

    if not candidates:
        catalog = payload.get("catalog") or {}
        if isinstance(catalog, dict) and isinstance(catalog.get("items"), list):
            candidates = catalog["items"]

    out = []
    for it in candidates:
        if not isinstance(it, dict):
            continue
        if it.get("type") in {"banner", "xlItem", "rubricator"}:
            continue
        if "item" in it and isinstance(it["item"], dict):
            out.append(it["item"])
        else:
            out.append(it)
    return out


def _proxy_kwargs(proxy: str | None) -> dict[str, Any]:
    if not proxy:
        return {}
    return {"proxies": {"http": proxy, "https": proxy}}


def _cookie_header(cookies: dict[str, str]) -> str:
    return "; ".join(f"{k}={v}" for k, v in cookies.items())


def _merge_set_cookie(cookies: dict[str, str], set_cookie: str | None) -> None:
    if not set_cookie:
        return
    # curl_cffi may join multiple Set-Cookie with ", " — split carefully on ", <name>="
    parts = re.split(r", (?=[A-Za-z0-9_]+=)", set_cookie)
    for part in parts:
        kv = part.split(";", 1)[0].strip()
        if "=" not in kv:
            continue
        name, value = kv.split("=", 1)
        cookies[name.strip()] = value.strip()


def _parse_jwt_payload(jwt: str) -> dict:
    parts = jwt.split(".")
    if len(parts) < 2:
        raise RuntimeError("invalid challenge jwt")
    pad = "=" * (-len(parts[1]) % 4)
    raw = base64.urlsafe_b64decode(parts[1] + pad)
    return json.loads(raw)


def _solve_pow(challenge_id: str, complexity: int) -> int:
    prefix = "0" * int(complexity)
    nonce = 0
    while True:
        digest = hashlib.sha256(f"{challenge_id}:{nonce}".encode()).hexdigest()
        if digest.startswith(prefix):
            return nonce
        nonce += 1
        if nonce > 5_000_000:
            raise RuntimeError(f"PoW too hard (compl={complexity})")


def _pass_pow(proxy: str | None) -> dict[str, str]:
    """Hit Avito firewall PoW and return session cookies."""
    from curl_cffi import requests as crequests

    cookies: dict[str, str] = {}
    headers = {
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
        "User-Agent": UA,
    }
    warm_url = "https://www.avito.ru/all/hobbi_i_otdyh/kollektsionirovanie/plastinki?s=104"
    r = crequests.get(
        warm_url,
        impersonate="chrome131",
        timeout=30,
        headers=headers,
        **_proxy_kwargs(proxy),
    )
    _merge_set_cookie(cookies, r.headers.get("set-cookie"))

    if r.status_code == 200 and "firewallPow" not in r.text and "pow_challenge" not in cookies:
        log.info("Avito warm OK without PoW")
        return cookies

    challenge = cookies.get("pow_challenge")
    if not challenge:
        if (
            r.status_code in {429, 403}
            or "too-many-requests" in r.text
            or "временно ограничен" in r.text
            or "подождите немного" in r.text
        ):
            raise AvitoBlockedError(f"IP hard-blocked by Avito (HTTP {r.status_code})")
        raise AvitoBlockedError(f"no pow_challenge cookie (HTTP {r.status_code})")

    api_headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Origin": "https://www.avito.ru",
        "Referer": warm_url,
        "User-Agent": UA,
        "Cookie": _cookie_header(cookies),
    }

    get_resp = crequests.post(
        "https://www.avito.ru/web/3/firewallPow/get",
        impersonate="chrome131",
        timeout=15,
        headers=api_headers,
        data=json.dumps({"challenge": challenge}),
        **_proxy_kwargs(proxy),
    )
    _merge_set_cookie(cookies, get_resp.headers.get("set-cookie"))
    get_data = get_resp.json()
    result = ((get_data or {}).get("success") or {}).get("result") or {}
    challenge_jwt = result.get("challenge_jwt")
    if not challenge_jwt:
        raise AvitoBlockedError(f"firewallPow/get failed: {get_data!r}"[:300])

    payload = _parse_jwt_payload(challenge_jwt)
    cid = str(payload.get("id") or "")
    complexity = int(payload.get("compl") or 0)
    if not cid or complexity < 1:
        raise AvitoBlockedError(f"bad PoW payload: {payload}")

    t0 = time.time()
    nonce = _solve_pow(cid, complexity)
    log.info("PoW solved nonce=%s compl=%s in %.2fs", nonce, complexity, time.time() - t0)

    api_headers["Cookie"] = _cookie_header(cookies)
    verify_resp = crequests.post(
        "https://www.avito.ru/web/3/firewallPow/verify",
        impersonate="chrome131",
        timeout=15,
        headers=api_headers,
        data=json.dumps({"challenge": challenge_jwt, "nonce": nonce}),
        **_proxy_kwargs(proxy),
    )
    _merge_set_cookie(cookies, verify_resp.headers.get("set-cookie"))
    verify_data = verify_resp.json()
    verified = (
        ((verify_data or {}).get("success") or {}).get("result") or {}
    ).get("verified")
    if not verified:
        raise AvitoBlockedError(f"firewallPow/verify failed: {verify_data!r}"[:300])

    cookies["pow_solved"] = "1"
    # drop spent challenge cookie
    cookies.pop("pow_challenge", None)
    return cookies


def _ensure_session(proxy: str | None) -> dict[str, str]:
    global _SESSION_COOKIES, _SESSION_PROXY, _SESSION_OK_UNTIL
    now = time.time()
    if (
        _SESSION_COOKIES
        and _SESSION_PROXY == proxy
        and now < _SESSION_OK_UNTIL
    ):
        return _SESSION_COOKIES
    log.info("Refreshing Avito PoW session (proxy=%s)", "yes" if proxy else "no")
    cookies = _pass_pow(proxy)
    _SESSION_COOKIES = cookies
    _SESSION_PROXY = proxy
    _SESSION_OK_UNTIL = now + 25 * 60  # reuse ~25 min
    return cookies


def _invalidate_session() -> None:
    global _SESSION_COOKIES, _SESSION_OK_UNTIL
    _SESSION_COOKIES = {}
    _SESSION_OK_UNTIL = 0.0


def _fetch_curl_cffi(url: str, proxy: str | None, cookies: dict[str, str]) -> tuple[int, str, dict[str, str]]:
    from curl_cffi import requests as crequests

    headers = {
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
        "Referer": "https://www.avito.ru/",
        "User-Agent": UA,
        "Cookie": _cookie_header(cookies),
    }
    r = crequests.get(
        url,
        impersonate="chrome131",
        timeout=30,
        headers=headers,
        **_proxy_kwargs(proxy),
    )
    _merge_set_cookie(cookies, r.headers.get("set-cookie"))
    return r.status_code, r.text, cookies


def _is_blocked(status: int, body: str) -> bool:
    if status in {403, 429, 439}:
        return True
    low = body.lower()
    return (
        "too-many-requests" in low
        or "pow_challenge" in low
        or "firewallpow" in low
        or "доступ ограничен" in low
        or "временно ограничен" in body
    )


def fetch_search(
    query: str,
    *,
    location_id: int = DEFAULT_LOCATION_ID,
    category_id: int = DEFAULT_CATEGORY_ID,
    page: int = 1,
    proxy: str | None = None,
    params_hash: str = DEFAULT_PARAMS,
) -> list[Listing]:
    """Fetch newest vinyl-ish listings for a query across Russia."""
    params = (
        f"categoryId={category_id}"
        f"&locationId={location_id}"
        f"&query={quote(query)}"
        f"&p={page}"
        f"&s=104"  # по дате
    )
    if params_hash:
        params += f"&params={quote(params_hash)}"
    url = f"https://www.avito.ru/web/1/js/items?{params}"

    last_err: Exception | None = None
    body = ""
    status = 0

    for attempt in range(1, 4):
        try:
            cookies = _ensure_session(proxy)
            status, body, cookies = _fetch_curl_cffi(url, proxy, dict(cookies))
            _SESSION_COOKIES.update(cookies)

            if status == 200 and body.strip().startswith(("{", "[")):
                if "too-many-requests" in body or "pow_challenge" in body:
                    raise AvitoBlockedError(body[:200])
                break

            if _is_blocked(status, body):
                log.warning("Avito blocked attempt %s (HTTP %s) — re-PoW", attempt, status)
                _invalidate_session()
                last_err = AvitoBlockedError(f"HTTP {status}: {body[:180]}")
                # Hard rate-limit / IP ban: don't burn more PoW attempts
                if status in {429, 403}:
                    raise last_err
                time.sleep(1.0 + random.random())
                continue

            last_err = RuntimeError(f"HTTP {status}: {body[:180]}")
        except AvitoBlockedError:
            _invalidate_session()
            raise
        except Exception as e:
            last_err = e
            log.warning("fetch attempt %s failed: %s", attempt, e)
            _invalidate_session()
            time.sleep(0.8 + random.random())
    else:
        if isinstance(last_err, AvitoBlockedError):
            raise last_err
        raise RuntimeError(f"Avito fetch failed: {last_err}")

    try:
        payload = json.loads(body)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Avito returned non-JSON ({status}): {body[:200]}") from e

    items = _extract_items(payload)
    listings: list[Listing] = []
    for raw in items:
        listing = _normalize_item(raw)
        if listing:
            listings.append(listing)
    log.info("query=%r page=%s -> %s items", query, page, len(listings))
    return listings
