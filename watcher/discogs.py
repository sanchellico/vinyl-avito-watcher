from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass
from typing import Any

import httpx

log = logging.getLogger("vinyl.discogs")

UA = "VinylAvitoWatcher/1.0 +https://t.me/Vinyl_avito_bot"
API = "https://api.discogs.com"

# query -> (expires_ts, result|None)
_CACHE: dict[str, tuple[float, "DiscogsQuote | None"]] = {}
_FX_CACHE: tuple[float, dict[str, float]] | None = None
CACHE_TTL = 6 * 3600


@dataclass
class DiscogsQuote:
    release_id: int
    title: str
    lowest_rub: int | None
    lowest_raw: float | None
    currency: str | None
    url: str
    num_for_sale: int | None = None

    @property
    def label(self) -> str:
        if self.lowest_rub is not None:
            price = f"{self.lowest_rub:,} ₽".replace(",", " ")
            extra = f" · {self.num_for_sale} шт" if self.num_for_sale else ""
            return f"Discogs от <b>{price}</b>{extra}"
        return "Discogs: цена н/д"


def _headers(token: str) -> dict[str, str]:
    return {
        "User-Agent": UA,
        "Authorization": f"Discogs token={token}",
        "Accept": "application/vnd.discogs.v2.plaintext+json",
    }


def _fx_rates() -> dict[str, float]:
    """Rub per 1 unit of foreign currency. USD/EUR via CBR XML-ish JSON mirror."""
    global _FX_CACHE
    now = time.time()
    if _FX_CACHE and now < _FX_CACHE[0]:
        return _FX_CACHE[1]
    rates = {"USD": 90.0, "EUR": 98.0, "GBP": 115.0, "RUB": 1.0}
    try:
        with httpx.Client(timeout=10.0) as client:
            r = client.get("https://www.cbr-xml-daily.ru/daily_json.js")
            r.raise_for_status()
            data = r.json()
            val = data.get("Valute") or {}
            for code in ("USD", "EUR", "GBP"):
                node = val.get(code) or {}
                v = node.get("Value")
                n = node.get("Nominal") or 1
                if v:
                    rates[code] = float(v) / float(n)
    except Exception as e:
        log.warning("FX fetch failed, using fallback: %s", e)
    _FX_CACHE = (now + 12 * 3600, rates)
    return rates


def to_rub(amount: float, currency: str | None) -> int | None:
    if amount is None:
        return None
    cur = (currency or "USD").upper()
    rates = _fx_rates()
    rate = rates.get(cur)
    if not rate:
        return None
    return int(round(float(amount) * rate))


def guess_artist_album(
    title: str,
    watch_hit: dict | None = None,
) -> tuple[str, str]:
    if watch_hit:
        artist = str(watch_hit.get("artist") or "").strip()
        album = str(watch_hit.get("album") or "").strip()
        if artist and album:
            return artist, album
        if artist:
            return artist, ""

    t = title.strip()
    for prefix in (
        "виниловая пластинка",
        "винил пластинка",
        "винил",
        "пластинка",
        "грампластинка",
        "lp",
        "vinyl",
    ):
        low = t.lower()
        if low.startswith(prefix):
            t = t[len(prefix) :].lstrip(" :—–-").strip()
            break

    parts = re.split(r"\s+[—–\-]+\s+", t, maxsplit=1)
    if len(parts) == 2:
        return parts[0].strip(), parts[1].strip()
    # "Artist Album Name" fallback: first 2-3 tokens as artist is unreliable —
    # use full string as query
    return t, ""


def _search_release(client: httpx.Client, token: str, artist: str, album: str) -> dict | None:
    q = f"{artist} {album}".strip()
    if not q:
        return None
    params: dict[str, Any] = {
        "q": q,
        "type": "release",
        "format": "Vinyl",
        "per_page": 5,
    }
    if artist:
        params["artist"] = artist
    if album:
        params["release_title"] = album
    r = client.get(f"{API}/database/search", headers=_headers(token), params=params)
    if r.status_code == 401:
        raise RuntimeError("Discogs token invalid")
    if r.status_code == 429:
        log.warning("Discogs rate limited")
        return None
    r.raise_for_status()
    results = (r.json() or {}).get("results") or []
    if not results:
        # retry looser
        r = client.get(
            f"{API}/database/search",
            headers=_headers(token),
            params={"q": q, "type": "release", "per_page": 5},
        )
        r.raise_for_status()
        results = (r.json() or {}).get("results") or []
    return results[0] if results else None


def _marketplace_stats(
    client: httpx.Client, token: str, release_id: int
) -> dict:
    r = client.get(
        f"{API}/marketplace/stats/{release_id}",
        headers=_headers(token),
    )
    if r.status_code == 404:
        return {}
    if r.status_code == 429:
        return {}
    r.raise_for_status()
    return r.json() or {}


def lookup_price(
    title: str,
    *,
    token: str | None,
    watch_hit: dict | None = None,
) -> DiscogsQuote | None:
    if not token:
        return None
    artist, album = guess_artist_album(title, watch_hit)
    cache_key = f"{artist}|{album}|{title}".lower()
    now = time.time()
    hit = _CACHE.get(cache_key)
    if hit and now < hit[0]:
        return hit[1]

    quote: DiscogsQuote | None = None
    try:
        with httpx.Client(timeout=20.0) as client:
            release = _search_release(client, token, artist, album)
            if not release:
                _CACHE[cache_key] = (now + CACHE_TTL, None)
                return None
            rid = int(release["id"])
            stats = _marketplace_stats(client, token, rid)
            lowest = stats.get("lowest_price") or {}
            value = lowest.get("value")
            currency = lowest.get("currency")
            rub = to_rub(float(value), currency) if value is not None else None
            title_s = str(release.get("title") or f"{artist} — {album}").strip()
            url = f"https://www.discogs.com/release/{rid}"
            if release.get("uri"):
                uri = release["uri"]
                url = uri if str(uri).startswith("http") else f"https://www.discogs.com{uri}"
            quote = DiscogsQuote(
                release_id=rid,
                title=title_s,
                lowest_rub=rub,
                lowest_raw=float(value) if value is not None else None,
                currency=currency,
                url=url,
                num_for_sale=stats.get("num_for_sale"),
            )
    except Exception as e:
        log.warning("Discogs lookup failed for %r: %s", title[:60], e)
        quote = None

    _CACHE[cache_key] = (now + CACHE_TTL, quote)
    return quote


def compare_tag(avito_price: int | None, quote: DiscogsQuote | None) -> str:
    """Human tag: ниже / около / выше Discogs."""
    if not quote or quote.lowest_rub is None or avito_price is None:
        return ""
    d = quote.lowest_rub
    if d <= 0:
        return ""
    ratio = avito_price / d
    if ratio <= 0.75:
        return "🟢 ниже Discogs"
    if ratio <= 1.15:
        return "🟡 около Discogs"
    if ratio <= 1.5:
        return "🟠 выше Discogs"
    return "🔴 дорого vs Discogs"


def _artist_name(artists: list[dict] | None) -> str:
    if not artists:
        return ""
    bits: list[str] = []
    for i, a in enumerate(artists):
        name = (a.get("anv") or a.get("name") or "").strip()
        if not name:
            continue
        # Discogs often suffixes " (2)" for disambiguation
        name = re.sub(r"\s*\(\d+\)$", "", name).strip()
        bits.append(name)
        join = (a.get("join") or "").strip()
        if join and i < len(artists) - 1:
            bits.append(join)
    return " ".join(bits).replace("  ", " ").strip()


@dataclass
class WantItem:
    discogs_id: int
    artist: str
    album: str
    year: int | None = None


def fetch_wantlist(token: str, *, username: str | None = None) -> list[WantItem]:
    """Pull full Discogs wantlist for the authenticated user (or username)."""
    items: list[WantItem] = []
    with httpx.Client(timeout=30.0) as client:
        if not username:
            me = client.get(f"{API}/oauth/identity", headers=_headers(token))
            me.raise_for_status()
            username = (me.json() or {}).get("username")
        if not username:
            raise RuntimeError("cannot resolve Discogs username")

        page = 1
        pages = 1
        while page <= pages:
            r = client.get(
                f"{API}/users/{username}/wants",
                headers=_headers(token),
                params={"page": page, "per_page": 100},
            )
            if r.status_code == 429:
                time.sleep(5)
                continue
            r.raise_for_status()
            data = r.json() or {}
            pag = data.get("pagination") or {}
            pages = int(pag.get("pages") or 1)
            for w in data.get("wants") or []:
                bi = w.get("basic_information") or {}
                rid = int(bi.get("id") or w.get("id") or 0)
                if not rid:
                    continue
                artist = _artist_name(bi.get("artists"))
                album = str(bi.get("title") or "").strip()
                if not artist or not album:
                    continue
                year = bi.get("year")
                items.append(
                    WantItem(
                        discogs_id=rid,
                        artist=artist,
                        album=album,
                        year=int(year) if year else None,
                    )
                )
            page += 1
            time.sleep(0.3)  # be nice to Discogs
    log.info("Discogs wantlist %s: %s items", username, len(items))
    return items


def remove_from_wantlist(token: str, release_id: int, *, username: str | None = None) -> bool:
    """Delete a release from the user's Discogs wantlist. Returns True if removed/absent."""
    with httpx.Client(timeout=20.0) as client:
        if not username:
            me = client.get(f"{API}/oauth/identity", headers=_headers(token))
            me.raise_for_status()
            username = (me.json() or {}).get("username")
        if not username:
            raise RuntimeError("cannot resolve Discogs username")
        r = client.delete(
            f"{API}/users/{username}/wants/{int(release_id)}",
            headers=_headers(token),
        )
        # 204 no content = deleted; 404 already gone
        if r.status_code in {204, 404}:
            log.info("Discogs want removed %s/%s (%s)", username, release_id, r.status_code)
            return True
        if r.status_code == 429:
            log.warning("Discogs rate limit on unwant %s", release_id)
            return False
        r.raise_for_status()
        return True


_LISTING_RE = re.compile(
    r"https?://(?:www\.)?discogs\.com/(?:[a-z]{2}/)?sell/item/(\d+)",
    re.I,
)


def parse_listing_id(text: str) -> str | None:
    m = _LISTING_RE.search(text or "")
    if m:
        return m.group(1)
    m = re.search(r"(?:^|\s)(\d{6,})\s*$", (text or "").strip())
    return m.group(1) if m else None


def listing_url(listing_id: str) -> str:
    return f"https://www.discogs.com/sell/item/{listing_id}"


@dataclass
class ListingStatus:
    listing_id: str
    ok: bool
    status: str  # active | sold | error
    title: str | None = None
    price_label: str | None = None
    seller: str | None = None
    raw_status: str | None = None
    message: str | None = None


def check_marketplace_listing(token: str, listing_id: str) -> ListingStatus:
    """Check if a Discogs marketplace listing is still for sale."""
    lid = str(listing_id)
    try:
        with httpx.Client(timeout=25.0) as client:
            r = client.get(
                f"{API}/marketplace/listings/{lid}",
                headers=_headers(token),
            )
        if r.status_code == 404:
            return ListingStatus(
                listing_id=lid,
                ok=True,
                status="sold",
                message="not found / deleted",
            )
        if r.status_code == 429:
            return ListingStatus(
                listing_id=lid,
                ok=False,
                status="error",
                message="rate limited",
            )
        if r.status_code >= 400:
            return ListingStatus(
                listing_id=lid,
                ok=False,
                status="error",
                message=f"HTTP {r.status_code}",
            )
        data = r.json() or {}
        raw = str(data.get("status") or "").strip()
        release = data.get("release") or {}
        title = (
            release.get("description")
            or release.get("title")
            or data.get("title")
            or None
        )
        price = data.get("price") or {}
        price_label = None
        if isinstance(price, dict) and price.get("value") is not None:
            price_label = f"{price.get('value')} {price.get('currency') or ''}".strip()
        seller = None
        s = data.get("seller") or {}
        if isinstance(s, dict):
            seller = s.get("username")
        low = raw.lower()
        if low in {"sold", "deleted", "draft", "expired", "cancelled", "canceled"}:
            st = "sold"
        elif low in {"for sale", "forsale", "active", ""}:
            st = "active"
        else:
            # unknown but resource exists — treat as active unless clearly gone
            st = "active" if raw else "active"
        return ListingStatus(
            listing_id=lid,
            ok=True,
            status=st,
            title=str(title) if title else None,
            price_label=price_label,
            seller=seller,
            raw_status=raw or None,
        )
    except Exception as e:
        return ListingStatus(
            listing_id=lid,
            ok=False,
            status="error",
            message=str(e)[:160],
        )


def sync_wantlist(store: Any, token: str) -> dict[str, int]:
    """Import Discogs wants into local watchlist. Returns counts.

    Respects store want_exclusions — never deletes anything on Discogs.
    """
    wants = fetch_wantlist(token)
    added = 0
    skipped = 0
    excluded = 0
    keep: set[int] = set()
    for w in wants:
        keep.add(w.discogs_id)
        if store.is_want_excluded(discogs_id=w.discogs_id, artist=w.artist, album=w.album):
            excluded += 1
            # ensure it stays out of active bot want list
            if store.has_discogs_id(w.discogs_id):
                # find and drop
                for row in store.list_watchlist():
                    if row.get("discogs_id") == w.discogs_id:
                        store.remove_watch(int(row["id"]))
                        break
            continue
        if store.has_discogs_id(w.discogs_id):
            skipped += 1
            continue
        # Only combined keyword — matching uses artist+album strictly in score.py
        kws = [f"{w.artist} {w.album}".lower()]
        store.add_watch(
            w.artist,
            w.album,
            None,
            kws,
            discogs_id=w.discogs_id,
            source="discogs",
        )
        added += 1
    removed = store.remove_discogs_missing(keep)
    return {
        "total": len(wants),
        "added": added,
        "skipped": skipped,
        "excluded": excluded,
        "removed": removed,
    }
