#!/usr/bin/env python3
"""Dialogue rating 1–5: /rate N, reply N, keep /good=/5 /bad=/1."""
from pathlib import Path

MEM = Path("/root/avito-bot/app/services/dialogue_memory_service.py")
WEBHOOK = Path("/root/avito-bot/app/api/webhook.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: count={text.count(old)}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"OK {label}")


must_replace(
    MEM,
    '''def _ensure_dirs() -> None:
    EXPORT_ROOT.mkdir(parents=True, exist_ok=True)
    (EXPORT_ROOT / "all").mkdir(parents=True, exist_ok=True)
    (EXPORT_ROOT / "good").mkdir(parents=True, exist_ok=True)
    (EXPORT_ROOT / "bad").mkdir(parents=True, exist_ok=True)
''',
    '''def _ensure_dirs() -> None:
    EXPORT_ROOT.mkdir(parents=True, exist_ok=True)
    (EXPORT_ROOT / "all").mkdir(parents=True, exist_ok=True)
    (EXPORT_ROOT / "good").mkdir(parents=True, exist_ok=True)
    (EXPORT_ROOT / "bad").mkdir(parents=True, exist_ok=True)
    for n in range(1, 6):
        (EXPORT_ROOT / f"score_{n}").mkdir(parents=True, exist_ok=True)


def score_to_bucket(score: int) -> str:
    """Map 1–5 to legacy good/bad (+ keep numeric)."""
    if score >= 4:
        return "good"
    if score <= 2:
        return "bad"
    return "ok"


def stars(score: int) -> str:
    s = max(1, min(5, int(score)))
    return "⭐" * s + "☆" * (5 - s)
''',
    "mem dirs + score helpers",
)

must_replace(
    MEM,
    '''    quality: Optional[str] = None,
    quality_note: str = "",
) -> str:
    lines = [
        f"chat_id: {avito_chat_id}",
        f"client: {client_name or '—'}",
        f"item: {item_title or '—'}",
        f"quality: {quality or 'unrated'}",
    ]
    if quality_note:
        lines.append(f"note: {quality_note}")
''',
    '''    quality: Optional[str] = None,
    quality_note: str = "",
    quality_score: Optional[int] = None,
) -> str:
    lines = [
        f"chat_id: {avito_chat_id}",
        f"client: {client_name or '—'}",
        f"item: {item_title or '—'}",
        f"quality: {quality or 'unrated'}",
    ]
    if quality_score is not None:
        lines.append(f"score: {int(quality_score)}/5")
    if quality_note:
        lines.append(f"note: {quality_note}")
''',
    "mem transcript score field",
)

must_replace(
    MEM,
        '''        "quality": ctx.get("quality"),
        "quality_note": ctx.get("quality_note") or "",
    }


async def rate_conversation(
    session: AsyncSession,
    avito_chat_id: str,
    quality: str,
    *,
    note: str = "",
    tagged_by: Optional[int] = None,
) -> Dict[str, Any]:
    """Mark dialogue good/bad and write a text snapshot under data/dialogues/."""
    if quality not in ("good", "bad"):
        raise ValueError("quality must be good or bad")

    bundle = await load_conversation_bundle(session, avito_chat_id)
    if not bundle:
        return {"ok": False, "error": "chat_not_found"}

    conv: Conversation = bundle["conversation"]
    ctx = dict(conv.context_json or {})
    ctx["quality"] = quality
    ctx["quality_note"] = (note or "").strip()[:500]
    ctx["quality_at"] = datetime.utcnow().isoformat() + "Z"
    if tagged_by is not None:
        ctx["quality_by"] = tagged_by
    conv.context_json = ctx
    await session.flush()

    path = await export_conversation_file(
        avito_chat_id=avito_chat_id,
        messages=bundle["messages"],
        client_name=bundle["client_name"],
        item_title=bundle["item_title"],
        quality=quality,
        quality_note=ctx["quality_note"],
        also_copy_to_rated=True,
    )
    _append_rated_index(
        {
            "avito_chat_id": avito_chat_id,
            "quality": quality,
            "note": ctx["quality_note"],
            "item": bundle["item_title"],
            "client": bundle["client_name"],
            "path": str(path),
            "at": ctx["quality_at"],
            "messages": len(bundle["messages"]),
        }
    )
    return {
        "ok": True,
        "quality": quality,
        "path": str(path),
        "messages": len(bundle["messages"]),
        "item": bundle["item_title"],
    }
''',
        '''        "quality": ctx.get("quality"),
        "quality_note": ctx.get("quality_note") or "",
        "quality_score": ctx.get("quality_score"),
    }


def parse_rating_command(text: str) -> Optional[Dict[str, Any]]:
    """Parse /rate 4, /4, rate 5, or bare 1–5 → {score, note, chat_from_args?}."""
    t = (text or "").strip()
    if not t:
        return None
    # /rate 4 [chat_id] [note]  |  /rate 4 note...
    m = re.match(
        r"^(?:/rate|rate)\s+([1-5])(?:\s+(\S+))?(?:\s+(.+))?$",
        t,
        re.I | re.S,
    )
    if m:
        score = int(m.group(1))
        mid = (m.group(2) or "").strip()
        rest = (m.group(3) or "").strip()
        chat_from_args = ""
        note = ""
        if mid and (mid.startswith("u2i-") or ":" in mid or len(mid) > 20):
            chat_from_args = mid
            note = rest
        else:
            note = f"{mid} {rest}".strip()
        return {"score": score, "note": note, "chat_from_args": chat_from_args}
    # /4 [note] or /5
    m = re.match(r"^/([1-5])(?:\s+(.+))?$", t, re.S)
    if m:
        return {
            "score": int(m.group(1)),
            "note": (m.group(2) or "").strip(),
            "chat_from_args": "",
        }
    # bare 1–5 (only when used as reply — caller checks)
    m = re.match(r"^([1-5])(?:\s+(.+))?$", t, re.S)
    if m:
        return {
            "score": int(m.group(1)),
            "note": (m.group(2) or "").strip(),
            "chat_from_args": "",
            "bare": True,
        }
    return None


async def rate_conversation(
    session: AsyncSession,
    avito_chat_id: str,
    quality: str = "",
    *,
    score: Optional[int] = None,
    note: str = "",
    tagged_by: Optional[int] = None,
) -> Dict[str, Any]:
    """Mark dialogue with score 1–5 (or legacy good/bad) and snapshot to disk."""
    if score is not None:
        score = int(score)
        if score < 1 or score > 5:
            raise ValueError("score must be 1..5")
        quality = score_to_bucket(score)
    elif quality in ("good", "bad"):
        score = 5 if quality == "good" else 1
    else:
        raise ValueError("need score 1..5 or quality good/bad")

    bundle = await load_conversation_bundle(session, avito_chat_id)
    if not bundle:
        return {"ok": False, "error": "chat_not_found"}

    conv: Conversation = bundle["conversation"]
    ctx = dict(conv.context_json or {})
    ctx["quality"] = quality
    ctx["quality_score"] = score
    ctx["quality_note"] = (note or "").strip()[:500]
    ctx["quality_at"] = datetime.utcnow().isoformat() + "Z"
    if tagged_by is not None:
        ctx["quality_by"] = tagged_by
    conv.context_json = ctx
    await session.flush()

    path = await export_conversation_file(
        avito_chat_id=avito_chat_id,
        messages=bundle["messages"],
        client_name=bundle["client_name"],
        item_title=bundle["item_title"],
        quality=quality,
        quality_note=ctx["quality_note"],
        quality_score=score,
        also_copy_to_rated=True,
    )
    _append_rated_index(
        {
            "avito_chat_id": avito_chat_id,
            "quality": quality,
            "score": score,
            "note": ctx["quality_note"],
            "item": bundle["item_title"],
            "client": bundle["client_name"],
            "path": str(path),
            "at": ctx["quality_at"],
            "messages": len(bundle["messages"]),
        }
    )
    return {
        "ok": True,
        "quality": quality,
        "score": score,
        "stars": stars(score),
        "path": str(path),
        "messages": len(bundle["messages"]),
        "item": bundle["item_title"],
    }
''',
    "mem rate_conversation score",
)

must_replace(
    MEM,
    '''async def export_conversation_file(
    *,
    avito_chat_id: str,
    messages: List[Message],
    client_name: str = "",
    item_title: str = "",
    quality: Optional[str] = None,
    quality_note: str = "",
    also_copy_to_rated: bool = False,
) -> Path:
    _ensure_dirs()
    text = format_transcript(
        messages,
        client_name=client_name,
        item_title=item_title,
        avito_chat_id=avito_chat_id,
        quality=quality,
        quality_note=quality_note,
    )
    stamp = datetime.utcnow().strftime("%Y%m%d")
    name = f"{stamp}_{_safe_name(avito_chat_id)}.txt"
    path = EXPORT_ROOT / "all" / name
    path.write_text(text, encoding="utf-8")
    if also_copy_to_rated and quality in ("good", "bad"):
        rated = EXPORT_ROOT / quality / name
        rated.write_text(text, encoding="utf-8")
    return path
''',
    '''async def export_conversation_file(
    *,
    avito_chat_id: str,
    messages: List[Message],
    client_name: str = "",
    item_title: str = "",
    quality: Optional[str] = None,
    quality_note: str = "",
    quality_score: Optional[int] = None,
    also_copy_to_rated: bool = False,
) -> Path:
    _ensure_dirs()
    text = format_transcript(
        messages,
        client_name=client_name,
        item_title=item_title,
        avito_chat_id=avito_chat_id,
        quality=quality,
        quality_note=quality_note,
        quality_score=quality_score,
    )
    stamp = datetime.utcnow().strftime("%Y%m%d")
    name = f"{stamp}_{_safe_name(avito_chat_id)}.txt"
    path = EXPORT_ROOT / "all" / name
    path.write_text(text, encoding="utf-8")
    if also_copy_to_rated:
        if quality in ("good", "bad"):
            rated = EXPORT_ROOT / quality / name
            rated.write_text(text, encoding="utf-8")
        if quality_score is not None and 1 <= int(quality_score) <= 5:
            scored = EXPORT_ROOT / f"score_{int(quality_score)}" / name
            scored.write_text(text, encoding="utf-8")
    return path
''',
    "mem export score folders",
)

must_replace(
    MEM,
    '''async def list_rated(session: AsyncSession, *, limit: int = 15) -> List[Dict[str, Any]]:
    result = await session.execute(
        select(Conversation)
        .options(selectinload(Conversation.item), selectinload(Conversation.user))
        .order_by(Conversation.updated_at.desc())
        .limit(200)
    )
    rows = []
    for conv in result.scalars().all():
        ctx = dict(conv.context_json or {})
        q = ctx.get("quality")
        if q not in ("good", "bad"):
            continue
        rows.append(
            {
                "avito_chat_id": conv.avito_chat_id,
                "quality": q,
                "note": ctx.get("quality_note") or "",
                "item": (conv.item.title if conv.item else "") or "—",
                "client": (conv.user.first_name if conv.user else "") or "—",
                "at": ctx.get("quality_at") or "",
            }
        )
        if len(rows) >= limit:
            break
    return rows
''',
    '''async def list_rated(session: AsyncSession, *, limit: int = 15) -> List[Dict[str, Any]]:
    result = await session.execute(
        select(Conversation)
        .options(selectinload(Conversation.item), selectinload(Conversation.user))
        .order_by(Conversation.updated_at.desc())
        .limit(200)
    )
    rows = []
    for conv in result.scalars().all():
        ctx = dict(conv.context_json or {})
        score = ctx.get("quality_score")
        q = ctx.get("quality")
        if score is None and q not in ("good", "bad", "ok"):
            continue
        if score is None:
            score = 5 if q == "good" else (1 if q == "bad" else 3)
        rows.append(
            {
                "avito_chat_id": conv.avito_chat_id,
                "quality": q,
                "score": int(score),
                "stars": stars(int(score)),
                "note": ctx.get("quality_note") or "",
                "item": (conv.item.title if conv.item else "") or "—",
                "client": (conv.user.first_name if conv.user else "") or "—",
                "at": ctx.get("quality_at") or "",
            }
        )
        if len(rows) >= limit:
            break
    return rows
''',
    "mem list_rated stars",
)

# few-shot: treat score>=4 as good
must_replace(
    MEM,
    '''        if ctx.get("quality") != "good":
''',
    '''        score = ctx.get("quality_score")
        is_good = ctx.get("quality") == "good" or (
            isinstance(score, int) and score >= 4
        )
        if not is_good:
''',
    "mem fewshot score>=4",
)

# --- webhook handlers ---
must_replace(
    WEBHOOK,
                '''                "/good — отметить удачный диалог (reply на уведомление или /good chat_id)\\n"
                "/bad — отметить неудачный диалог\\n"
                "/dialogues — последние размеченные диалоги\\n"
''',
                '''                "/rate 1..5 — оценка диалога (reply на уведомление или /rate 4 chat_id)\\n"
                "Ещё проще: reply на уведомление цифрой <code>1</code>–<code>5</code> или <code>/4</code>\\n"
                "/good / /bad — то же, что /rate 5 и /rate 1\\n"
                "/dialogues — последние оценённые диалоги\\n"
''',
    "help rate",
)

must_replace(
    WEBHOOK,
    '''        elif text.startswith("/good") or text.startswith("/bad"):
            import re as _re
            from app.services.dialogue_memory_service import rate_conversation
            quality = "good" if text.startswith("/good") else "bad"
            target_chat = ""
            note = ""
            # 1) reply to notification with reply:CHAT_ID
            if reply_to:
                m = _re.search(r"reply:(\\S+)", reply_to.text or "")
                if m:
                    target_chat = m.group(1)
                    rest = text.split(maxsplit=1)
                    note = rest[1].strip() if len(rest) > 1 else ""
            # 2) /good CHAT_ID [note]
            if not target_chat:
                parts = text.split(maxsplit=2)
                if len(parts) >= 2:
                    target_chat = parts[1].strip()
                    note = parts[2].strip() if len(parts) >= 3 else ""
            if not target_chat:
                await _send(
                    "Укажите чат: ответьте на уведомление командой /good или /bad\\n"
                    "или: /good &lt;chat_id&gt; [комментарий]"
                )
            else:
                info = await rate_conversation(
                    session,
                    target_chat,
                    quality,
                    note=note,
                    tagged_by=user_id,
                )
                await session.commit()
                if not info.get("ok"):
                    await _send(f"❌ Чат не найден: <code>{target_chat}</code>")
                else:
                    mark = "✅ Удачный" if quality == "good" else "⚠️ Неудачный"
                    await _send(
                        f"{mark} диалог сохранён\\n"
                        f"📦 {info.get('item') or '—'}\\n"
                        f"💬 сообщений: {info.get('messages')}\\n"
                        f"📁 <code>{info.get('path')}</code>"
                        + (f"\\n📝 {note}" if note else "")
                    )

        elif text.startswith("/dialogues"):
            from app.services.dialogue_memory_service import list_rated
            rows = await list_rated(session, limit=12)
            if not rows:
                await _send("Пока нет размеченных диалогов. Отметьте /good или /bad.")
            else:
                lines = ["📚 <b>Размеченные диалоги:</b>\\n"]
                for r in rows:
                    mark = "✅" if r["quality"] == "good" else "⚠️"
                    item = (r.get("item") or "—")[:40]
                    note = (r.get("note") or "")[:60]
                    lines.append(
                        f"{mark} {item}\\n<code>reply:{r['avito_chat_id']}</code>"
                        + (f"\\n_{note}_" if note else "")
                    )
                await _send("\\n\\n".join(lines))
''',
    '''        elif (
            text.startswith("/good")
            or text.startswith("/bad")
            or text.startswith("/rate")
            or text.startswith("/1")
            or text.startswith("/2")
            or text.startswith("/3")
            or text.startswith("/4")
            or text.startswith("/5")
            or (
                reply_to
                and re.match(r"^[1-5](?:\\s|$)", text.strip())
            )
        ):
            import re as _re
            from app.services.dialogue_memory_service import (
                rate_conversation,
                parse_rating_command,
                stars as _stars,
            )

            parsed = parse_rating_command(text)
            # legacy /good /bad without digit
            if not parsed and (
                text.startswith("/good") or text.startswith("/bad")
            ):
                quality = "good" if text.startswith("/good") else "bad"
                score = 5 if quality == "good" else 1
                rest = text.split(maxsplit=1)
                note_legacy = rest[1].strip() if len(rest) > 1 else ""
                parsed = {
                    "score": score,
                    "note": note_legacy,
                    "chat_from_args": "",
                    "legacy_quality": quality,
                }
            if not parsed:
                await _send(
                    "Оценка: reply на уведомление цифрой <code>1</code>–<code>5</code>\\n"
                    "или <code>/rate 4</code> / <code>/4</code>\\n"
                    "или <code>/rate 4 chat_id комментарий</code>"
                )
            else:
                score = int(parsed["score"])
                note = parsed.get("note") or ""
                target_chat = (parsed.get("chat_from_args") or "").strip()
                # chat_id из args мог попасть в note у /good CHAT_ID
                if not target_chat and (
                    text.startswith("/good") or text.startswith("/bad")
                ):
                    parts = text.split(maxsplit=2)
                    if len(parts) >= 2 and not parts[1].isdigit():
                        target_chat = parts[1].strip()
                        note = parts[2].strip() if len(parts) >= 3 else ""
                if reply_to and not target_chat:
                    m = _re.search(r"reply:(\\S+)", reply_to.text or "")
                    if m:
                        target_chat = m.group(1)
                        # для /good reply — note = всё после команды
                        if text.startswith("/good") or text.startswith("/bad"):
                            rest = text.split(maxsplit=1)
                            note = rest[1].strip() if len(rest) > 1 else note
                if not target_chat:
                    await _send(
                        "Укажите чат: ответьте на уведомление "
                        "<code>4</code> / <code>/rate 4</code>\\n"
                        "или: /rate 4 &lt;chat_id&gt; [комментарий]"
                    )
                else:
                    # bare digit only as reply (avoid eating random "5" commands)
                    if parsed.get("bare") and not reply_to:
                        await _send(
                            "Чтобы оценить цифрой <code>1</code>–<code>5</code>, "
                            "сделайте reply на уведомление о чате "
                            "(или /rate 4 chat_id)."
                        )
                    else:
                        info = await rate_conversation(
                            session,
                            target_chat,
                            score=score,
                            note=note,
                            tagged_by=user_id,
                        )
                        await session.commit()
                        if not info.get("ok"):
                            await _send(
                                f"❌ Чат не найден: <code>{target_chat}</code>"
                            )
                        else:
                            await _send(
                                f"{info.get('stars') or _stars(score)} "
                                f"оценка <b>{score}/5</b> сохранена\\n"
                                f"📦 {info.get('item') or '—'}\\n"
                                f"💬 сообщений: {info.get('messages')}\\n"
                                f"📁 <code>{info.get('path')}</code>"
                                + (f"\\n📝 {note}" if note else "")
                            )

        elif text.startswith("/dialogues"):
            from app.services.dialogue_memory_service import list_rated
            rows = await list_rated(session, limit=12)
            if not rows:
                await _send(
                    "Пока нет оценённых диалогов. "
                    "Reply на уведомление: <code>1</code>–<code>5</code> или /rate 4"
                )
            else:
                lines = ["📚 <b>Оценённые диалоги:</b>\\n"]
                for r in rows:
                    mark = r.get("stars") or (
                        "✅" if r.get("quality") == "good" else "⚠️"
                    )
                    item = (r.get("item") or "—")[:40]
                    note = (r.get("note") or "")[:60]
                    sc = r.get("score")
                    sc_s = f" {sc}/5" if sc else ""
                    lines.append(
                        f"{mark}{sc_s} {item}\\n<code>reply:{r['avito_chat_id']}</code>"
                        + (f"\\n_{note}_" if note else "")
                    )
                await _send("\\n\\n".join(lines))
''',
    "webhook rate 1-5 handler",
)

# Bare digit replies currently blocked by `if reply_to and text and not text.startswith("/")`
# — they fall into forward-to-avito path. Need to handle rating BEFORE the forward block
# OR allow digits into command section.

# The command section is AFTER the reply_to forward block. Bare "4" with reply_to
# currently gets forwarded to Avito as seller message! Critical fix: intercept
# rating replies before forward-to-avito.
must_replace(
    WEBHOOK,
    '''        # --- Handle reply to ВАЖНО notification → forward to Avito ---
        reply_to = update.message.reply_to_message
        if reply_to and text and not text.startswith("/"):
            reply_text = reply_to.text or ""
            import re as _re
            chat_id_match = _re.search(r"reply:(\\S+)", reply_text)
            if chat_id_match:
                avito_chat_id = chat_id_match.group(1)

                # --- /search command: search catalog and send results to client ---
''',
    '''        # --- Handle reply to ВАЖНО notification → forward to Avito ---
        reply_to = update.message.reply_to_message
        if reply_to and text and not text.startswith("/"):
            reply_text = reply_to.text or ""
            import re as _re
            chat_id_match = _re.search(r"reply:(\\S+)", reply_text)
            if chat_id_match:
                avito_chat_id = chat_id_match.group(1)

                # Оценка диалога цифрой 1–5 (не пересылать клиенту)
                from app.services.dialogue_memory_service import (
                    parse_rating_command,
                    rate_conversation,
                )
                _rate = parse_rating_command(text)
                if _rate and not _rate.get("chat_from_args"):
                    info = await rate_conversation(
                        session,
                        avito_chat_id,
                        score=int(_rate["score"]),
                        note=_rate.get("note") or "",
                        tagged_by=user_id,
                    )
                    await session.commit()
                    if not info.get("ok"):
                        await _send(f"❌ Чат не найден: <code>{avito_chat_id}</code>")
                    else:
                        await _send(
                            f"{info.get('stars')} оценка <b>{info.get('score')}/5</b> "
                            f"сохранена\\n"
                            f"📦 {info.get('item') or '—'}\\n"
                            f"💬 сообщений: {info.get('messages')}\\n"
                            f"📁 <code>{info.get('path')}</code>"
                            + (
                                f"\\n📝 {_rate.get('note')}"
                                if _rate.get("note")
                                else ""
                            )
                        )
                    return {"status": "ok"}

                # --- /search command: search catalog and send results to client ---
''',
    "intercept bare rating before forward",
)

print("DONE")
