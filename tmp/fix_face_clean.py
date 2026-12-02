#!/usr/bin/env python3
from pathlib import Path
import py_compile

p = Path("/root/avito-bot/app/services/faq_rules.py")
t = p.read_text(encoding="utf-8")

# Fix accidental literal \n from previous botch
t = t.replace(
    "    # Title лота «ремонт Face ID» НЕ перехватывает цену крышки/панели/АКБ и т.п.\\n    # Avoid NameError if somehow called during import — use regex only at def time\n",
    "    # Title лота «ремонт Face ID» НЕ перехватывает цену крышки/панели/АКБ и т.п.\n",
)
# Also if doubled comment remains differently
t = t.replace(
    "    # Title лота «ремонт Face ID» НЕ перехватывает цену крышки/панели/АКБ и т.п.\\n",
    "    # Title лота «ремонт Face ID» НЕ перехватывает цену крышки/панели/АКБ и т.п.\n",
)

# Ensure single clean other_part block after FACE_ID_FLEX check
start = t.find("def answer_face_id_price_range(")
end = t.find("\n    hist_texts = [", start)
block = t[start:end]
# Rebuild from function start through hist_texts
new_fn = '''def answer_face_id_price_range(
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
    # Title лота «ремонт Face ID» НЕ перехватывает цену крышки/панели/АКБ и т.п.
    other_part = bool(
        re.search(
            r"задн\\w*\\s+(?:панел|крышк|стекл)|"
            r"(?:панел|крышк)\\w*.{0,20}задн|"
            r"\\bкорпус|\\bакб|аккумулятор|дисплей|экран|\\bкамер|"
            r"материнск|плат\\w*|шлейф",
            t,
        )
    )
    if not _has_face_id_topic(t) and other_part:
        return None
    in_ctx = (
        _has_face_id_topic(t)
        or face_id_in_conversation(history, message)
    )
    if not in_ctx:
        # Последние реплики бота уже про Face ID repair (не title лота!)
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
'''
# Fix escapes for file: want single backslash in regex source
new_fn = new_fn.replace("\\\\", "\\")

t = t[:start] + new_fn + t[end:]
p.write_text(t, encoding="utf-8")
py_compile.compile(str(p), doraise=True)
py_compile.compile("/root/avito-bot/app/services/conversation_service.py", doraise=True)
print("OK compile")
print(p.read_text(encoding="utf-8")[start : start + 700])
