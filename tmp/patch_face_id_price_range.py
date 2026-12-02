#!/usr/bin/env python3
"""Face ID repair: give price range ~10000 (6000–12000), not refuse."""
from pathlib import Path

ROOT = Path("/root/avito-bot")
faq = ROOT / "app/services/faq_rules.py"
ft = faq.read_text(encoding="utf-8")

# --- Replace final text to include range ---
old_final = '''def _face_id_final_text(model_str: Optional[str]) -> str:
    flex = _face_id_iphone16_flex_note(model_str)
    return (
        "Спасибо за ответы. Точную стоимость восстановления Face ID можно назвать "
        "только после диагностики — на основе переписки сумму не называем: вариантов десятки, "
        "и выдумывать цену было бы неправильно. Причины отказа бывают разные; иногда восстановить "
        "невозможно — тогда помогает только замена платы вместе с комплектом родных шлейфов Face ID."
        f"{flex} "
        "Приезжайте — осмотрим, прочитаем данные с датчиков, проверим, считаются ли они, "
        "живая ли инфракрасная камера и другие важные компоненты; определим неисправность "
        "и назовём цену и сроки ремонта. "
        "Важно: на iOS 26 при включённой «Защите от украденного устройства» (она включена по умолчанию) "
        "диагностика через компьютер затруднена — телефон может не определиться для считывания данных. "
        "Для отключения этой функции как раз нужен рабочий Face ID, поэтому заранее сделайте резервную копию: "
        "для ремонта, скорее всего, потребуется прошить устройство «под ноль» и отключить эту защиту."
    )
'''

new_final = '''FACE_ID_PRICE_RANGE_REPLY = (
    "В среднем восстановление Face ID обходится около 10 000 ₽ — "
    "обычно в диапазоне от 6 000 до 12 000 ₽, смотря какая модель "
    "и что именно нужно исправить, чтобы функция снова заработала. "
    "Точную сумму назовём после диагностики."
)

FACE_ID_PRICE_RANGE_RE = re.compile(
    r"(?:сколько\\s+сто|какая\\s+(?:цен|сумм)|почем|почём|"
    r"диапазон|ориентир|вилка|"
    r"примерно\\s+(?:скольк|цен)|хотя\\s+бы\\s+(?:диапазон|цен|сумм|ориентир)|"
    r"в\\s+какую\\s+цен|от\\s+скольк|бюджет|"
    r"по\\s+деньгам|по\\s+стоимост)",
    re.IGNORECASE,
)


def _face_id_price_range_text(model_str: Optional[str] = None) -> str:
    flex = _face_id_iphone16_flex_note(model_str)
    return FACE_ID_PRICE_RANGE_REPLY + (flex or "")


def answer_face_id_price_range(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
    title: str = "",
) -> Optional[str]:
    """«Сколько стоит / диапазон цен» по ремонту Face ID — даём ориентир 6–12 тыс."""
    t = _t(message)
    if not FACE_ID_PRICE_RANGE_RE.search(t):
        return None
    # Не перехватывать «сколько стоит шлейф с Face ID» — отдельный flex-flow
    if FACE_ID_FLEX_PRICE_RE.search(t):
        return None
    in_ctx = (
        _has_face_id_topic(t)
        or face_id_in_conversation(history, message)
        or _has_face_id_topic(title or "")
        or bool(
            re.search(
                r"ремонт.*face|face.*ремонт|выезд.*face|face\\s*id",
                _t(title or ""),
                re.I,
            )
        )
    )
    if not in_ctx:
        # Последние реплики бота уже про Face ID repair
        for m in reversed(history or []):
            if m.get("role") != "assistant":
                continue
            c = _t(m.get("content") or "")
            if "face id" in c and (
                "диагностик" in c
                or "восстановлен" in c
                or "10 000" in c
                or "фронтальная" in c
            ):
                in_ctx = True
            break
    if not in_ctx:
        return None
    hist_texts = [
        (m.get("content") or "")
        for m in (history or [])
        if m.get("role") == "user"
    ]
    model_str = _extract_iphone_model_str(message, title, *hist_texts)
    return _face_id_price_range_text(model_str)


def _face_id_final_text(model_str: Optional[str]) -> str:
    flex = _face_id_iphone16_flex_note(model_str)
    return (
        "Спасибо за ответы. "
        f"{FACE_ID_PRICE_RANGE_REPLY}"
        " Причины отказа бывают разные; иногда восстановить "
        "невозможно — тогда помогает только замена платы вместе с комплектом родных шлейфов Face ID."
        f"{flex} "
        "Приезжайте — осмотрим, прочитаем данные с датчиков, проверим, считаются ли они, "
        "живая ли инфракрасная камера и другие важные компоненты; определим неисправность "
        "и назовём точную цену и сроки ремонта. "
        "Важно: на iOS 26 при включённой «Защите от украденного устройства» (она включена по умолчанию) "
        "диагностика через компьютер затруднена — телефон может не определиться для считывания данных. "
        "Для отключения этой функции как раз нужен рабочий Face ID, поэтому заранее сделайте резервную копию: "
        "для ремонта, скорее всего, потребуется прошить устройство «под ноль» и отключить эту защиту."
    )
'''

if "FACE_ID_PRICE_RANGE_REPLY" not in ft:
    if old_final not in ft:
        raise SystemExit("final text block not found")
    ft = ft.replace(old_final, new_final, 1)
    print("OK final + price range fn")
else:
    print("SKIP final")

# Update flow_completed marker — old text had "только после диагностики"
old_done = '''def _face_id_flow_completed(history: Optional[List[Dict[str, Any]]]) -> bool:
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        c = (msg.get("content") or "").lower()
        if "face id" in c and "только после диагностики" in c:
            return True
    return False
'''
new_done = '''def _face_id_flow_completed(history: Optional[List[Dict[str, Any]]]) -> bool:
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        c = (msg.get("content") or "").lower()
        if "face id" not in c:
            continue
        if (
            "только после диагностики" in c
            or "от 6 000 до 12 000" in c
            or "около 10 000" in c
        ):
            # Финальный блок или уже озвученный диапазон после опроса
            if (
                "спасибо за ответы" in c
                or "приезжайте" in c
                or "прочитаем данные" in c
            ):
                return True
    return False
'''
if "от 6 000 до 12 000" not in ft.split("def _face_id_flow_completed")[1][:500]:
    if old_done not in ft:
        raise SystemExit("flow_completed not found")
    ft = ft.replace(old_done, new_done, 1)
    print("OK flow_completed")
else:
    print("SKIP flow_completed")

faq.write_text(ft, encoding="utf-8")

# --- conversation_service: import + wire ---
cs = ROOT / "app/services/conversation_service.py"
ct = cs.read_text(encoding="utf-8")

if "answer_face_id_price_range" not in ct:
    old_imp = "    answer_face_id_flex_price_question,\n"
    if old_imp not in ct:
        # try other import style
        old_imp2 = "answer_face_id_flex_price_question,\n"
        if old_imp2 not in ct:
            raise SystemExit("import face_id_flex not found")
        ct = ct.replace(
            old_imp2,
            "answer_face_id_flex_price_question,\n    answer_face_id_price_range,\n",
            1,
        )
    else:
        ct = ct.replace(
            old_imp,
            "    answer_face_id_flex_price_question,\n"
            "    answer_face_id_price_range,\n",
            1,
        )
    print("OK import")
else:
    print("SKIP import")

# Add method and wire before repair response
method = '''
    async def _try_face_id_price_range_response(
        self,
        current_message: str,
        history,
        title: str = "",
        greeting_prefix: str = "",
    ):
        """«Диапазон / сколько стоит ремонт Face ID» → ориентир 6–12 тыс."""
        reply = answer_face_id_price_range(
            current_message, history, title=title
        )
        if not reply:
            return None
        return {"text": f"{greeting_prefix}{reply}"}

'''

if "_try_face_id_price_range_response" not in ct:
    anchor = "    async def _try_face_id_flex_price_response("
    if anchor not in ct:
        raise SystemExit("flex price method not found")
    ct = ct.replace(anchor, method + anchor, 1)
    print("OK method")
else:
    print("SKIP method")

old_wire = '''        face_id_flex_price_reply = await self._try_face_id_flex_price_response(
'''
# Find exact wire block
wire_old = '''        face_id_flex_price_reply = await self._try_face_id_flex_price_response(
'''
# Read nearby - need full block. Insert price range AFTER flex, BEFORE repair
if "face_id_price_range_reply" not in ct:
    idx = ct.find("face_id_flex_price_reply = await self._try_face_id_flex_price_response")
    if idx < 0:
        raise SystemExit("wire flex not found")
    # find return face_id_flex then face_id_reply
    marker = "        if face_id_flex_price_reply:\n            return face_id_flex_price_reply\n\n        face_id_reply = await self._try_face_id_repair_response("
    insert = (
        "        if face_id_flex_price_reply:\n"
        "            return face_id_flex_price_reply\n\n"
        "        face_id_price_range_reply = await self._try_face_id_price_range_response(\n"
        "            current_message,\n"
        "            history,\n"
        "            title=title,\n"
        "            greeting_prefix=greeting_prefix,\n"
        "        )\n"
        "        if face_id_price_range_reply:\n"
        "            return face_id_price_range_reply\n\n"
        "        face_id_reply = await self._try_face_id_repair_response("
    )
    if marker not in ct:
        # try without blank line
        marker2 = "        if face_id_flex_price_reply:\n            return face_id_flex_price_reply\n\n        face_id_reply ="
        if marker2 not in ct:
            raise SystemExit(f"wire marker not found near {ct[idx:idx+200]!r}")
        ct = ct.replace(
            marker2,
            "        if face_id_flex_price_reply:\n"
            "            return face_id_flex_price_reply\n\n"
            "        face_id_price_range_reply = await self._try_face_id_price_range_response(\n"
            "            current_message,\n"
            "            history,\n"
            "            title=title,\n"
            "            greeting_prefix=greeting_prefix,\n"
            "        )\n"
            "        if face_id_price_range_reply:\n"
            "            return face_id_price_range_reply\n\n"
            "        face_id_reply =",
            1,
        )
        print("OK wire soft")
    else:
        ct = ct.replace(marker, insert, 1)
        print("OK wire")
else:
    print("SKIP wire")

cs.write_text(ct, encoding="utf-8")

# --- llm_prompts ---
lp = ROOT / "app/services/llm_prompts.py"
lt = lp.read_text(encoding="utf-8")
old_p = '''После ответов: точную стоимость — только после диагностики; вариантов десятки; иногда нужна замена платы с родными шлейфами Face ID.
iPhone 16: замена шлейфа фронтальной камеры (Face ID) — ориентир 15 000 ₽; 16 Pro — 18 000 ₽; 16 Pro Max — 20 000 ₽ (если нужна именно замена шлейфа).
Пригласи на диагностику. Предупреди про iOS 26 и «Защиту от украденного устройства» — нужен бэкап, возможна прошивка «под ноль».
НЕ называй точную сумму ремонта Face ID до диагностики (кроме ориентиров iPhone 16 выше).
'''
new_p = '''После ответов / на вопрос про цену или диапазон: говори ориентир —
в среднем около 10 000 ₽, обычно от 6 000 до 12 000 ₽ в зависимости от модели
и того, что нужно исправить, чтобы Face ID снова заработал.
Точную сумму — после диагностики. Иногда нужна замена платы с родными шлейфами Face ID.
iPhone 16: замена шлейфа фронтальной камеры (Face ID) — ориентир 15 000 ₽; 16 Pro — 18 000 ₽; 16 Pro Max — 20 000 ₽ (если нужна именно замена шлейфа).
Пригласи на диагностику. Предупреди про iOS 26 и «Защиту от украденного устройства» — нужен бэкап, возможна прошивка «под ноль».
НЕ отказывайся называть диапазон («не могу сказать даже примерно» — запрещено).
НЕ выдумывай точную сумму до диагностики сверх ориентира 6–12 тыс. / ~10 тыс.
'''
if "от 6 000 до 12 000" not in lt:
    if old_p not in lt:
        raise SystemExit("llm prompt face id block not found")
    lt = lt.replace(old_p, new_p, 1)
    lp.write_text(lt, encoding="utf-8")
    print("OK prompt")
else:
    print("SKIP prompt")

print("DONE")
