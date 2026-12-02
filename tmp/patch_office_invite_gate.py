#!/usr/bin/env python3
"""Wire office-invite confirmation gate (weekdays 10–16 MSK)."""
from pathlib import Path
import shutil

ROOT = Path("/root/avito-bot")
SRC = Path("/tmp/office_invite_gate.py")
DST = ROOT / "app/services/office_invite_gate.py"
CONV = ROOT / "app/services/conversation_service.py"
WEBHOOK = ROOT / "app/api/webhook.py"
PROMPT = ROOT / "app/services/llm_prompts.py"

shutil.copyfile(SRC, DST)
print(f"OK wrote {DST}")


def _replace(path: Path, old: str, new: str, label: str) -> None:
    src = path.read_text(encoding="utf-8")
    if old not in src:
        raise SystemExit(f"{path.name}: not found: {label}")
    path.write_text(src.replace(old, new, 1), encoding="utf-8")
    print(f"OK {path.name}: {label}")


# --- Helper on ConversationService (insert before _try_front_glass_response) ---
_replace(
    CONV,
    '''    async def _try_front_glass_response(
''',
    '''    async def _reply_office_invite(
        self,
        *,
        invite_text: str,
        kind: str,
        current_message: str,
        client_name: str,
        title: str,
        avito_chat_id: str,
        greeting_prefix: str,
    ) -> dict:
        """Send address/visit invite, or hold until Telegram ok/да/+ (weekdays 10–16)."""
        from app.services.office_invite_gate import (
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
                build_admin_alert(
                    client_name=client_name or "",
                    title=title or "",
                    client_message=current_message or "",
                    avito_chat_id=avito_chat_id,
                    kind=kind,
                )
            )
            return {"text": f"{greeting_prefix}{HOLDING_REPLY}"}

        await self.telegram.send_to_all_admins(
            build_normal_alert(
                client_name=client_name or "",
                title=title or "",
                client_message=current_message or "",
                avito_chat_id=avito_chat_id,
                kind=kind,
            )
        )
        return {"text": f"{greeting_prefix}{invite_text}"}

    async def _try_front_glass_response(
''',
    "add _reply_office_invite helper",
)

_replace(
    CONV,
    '''        # --- Адрес / как добраться ---
        address_answer = answer_address_directions(current_message)
        if address_answer:
            await self.telegram.send_to_all_admins(
                f"\\U0001F6A8 <b>ВАЖНО — клиент спрашивает адрес / едет!</b>\\n\\n"
                f"\\U0001F464 {client_name}\\n"
                f"\\U0001F4E6 {title or 'Не указан'}\\n"
                f"\\U0001F4AC {current_message[:200]}"
                f"\\n\\n<code>reply:{avito_chat_id}</code>"
            )
            return {"text": f"{greeting_prefix}{address_answer}"}

        # --- Клиент уже в БЦ / ищет офис ---
        office_find = answer_office_find_question(current_message)
        if office_find:
            await self.telegram.send_to_all_admins(
                f"\\U0001F6A8 <b>ВАЖНО — клиент на месте / ищет офис!</b>\\n\\n"
                f"\\U0001F464 {client_name}\\n"
                f"\\U0001F4E6 {title or 'Не указан'}\\n"
                f"\\U0001F4AC {current_message[:200]}"
                f"\\n\\n<code>reply:{avito_chat_id}</code>"
            )
            return {"text": f"{greeting_prefix}{office_find}"}

        # --- Визит на установку/ремонт (не поиск корпуса в каталоге) ---
        visit_answer = answer_service_visit_question(current_message, title=title)
        if visit_answer:
            await self.telegram.send_to_all_admins(
                f"\\U0001F6A8 <b>ВАЖНО — клиент планирует визит!</b>\\n\\n"
                f"\\U0001F464 {client_name}\\n"
                f"\\U0001F4E6 {title or 'Не указан'}\\n"
                f"\\U0001F4AC {current_message[:200]}"
                f"\\n\\n<code>reply:{avito_chat_id}</code>"
            )
            return {"text": f"{greeting_prefix}{visit_answer}"}
''',
    '''        # --- Адрес / как добраться ---
        address_answer = answer_address_directions(current_message)
        if address_answer:
            return await self._reply_office_invite(
                invite_text=address_answer,
                kind="address",
                current_message=current_message,
                client_name=client_name,
                title=title,
                avito_chat_id=avito_chat_id,
                greeting_prefix=greeting_prefix,
            )

        # --- Клиент уже в БЦ / ищет офис (уже на месте — адрес двери сразу) ---
        office_find = answer_office_find_question(current_message)
        if office_find:
            await self.telegram.send_to_all_admins(
                f"\\U0001F6A8 <b>ВАЖНО — клиент на месте / ищет офис!</b>\\n\\n"
                f"\\U0001F464 {client_name}\\n"
                f"\\U0001F4E6 {title or 'Не указан'}\\n"
                f"\\U0001F4AC {current_message[:200]}"
                f"\\n\\n<code>reply:{avito_chat_id}</code>"
            )
            return {"text": f"{greeting_prefix}{office_find}"}

        # --- Визит на установку/ремонт (не поиск корпуса в каталоге) ---
        visit_answer = answer_service_visit_question(current_message, title=title)
        if visit_answer:
            # Режим /closed уже вернул notice — не ждём ok, клиенту нужен этот текст.
            try:
                from app.services.temp_notice_service import get_temp_notice
                _closed = bool(get_temp_notice())
            except Exception:
                _closed = False
            if _closed:
                await self.telegram.send_to_all_admins(
                    f"\\U0001F6A8 <b>ВАЖНО — клиент планирует визит (офис закрыт)!</b>\\n\\n"
                    f"\\U0001F464 {client_name}\\n"
                    f"\\U0001F4E6 {title or 'Не указан'}\\n"
                    f"\\U0001F4AC {current_message[:200]}"
                    f"\\n\\n<code>reply:{avito_chat_id}</code>"
                )
                return {"text": f"{greeting_prefix}{visit_answer}"}
            return await self._reply_office_invite(
                invite_text=visit_answer,
                kind="visit",
                current_message=current_message,
                client_name=client_name,
                title=title,
                avito_chat_id=avito_chat_id,
                greeting_prefix=greeting_prefix,
            )
''',
    "gate address + visit replies",
)

# Sanitize LLM address leak after other sanitizers
_replace(
    CONV,
    '''            text = sanitize_stale_shipping_after_receipt(text, current_message, history)
            text = sanitize_new_part_claim(text, title=title, description=description)
''',
    '''            text = sanitize_stale_shipping_after_receipt(text, current_message, history)
            try:
                from app.services.office_invite_gate import (
                    sanitize_address_leak,
                    needs_gate,
                    set_pending,
                    build_admin_alert,
                    ADDRESS_LEAK_RE,
                )
                if needs_gate(avito_chat_id) and ADDRESS_LEAK_RE.search(text or ""):
                    from app.services.faq_rules import (
                        answer_address_directions as _aad,
                        answer_service_visit_question as _asv,
                    )
                    _invite = _aad(current_message) or _asv(
                        current_message, title=title
                    ) or text
                    set_pending(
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
                text = sanitize_address_leak(text, avito_chat_id)
            except Exception:
                pass
            text = sanitize_new_part_claim(text, title=title, description=description)
''',
    "sanitize LLM address leak under gate",
)

# Prompt injection near order stage / system content — add after ВРЕМЕННЫЙ РЕЖИМ try or near order_stage
_replace(
    CONV,
    '''        order_stage = infer_avito_order_stage(current_message, history)
        if order_stage != "none":
''',
    '''        try:
            from app.services.office_invite_gate import needs_gate as _office_gate_on
            if _office_gate_on(avito_chat_id):
                system_content += (
                    "\\n\\nВРЕМЕННЫЙ БАРЬЕР ОФИСА (будни 10–16 МСК):\\n"
                    "НЕ называй адрес (Ефимова / Сенная / офис 244) и НЕ приглашай "
                    "подъехать «прямо сейчас». Скажи, что уточнишь приём и напишешь. "
                    "Адрес клиенту уйдёт отдельно после подтверждения продавца.\\n"
                )
        except Exception:
            pass
        order_stage = infer_avito_order_stage(current_message, history)
        if order_stage != "none":
''',
    "LLM prompt office gate",
)

# --- webhook: intercept ok/да/+ on pending office invite ---
_replace(
    WEBHOOK,
    '''                if _is_permanent_mute_trigger(text):
                    await _handle_permanent_mute(session, avito_chat_id)
                    await _send(
                        "🔇 Бот больше не отвечает в этом чате "
                        "(даже после часа паузы). Вернуть: «..» в чат или reply .."
                    )
                    return {"status": "ok"}

                try:
                    from app.services.avito_service import AvitoService
                    avito = AvitoService()
                    await avito.send_message(avito_chat_id, text)
                    _activate_human_takeover(avito_chat_id)
                    await _persist_human_takeover(session, avito_chat_id)
                    await _send(f"✅ Отправлено клиенту в Авито")
                    logger.info("telegram_reply_to_avito", avito_chat_id=avito_chat_id, text=text[:100])
                except Exception as e:
                    await _send(f"❌ Не удалось отправить: {e}")
                    logger.error("telegram_reply_to_avito_failed", error=str(e))
                return {"status": "ok"}
''',
    '''                if _is_permanent_mute_trigger(text):
                    await _handle_permanent_mute(session, avito_chat_id)
                    await _send(
                        "🔇 Бот больше не отвечает в этом чате "
                        "(даже после часа паузы). Вернуть: «..» в чат или reply .."
                    )
                    return {"status": "ok"}

                # --- Office invite gate: ok/да/+ releases pending address ---
                try:
                    from app.services.office_invite_gate import (
                        get_pending,
                        clear_pending,
                        mark_approved,
                        is_confirm,
                        is_deny,
                        DENY_CLIENT_REPLY,
                    )
                    _pend = get_pending(avito_chat_id)
                except Exception:
                    _pend = None
                if _pend:
                    from app.services.avito_service import AvitoService
                    avito = AvitoService()
                    if is_confirm(text):
                        invite = (_pend.get("invite_text") or "").strip()
                        if not invite:
                            clear_pending(avito_chat_id)
                            await _send("❌ Нет текста приглашения в ожидании")
                            return {"status": "ok"}
                        try:
                            await avito.send_message(avito_chat_id, invite)
                            _register_bot_message(avito_chat_id, invite)
                            mark_approved(avito_chat_id)
                            clear_pending(avito_chat_id)
                            _activate_human_takeover(avito_chat_id)
                            await _persist_human_takeover(session, avito_chat_id)
                            await _send(
                                "✅ Адрес/приглашение отправлено клиенту "
                                "(подтверждение офиса)"
                            )
                            logger.info(
                                "office_invite_confirmed",
                                avito_chat_id=avito_chat_id,
                            )
                        except Exception as e:
                            await _send(f"❌ Не удалось отправить: {e}")
                        return {"status": "ok"}
                    if is_deny(text):
                        try:
                            await avito.send_message(avito_chat_id, DENY_CLIENT_REPLY)
                            _register_bot_message(avito_chat_id, DENY_CLIENT_REPLY)
                            clear_pending(avito_chat_id)
                            _activate_human_takeover(avito_chat_id)
                            await _persist_human_takeover(session, avito_chat_id)
                            await _send("✅ Клиенту отказано в визите сейчас")
                            logger.info(
                                "office_invite_denied",
                                avito_chat_id=avito_chat_id,
                            )
                        except Exception as e:
                            await _send(f"❌ Не удалось отправить: {e}")
                        return {"status": "ok"}
                    # Свободный текст продавца — обычная пересылка, снимаем ожидание
                    clear_pending(avito_chat_id)
                    mark_approved(avito_chat_id)

                try:
                    from app.services.avito_service import AvitoService
                    avito = AvitoService()
                    await avito.send_message(avito_chat_id, text)
                    _activate_human_takeover(avito_chat_id)
                    await _persist_human_takeover(session, avito_chat_id)
                    await _send(f"✅ Отправлено клиенту в Авито")
                    logger.info("telegram_reply_to_avito", avito_chat_id=avito_chat_id, text=text[:100])
                except Exception as e:
                    await _send(f"❌ Не удалось отправить: {e}")
                    logger.error("telegram_reply_to_avito_failed", error=str(e))
                return {"status": "ok"}
''',
    "telegram confirm/deny office invite",
)

# Prompt docs
src_p = PROMPT.read_text(encoding="utf-8")
marker = "--- НЕ ТОТ ТОВАР / ОТКАЗ ПОСЛЕ ПОЛУЧЕНИЯ ---"
block = '''--- БАРЬЕР ОФИСА (БУДНИ 10–16 МСК) ---
В будни с 10:00 до 16:00 по Москве НЕ называй адрес офиса и НЕ зови «приезжайте сейчас», пока продавец не подтвердил приём.
Клиенту: «уточню, можно ли принять — напишу». Адрес/график уходят отдельно после «ок» продавца в Telegram.
После 16:00 и в выходные — обычные правила (адрес можно назвать).
Если в контексте уже подтвердили визит — можно дать адрес.

'''
if "--- БАРЬЕР ОФИСА" not in src_p:
    if marker in src_p:
        PROMPT.write_text(src_p.replace(marker, block + marker, 1), encoding="utf-8")
        print("OK llm_prompts.py: office gate section")
    else:
        # fallback: insert near address section
        addr = "Ответ: ул. Ефимова 1/4"
        if addr in src_p:
            PROMPT.write_text(src_p.replace(addr, block + addr, 1), encoding="utf-8")
            print("OK llm_prompts.py: office gate near address")
        else:
            print("WARN llm_prompts.py: marker not found")
else:
    print("SKIP llm_prompts.py")

print("All done.")
