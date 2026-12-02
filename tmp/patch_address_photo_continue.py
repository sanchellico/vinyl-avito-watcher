#!/usr/bin/env python3
"""After address photo — continue with door tip + programmer; don't go silent."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: expected 1, got {text.count(old)}")
    path.write_text(text.replace(old, new), encoding="utf-8")
    print(f"OK {label}")


must_replace(
    FAQ,
    '''ADDRESS_IMAGE_PATH = "/app/data/office_address.jpg"
ADDRESS_IMAGE_FOLLOWUP_TEXT = "Вот ориентир по адресу:"
''',
    '''ADDRESS_IMAGE_PATH = "/app/data/office_address.jpg"
ADDRESS_IMAGE_FOLLOWUP_TEXT = "Вот ориентир по адресу:"

ADDRESS_AFTER_PHOTO_TEXT = (
    "Если будете подъезжать — напишите заранее, подскажу по двери на месте."
)
''',
    "faq_after_photo_text",
)

must_replace(
    CONV,
    '''    ADDRESS_IMAGE_PATH,
    ADDRESS_IMAGE_FOLLOWUP_TEXT,
    ADDRESS_SPB_PHOTO_HOLD,
''',
    '''    ADDRESS_IMAGE_PATH,
    ADDRESS_IMAGE_FOLLOWUP_TEXT,
    ADDRESS_AFTER_PHOTO_TEXT,
    ADDRESS_SPB_PHOTO_HOLD,
    PROGRAMMER_FOLLOWUP_TEXT,
    PROGRAMMER_IMAGE_PATH,
''',
    "conv_imports",
)

must_replace(
    CONV,
    '''        spb_follow = answer_address_spb_followup(current_message, history)
        if spb_follow == "__ADDRESS_PHOTO__":
            from pathlib import Path as _Path
            if _Path(ADDRESS_IMAGE_PATH).is_file():
                return {
                    "text": f"{greeting_prefix}{ADDRESS_IMAGE_FOLLOWUP_TEXT}",
                    "after_send": [
                        {"type": "image", "path": ADDRESS_IMAGE_PATH},
                    ],
                }
            await self.telegram.send_to_all_admins(
                f"\\U0001F4CD <b>Адрес — нужно фото</b>\\n\\n"
                f"Клиент подтвердил, что в СПб, а файла "
                f"<code>{ADDRESS_IMAGE_PATH}</code> нет.\\n\\n"
                f"\\U0001F464 {client_name}\\n"
                f"\\U0001F4E6 {title or 'Не указан'}\\n"
                f"\\U0001F4AC {(current_message or '')[:200]}"
                f"\\n\\n<code>reply:{avito_chat_id}</code>"
            )
            return {"text": f"{greeting_prefix}{ADDRESS_SPB_PHOTO_HOLD}"}
''',
    '''        spb_follow = answer_address_spb_followup(current_message, history)
        if spb_follow == "__ADDRESS_PHOTO__":
            from pathlib import Path as _Path
            after: list = []
            if _Path(ADDRESS_IMAGE_PATH).is_file():
                after.append({"type": "image", "path": ADDRESS_IMAGE_PATH})
                after.append(
                    {"type": "text", "content": ADDRESS_AFTER_PHOTO_TEXT}
                )
            else:
                await self.telegram.send_to_all_admins(
                    f"\\U0001F4CD <b>Адрес — нужно фото</b>\\n\\n"
                    f"Клиент подтвердил, что в СПб, а файла "
                    f"<code>{ADDRESS_IMAGE_PATH}</code> нет.\\n\\n"
                    f"\\U0001F464 {client_name}\\n"
                    f"\\U0001F4E6 {title or 'Не указан'}\\n"
                    f"\\U0001F4AC {(current_message or '')[:200]}"
                    f"\\n\\n<code>reply:{avito_chat_id}</code>"
                )
            # Не замолкать: дальше программатор (как после ответа про самовывоз)
            if _Path(PROGRAMMER_IMAGE_PATH).is_file():
                after.append(
                    {"type": "text", "content": PROGRAMMER_FOLLOWUP_TEXT}
                )
                after.append(
                    {"type": "image", "path": PROGRAMMER_IMAGE_PATH}
                )
            if after and _Path(ADDRESS_IMAGE_PATH).is_file():
                return {
                    "text": f"{greeting_prefix}{ADDRESS_IMAGE_FOLLOWUP_TEXT}",
                    "after_send": after,
                }
            if after:
                # Нет фото адреса — hold + всё равно программатор
                return {
                    "text": f"{greeting_prefix}{ADDRESS_SPB_PHOTO_HOLD}",
                    "after_send": after,
                }
            return {"text": f"{greeting_prefix}{ADDRESS_SPB_PHOTO_HOLD}"}
''',
    "conv_spb_continue",
)

print("DONE")
