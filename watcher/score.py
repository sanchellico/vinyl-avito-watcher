from __future__ import annotations

import re
from dataclasses import dataclass

from watcher.avito import Listing

STOPWORDS = {
    "the",
    "a",
    "an",
    "of",
    "and",
    "or",
    "to",
    "in",
    "on",
    "at",
    "for",
    "with",
    "from",
    "vol",
    "volume",
    "vol.",
    "lp",
    "ep",
    "cd",
    "vinyl",
    "record",
    "album",
    "live",
    "remix",
    "remastered",
    "remaster",
    "edition",
    "deluxe",
    "limited",
    "original",
    "ost",
    "soundtrack",
    "виниловая",
    "виниловый",
    "винил",
    "пластинка",
    "пластинки",
    "грампластинка",
    "новый",
    "новая",
    "новое",
    "sealed",
}


def _norm(text: str) -> str:
    t = text.lower().replace("ё", "е")
    t = t.replace("&", " and ")
    t = re.sub(r"[^\w\s\-./+]", " ", t, flags=re.UNICODE)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def _tokens(text: str, *, keep_short: bool = False) -> list[str]:
    out: list[str] = []
    for t in _norm(text).split():
        t = t.strip(".-/")
        if not t or t in STOPWORDS:
            continue
        if not keep_short and len(t) < 2:
            continue
        out.append(t)
    return out


def _word_in_hay(hay: str, word: str) -> bool:
    """Whole-token match (avoids 'one' inside other words / noise)."""
    w = _norm(word)
    if not w:
        return False
    if len(w) <= 3:
        return bool(re.search(rf"(?<!\w){re.escape(w)}(?!\w)", hay))
    # longer: allow token equality after norm split
    return w in hay.split() or bool(re.search(rf"(?<!\w){re.escape(w)}(?!\w)", hay))


def _all_tokens_in_hay(hay: str, tokens: list[str]) -> bool:
    return all(_word_in_hay(hay, t) for t in tokens)


def _strip_artist(hay: str, artist: str) -> str:
    """Remove one occurrence of the artist from title before album matching."""
    raw = _norm(artist)
    if raw and raw in hay:
        return _norm(hay.replace(raw, " ", 1))
    out = hay
    for t in _tokens(artist, keep_short=True):
        out = re.sub(rf"(?<!\w){re.escape(t)}(?!\w)", " ", out, count=1)
    return _norm(out)


def _album_match(hay: str, album: str) -> bool:
    """Require enough of the album title — short names need exact token."""
    raw = _norm(album)
    if not raw:
        return False
    # Full album phrase as contiguous substring (strong)
    if len(raw) >= 6 and raw in hay:
        return True

    toks = _tokens(album, keep_short=True)
    significant = [t for t in toks if len(t) >= 4]
    short = [t for t in toks if len(t) < 4]

    if significant:
        if len(significant) == 1:
            return _word_in_hay(hay, significant[0])
        if len(significant) >= 3:
            need = list(dict.fromkeys([significant[0], significant[-1]] + significant[1:-1][:1]))
        else:
            need = significant
        return _all_tokens_in_hay(hay, need)

    # album like "One", "Why", "4" — exact token only
    if short:
        return all(_word_in_hay(hay, t) for t in short)
    return False


def _artist_match(hay: str, artist: str) -> bool:
    raw = _norm(artist)
    if not raw:
        return False
    if len(raw) >= 4 and raw in hay:
        return True
    toks = _tokens(artist, keep_short=True)
    if not toks:
        return _word_in_hay(hay, raw)
    if len(toks) == 1:
        return _word_in_hay(hay, toks[0])
    return _all_tokens_in_hay(hay, toks)


def watch_match_score(title: str, w: dict) -> int:
    """
    0 = no match.
    Higher = better. Artist+album required when album is set.
    Album is matched on title with artist tokens stripped once (avoids
    self-titled false hits like Metallica matching album "Metallica").
    """
    hay = _norm(title)
    artist = (w.get("artist") or "").strip()
    album = (w.get("album") or "").strip()
    if not artist:
        return 0
    if not _artist_match(hay, artist):
        return 0
    if album:
        hay_album = _strip_artist(hay, artist)
        if not _album_match(hay_album, album):
            return 0
        return 100 + min(40, len(_tokens(album)))
    # artist-only want
    if len(_norm(artist)) < 4:
        return 0
    return 50


@dataclass
class Decision:
    keep: bool
    reason: str
    watch_hit: dict | None = None
    priority: int = 0  # higher = post first / mark stronger


def evaluate(
    listing: Listing,
    *,
    min_price: int,
    max_price: int,
    exclude_keywords: list[str],
    require_photo: bool,
    watchlist: list[dict],
) -> Decision:
    title_n = _norm(listing.title)

    for bad in exclude_keywords:
        b = _norm(bad)
        if b and b in title_n:
            return Decision(False, f"exclude:{bad}")

    # Soft vinyl signal for Avito stream (Meshok cat 2211 is already LP)
    if not str(listing.item_id).startswith("meshok:"):
        vinyl_hints = (
            "винил",
            "пластинка",
            "пластинки",
            "lp",
            "vinyl",
            "gramophone",
            "грампластин",
        )
        if not any(h in title_n for h in vinyl_hints):
            if not any(w in title_n for w in ("альбом", "album", "record")):
                return Decision(False, "not_vinylish")

    if require_photo and not listing.image:
        return Decision(False, "no_photo")

    price = listing.price

    # Want list: pick best strict match (artist + album), never keyword-only
    best: tuple[int, dict] | None = None
    for w in watchlist:
        score = watch_match_score(listing.title, w)
        if score <= 0:
            continue
        wmax = w.get("max_price")
        if price is not None and wmax is not None and price > int(wmax):
            continue
        if best is None or score > best[0]:
            best = (score, w)
    if best:
        return Decision(True, "watchlist", best[1], priority=100 + best[0])

    if price is None:
        return Decision(False, "no_price")
    if price < min_price or price > max_price:
        return Decision(False, "price_out_of_range")

    return Decision(True, "general", None, priority=10)


def _condition_label(listing: Listing) -> str:
    if listing.is_new is True:
        return "🆕 Новая"
    if listing.is_new is False:
        return "♻️ Б/у"
    return "💿 Состояние ?"


def format_post(
    listing: Listing,
    decision: Decision,
    *,
    discogs_line: str | None = None,
) -> str:
    price = f"{listing.price:,} ₽".replace(",", " ") if listing.price is not None else "цена не указана"
    loc = listing.location or "Россия"
    cond = _condition_label(listing)
    if decision.watch_hit:
        artist = _esc(decision.watch_hit.get("artist", ""))
        album = _esc(decision.watch_hit.get("album", "") or "")
        target = f"<b>{artist}</b> — {album}" if album else f"<b>{artist}</b> (все издания)"
        head = f"🎯 <b>WANT LIST</b> · {cond}\n{target}"
    else:
        head = f"{cond} <b>пластинка</b>"

    seller = ""
    if listing.seller_name or listing.seller_id:
        name = _esc(listing.seller_name or "продавец")
        sid = _esc(listing.seller_id or "")
        seller = f"\n👤 {name}" + (f" · <code>{sid}</code>" if sid else "")

    discogs = f"\n📊 {discogs_line}" if discogs_line else ""
    source = (
        "Meshok"
        if str(listing.item_id).startswith("meshok:") or "meshok.net" in (listing.url or "")
        else "Avito"
    )

    return (
        f"{head}\n"
        f"{_esc(listing.title)}\n"
        f"💰 <b>{price}</b> · 📍 {_esc(loc)}"
        f"{seller}"
        f"{discogs}\n"
        f'<a href="{_esc(listing.url)}">Открыть на {source}</a>'
    )


def _esc(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
