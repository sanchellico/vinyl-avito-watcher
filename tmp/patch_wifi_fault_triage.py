#!/usr/bin/env python3
"""Wi-Fi triage: weak signal/AP vs gray Settings toggle (antenna vs motherboard)."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")
CS = Path("/root/avito-bot/app/services/conversation_service.py")

faq = FAQ.read_text(encoding="utf-8")
prompt = PROMPT.read_text(encoding="utf-8")
cs = CS.read_text(encoding="utf-8")


def must(text, old, new, label):
    if old not in text:
        raise SystemExit(f"FAIL: {label}")
    return text.replace(old, new, 1)


INSERT = r'''
# --- Wi‑Fi triage: слабый сигнал / точка vs серый переключатель (плата) ---
WIFI_FAULT_CLARIFY_MARKER = "переключатель wi"
WIFI_FAULT_CLARIFY_ASK = (
    "Уточните по Wi‑Fi: у вас просто слабый сигнал / не подключается к точке доступа, "
    "или переключатель Wi‑Fi в настройках стал серым и его нельзя включить? "
    "Это две разные неисправности."
)

WIFI_FAULT_WEAK_REPLY = (
    "Если сигнал слабый или не цепляется к точке доступа, а переключатель в настройках "
    "обычный (не серый) — чаще виноваты антенны / шлейфы антенн, а не сразу материнская плата. "
    "После осмотра обычно понятно, хватит ли замены шлейфа/антенны. "
    "Материнскую плату в таком случае сразу не списываем."
)

WIFI_FAULT_GRAY_REPLY = (
    "Если переключатель Wi‑Fi в Настройках серый и включить его нельзя — это уже серьёзнее: "
    "как правило неисправность на материнской плате, ремонт может выйти в кругленькую сумму. "
    "Точную причину и смету скажем только после диагностики — цифру «от балды» не назову."
)

_WIFI_MENTION_RE = re.compile(
    r"вай[\s-]?фай|wi[\s-]?fi|\bwifi\b|\bwlan\b",
    re.IGNORECASE,
)

_WIFI_FAULT_HINT_RE = re.compile(
    r"не\s+работ|не\s+ловит|перестал|пропал|отказ|глюч|барахл|"
    r"не\s+включа|не\s+цепля|не\s+подключ|нет\s+(?:вай|wi)|"
    r"слаб\w*\s+сигнал|серый|серым|серая|неисправн|сломан|"
    r"проблем\w*.{0,20}(?:вай|wi|wifi)|(?:вай|wi|wifi).{0,20}проблем",
    re.IGNORECASE,
)

_WIFI_GRAY_TOGGLE_RE = re.compile(
    r"сер(?:ый|ым|ая|ое).{0,40}(?:переключ|тумблер|кнопк|wi|вай|wifi)|"
    r"(?:переключ|тумблер).{0,40}сер(?:ый|ым|ая|ое)|"
    r"серый\s+(?:и\s+)?не\s+(?:получа|можн|уда|включ)|"
    r"не\s+(?:получа|можн|уда).{0,25}включ.{0,30}(?:вай|wi|wifi|переключ)|"
    r"(?:вай|wi|wifi).{0,30}(?:серый|неактивн|заблок)|"
    r"нельзя\s+включ|включ\w*\s+нельзя|"
    r"не\s+нажимаетс|не\s+тапа",
    re.IGNORECASE,
)

_WIFI_WEAK_SIGNAL_RE = re.compile(
    r"слаб\w*\s+сигнал|плох\w*\s+(?:ловит|сигнал)|"
    r"не\s+подключ\w*\s+(?:к\s+)?(?:точк|сети|роутер|wifi|вай)|"
    r"не\s+цепля|не\s+ловит\s+(?:точк|сети|вай|wi)|"
    r"точк\w*\s+доступ|к\s+точк|"
    r"сети\s+вид\w*|видит\s+сети|"
    r"не\s+коннект|разрывает\s+связь|отваливается",
    re.IGNORECASE,
)


def _last_bot_asked_wifi_fault_clarify(
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        c = _t(msg.get("content") or "")
        return WIFI_FAULT_CLARIFY_MARKER in c or "две разные неисправности" in c
    return False


def is_wifi_fault_context(
    message: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    t = _t(message or "")
    if _WIFI_MENTION_RE.search(t) and _WIFI_FAULT_HINT_RE.search(t):
        return True
    if _last_bot_asked_wifi_fault_clarify(history):
        if _WIFI_MENTION_RE.search(t):
            return True
        if re.search(
            r"сер(?:ый|ым|ая)|слаб|точк|сигнал|переключ|подключ|не\s+включ|антенн|плат",
            t,
        ):
            return True
    if _WIFI_MENTION_RE.search(t):
        for m in reversed(history or []):
            if m.get("role") != "assistant":
                continue
            c = _t(m.get("content") or "")
            if (
                "разбито ли что-то ещё" in c
                or "рамка/корпус погнут" in c
                or "всё ли работает" in c
                or "все ли работает" in c
            ):
                return True
            break
    return False


def answer_wifi_fault_triage(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """Слабый сигнал/точка vs серый переключатель Wi‑Fi — разные ремонты."""
    msg = message or ""
    t = _t(msg)
    if not t:
        return None

    awaiting = _last_bot_asked_wifi_fault_clarify(history)
    if awaiting:
        if len(t) > 400:
            return None
        gray = bool(
            _WIFI_GRAY_TOGGLE_RE.search(t)
            or re.search(r"\bсер(?:ый|ым|ая|ое)\b|не\s+включ|нельзя|неактив|переключ", t)
        )
        weak = bool(
            _WIFI_WEAK_SIGNAL_RE.search(t)
            or re.search(r"слаб|точк|сигнал|подключ|цепля|антенн", t)
        )
        if gray and not weak:
            return WIFI_FAULT_GRAY_REPLY
        if weak and not gray:
            return WIFI_FAULT_WEAK_REPLY
        if gray and weak:
            # «серый» важнее при смешанном ответе после нашего вопроса
            if re.search(r"сер(?:ый|ым|ая)|переключ|не\s+включ", t):
                return WIFI_FAULT_GRAY_REPLY
            return WIFI_FAULT_WEAK_REPLY
        if re.search(r"плат|материнск|дорог|сложн", t):
            return WIFI_FAULT_GRAY_REPLY
        return WIFI_FAULT_CLARIFY_ASK

    if not is_wifi_fault_context(msg, history):
        return None

    # Сообщение в основном про стёкла/удар — glass_damage сам допишет уточнение
    if re.search(r"разбил|трещин|стекл|экран|дисплей|рамк\w*\s+погнут", t):
        return None

    if _WIFI_GRAY_TOGGLE_RE.search(t):
        return WIFI_FAULT_GRAY_REPLY
    if re.search(r"слаб\w*\s+сигнал|точк\w*\s+доступ|не\s+подключ\w*\s+к", t):
        return WIFI_FAULT_WEAK_REPLY
    return WIFI_FAULT_CLARIFY_ASK


'''

if "def answer_wifi_fault_triage" not in faq:
    faq = must(
        faq,
        "def answer_glass_damage_dialog(\n",
        INSERT + "def answer_glass_damage_dialog(\n",
        "insert wifi triage",
    )
else:
    print("faq triage already present")

faq = must(
    faq,
    '''        if re.search(r"вай[\\s-]?фай|wi[\\s-]?fi|wifi", t):
            bits.append(
                "По Wi‑Fi без осмотра не обещаю: иногда помогает замена корпуса "
                "в сборе со шлейфами, но это не гарантия — смотрим на месте."
            )
''',
    '''        if re.search(r"вай[\\s-]?фай|wi[\\s-]?fi|wifi", t):
            bits.append(WIFI_FAULT_CLARIFY_ASK)
''',
    "glass wifi awaiting",
)

faq = must(
    faq,
    '''    if re.search(r"вай[\\s-]?фай|wi[\\s-]?fi|wifi", t):
        lines.append(
            "Wi‑Fi без осмотра не гарантирую: иногда помогает корпус в сборе, "
            "решение — после диагностики."
        )
''',
    '''    if re.search(r"вай[\\s-]?фай|wi[\\s-]?fi|wifi", t):
        lines.append(WIFI_FAULT_CLARIFY_ASK)
''',
    "glass wifi lines",
)

faq = must(
    faq,
    '''    "у вас не работает face id",
    "что именно разбито",
    "только стёкла или ещё",
)
''',
    '''    "у вас не работает face id",
    "что именно разбито",
    "только стёкла или ещё",
    "переключатель wi",
    "две разные неисправности",
)
''',
    "confirm await wifi",
)

FAQ.write_text(faq, encoding="utf-8")
print("OK faq")

if "answer_wifi_fault_triage" not in cs:
    cs = must(
        cs,
        "    answer_glass_damage_dialog,\n",
        "    answer_glass_damage_dialog,\n    answer_wifi_fault_triage,\n",
        "import wifi",
    )
    cs = must(
        cs,
        '''        # --- Разбито / переклейка экрана / заднее стекло (lcd-fix) — не молчать ---
        glass_damage = answer_glass_damage_dialog(
''',
        '''        # --- Wi‑Fi: слабый сигнал vs серый переключатель (плата) ---
        wifi_triage = answer_wifi_fault_triage(current_message, history=history)
        if wifi_triage:
            return {"text": f"{greeting_prefix}{wifi_triage}"}

        # --- Разбито / переклейка экрана / заднее стекло (lcd-fix) — не молчать ---
        glass_damage = answer_glass_damage_dialog(
''',
        "wire wifi before glass",
    )
    CS.write_text(cs, encoding="utf-8")
    print("OK cs")
else:
    print("cs already wired")

prompt = must(
    prompt,
    '''• Wi‑Fi после удара без осмотра не обещай исправить заменой корпуса.
''',
    '''• Wi‑Fi после удара / «не ловит Wi‑Fi» — НЕ сразу «корпус в сборе» и НЕ сразу «плата».
  Сначала уточни: (1) слабый сигнал / не подключается к точке при нормальном переключателе —
  чаще антенны/шлейфы антенн; (2) переключатель Wi‑Fi в Настройках серый и не включается —
  обычно материнская плата, ремонт может быть дорогим; смету — только после диагностики.
''',
    "prompt glass wifi",
)

if "WI‑FI НЕИСПРАВНОСТИ" not in prompt and "WI-FI НЕИСПРАВНОСТИ" not in prompt:
    anchor = "--- ВЫЕЗДНОЙ РЕМОНТ ---"
    if anchor not in prompt:
        raise SystemExit("FAIL: prompt anchor")
    section = (
        "--- WI‑FI НЕИСПРАВНОСТИ (УТОЧНЕНИЕ) ---\n"
        "Если клиент пишет «не ловит Wi‑Fi», «пропал Wi‑Fi», «Wi‑Fi не работает» "
        "(в т.ч. после удара / когда спрашиваешь что ещё разбито / всё ли работает):\n"
        "НЕ смешивай два случая и НЕ обещай починку «корпусом в сборе» без уточнения.\n"
        "Обязательно спроси:\n"
        "«Уточните: слабый сигнал / не подключается к точке доступа — или переключатель "
        "Wi‑Fi в настройках серый и его нельзя включить?»\n"
        "Ветки:\n"
        "1) Слабый сигнал / не коннектится к точке, переключатель обычный (не серый) → "
        "чаще антенны и шлейфы антенн; плату сразу не списывать; осмотр.\n"
        "2) Переключатель серый / не включается → серьёзный дефект материнской платы, "
        "ремонт может встать в кругленькую сумму; без диагностики цену не выдумывай.\n"
        "ЗАПРЕЩЕНО на голое «нет Wi‑Fi» сразу писать только про корпус или только про плату.\n\n"
    )
    prompt = prompt.replace(anchor, section + anchor, 1)
    print("OK prompt section")

PROMPT.write_text(prompt, encoding="utf-8")
print("OK prompt")
