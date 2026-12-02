#!/usr/bin/env python3
"""Office invite gate: no seller reply in 5 minutes → treat as «нет»."""
from pathlib import Path

ROOT = Path("/root/avito-bot")
GATE = ROOT / "app/services/office_invite_gate.py"
CONV = ROOT / "app/services/conversation_service.py"
PROMPT = ROOT / "app/services/llm_prompts.py"


def _replace(path: Path, old: str, new: str, label: str) -> None:
    src = path.read_text(encoding="utf-8")
    if old not in src:
        raise SystemExit(f"{path.name}: not found: {label}")
    if new in src and old not in src:
        print(f"SKIP {path.name}: {label}")
        return
    path.write_text(src.replace(old, new, 1), encoding="utf-8")
    print(f"OK {path.name}: {label}")


# --- imports ---
_replace(
    GATE,
    "from __future__ import annotations\n\nimport json\nimport logging\nimport re\n",
    "from __future__ import annotations\n\nimport asyncio\nimport json\nimport logging\nimport re\n",
    "import asyncio",
)

_replace(
    GATE,
    "PENDING_TTL_SEC = 3 * 3600\nAPPROVED_TTL_SEC = 4 * 3600\n",
    "PENDING_TTL_SEC = 3 * 3600\nAPPROVED_TTL_SEC = 4 * 3600\n"
    "# No seller reply within this window → auto «нет» to the client.\n"
    "AUTO_DENY_AFTER_SEC = 5 * 60\n",
    "AUTO_DENY_AFTER_SEC",
)

_replace(
    GATE,
    '''def set_pending(
    chat_id: str,
    *,
    invite_text: str,
    kind: str = "visit",
    client_message: str = "",
    title: str = "",
    client_name: str = "",
) -> None:
    payload = {
        "invite_text": invite_text,
        "kind": kind,
        "client_message": (client_message or "")[:500],
        "title": (title or "")[:120],
        "client_name": (client_name or "")[:80],
        "created_at": datetime.now(MSK).isoformat(),
    }
    try:
        _client().setex(_pending_key(chat_id), PENDING_TTL_SEC, json.dumps(payload, ensure_ascii=False))
    except Exception:
        _log.exception("office_invite_set_pending_failed")
''',
    '''def set_pending(
    chat_id: str,
    *,
    invite_text: str,
    kind: str = "visit",
    client_message: str = "",
    title: str = "",
    client_name: str = "",
) -> str:
    """Store pending invite. Returns created_at token for auto-deny matching."""
    created_at = datetime.now(MSK).isoformat()
    payload = {
        "invite_text": invite_text,
        "kind": kind,
        "client_message": (client_message or "")[:500],
        "title": (title or "")[:120],
        "client_name": (client_name or "")[:80],
        "created_at": created_at,
    }
    try:
        _client().setex(_pending_key(chat_id), PENDING_TTL_SEC, json.dumps(payload, ensure_ascii=False))
    except Exception:
        _log.exception("office_invite_set_pending_failed")
    return created_at
''',
    "set_pending returns created_at",
)

_replace(
    GATE,
    (
        "f\"Ответьте на это сообщение:\\n\"\n"
        "        f\"<b>ок</b> / <b>да</b> / <b>+</b> — отправить адрес/приглашение\\n\"\n"
        "        f\"<b>нет</b> — отказать в визите сейчас\\n\\n\"\n"
        "        f\"<code>reply:{avito_chat_id}</code>\"\n"
    ),
    (
        "f\"Ответьте на это сообщение:\\n\"\n"
        "        f\"<b>ок</b> / <b>да</b> / <b>+</b> — отправить адрес/приглашение\\n\"\n"
        "        f\"<b>нет</b> — отказать в визите сейчас\\n\"\n"
        "        f\"⏱ Без ответа <b>5 минут</b> — клиенту уйдёт отказ (как «нет»).\\n\\n\"\n"
        "        f\"<code>reply:{avito_chat_id}</code>\"\n"
    ),
    "alert 5 min note",
)

# Append auto-deny helpers once
gate_src = GATE.read_text(encoding="utf-8")
if "def schedule_auto_deny" not in gate_src:
    GATE.write_text(
        gate_src.rstrip()
        + """


def schedule_auto_deny(chat_id: str, created_at: str) -> None:
    \"\"\"Fire-and-forget: after AUTO_DENY_AFTER_SEC, deny if still pending.\"\"\"
    if not chat_id or not created_at:
        return
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        _log.warning("office_invite_auto_deny_no_loop chat_id=%s", chat_id)
        return
    loop.create_task(auto_deny_after_timeout(chat_id, created_at))


async def auto_deny_after_timeout(chat_id: str, created_at: str) -> None:
    \"\"\"If seller never answered ok/нет — send DENY_CLIENT_REPLY as «нет».\"\"\"
    try:
        await asyncio.sleep(AUTO_DENY_AFTER_SEC)
    except asyncio.CancelledError:
        return

    pending = get_pending(chat_id)
    if not pending:
        _log.info("office_invite_auto_deny_skip_cleared chat_id=%s", chat_id)
        return
    if pending.get("created_at") != created_at:
        _log.info("office_invite_auto_deny_skip_superseded chat_id=%s", chat_id)
        return

    try:
        from app.core.database import async_session_maker
        from app.services.avito_service import AvitoService
        from app.services.telegram_service import TelegramService
        from app.api.webhook import (
            _activate_human_takeover,
            _register_bot_message,
            _persist_human_takeover,
        )

        avito = AvitoService()
        await avito.send_message(chat_id, DENY_CLIENT_REPLY)
        _register_bot_message(chat_id, DENY_CLIENT_REPLY)
        clear_pending(chat_id)
        _activate_human_takeover(chat_id)
        async with async_session_maker() as session:
            await _persist_human_takeover(session, chat_id)
            await session.commit()

        tg = TelegramService()
        await tg.send_to_all_admins(
            "⏱ <b>ОФИС — авто-отказ</b> (нет ответа 5 мин)\\n\\n"
            f"Клиенту отправлено: «{DENY_CLIENT_REPLY}»\\n"
            f"<code>reply:{chat_id}</code>"
        )
        _log.info("office_invite_auto_denied chat_id=%s", chat_id)
    except Exception:
        _log.exception("office_invite_auto_deny_failed chat_id=%s", chat_id)
"""
        ,
        encoding="utf-8",
    )
    print("OK office_invite_gate.py: appended schedule_auto_deny")
else:
    print("SKIP office_invite_gate.py: schedule_auto_deny already present")


# --- conversation_service ---
_replace(
    CONV,
    '''        from app.services.office_invite_gate import (
            needs_gate,
            set_pending,
            HOLDING_REPLY,
            build_admin_alert,
            build_normal_alert,
        )

        if needs_gate(avito_chat_id):
            set_pending(
                avito_chat_id,
                invite_text=invite_text,
                kind=kind,
                client_message=current_message,
                title=title or "",
                client_name=client_name or "",
            )
            await self.telegram.send_to_all_admins(
''',
    '''        from app.services.office_invite_gate import (
            needs_gate,
            set_pending,
            schedule_auto_deny,
            HOLDING_REPLY,
            build_admin_alert,
            build_normal_alert,
        )

        if needs_gate(avito_chat_id):
            _created = set_pending(
                avito_chat_id,
                invite_text=invite_text,
                kind=kind,
                client_message=current_message,
                title=title or "",
                client_name=client_name or "",
            )
            schedule_auto_deny(avito_chat_id, _created)
            await self.telegram.send_to_all_admins(
''',
    "_reply_office_invite schedules auto-deny",
)

_replace(
    CONV,
    '''                    set_pending(
                        avito_chat_id,
                        invite_text=_invite,
                        kind="llm",
                        client_message=current_message,
                        title=title or "",
                        client_name=client_name or "",
                    )
                    await self.telegram.send_to_all_admins(
                        build_admin_alert(
                            client_name=client_name or "",
                            title=title or "",
                            client_message=current_message or "",
                            avito_chat_id=avito_chat_id,
                            kind="llm",
                        )
                    )
''',
    '''                    from app.services.office_invite_gate import (
                        schedule_auto_deny as _sched_deny,
                    )
                    _created = set_pending(
                        avito_chat_id,
                        invite_text=_invite,
                        kind="llm",
                        client_message=current_message,
                        title=title or "",
                        client_name=client_name or "",
                    )
                    _sched_deny(avito_chat_id, _created)
                    await self.telegram.send_to_all_admins(
                        build_admin_alert(
                            client_name=client_name or "",
                            title=title or "",
                            client_message=current_message or "",
                            avito_chat_id=avito_chat_id,
                            kind="llm",
                        )
                    )
''',
    "LLM leak path schedules auto-deny",
)

# Prompt note
prompt = PROMPT.read_text(encoding="utf-8")
needle = "--- БАРЬЕР ОФИСА (ЕЖЕДНЕВНО 10–16 МСК, В Т.Ч. ВЫХОДНЫЕ) ---"
if needle not in prompt:
    raise SystemExit("prompt section missing")
if "Без ответа 5 минут" not in prompt and "авто-отказ" not in prompt:
    insert = (
        needle
        + "\nЕсли продавец не подтвердил визит в Telegram за 5 минут — "
        "системе это «нет», клиенту уходит отказ (не слать адрес)."
    )
    PROMPT.write_text(prompt.replace(needle, insert, 1), encoding="utf-8")
    print("OK llm_prompts: auto-deny note")
else:
    print("SKIP llm_prompts: note present")

print("DONE")
