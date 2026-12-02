#!/usr/bin/env python3
"""Don't continue stale on-site intake on new diagnostic questions; reboot cause FAQ."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CS = Path("/root/avito-bot/app/services/conversation_service.py")

faq = FAQ.read_text(encoding="utf-8")
cs = CS.read_text(encoding="utf-8")


def must(text, old, new, label):
    if old not in text:
        raise SystemExit(f"FAIL: {label}\n{old[:200]!r}")
    return text.replace(old, new, 1)


# --- escape helper + use in answer_on_site_repair ---
if "_on_site_should_drop_to_normal" not in faq:
    faq = must(
        faq,
        "def answer_on_site_repair(\n",
        '''_ON_SITE_TOPIC_ESCAPE_RE = re.compile(
    r"из[- ]?за\\s+чего|почему\\s+(?:так|такое|он|оно|это)|"
    r"почем\\w*\\s+быва|какая\\s+причин|в\\s+чем\\s+причин|"
    r"удаленн|panic[- ]?full|журнал\\s+диагност|"
    r"помочь\\s+выясн|выяснить\\s+причин|"
    r"сам\\s+приед|приеду\\s+сам|подъед\\w*\\s+сам|"
    r"лучше\\s+(?:сам\\s+)?приед|самовывоз|"
    r"такой\\s+вопрос|другой\\s+вопрос",
    re.IGNORECASE,
)


def _on_site_should_drop_to_normal(
    message: str,
    last_bot_msg: Optional[str] = None,
) -> bool:
    """New topic / diagnostic / self-visit — don't force выезд intake."""
    t = _t(message or "")
    if not t:
        return False
    if _ON_SITE_TOPIC_ESCAPE_RE.search(t):
        return True
    # After bare price quote: continue intake only if client confirms visit
    if _on_site_price_offered(last_bot_msg):
        if ON_SITE_AGREE_RE.match(t.strip()):
            return False
        if _wants_on_site_master(message):
            return False
        if ON_SITE_REPAIR_RE.search(t):
            return False
        return True
    return False


def answer_on_site_repair(
''',
        "escape helper",
    )

    faq = must(
        faq,
        '    """On-site repair: price quote and master call intake. Returns {text, notify_admin}."""\n'
        "    if _on_site_flow_completed(history):\n"
        "        return None\n"
        "\n"
        "    lb = _t(last_bot_msg or \"\")\n"
        "    in_flow = on_site_repair_in_conversation(history, message, last_bot_msg)\n"
        "\n"
        "    if in_flow:\n",
        '    """On-site repair: price quote and master call intake. Returns {text, notify_admin}."""\n'
        "    if _on_site_flow_completed(history):\n"
        "        return None\n"
        "\n"
        "    lb = _t(last_bot_msg or \"\")\n"
        "    in_flow = on_site_repair_in_conversation(history, message, last_bot_msg)\n"
        "\n"
        "    if in_flow and _on_site_should_drop_to_normal(message, last_bot_msg):\n"
        "        return None\n"
        "\n"
        "    if in_flow:\n",
        "wire escape",
    )

# reboot in complex on-site
old_complex = (
    '    r"не\\s+включа|не\\s+заряжа|boot\\s*loop|"\n'
)
if "перезагруз" not in faq[
    faq.find("COMPLEX_ON_SITE_RE") : faq.find("COMPLEX_ON_SITE_RE") + 500
]:
    faq = must(
        faq,
        '    r"не\\s+включа|не\\s+заряжа|boot\\s*loop|"\n',
        '    r"не\\s+включа|не\\s+заряжа|boot\\s*loop|"\n'
        '    r"перезагруз|ребут|сам\\w*\\s+уход|уходит\\s+в\\s+перезагруз|"\n',
        "complex reboot",
    )

# --- general reboot cause FAQ (with panic photo ask) ---
if "def answer_reboot_cause_question" not in faq:
    # insert before answer_flex_reboot_question
    block = '''
REBOOT_CAUSE_Q_RE = re.compile(
    r"(?:перезагруз|ребут|boot\\s*loop|сам\\w*\\s+уход|уходит\\s+в\\s+перезагруз)"
    r".{0,50}(?:из[- ]?за|почему|причин|быва)|"
    r"(?:из[- ]?за\\s+чего|почему|причин\\w*|почем\\w*\\s+быва).{0,50}"
    r"(?:перезагруз|ребут|такое)|"
    r"из[- ]?за\\s+чего\\s+такое\\s+быва|"
    r"(?:помочь\\s+)?выяснить\\s+причин|"
    r"удаленн\\w*.{0,40}(?:диагност|причин|выясн|помо)"
    r"|можно\\s+ли\\s+удаленн",
    re.IGNORECASE,
)

REBOOT_CAUSE_REPLY = (
    "Причин может быть несколько: неисправный шлейф или один из компонентов "
    "на нём (например, микрофон), проблемы с аккумулятором или разъёмом, "
    "либо дефект на материнской плате. Точнее подскажет журнал диагностики — "
    "подскажет отчёт panic-full. "
    + PANIC_PHOTO_ASK_LINE
)

REBOOT_REMOTE_REPLY = (
    "Частично — по файлу panic-full из журнала диагностики можно предположить "
    "вероятную причину. Точный диагноз всё равно ставится после осмотра. "
    + PANIC_PHOTO_ASK_LINE
)


def answer_reboot_cause_question(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """Почему сам перезагружается / можно ли выяснить удалённо — + просьба скрина panic."""
    msg = _t(message)
    if not msg or len(msg) > 280:
        return None
    remote = bool(
        re.search(r"удаленн|дистанцион|без\\s+визит|по\\s+фото|по\\s+скрину", msg)
    )
    if remote and (
        re.search(r"причин|диагност|выясн|помо|panic", msg)
        or _last_bot_mentioned_panic_full(history)
        or any(
            re.search(r"перезагруз|panic-full|журнал", _t(m.get("content") or ""))
            for m in reversed(history or [])
            if m.get("role") == "assistant"
            for _ in [0]
        )
    ):
        # remote ask after reboot talk
        for m in reversed(history or []):
            if m.get("role") != "assistant":
                continue
            if re.search(r"перезагруз|panic-full|причин может быть", _t(m.get("content") or "")):
                return REBOOT_REMOTE_REPLY
            break
        if re.search(r"перезагруз|panic|диагност", msg):
            return REBOOT_REMOTE_REPLY

    if not REBOOT_CAUSE_Q_RE.search(msg):
        # bare reboot symptom after we already talked? skip — let flex/LLM handle
        if re.search(r"перезагруз|ребут|сам\\w*\\s+уход", msg) and re.search(
            r"из[- ]?за|почему|причин|быва", msg
        ):
            return REBOOT_CAUSE_REPLY
        return None
    if remote:
        return REBOOT_REMOTE_REPLY
    return REBOOT_CAUSE_REPLY


'''
    faq = must(
        faq,
        "def answer_flex_reboot_question(\n",
        block + "def answer_flex_reboot_question(\n",
        "reboot cause faq",
    )

FAQ.write_text(faq, encoding="utf-8")
print("OK faq")

# --- conversation_service import + wire ---
if "answer_reboot_cause_question" not in cs:
    cs = must(
        cs,
        "    answer_flex_reboot_question,\n"
        "    answer_panic_full_how_to,\n",
        "    answer_flex_reboot_question,\n"
        "    answer_reboot_cause_question,\n"
        "    answer_panic_full_how_to,\n",
        "cs import",
    )
    cs = must(
        cs,
        "        # --- Где смотреть panic-full (после ответа про перезагрузки) ---\n"
        "        panic_how = answer_panic_full_how_to(current_message, history)\n"
        "        if panic_how:\n"
        '            return {"text": f"{greeting_prefix}{panic_how}"}\n'
        "\n"
        "        # --- Шлейф и цикличные перезагрузки / panic-full ---\n"
        "        flex_reboot = answer_flex_reboot_question(\n"
        "            current_message, title=title, description=description\n"
        "        )\n"
        "        if flex_reboot:\n"
        '            return {"text": f"{greeting_prefix}{flex_reboot}"}\n',
        "        # --- Почему перезагружается / удалённая диагностика ---\n"
        "        reboot_cause = answer_reboot_cause_question(\n"
        "            current_message, history=history\n"
        "        )\n"
        "        if reboot_cause:\n"
        '            return {"text": f"{greeting_prefix}{reboot_cause}"}\n'
        "\n"
        "        # --- Где смотреть panic-full (после ответа про перезагрузки) ---\n"
        "        panic_how = answer_panic_full_how_to(current_message, history)\n"
        "        if panic_how:\n"
        '            return {"text": f"{greeting_prefix}{panic_how}"}\n'
        "\n"
        "        # --- Шлейф и цикличные перезагрузки / panic-full ---\n"
        "        flex_reboot = answer_flex_reboot_question(\n"
        "            current_message, title=title, description=description\n"
        "        )\n"
        "        if flex_reboot:\n"
        '            return {"text": f"{greeting_prefix}{flex_reboot}"}\n',
        "cs wire reboot",
    )
    CS.write_text(cs, encoding="utf-8")
    print("OK cs")
else:
    print("cs already")

print("DONE")
