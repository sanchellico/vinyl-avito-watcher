"""Waitlist for unmet part requests → ping client when listing appears.

Flow:
1. Catalog search empty (корпус/АКБ/дисплей/плата/…) → remember(chat, part, model).
2. After /catalog XLSX import (new or reactivated lots) → match open requests.
3. Soft ask in Avito chat with link + Telegram ping to seller.
"""
from __future__ import annotations

import json
import logging
import re
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import async_session_maker
from app.models import Conversation, Message

_log = logging.getLogger(__name__)

WAITLIST_DIR = Path("/app/data/waitlist")
ACTIVE_PATH = WAITLIST_DIR / "active.json"
ARCHIVE_PATH = WAITLIST_DIR / "archive.jsonl"

TTL_DAYS = 45
MAX_ACTIVE = 400
MAX_MATCHES_PER_RUN = 25

WAITLIST_NOTE = (
    "\nЗапомнил ваш запрос — если появится в каталоге, напишу."
)

# Related part buckets for matching (title part ↔ request part)
_PART_ALIASES = {
    "дисплей": {"дисплей", "экран"},
    "экран": {"дисплей", "экран"},
    "аккумулятор": {"аккумулятор", "акб", "батаре"},
    "корпус": {"корпус", "крышк"},
    "крышк": {"корпус", "крышк"},
    "камер": {"камер"},
    "шлейф": {"шлейф", "системн", "разъем"},
    "материнская плата": {"материнск", "плата", "motherboard"},
}


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: Optional[datetime] = None) -> str:
    d = dt or _utc_now()
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _parse_iso(s: str) -> Optional[datetime]:
    if not s:
        return None
    try:
        t = s.strip().replace("Z", "+00:00")
        dt = datetime.fromisoformat(t)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return None


def _ensure_dir() -> None:
    WAITLIST_DIR.mkdir(parents=True, exist_ok=True)


def _load_active() -> List[Dict[str, Any]]:
    _ensure_dir()
    if not ACTIVE_PATH.is_file():
        return []
    try:
        data = json.loads(ACTIVE_PATH.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return data
    except Exception as e:
        _log.error("waitlist_load_failed", error=str(e))
    return []


def _save_active(rows: List[Dict[str, Any]]) -> None:
    _ensure_dir()
    tmp = ACTIVE_PATH.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    tmp.replace(ACTIVE_PATH)


def _archive(row: Dict[str, Any], reason: str) -> None:
    _ensure_dir()
    payload = dict(row)
    payload["archived_at"] = _iso()
    payload["archive_reason"] = reason
    with ARCHIVE_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(payload, ensure_ascii=False) + "\n")


def _norm_model(text: str) -> str:
    from app.services.faq_rules import _normalize_model_text, _extract_model_from_texts

    m = _extract_model_from_texts(text or "")
    if m:
        return re.sub(r"\s+", " ", m.lower()).strip()
    return re.sub(r"\s+", " ", _normalize_model_text(text or "").lower()).strip()


def _detect_part(text: str) -> Optional[str]:
    from app.services.faq_rules import _detect_part_type, _t

    t = _t(text or "")
    if re.search(r"материнск\w*\s+плат|плат\w*\s+материнск|\bmotherboard\b", t):
        return "материнская плата"
    if re.search(r"\bплат[аыуе]?\b", t) and "запчаст" not in t:
        # bare «плата» in catalog titles usually means motherboard
        if "материн" in t or re.search(r"плата\s+iphone|iphone.{0,20}плата", t):
            return "материнская плата"
    return _detect_part_type(text or "")


def parse_query(query: str) -> Tuple[Optional[str], Optional[str]]:
    """Extract (part, model) from a search query like «корпус iphone 13 pro»."""
    q = (query or "").strip()
    if not q:
        return None, None
    part = _detect_part(q)
    model = _norm_model(q) or None
    if model and not model.startswith("iphone"):
        # _extract may return full string; keep as-is if looks like model
        pass
    return part, model


def parts_match(request_part: str, title_part: Optional[str], title: str) -> bool:
    rp = (request_part or "").lower().strip()
    if not rp:
        return False
    title_l = (title or "").lower()
    aliases = _PART_ALIASES.get(rp, {rp})
    # title_part from detector
    if title_part:
        tp = title_part.lower()
        if tp == rp:
            return True
        if tp in aliases or any(a in tp for a in aliases):
            return True
        # корпус request vs крышк title
        for a in aliases:
            if a in tp:
                return True
    for a in aliases:
        if a in title_l:
            return True
    return False


def models_match(req_model: str, title_model: Optional[str]) -> bool:
    a = (req_model or "").lower().strip()
    b = (title_model or "").lower().strip()
    if not a or not b:
        return False
    a = re.sub(r"\s+", " ", a)
    b = re.sub(r"\s+", " ", b)
    return a == b


def purge_expired(rows: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
    rows = list(rows if rows is not None else _load_active())
    now = _utc_now()
    keep: List[Dict[str, Any]] = []
    changed = False
    for r in rows:
        if r.get("status") != "open":
            continue
        exp = _parse_iso(r.get("expires_at") or "")
        if exp and exp < now:
            _archive(r, "expired")
            changed = True
            continue
        keep.append(r)
    if changed or rows is not None:
        _save_active(keep)
    return keep


def remember_request(
    *,
    avito_chat_id: str,
    query: str = "",
    part: str = "",
    model: str = "",
    client_name: str = "",
    source: str = "catalog_miss",
    extra: Optional[Dict[str, Any]] = None,
) -> Optional[Dict[str, Any]]:
    """Store unmet demand. Dedupes open entries by chat+part+model."""
    chat = (avito_chat_id or "").strip()
    if not chat:
        return None

    p = (part or "").strip()
    m = (model or "").strip()
    if not p or not m:
        qp, qm = parse_query(query)
        p = p or (qp or "")
        m = m or (qm or "")
    m = _norm_model(m) if m else ""
    if not p or not m:
        _log.info(
            "waitlist_skip_incomplete",
            chat_id=chat,
            query=query,
            part=p,
            model=m,
        )
        return None

    rows = purge_expired()
    # refresh existing
    for r in rows:
        if (
            r.get("status") == "open"
            and r.get("avito_chat_id") == chat
            and (r.get("part") or "").lower() == p.lower()
            and _norm_model(r.get("model") or "") == m
        ):
            r["query"] = query or r.get("query") or f"{p} {m}"
            r["updated_at"] = _iso()
            r["source"] = source
            if client_name:
                r["client_name"] = client_name
            if extra:
                r["extra"] = {**(r.get("extra") or {}), **extra}
            _save_active(rows)
            _log.info("waitlist_refreshed", id=r.get("id"), chat_id=chat, part=p, model=m)
            return r

    row = {
        "id": str(uuid.uuid4())[:12],
        "avito_chat_id": chat,
        "part": p,
        "model": m,
        "query": query or f"{p} {m}",
        "client_name": client_name or "",
        "source": source,
        "status": "open",
        "created_at": _iso(),
        "updated_at": _iso(),
        "expires_at": _iso(_utc_now() + timedelta(days=TTL_DAYS)),
        "notified_item_ids": [],
        "extra": extra or {},
    }
    rows.insert(0, row)
    if len(rows) > MAX_ACTIVE:
        for old in rows[MAX_ACTIVE:]:
            _archive(old, "capacity")
        rows = rows[:MAX_ACTIVE]
    _save_active(rows)
    _log.info("waitlist_remembered", id=row["id"], chat_id=chat, part=p, model=m)
    return row


def list_open(*, limit: int = 30) -> List[Dict[str, Any]]:
    rows = purge_expired()
    return [r for r in rows if r.get("status") == "open"][:limit]


def item_fingerprint(item: Dict[str, Any]) -> Dict[str, Any]:
    title = (item.get("title") or "").strip()
    part = _detect_part(title)
    model = _norm_model(title) or None
    return {
        "avito_item_id": item.get("avito_item_id"),
        "title": title,
        "url": item.get("url") or "",
        "price_rub": item.get("price_rub"),
        "part": part,
        "model": model,
        "is_active": item.get("is_active", 1),
    }


def find_matches_for_item(
    item: Dict[str, Any],
    rows: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """Open waitlist rows that match this catalog item."""
    fp = item_fingerprint(item)
    if not fp.get("model") or not fp.get("part"):
        return []
    if int(fp.get("is_active") or 0) != 1:
        return []
    rows = rows if rows is not None else purge_expired()
    item_id = str(fp.get("avito_item_id") or "")
    hits: List[Dict[str, Any]] = []
    for r in rows:
        if r.get("status") != "open":
            continue
        if item_id and item_id in [str(x) for x in (r.get("notified_item_ids") or [])]:
            continue
        if not parts_match(r.get("part") or "", fp.get("part"), fp.get("title") or ""):
            continue
        if not models_match(r.get("model") or "", fp.get("model")):
            continue
        hits.append(r)
    return hits


def build_client_message(req: Dict[str, Any], item: Dict[str, Any]) -> str:
    part = req.get("part") or "запчасть"
    model = req.get("model") or ""
    # pretty model
    pretty = model
    if pretty.lower().startswith("iphone"):
        pretty = "iPhone" + pretty[6:]
    title = (item.get("title") or "").strip()
    url = (item.get("url") or "").strip()
    price = item.get("price_rub")
    price_s = f"{int(price)} ₽" if price is not None else ""
    lines = [
        f"Здравствуйте! Ранее вы интересовались: {part} {pretty}.",
        "Появилось объявление — актуально ещё?",
    ]
    if title:
        bit = title
        if price_s:
            bit = f"{title} — {price_s}"
        lines.append(bit)
    if url:
        lines.append(url)
    return "\n".join(lines)


async def _conversation_muted(avito_chat_id: str) -> Tuple[bool, Optional[Conversation]]:
    async with async_session_maker() as session:
        result = await session.execute(
            select(Conversation)
            .options(selectinload(Conversation.user))
            .where(Conversation.avito_chat_id == avito_chat_id)
        )
        conv = result.scalar_one_or_none()
        if not conv:
            return True, None
        ctx = dict(conv.context_json or {})
        if ctx.get("bot_muted"):
            return True, conv
        return False, conv


async def _save_bot_out(conversation_id, text: str) -> None:
    async with async_session_maker() as session:
        async with session.begin():
            session.add(
                Message(
                    conversation_id=conversation_id,
                    sender_type="BOT",
                    sender_id=None,
                    direction="OUT",
                    content=text,
                    message_type="text",
                )
            )
            conv = await session.get(Conversation, conversation_id)
            if conv:
                conv.last_message_at = datetime.utcnow()


async def notify_match(
    req: Dict[str, Any],
    item: Dict[str, Any],
    *,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Send soft ask to client + Telegram admin note."""
    from app.services.avito_service import AvitoService
    from app.services.telegram_service import TelegramService

    chat_id = req.get("avito_chat_id") or ""
    muted, conv = await _conversation_muted(chat_id)
    text = build_client_message(req, item)
    result: Dict[str, Any] = {
        "ok": False,
        "id": req.get("id"),
        "chat_id": chat_id,
        "item_id": item.get("avito_item_id"),
        "muted": muted,
        "dry_run": dry_run,
    }
    if dry_run:
        result["ok"] = True
        result["text"] = text
        return result

    tg = TelegramService()
    client = ""
    if conv and conv.user:
        client = conv.user.first_name or ""
    admin_msg = (
        f"🔔 <b>Лист ожидания — появилось то, что искали</b>\n\n"
        f"👤 {client or req.get('client_name') or 'Клиент'}\n"
        f"🔎 {req.get('part')} {req.get('model')}\n"
        f"📦 {item.get('title') or '—'}\n"
        f"🔗 {item.get('url') or '—'}\n\n"
        f"<code>reply:{chat_id}</code>"
    )

    if muted or not conv:
        await tg.send_to_all_admins(
            admin_msg
            + "\n\n⚠️ Чат в mute или не найден — клиенту не писал, только вам."
        )
        result["ok"] = True
        result["sent_client"] = False
        result["reason"] = "muted_or_missing"
    else:
        avito = AvitoService()
        try:
            await avito.send_message(chat_id, text)
            await _save_bot_out(conv.id, text)
            result["sent_client"] = True
            result["ok"] = True
        except Exception as e:
            _log.exception("waitlist_send_failed", chat_id=chat_id, error=str(e))
            result["ok"] = False
            result["error"] = str(e)
            await tg.send_to_all_admins(
                admin_msg + f"\n\n❌ Не смог написать клиенту: {e}"
            )
            return result
        finally:
            await avito.close()
        await tg.send_to_all_admins(admin_msg + "\n\n✅ Клиенту отправил уточнение со ссылкой.")

    # mark notified
    rows = _load_active()
    for r in rows:
        if r.get("id") != req.get("id"):
            continue
        ids = list(r.get("notified_item_ids") or [])
        iid = item.get("avito_item_id")
        if iid is not None and str(iid) not in [str(x) for x in ids]:
            ids.append(iid)
        r["notified_item_ids"] = ids
        r["status"] = "notified"
        r["notified_at"] = _iso()
        r["matched_item_id"] = iid
        r["matched_url"] = item.get("url") or ""
        r["matched_title"] = item.get("title") or ""
        _archive(r, "notified")
        break
    rows = [r for r in rows if r.get("id") != req.get("id")]
    _save_active(rows)
    return result


async def process_new_items(
    items: List[Dict[str, Any]],
    *,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Match newly inserted/reactivated catalog items against waitlist."""
    rows = purge_expired()
    if not rows:
        return {"matched": 0, "sent": 0, "skipped": 0, "details": []}

    sent = 0
    matched = 0
    skipped = 0
    details: List[Dict[str, Any]] = []
    # one notification per waitlist request per run
    used_req_ids: set = set()

    for raw in items:
        if matched >= MAX_MATCHES_PER_RUN:
            break
        if int(raw.get("is_active") or 0) != 1:
            continue
        hits = find_matches_for_item(raw, rows)
        for req in hits:
            rid = req.get("id")
            if rid in used_req_ids:
                continue
            used_req_ids.add(rid)
            matched += 1
            info = await notify_match(req, raw, dry_run=dry_run)
            details.append(info)
            if info.get("ok") and info.get("sent_client", True):
                sent += 1
            else:
                skipped += 1
            if matched >= MAX_MATCHES_PER_RUN:
                break
        # refresh rows after mutations
        rows = _load_active()

    stats = {
        "matched": matched,
        "sent": sent,
        "skipped": skipped,
        "open_left": len([r for r in _load_active() if r.get("status") == "open"]),
        "details": details,
    }
    _log.info("waitlist_process_done", **{k: v for k, v in stats.items() if k != "details"})
    return stats
