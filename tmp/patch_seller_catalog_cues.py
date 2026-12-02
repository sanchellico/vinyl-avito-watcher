#!/usr/bin/env python3
"""Widen seller catalog cues: part-before-verb + «по вашему запросу»."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: expected 1, got {text.count(old)}")
    path.write_text(text.replace(old, new), encoding="utf-8")
    print(f"OK {label}")


# Use raw concatenation so \s stays as two chars in the .py file.
OLD = r'''_SELLER_CATALOG_CMD_RE = re.compile(
    r"(?is)"
    r"(?:сейчас\s+)?(?:поищу|гляну|найду|подберу|покажу)"
    r".{0,100}(?:что\s+есть|наличи|каталог|вариант|"
    r"крышк|дисплей|экран|акб|аккумулятор|батаре|корпус|камер|шлейф|разъем)|"
    r"что\s+есть\s+по\b"
)
_SELLER_CATALOG_SHORT_RE = re.compile(
    r"(?is)^\s*(?:ок[,.]?\s+|хорошо[,.]?\s+|сейчас\s+)?"
    r"(?:поищу|гляну|найду|подберу|покажу)"
    r"(?:\s+на\s+складе|\s+в\s+каталоге)?[.!…]?\s*$"
)


def is_seller_catalog_search_command(message: str) -> bool:
    """Seller cue to dump catalog links into the Avito chat.

    Accepts full cues («поищу крышку на 16») and short ones («сейчас гляну»)
    where part/model are taken from the client history / listing.
    """
    t = _t(message or "")
    if not t or len(t) > 320:
        return False
    if _SELLER_CATALOG_SHORT_RE.match((message or "").strip()):
        return True
    if not _SELLER_CATALOG_CMD_RE.search(t):
        return False
    return bool(_detect_part_type(t))
'''

NEW = r'''_SELLER_PART_WORDS = (
    r"крышк|дисплей|экран|акб|аккумулятор|батаре|корпус|камер|шлейф|разъем"
)

_SELLER_CATALOG_CMD_RE = re.compile(
    r"(?is)"
    # «поищу крышку…» / «гляну что есть…»
    r"(?:сейчас\s+)?(?:поищу|гляну|найду|подберу|покажу)"
    r".{0,120}(?:что\s+есть|наличи|каталог|вариант|запрос|"
    + _SELLER_PART_WORDS
    + r")|"
    # «…по аккумуляторам iphone 16 pro, сейчас гляну»
    r"(?:"
    + _SELLER_PART_WORDS
    + r").{0,140}(?:сейчас\s+)?(?:поищу|гляну|найду|подберу|покажу)|"
    r"что\s+есть\s+по\b"
)

# «поищу что есть по вашему запросу» — деталь/модель из истории клиента
_SELLER_CATALOG_CONTEXT_RE = re.compile(
    r"(?is)"
    r"(?:поищу|гляну|найду|подберу|покажу)"
    r".{0,100}(?:"
    r"по\s+вашему\s+запросу|"
    r"по\s+запросу(?:\s+клиента)?|"
    r"что\s+есть\s+по\s+(?:вашему\s+)?запросу|"
    r"по\s+тому\s+что\s+(?:просил|нужен|нужна|ищете)|"
    r"что\s+есть\s+по\s+вашему"
    r")"
)

_SELLER_CATALOG_SHORT_RE = re.compile(
    r"(?is)^\s*(?:ок[,.]?\s+|хорошо[,.]?\s+)?"
    r"(?:сейчас\s+)?"
    r"(?:поищу|гляну|найду|подберу|покажу)"
    r"(?:\s+на\s+складе|\s+в\s+каталоге)?[.!…]?\s*$"
)


def is_seller_catalog_search_command(message: str) -> bool:
    """Seller cue to dump catalog links into the Avito chat.

    Accepts:
    - full cues with part in the message («поищу крышку на 16»,
      «вроде было по аккумуляторам 16 pro, сейчас гляну»);
    - context cues without part («поищу что есть по вашему запросу») —
      part/model taken from client history / listing;
    - short cues («сейчас гляну», «ок, сейчас поищу»).
    """
    t = _t(message or "")
    if not t or len(t) > 320:
        return False
    if _SELLER_CATALOG_SHORT_RE.match((message or "").strip()):
        return True
    if _SELLER_CATALOG_CONTEXT_RE.search(t):
        return True
    if not _SELLER_CATALOG_CMD_RE.search(t):
        return False
    return bool(_detect_part_type(t))
'''

must_replace(FAQ, OLD, NEW, "seller_catalog_cues")
print("DONE")
