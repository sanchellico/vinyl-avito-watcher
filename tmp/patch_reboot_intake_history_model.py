#!/usr/bin/env python3
"""Reboot intake: use model from history; never re-ask if already known."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
t = FAQ.read_text(encoding="utf-8")

old = '''_REBOOT_ASK_MODEL_VARIANTS = (
    "Давайте разберёмся. Для начала напишите модель iPhone — "
    "дальше скажу, что смотреть в отчёте.",
    "Ок, по перезагрузкам можно копнуть. Какая модель у аппарата?",
    "Сделаем по шагам. Напишите модель iPhone (например 11 или 13 Pro Max).",
    "Понял симптом. Киньте модель устройства — от неё зависит расшифровка лога.",
)
'''
new = '''_REBOOT_ASK_MODEL_VARIANTS = (
    "Ок, по перезагрузкам можно копнуть. Какая модель у аппарата?",
    "Сделаем по шагам. Напишите модель iPhone (например 11 или 13 Pro Max).",
    "Понял симптом. Киньте модель устройства — от неё зависит расшифровка лога.",
    "Чтобы не гадать по железу — какая именно модель iPhone?",
)
'''
if old not in t:
    raise SystemExit("ASK variants not found")
t = t.replace(old, new, 1)
print("OK ask variants")

old_fn = '''def answer_reboot_intake(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    # Живой вход в разбор ребута: модель → panic, без канцелярского копипаста.
    msg = _t(message or "")
    if not msg or len(msg) > 280:
        return None

    from app.services.panic_decoder import extract_model_hint_from_text

    model = extract_model_hint_from_text(message or "")
    asked_model = _recent_bot_asked_reboot_model(history)
    reboot_ctx = bool(
        re.search(
            r"перезагруз|перезапуск|ребут|reboot|boot\\s*loop|"
            r"каждые\\s+\\d+\\s*мин|сам\\w*\\s+перезагруж|"
            r"уходит\\s+в\\s+перезапуск|цикл\\w*\\s+перезагруз",
            msg,
        )
    ) or any(
        re.search(
            r"перезагруз|ребут|panic-full|разбер|модель iphone|какая модель",
            _t(m.get("content") or ""),
        )
        for m in (history or [])[-8:]
    )

    # Client sent only model after we asked
    if asked_model and model and not re.search(r"panic|скрин|аналитик|3u", msg):
        ask = pick_panic_photo_ask_line()
        # lower first letter of ask when embedded mid-sentence variants use {ask}
        body = random.choice(_REBOOT_GOT_MODEL_VARIANTS).format(
            model=model.strip(),
            ask=ask[0].lower() + ask[1:] if ask else ask,
        )
        return body

    # Bare symptom / problem statement without model
    symptom = bool(
        re.search(
            r"перезагруз|перезапуск|ребут|reboot|boot\\s*loop|"
            r"уходит\\s+в\\s+перезапуск|каждые\\s+\\d+\\s*мин|"
            r"сам\\w*\\s+перезагруж|постоянно\\s+перезагруж|"
            r"трабл|проблем\\w*.{0,40}(?:iphone|айфон)|"
            r"не\\s+работает.{0,20}(?:iphone|айфон)",
            msg,
        )
    )
    if not symptom:
        return None
    # Don't steal detailed FAQ (почему/из-за) — those have their own pick_* replies
    if REBOOT_CAUSE_Q_RE.search(msg) and re.search(r"почему|из[- ]?за|причин", msg):
        return None
    if model:
        ask = pick_panic_photo_ask_line()
        return random.choice(_REBOOT_GOT_MODEL_VARIANTS).format(
            model=model.strip(),
            ask=ask[0].lower() + ask[1:] if ask else ask,
        )
    return random.choice(_REBOOT_ASK_MODEL_VARIANTS)
'''

new_fn = '''def _model_from_history(
    history: Optional[List[Dict[str, Any]]] = None,
) -> str:
    """Последняя названная клиентом (или подтверждённая ботом) модель iPhone."""
    from app.services.panic_decoder import extract_model_hint_from_text

    for m in reversed(history or []):
        role = m.get("role") or ""
        content = m.get("content") or ""
        if role == "user":
            hint = extract_model_hint_from_text(content)
            if hint:
                return hint.strip()
        if role == "assistant":
            # «Понял, iPhone 11 Pro Max…» / «Принял, 13 Pro…»
            if re.search(
                r"понял|принял|отлично|хорошо|модель\\s+вы\\s+уже",
                _t(content),
            ):
                hint = extract_model_hint_from_text(content)
                if hint:
                    return hint.strip()
    return ""


def _bot_asked_reboot_symptom(
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    for m in reversed(history or []):
        if m.get("role") != "assistant":
            continue
        c = _t(m.get("content") or "")
        return bool(
            re.search(
                r"что\\s+с\\s+ним|уходит\\s+в\\s+перезагруз|"
                r"что\\s+происходит|какой\\s+симптом|что\\s+слома",
                c,
            )
        )
    return False


def answer_reboot_intake(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    # Живой вход в разбор ребута: модель → panic, без канцелярского копипаста.
    msg = _t(message or "")
    if not msg or len(msg) > 280:
        return None

    from app.services.panic_decoder import extract_model_hint_from_text

    model = extract_model_hint_from_text(message or "") or _model_from_history(
        history
    )
    asked_model = _recent_bot_asked_reboot_model(history)
    reboot_ctx = bool(
        re.search(
            r"перезагруз|перезапуск|ребут|reboot|boot\\s*loop|"
            r"каждые\\s+\\d+\\s*мин|сам\\w*\\s+перезагруж|"
            r"уходит\\s+в\\s+перезапуск|цикл\\w*\\s+перезагруз|"
            r"цикличн\\w*\\s+перезагруз|посто\\w*\\s+циклич",
            msg,
        )
    ) or any(
        re.search(
            r"перезагруз|ребут|panic-full|разбер|модель iphone|какая модель|"
            r"уходит\\s+в\\s+перезагруз",
            _t(m.get("content") or ""),
        )
        for m in (history or [])[-8:]
    )

    def _panic_ask_for(model_s: str) -> str:
        ask = pick_panic_photo_ask_line()
        return random.choice(_REBOOT_GOT_MODEL_VARIANTS).format(
            model=model_s.strip(),
            ask=ask[0].lower() + ask[1:] if ask else ask,
        )

    # Client sent only model after we asked
    if asked_model and model and not re.search(r"panic|скрин|аналитик|3u", msg):
        return _panic_ask_for(model)

    # Bare symptom / problem statement
    symptom = bool(
        re.search(
            r"перезагруз|перезапуск|ребут|reboot|boot\\s*loop|"
            r"уходит\\s+в\\s+перезапуск|каждые\\s+\\d+\\s*мин|"
            r"сам\\w*\\s+перезагруж|постоянно\\s+перезагруж|"
            r"посто\\w*\\s+циклич|цикличн\\w*\\s+перезагруз|"
            r"трабл|проблем\\w*.{0,40}(?:iphone|айфон)|"
            r"не\\s+работает.{0,20}(?:iphone|айфон)",
            msg,
        )
    )
    # «Да» после вопроса бота «уходит в перезагрузку?»
    confirm = bool(
        re.match(r"^(?:да|ага|угу|yes|именно|так)[.!]?\s*$", msg)
    )
    if confirm and model and (_bot_asked_reboot_symptom(history) or reboot_ctx):
        return _panic_ask_for(model)

    if not symptom:
        return None
    # Don't steal detailed FAQ (почему/из-за) — those have their own pick_* replies
    if REBOOT_CAUSE_Q_RE.search(msg) and re.search(r"почему|из[- ]?за|причин", msg):
        return None
    if model:
        return _panic_ask_for(model)
    return random.choice(_REBOOT_ASK_MODEL_VARIANTS)
'''

if old_fn not in t:
    raise SystemExit("answer_reboot_intake block not found")
t = t.replace(old_fn, new_fn, 1)
FAQ.write_text(t, encoding="utf-8")
print("OK answer_reboot_intake")
print("DONE")
