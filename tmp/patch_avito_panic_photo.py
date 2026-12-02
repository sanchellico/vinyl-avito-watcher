#!/usr/bin/env python3
"""Avito client panic-full photo → OCR → client reply + TG photo notify."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
PANIC = Path("/root/avito-bot/app/services/panic_decoder.py")
AVITO = Path("/root/avito-bot/app/services/avito_service.py")
TG = Path("/root/avito-bot/app/services/telegram_service.py")
CS = Path("/root/avito-bot/app/services/conversation_service.py")
WH = Path("/root/avito-bot/app/api/webhook.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")


def must(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise SystemExit(f"FAIL: {label}\n--- old[:240]={old[:240]!r}")
    return text.replace(old, new, 1)


# ---------------------------------------------------------------------------
# 1) faq_rules
# ---------------------------------------------------------------------------
faq = FAQ.read_text(encoding="utf-8")

if "PANIC_PHOTO_ASK_LINE" not in faq:
    faq = must(
        faq,
        'FLEX_REBOOT_REPLY = (\n'
        '    "Сам по себе исправный шлейф к перезагрузкам обычно не приводит. "\n'
        '    "Но если на нём один из микрофонов или другие компоненты, и они неисправны — "\n'
        '    "да, такое часто бывает: iPhone опрашивает все компоненты, и если какой-то "\n'
        '    "не отвечает, начинается цикличная перезагрузка примерно каждые 3 минуты. "\n'
        '    "Чтобы точно определить тип неисправности, лучше заглянуть в журнал диагностики — "\n'
        '    "подскажет отчёт panic-full."\n'
        ')\n',
        'PANIC_PHOTO_ASK_LINE = (\n'
        '    "Если удобно — пришлите сюда скрин самого свежего panic-full "\n'
        '    "(из Аналитики или 3uTools): по скрину подскажу, на что похоже."\n'
        ')\n'
        'PANIC_PHOTO_ASK_MARKER = "пришлите сюда скрин"\n'
        '\n'
        'FLEX_REBOOT_REPLY = (\n'
        '    "Сам по себе исправный шлейф к перезагрузкам обычно не приводит. "\n'
        '    "Но если на нём один из микрофонов или другие компоненты, и они неисправны — "\n'
        '    "да, такое часто бывает: iPhone опрашивает все компоненты, и если какой-то "\n'
        '    "не отвечает, начинается цикличная перезагрузка примерно каждые 3 минуты. "\n'
        '    "Чтобы точно определить тип неисправности, лучше заглянуть в журнал диагностики — "\n'
        '    "подскажет отчёт panic-full. "\n'
        '    + PANIC_PHOTO_ASK_LINE\n'
        ')\n',
        "flex ask",
    )

if "PANIC_FULL_HOW_TO_REPLY" in faq and "+ PANIC_PHOTO_ASK_LINE" not in faq[
    faq.find("PANIC_FULL_HOW_TO_REPLY") : faq.find("PANIC_FULL_HOW_TO_REPLY") + 800
]:
    faq = must(
        faq,
        'PANIC_FULL_HOW_TO_REPLY = (\n'
        '    "Удобнее всего сделать это через компьютер, где установлена специализированная "\n'
        '    "программа 3uTools: подключаете устройство к компьютеру, разрешаете доступ и "\n'
        '    "смотрите раздел анализа сбоев. Софт лучше скачать с официального сайта — "\n'
        '    "там есть версии и для Windows, и для Mac. "\n'
        '    "Если компьютера нет — можно посмотреть и на самом iPhone: "\n'
        '    "Настройки → Конфиденциальность и безопасность → Аналитика и улучшения → "\n'
        '    "Данные аналитики — там найдите самый свежий по дате создания файл panic-full."\n'
        ')\n',
        'PANIC_FULL_HOW_TO_REPLY = (\n'
        '    "Удобнее всего сделать это через компьютер, где установлена специализированная "\n'
        '    "программа 3uTools: подключаете устройство к компьютеру, разрешаете доступ и "\n'
        '    "смотрите раздел анализа сбоев. Софт лучше скачать с официального сайта — "\n'
        '    "там есть версии и для Windows, и для Mac. "\n'
        '    "Если компьютера нет — можно посмотреть и на самом iPhone: "\n'
        '    "Настройки → Конфиденциальность и безопасность → Аналитика и улучшения → "\n'
        '    "Данные аналитики — там найдите самый свежий по дате создания файл panic-full. "\n'
        '    + PANIC_PHOTO_ASK_LINE\n'
        ')\n',
        "how-to ask",
    )

if "def set_avito_panic_await" not in faq:
    stock_clear = (
        'def clear_stock_confirm_pending(chat_id: str) -> None:\n'
        '    if not chat_id:\n'
        '        return\n'
        '    try:\n'
        '        import redis as _redis\n'
        '        from app.core.config import settings as _settings\n'
        '\n'
        '        r = _redis.from_url(_settings.REDIS_URL, decode_responses=True)\n'
        '        r.delete(_stock_confirm_pending_key(chat_id))\n'
        '    except Exception:\n'
        '        pass\n'
    )
    faq = must(
        faq,
        stock_clear,
        stock_clear
        + '\n'
        'AVITO_PANIC_AWAIT_KEY = "bot:avito_panic_await:{chat_id}"\n'
        'AVITO_PANIC_AWAIT_TTL_SEC = 24 * 3600\n'
        '\n'
        '\n'
        'def _avito_panic_await_key(chat_id: str) -> str:\n'
        '    return AVITO_PANIC_AWAIT_KEY.format(chat_id=chat_id)\n'
        '\n'
        '\n'
        'def set_avito_panic_await(chat_id: str, reason: str = "panic_photo") -> None:\n'
        '    """Ждём скрин panic-full от клиента в этом Avito-чате."""\n'
        '    if not chat_id:\n'
        '        return\n'
        '    try:\n'
        '        import redis as _redis\n'
        '        from app.core.config import settings as _settings\n'
        '\n'
        '        r = _redis.from_url(_settings.REDIS_URL, decode_responses=True)\n'
        '        r.setex(\n'
        '            _avito_panic_await_key(chat_id),\n'
        '            AVITO_PANIC_AWAIT_TTL_SEC,\n'
        '            (reason or "panic_photo")[:80],\n'
        '        )\n'
        '    except Exception:\n'
        '        pass\n'
        '\n'
        '\n'
        'def get_avito_panic_await(chat_id: str) -> Optional[str]:\n'
        '    if not chat_id:\n'
        '        return None\n'
        '    try:\n'
        '        import redis as _redis\n'
        '        from app.core.config import settings as _settings\n'
        '\n'
        '        r = _redis.from_url(_settings.REDIS_URL, decode_responses=True)\n'
        '        return r.get(_avito_panic_await_key(chat_id))\n'
        '    except Exception:\n'
        '        return None\n'
        '\n'
        '\n'
        'def clear_avito_panic_await(chat_id: str) -> None:\n'
        '    if not chat_id:\n'
        '        return\n'
        '    try:\n'
        '        import redis as _redis\n'
        '        from app.core.config import settings as _settings\n'
        '\n'
        '        r = _redis.from_url(_settings.REDIS_URL, decode_responses=True)\n'
        '        r.delete(_avito_panic_await_key(chat_id))\n'
        '    except Exception:\n'
        '        pass\n'
        '\n'
        '\n'
        'def should_arm_panic_photo_await(bot_reply: str) -> bool:\n'
        '    t = _t(bot_reply or "")\n'
        '    return bool(PANIC_FULL_MARKER in t and PANIC_PHOTO_ASK_MARKER in t)\n',
        "await helpers",
    )

FAQ.write_text(faq, encoding="utf-8")
print("OK faq")


# ---------------------------------------------------------------------------
# 2) panic_decoder — write helper via exact append before ocr
# ---------------------------------------------------------------------------
panic = PANIC.read_text(encoding="utf-8")
if "def diagnosis_for_avito" not in panic:
    if "import html\n" not in panic:
        panic = must(panic, "import base64\n", "import base64\nimport html\n", "html import")
    helper_lines = [
        "",
        '_HTML_TAG_RE = __import__("re").compile(r"<[^>]+>")',
        "",
        "",
        "def diagnosis_for_avito(html_or_text: str, max_len: int = 980) -> str:",
        '    """Strip Telegram HTML tags for Avito messenger (~1000 char soft limit)."""',
        '    t = html_or_text or ""',
        "    t = (",
        '        t.replace("<br>", "\\n")',
        '        .replace("<br/>", "\\n")',
        '        .replace("<br />", "\\n")',
        '        .replace("</p>", "\\n")',
        '        .replace("</li>", "\\n")',
        "    )",
        '    t = _HTML_TAG_RE.sub("", t)',
        "    t = html.unescape(t)",
        '    t = __import__("re").sub(r"[ \\t]+", " ", t)',
        '    t = __import__("re").sub(r"\\n{3,}", "\\n\\n", t)',
        "    t = t.strip()",
        "    if len(t) > max_len:",
        '        t = t[: max_len - 1].rstrip() + "…"',
        "    return t",
        "",
        "",
    ]
    # Build with real escapes for target source file
    block = "\n".join(
        [
            "",
            '_HTML_TAG_RE = __import__("re").compile(r"<[^>]+>")',
            "",
            "",
            "def diagnosis_for_avito(html_or_text: str, max_len: int = 980) -> str:",
            '    """Strip Telegram HTML tags for Avito messenger (~1000 char soft limit)."""',
            '    t = html_or_text or ""',
            "    t = (",
            '        t.replace("<br>", "\\n")',
            '        .replace("<br/>", "\\n")',
            '        .replace("<br />", "\\n")',
            '        .replace("</p>", "\\n")',
            '        .replace("</li>", "\\n")',
            "    )",
            '    t = _HTML_TAG_RE.sub("", t)',
            "    t = html.unescape(t)",
            '    t = __import__("re").sub(r"[ \\t]+", " ", t)',
            '    t = __import__("re").sub(r"\\n{3,}", "\\n\\n", t)',
            "    t = t.strip()",
            "    if len(t) > max_len:",
            '        t = t[: max_len - 1].rstrip() + "…"',
            "    return t",
            "",
            "",
        ]
    )
    panic = must(
        panic,
        "\nasync def ocr_image_yandex(image_bytes: bytes) -> str:\n",
        "\n" + block + "async def ocr_image_yandex(image_bytes: bytes) -> str:\n",
        "diagnosis insert",
    )
    PANIC.write_text(panic, encoding="utf-8")
    print("OK panic_decoder")
else:
    print("panic already")


# ---------------------------------------------------------------------------
# 3) avito_service
# ---------------------------------------------------------------------------
avito = AVITO.read_text(encoding="utf-8")
if "async def fetch_inbound_image_bytes" not in avito:
    if "from typing import" in avito and "Optional" not in avito.split("from typing import", 1)[1].split("\n", 1)[0]:
        import re as _re

        m = _re.search(r"from typing import ([^\n]+)", avito)
        if m:
            avito = avito.replace(m.group(0), m.group(0) + ", Optional", 1)
    if "import httpx" not in avito:
        avito = must(avito, "import time\n", "import time\nimport httpx\n", "httpx")

    method = r'''
    @staticmethod
    def _pick_largest_image_url(sizes: dict):
        if not isinstance(sizes, dict) or not sizes:
            return None
        best_url = None
        best_area = -1
        for key, url in sizes.items():
            if not url or not isinstance(url, str):
                continue
            area = 0
            try:
                parts = str(key).lower().replace("×", "x").split("x")
                if len(parts) == 2:
                    area = int(parts[0]) * int(parts[1])
            except Exception:
                area = 0
            if area >= best_area:
                best_area = area
                best_url = url
        if best_url:
            return best_url
        for u in sizes.values():
            if isinstance(u, str) and u.startswith("http"):
                return u
        return None

    async def fetch_inbound_image_bytes(
        self,
        chat_id: str,
        message_id: Optional[str] = None,
        content_hint: Optional[dict] = None,
    ):
        """Download client image: webhook content.image.sizes or Messenger messages list."""
        import structlog as _slog

        _log = _slog.get_logger()
        if isinstance(content_hint, dict):
            image = content_hint.get("image") or {}
            if isinstance(image, dict):
                url = self._pick_largest_image_url(image.get("sizes") or {})
                if url:
                    try:
                        async with httpx.AsyncClient(timeout=45.0) as dl:
                            r = await dl.get(url)
                            if r.status_code == 200 and r.content:
                                return r.content
                    except Exception as e:
                        _log.warning("avito_image_hint_download_failed", error=str(e))

        token = await self.get_token()
        headers = {"Authorization": f"Bearer {token}"}
        messages = []
        for ver in ("v3", "v2"):
            try:
                r = await self.client.get(
                    f"{self.base_url}/messenger/{ver}/accounts/{self.user_id}/chats/{chat_id}/messages/",
                    headers=headers,
                    params={"limit": 30},
                )
                try:
                    from app.services.avito_subscription_watch import note_http

                    await note_http(r.status_code, r.text or "")
                except Exception:
                    pass
                if r.status_code != 200:
                    continue
                data = r.json() or {}
                messages = (
                    data.get("messages")
                    or data.get("items")
                    or (data if isinstance(data, list) else [])
                )
                if messages:
                    break
            except Exception as e:
                _log.warning("avito_list_messages_failed", ver=ver, error=str(e))

        target = None
        for msg in messages or []:
            if not isinstance(msg, dict):
                continue
            if (msg.get("type") or "") != "image":
                continue
            if message_id and str(msg.get("id") or "") != str(message_id):
                continue
            if (msg.get("direction") or "").lower() == "out":
                continue
            target = msg
            break

        if not target:
            _log.warning(
                "avito_inbound_image_not_found",
                chat_id=chat_id,
                message_id=message_id,
            )
            return None

        content = target.get("content") or {}
        image = content.get("image") or {}
        url = self._pick_largest_image_url(
            image.get("sizes") if isinstance(image, dict) else {}
        )
        if not url:
            return None
        try:
            async with httpx.AsyncClient(timeout=45.0) as dl:
                r = await dl.get(url)
                if r.status_code == 200 and r.content:
                    return r.content
                _log.warning(
                    "avito_image_download_http",
                    status=r.status_code,
                    url=url[:80],
                )
        except Exception as e:
            _log.warning("avito_image_download_failed", error=str(e))
        return None

'''
    avito = must(
        avito,
        "    async def send_image_file(self, chat_id: str, file_path: str) -> Dict[str, Any]:\n"
        "        image_id = await self.upload_image(file_path)\n"
        "        return await self.send_image(chat_id, image_id)\n",
        "    async def send_image_file(self, chat_id: str, file_path: str) -> Dict[str, Any]:\n"
        "        image_id = await self.upload_image(file_path)\n"
        "        return await self.send_image(chat_id, image_id)\n"
        + method,
        "fetch method",
    )
    AVITO.write_text(avito, encoding="utf-8")
    print("OK avito_service")
else:
    print("avito already")


# ---------------------------------------------------------------------------
# 4) telegram_service
# ---------------------------------------------------------------------------
tg = TG.read_text(encoding="utf-8")
if "async def send_photo_to_admins" not in tg:
    tg_method = Path("/tmp/_tg_send_photo_method.py")
    tg_method.write_text(
        "\n"
        "    async def send_photo_to_admins(\n"
        "        self,\n"
        "        photo_bytes: bytes,\n"
        '        caption: str = "",\n'
        '        parse_mode: str = "HTML",\n'
        "    ) -> list:\n"
        '        """Send photo+caption to all admins via TG proxy (httpx)."""\n'
        "        if not photo_bytes or not self.admin_ids or not settings.telegram_bot_token:\n"
        "            return []\n"
        "        from app.core.tg_http import tg_async_client\n"
        "\n"
        "        api = (\n"
        '            "https://tg-proxy.sanchellico.workers.dev/bot"\n'
        "            + settings.telegram_bot_token\n"
        "        )\n"
        '        cap = (caption or "")[:1024]\n'
        "        results = []\n"
        "        async with tg_async_client(timeout=45) as client:\n"
        "            for admin_id in self.admin_ids:\n"
        "                try:\n"
        '                    files = {"photo": ("panic.jpg", photo_bytes, "image/jpeg")}\n'
        "                    data = {\n"
        '                        "chat_id": str(admin_id),\n'
        '                        "caption": cap,\n'
        '                        "parse_mode": parse_mode,\n'
        "                    }\n"
        '                    r = await client.post(f"{api}/sendPhoto", data=data, files=files)\n'
        '                    ok = r.status_code == 200 and bool((r.json() or {}).get("ok"))\n'
        "                    if not ok:\n"
        "                        logger.error(\n"
        '                            "telegram_send_photo_failed",\n'
        "                            admin=admin_id,\n"
        '                            body=(r.text or "")[:300],\n'
        "                        )\n"
        "                    results.append(ok)\n"
        "                except Exception as e:\n"
        "                    logger.error(\n"
        '                        "telegram_send_photo_error", admin=admin_id, error=str(e)\n'
        "                    )\n"
        "                    results.append(False)\n"
        "        return results\n",
        encoding="utf-8",
    )
    tg = tg.rstrip() + "\n" + tg_method.read_text(encoding="utf-8")
    TG.write_text(tg + "\n", encoding="utf-8")
    print("OK telegram_service")
else:
    print("tg already")


# ---------------------------------------------------------------------------
# 5) conversation_service
# ---------------------------------------------------------------------------
cs = CS.read_text(encoding="utf-8")
if "set_avito_panic_await" not in cs:
    cs = must(
        cs,
        "    set_stock_confirm_pending,\n",
        "    set_stock_confirm_pending,\n"
        "    set_avito_panic_await,\n"
        "    should_arm_panic_photo_await,\n",
        "cs import",
    )
    cs = must(
        cs,
        "        self._arm_stock_confirm_if_warehouse_promise(avito_chat_id, prepared)\n"
        "        return prepared\n"
        "\n"
        "    def _arm_stock_confirm_if_warehouse_promise(\n",
        "        self._arm_stock_confirm_if_warehouse_promise(avito_chat_id, prepared)\n"
        "        self._arm_panic_photo_await_if_asked(avito_chat_id, prepared)\n"
        "        return prepared\n"
        "\n"
        "    def _arm_panic_photo_await_if_asked(\n"
        "        self, avito_chat_id: str, sent_text: str\n"
        "    ) -> None:\n"
        '        """Если попросили скрин panic-full — следующее фото клиента OCR-им."""\n'
        "        if not avito_chat_id or not should_arm_panic_photo_await(sent_text or \"\"):\n"
        "            return\n"
        '        set_avito_panic_await(avito_chat_id, "asked")\n'
        "        logger.info(\n"
        '            "avito_panic_await_armed",\n'
        "            chat_id=avito_chat_id,\n"
        "            preview=(sent_text or \"\")[:80],\n"
        "        )\n"
        "\n"
        "    def _arm_stock_confirm_if_warehouse_promise(\n",
        "cs arm",
    )
    needle = "self._arm_stock_confirm_if_warehouse_promise(avito_chat_id, text)"
    if needle in cs and "self._arm_panic_photo_await_if_asked(avito_chat_id, text)" not in cs:
        cs = cs.replace(
            needle,
            needle
            + "\n                    self._arm_panic_photo_await_if_asked(avito_chat_id, text)",
            1,
        )
    CS.write_text(cs, encoding="utf-8")
    print("OK conversation_service")
else:
    print("cs already")


# ---------------------------------------------------------------------------
# 6) webhook handler + branch
# ---------------------------------------------------------------------------
wh = WH.read_text(encoding="utf-8")
if "_handle_avito_panic_photo" not in wh:
    # Write handler to a sidecar then inject — avoids escape hell
    handler_path = Path("/tmp/_avito_panic_photo_handler.py")
    handler_path.write_text(
        '''async def _handle_avito_panic_photo(
    session,
    chat_id: str,
    message_id: str,
    item_id,
    user_id,
    content_data,
) -> dict:
    """Client sent panic-full screenshot after we asked — OCR + TG + Avito reply."""
    from sqlalchemy import select
    from app.models import Conversation
    from app.services.faq_rules import clear_avito_panic_await, get_avito_panic_await
    from app.services.panic_decoder import decode_panic_image, diagnosis_for_avito
    from app.services.avito_service import AvitoService
    from app.services.telegram_service import TelegramService
    from app.services.conversation_service import ConversationService

    if not get_avito_panic_await(chat_id):
        return {"status": "ok", "note": "panic await missing"}

    avito = AvitoService()
    tg = TelegramService()
    service = ConversationService(session)
    try:
        raw = await avito.fetch_inbound_image_bytes(
            chat_id,
            message_id=message_id or None,
            content_hint=content_data if isinstance(content_data, dict) else None,
        )
        if not raw:
            clear_avito_panic_await(chat_id)
            msg = (
                "Не получилось скачать фото. Пришлите скрин ещё раз "
                "или скопируйте PanicString текстом."
            )
            _register_bot_message(chat_id, msg)
            await avito.send_message(chat_id, msg)
            return {"status": "ok", "note": "panic image download failed"}

        caption = (
            "🔬 <b>Panic-скрин от клиента</b>\\n"
            f"<code>reply:{chat_id}</code>"
        )
        try:
            await tg.send_photo_to_admins(raw, caption=caption)
        except Exception as e:
            logger.warning("panic_photo_tg_failed", error=str(e))

        reading = "Секунду — читаю скрин panic-full…"
        _register_bot_message(chat_id, reading)
        try:
            await avito.send_message(chat_id, reading)
        except Exception as e:
            logger.warning("panic_photo_reading_failed", error=str(e))

        try:
            html_reply = await decode_panic_image(raw)
        except Exception as e:
            logger.error("panic_photo_ocr_failed", error=str(e))
            html_reply = (
                f"❌ Не разобрал скрин: {e}. "
                "Пришлите более чёткое фото или текст PanicString."
            )

        try:
            await tg.send_to_all_admins(
                "🔬 <b>Расшифровка (Avito)</b>\\n"
                f"<code>reply:{chat_id}</code>\\n\\n" + html_reply
            )
        except Exception as e:
            logger.warning("panic_photo_tg_diag_failed", error=str(e))

        plain = diagnosis_for_avito(html_reply)
        client_text = "Глянул по скрину:\\n\\n" + plain
        if len(client_text) > 990:
            client_text = client_text[:989].rstrip() + "…"

        _register_bot_message(chat_id, client_text)
        await avito.send_message(chat_id, client_text)

        try:
            result = await session.execute(
                select(Conversation).where(Conversation.avito_chat_id == chat_id)
            )
            conv_obj = result.scalar_one_or_none()
            if conv_obj:
                await service._save_message(
                    conversation_id=conv_obj.id,
                    sender_type="USER",
                    sender_id=None,
                    direction="IN",
                    content="[фото panic-full]",
                    message_type="image",
                    avito_message_id=message_id or None,
                )
                await service._save_message(
                    conversation_id=conv_obj.id,
                    sender_type="BOT",
                    sender_id=None,
                    direction="OUT",
                    content=client_text,
                    message_type="text",
                )
                await session.commit()
        except Exception as e:
            logger.warning("panic_photo_save_failed", error=str(e))

        clear_avito_panic_await(chat_id)
        await _clear_human_takeover(session, chat_id)
        logger.info("avito_panic_photo_done", chat_id=chat_id, bytes=len(raw))
        return {"status": "ok", "note": "panic photo decoded", "text": client_text}
    finally:
        try:
            await service.close()
        except Exception:
            pass
        try:
            await avito.close()
        except Exception:
            pass
'''.replace("\\\\n", "\\n"),
        encoding="utf-8",
    )
    # The write_text above: in the ''' string, \\n becomes \n (2 chars) in the file content
    # of handler_path. Then .replace("\\\\n", "\\n") on that content — the content has \n
    # (backslash+n), and we're replacing \\\\n (4 chars in pattern = 2 backslashes + n in
    # actual search string which is \\n = backslash+backslash+n)... this is confusing.
    # Re-read handler from disk and fix captions to use real escapes.
    h = handler_path.read_text(encoding="utf-8")
    # Ensure string literals use \n escapes (backslash-n), not real newlines inside quotes.
    # After ''' write with \\n, file should already have backslash-n. Good.
    wh = must(
        wh,
        '@router.post("/webhook/avito/message")',
        h.rstrip() + "\n\n\n@router.post(\"/webhook/avito/message\")",
        "insert handler",
    )
    wh = must(
        wh,
        '    # Skip non-text messages (system, links, images, calls, item_info, etc.)\n'
        '    if message_type != "text":\n'
        '        logger.info("webhook_skip_non_text", chat_id=chat_id, type=message_type, content=content[:80])\n'
        '        return {"status": "ok", "note": f"skipped {message_type} message"}\n',
        '    # Panic-full screenshot from client (after we asked)\n'
        '    if (message_type or "") in ("image", "photo") and chat_id:\n'
        '        from app.services.faq_rules import get_avito_panic_await\n'
        '        if get_avito_panic_await(chat_id):\n'
        '            if not _should_process(chat_id, message_id, f"panic-img:{message_id}"):\n'
        '                return {"status": "ok", "note": "panic photo dedup"}\n'
        '            result = await _handle_avito_panic_photo(\n'
        '                session,\n'
        '                chat_id,\n'
        '                message_id,\n'
        '                item_id,\n'
        '                user_id,\n'
        '                content_data if isinstance(content_data, dict) else {},\n'
        '            )\n'
        '            return {"status": "ok", "result": result}\n'
        '\n'
        '    # Skip non-text messages (system, links, images, calls, item_info, etc.)\n'
        '    if message_type != "text":\n'
        '        logger.info("webhook_skip_non_text", chat_id=chat_id, type=message_type, content=content[:80])\n'
        '        return {"status": "ok", "note": f"skipped {message_type} message"}\n',
        "image branch",
    )
    WH.write_text(wh, encoding="utf-8")
    print("OK webhook")
else:
    print("webhook already")


# ---------------------------------------------------------------------------
# 7) prompt
# ---------------------------------------------------------------------------
prompt = PROMPT.read_text(encoding="utf-8")
if "пришлите сюда скрин" not in prompt and "по скрину можно подсказать" not in prompt:
    needle = "подскажет отчёт panic-full."
    if needle in prompt:
        prompt = prompt.replace(
            needle,
            needle
            + " После этого предложи прислать скрин panic-full в этот чат — "
            "по скрину можно подсказать вероятную неисправность.",
            1,
        )
        PROMPT.write_text(prompt, encoding="utf-8")
        print("OK prompt")
    else:
        print("WARN prompt needle")
else:
    print("prompt ok")

print("DONE")
