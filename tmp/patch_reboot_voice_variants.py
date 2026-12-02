#!/usr/bin/env python3
"""Diversify reboot/panic intake replies — natural variants, stepwise model→panic."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CS = Path("/root/avito-bot/app/services/conversation_service.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")

t = FAQ.read_text(encoding="utf-8")


def must(old: str, new: str, label: str) -> None:
    global t
    if old not in t:
        raise SystemExit(f"FAIL {label}\n{old[:200]!r}")
    t = t.replace(old, new, 1)
    print("OK", label)


# Replace ask line + main FAQ replies with random variants
must(
    '''PANIC_PHOTO_ASK_LINE = (
    "Если удобно — пришлите сюда скрин самого свежего panic-full "
    "(из Аналитики или 3uTools): по скрину подскажу, на что похоже."
)
PANIC_PHOTO_ASK_MARKER = "пришлите сюда скрин"

FLEX_REBOOT_REPLY = (
    "Сам по себе исправный шлейф к перезагрузкам обычно не приводит. "
    "Но если на нём один из микрофонов или другие компоненты, и они неисправны — "
    "да, такое часто бывает: iPhone опрашивает все компоненты, и если какой-то "
    "не отвечает, начинается цикличная перезагрузка примерно каждые 3 минуты. "
    "Чтобы точно определить тип неисправности, лучше заглянуть в журнал диагностики — "
    "подскажет отчёт panic-full. "
    + PANIC_PHOTO_ASK_LINE
)

PANIC_FULL_MARKER = "panic-full"
''',
    '''PANIC_PHOTO_ASK_MARKER = "пришлите сюда скрин"
PANIC_FULL_MARKER = "panic-full"

# Маркер для await обязан быть в каждой фразе (PANIC_PHOTO_ASK_MARKER + panic-full).
_PANIC_ASK_TAILS = (
    "Если удобно — пришлите сюда скрин самого свежего panic-full "
    "(Аналитика или 3uTools): гляну и скажу, на что похоже.",
    "Киньте сюда скрин свежего panic-full — пришлите сюда скрин, "
    "и попробую вытащить причину по логу.",
    "Буду ждать скрин panic-full: пришлите сюда скрин самого свежего файла — "
    "дальше, возможно, узнаем истину.",
    "Пришлите сюда скрин panic-full (самый свежий) — по нему обычно видно узел.",
)


def pick_panic_photo_ask_line() -> str:
    return random.choice(_PANIC_ASK_TAILS)


# backward-compat for any code concatenating the constant
PANIC_PHOTO_ASK_LINE = _PANIC_ASK_TAILS[0]


_FLEX_REBOOT_VARIANTS = (
    "Исправный шлейф сам по себе редко виноват. Но если на нём «отвалился» "
    "микрофон или другой датчик — да, телефон может уходить в цикл примерно "
    "каждые 3 минуты: система опрашивает компоненты и паникует, если тишина. "
    "Точнее скажет отчёт panic-full. ",
    "К перезагрузкам чаще приводит не «просто шлейф», а конкретный сенсор на нём. "
    "iPhone ждёт ответ от всех обязательных датчиков — нет ответа → ребут. "
    "В журнале это panic-full. ",
    "Бывает: шлейф целый, а микрофон/датчик на нём — нет, и аппарат ребутится "
    "раз в ~3 минуты. Без panic-full гадание. ",
)


def pick_flex_reboot_reply() -> str:
    return random.choice(_FLEX_REBOOT_VARIANTS) + pick_panic_photo_ask_line()


# keep name used by answer_flex_reboot_question
@property  # placeholder removed below
def _unused_flex():
    return None
''',
    "ask variants head",
)

# The @property placeholder will break — fix by removing it in next must
must(
    '''# keep name used by answer_flex_reboot_question
@property  # placeholder removed below
def _unused_flex():
    return None
''',
    '''FLEX_REBOOT_REPLY = _FLEX_REBOOT_VARIANTS[0] + PANIC_PHOTO_ASK_LINE
''',
    "flex reply compat",
)

must(
    '''PANIC_FULL_HOW_TO_REPLY = (
    "Удобнее всего сделать это через компьютер, где установлена специализированная "
    "программа 3uTools: подключаете устройство к компьютеру, разрешаете доступ и "
    "смотрите раздел анализа сбоев. Софт лучше скачать с официального сайта — "
    "там есть версии и для Windows, и для Mac. "
    "Если компьютера нет — можно посмотреть и на самом iPhone: "
    "Настройки → Конфиденциальность и безопасность → Аналитика и улучшения → "
    "Данные аналитики — там найдите самый свежий по дате создания файл panic-full. "
    + PANIC_PHOTO_ASK_LINE
)
''',
    '''_PANIC_HOW_TO_VARIANTS = (
    "Проще всего с компьютера через 3uTools: подключили iPhone, разрешили доступ, "
    "раздел анализа сбоев — там panic-full. Софт с официального сайта (Windows/Mac). "
    "Без ПК: Настройки → Конфиденциальность и безопасность → Аналитика и улучшения → "
    "Данные аналитики → самый свежий panic-full. ",
    "Знаете 3uTools? Подключили к компу — и отчёт panic-full в анализе сбоев. "
    "Или на телефоне: Настройки → Конфиденциальность… → Аналитика → Данные аналитики, "
    "ищем свежий panic-full. ",
    "Добыть отчёт можно так: 3uTools на компе (анализ сбоев) либо на самом iPhone "
    "в «Данных аналитики» — файл panic-full с самой свежей датой. ",
)


def pick_panic_full_how_to_reply() -> str:
    return random.choice(_PANIC_HOW_TO_VARIANTS) + pick_panic_photo_ask_line()


PANIC_FULL_HOW_TO_REPLY = _PANIC_HOW_TO_VARIANTS[0] + PANIC_PHOTO_ASK_LINE
''',
    "how-to variants",
)

must(
    '''REBOOT_CAUSE_REPLY = (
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
''',
    '''_REBOOT_CAUSE_VARIANTS = (
    "Причин пачка: шлейф/датчик на нём, АКБ, разъём или уже плата. "
    "Без panic-full это гадание. ",
    "Так бывает из‑за «тихого» датчика на шлейфе, батареи или логики на плате. "
    "Отчёт panic-full обычно сразу сужает круг. ",
    "Ребут сам по себе — симптом. Источник чаще в шлейфе, АКБ или плате; "
    "лог panic-full покажет узел. ",
)

_REBOOT_REMOTE_VARIANTS = (
    "По panic-full можно прикинуть узел удалённо — не 100% приговор, "
    "но часто попадаем. Финал всё равно после осмотра. ",
    "Да, по скрину panic-full уже есть что сказать. Это ориентир, не замена "
    "диагностике на столе — но для старта хватает. ",
    "Частично да: лог подскажет деталь. Точную смету/железо подтвердим на месте. ",
)


def pick_reboot_cause_reply() -> str:
    return random.choice(_REBOOT_CAUSE_VARIANTS) + pick_panic_photo_ask_line()


def pick_reboot_remote_reply() -> str:
    return random.choice(_REBOOT_REMOTE_VARIANTS) + pick_panic_photo_ask_line()


REBOOT_CAUSE_REPLY = _REBOOT_CAUSE_VARIANTS[0] + PANIC_PHOTO_ASK_LINE
REBOOT_REMOTE_REPLY = _REBOOT_REMOTE_VARIANTS[0] + PANIC_PHOTO_ASK_LINE


_REBOOT_ASK_MODEL_VARIANTS = (
    "Давайте разберёмся. Для начала напишите модель iPhone — "
    "дальше скажу, что смотреть в отчёте.",
    "Ок, по перезагрузкам можно копнуть. Какая модель у аппарата?",
    "Сделаем по шагам. Напишите модель iPhone (например 11 или 13 Pro Max).",
    "Понял симптом. Киньте модель устройства — от неё зависит расшифровка лога.",
)

_REBOOT_GOT_MODEL_VARIANTS = (
    "Принял, {model}. Знаете, как достать отчёт panic-full? "
    "Если да — {ask} Если нет — напишите «как», подскажу коротко.",
    "Отлично, {model}. Дальше нужен свежий panic-full. "
    "Знаете где его взять? Тогда {ask} Нет — скажите, распишу путь.",
    "{model}, хорошо. Сейчас самый быстрый путь — скрин panic-full: {ask} "
    "Не знаете как добыть отчёт — напишите, проведу.",
)

_REBOOT_WAIT_VARIANTS = (
    "Жду скрин — как будет, сразу гляну.",
    "Ок, жду panic-full. Как кинете — разберём.",
    "Буду на связи: прислали скрин — продолжим.",
)


def _recent_bot_asked_reboot_model(
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    for m in reversed(history or []):
        if m.get("role") != "assistant":
            continue
        c = _t(m.get("content") or "")
        return bool(
            ("модель" in c and ("iphone" in c or "аппарат" in c or "устройств" in c))
            and (
                "перезагруз" in c
                or "panic" in c
                or "разбер" in c
                or "симптом" in c
                or "ребут" in c
            )
        ) or bool(
            "напишите модель" in c or "какая модель" in c or "модель iphone" in c
        )
    return False


def answer_reboot_intake(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    \"\"\"Живой вход в разбор ребута: модель → panic, без канцелярского копипаста.\"\"\"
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
''',
    "reboot variants + intake",
)

# Fix docstrings that break — the insert used \"\"\" which in this file's ''' becomes """
# Actually the must() new string is in '''...''' so \"\"\" becomes """ - BREAKS the patch script!

# Check if we already broke - the Write tool wrote the file. When Python runs it,
# the new='''... \"\"\"Живой...\"\"\" ...'''  - inside triple single quotes, \" is just "
# so we get """Живой which terminates... wait, ''' strings don't use \" escape the same way.
# In ''' ... \"\"\" ... ''' the backslash-quote is backslash + quote, NOT ending.
# Actually in Python '''..."foo"...''' is fine. '''...\"\"\"...''' is \ " \ " \ " - three backslash-quote pairs? 
# \" inside ''' is: backslash + quote character. So \"\"\" is \ " \ " \ " - no triple-quote.
# Good.

# Wire answer functions to use pick_*
must(
    '''    # Явно про panic / журнал / 3uTools — всегда
    if re.search(r"panic|журнал\\s+диагност|3u\\s*tools|3utools|отч[её]т", msg):
        return PANIC_FULL_HOW_TO_REPLY
    # «как посмотреть / где найти» — только после нашего ответа про panic-full
    if _last_bot_mentioned_panic_full(history):
        return PANIC_FULL_HOW_TO_REPLY
    return None
''',
    '''    # Явно про panic / журнал / 3uTools — всегда
    if re.search(r"panic|журнал\\s+диагност|3u\\s*tools|3utools|отч[её]т", msg):
        return pick_panic_full_how_to_reply()
    # «как посмотреть / где найти» — только после нашего ответа про panic-full
    if _last_bot_mentioned_panic_full(history):
        return pick_panic_full_how_to_reply()
    # короткое «как» / «не знаю» после просьбы panic
    if re.search(r"^(?:как|не\\s+знаю|подскажи|расскажи)\\s*[.?]?$", msg.strip()) and (
        _last_bot_mentioned_panic_full(history)
        or any("panic" in _t(m.get("content") or "") for m in (history or [])[-3:]
               if m.get("role") == "assistant")
    ):
        return pick_panic_full_how_to_reply()
    return None
''',
    "how-to pick",
)

must(
    '''                return REBOOT_REMOTE_REPLY
            break
        if re.search(r"перезагруз|panic|диагност", msg):
            return REBOOT_REMOTE_REPLY

    has_reboot_ctx = bool(
        re.search(r"перезагруз|ребут|boot\\s*loop|сам\\w*\\s+уход", msg)
    ) or any(
        re.search(
            r"перезагруз|ребут|boot\\s*loop|panic-full",
            _t(m.get("content") or ""),
        )
        for m in (history or [])
    )
    if not REBOOT_CAUSE_Q_RE.search(msg):
        return None
    if not has_reboot_ctx and not remote:
        return None
    if remote:
        return REBOOT_REMOTE_REPLY
    return REBOOT_CAUSE_REPLY
''',
    '''                return pick_reboot_remote_reply()
            break
        if re.search(r"перезагруз|panic|диагност", msg):
            return pick_reboot_remote_reply()

    has_reboot_ctx = bool(
        re.search(r"перезагруз|ребут|boot\\s*loop|сам\\w*\\s+уход", msg)
    ) or any(
        re.search(
            r"перезагруз|ребут|boot\\s*loop|panic-full",
            _t(m.get("content") or ""),
        )
        for m in (history or [])
    )
    if not REBOOT_CAUSE_Q_RE.search(msg):
        return None
    if not has_reboot_ctx and not remote:
        return None
    if remote:
        return pick_reboot_remote_reply()
    return pick_reboot_cause_reply()
''',
    "reboot pick",
)

t = t.replace("return FLEX_REBOOT_REPLY", "return pick_flex_reboot_reply()")
print("OK flex pick all")

# docstring in intake → comment (safer)
t = t.replace(
    '    """Живой вход в разбор ребута: модель → panic, без канцелярского копипаста."""\n',
    "    # Живой вход в разбор ребута: модель → panic, без канцелярского копипаста.\n",
)

FAQ.write_text(t, encoding="utf-8")
print("FAQ written")

# CS: import + wire answer_reboot_intake early (before reboot_cause)
cs = CS.read_text(encoding="utf-8")
if "answer_reboot_intake" not in cs:
    cs = cs.replace(
        "    answer_reboot_cause_question,\n",
        "    answer_reboot_cause_question,\n"
        "    answer_reboot_intake,\n",
        1,
    )
    old = '''        # --- Почему перезагружается / удалённая диагностика ---
        reboot_cause = answer_reboot_cause_question(
            current_message, history=history
        )
        if reboot_cause:
            return {"text": f"{greeting_prefix}{reboot_cause}"}
'''
    new = '''        # --- Вход в разбор ребута (модель → panic), живые формулировки ---
        reboot_intake = answer_reboot_intake(
            current_message, history=history
        )
        if reboot_intake:
            return {"text": f"{greeting_prefix}{reboot_intake}"}

        # --- Почему перезагружается / удалённая диагностика ---
        reboot_cause = answer_reboot_cause_question(
            current_message, history=history
        )
        if reboot_cause:
            return {"text": f"{greeting_prefix}{reboot_cause}"}
'''
    if old not in cs:
        raise SystemExit("FAIL cs wire")
    cs = cs.replace(old, new, 1)
    CS.write_text(cs, encoding="utf-8")
    print("OK cs")
else:
    print("cs already")

# Prompt: diversify reboot dialogue
pt = PROMPT.read_text(encoding="utf-8")
needle = "После этого предложи прислать скрин panic-full в этот чат — по скрину можно подсказать вероятную неисправность."
if needle in pt and "ЖИВОЙ РАЗБОР ПЕРЕЗАГРУЗОК" not in pt:
    insert = '''
--- ЖИВОЙ РАЗБОР ПЕРЕЗАГРУЗОК (не канцелярит) ---
Не пиши один и тот же шаблон «Добрый день. Давайте разбираться. Для начала мне потребуется модель…».
Говори коротко и по-человечески, чередуй формулировки.
Схема:
1) Симптом без модели → попроси модель (1 фраза + вопрос модели).
2) Модель есть → спроси, знает ли клиент как достать panic-full; если знает — пусть пришлёт скрин; если нет — кратко путь (3uTools или Аналитика на iPhone) и жди скрин.
3) Не устраивай допрос «сам менять / к нам в сервис» до расшифровки лога.
4) После скрина/лога — вердикт по детали; ссылки на лот можно сразу.
Маркер для фото: если просишь скрин, используй связку слов «пришлите сюда скрин» и «panic-full».

'''
    # put before the flex reboot section or after needle paragraph
    pt = pt.replace(needle, needle + "\n" + insert, 1)
    PROMPT.write_text(pt, encoding="utf-8")
    print("OK prompt")
else:
    print("prompt skip or already")

print("DONE")
