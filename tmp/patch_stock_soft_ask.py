#!/usr/bin/env python3
"""Add «не найдётся / не завалялось» to stock intent regexes."""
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


SOFT = (
    r"не\s+найд[её]т|найд[её]тся|завалял|"
)

must_replace(
    FAQ,
    '''_MB_STOCK_INTENT_RE = re.compile(
    r"\\bесть\\b|\\bнету?\\b|\\bнет\\b|в\\s+наличии|нужн|ищу|интересу|подбер|поиск|"
    r"у\\s+тебя|у\\s+вас|имеется|остал|прода[её]|случайно|"
    r"сколько\\s+сто|какая\\s+цена|\\bцена\\b|почем",
    re.IGNORECASE,
)
''',
    '''_MB_STOCK_INTENT_RE = re.compile(
    r"\\bесть\\b|\\bнету?\\b|\\bнет\\b|в\\s+наличии|нужн|ищу|интересу|подбер|поиск|"
    r"у\\s+тебя|у\\s+вас|имеется|остал|прода[её]|случайно|"
    r"не\\s+найд[её]т|найд[её]тся|завалял|"
    r"сколько\\s+сто|какая\\s+цена|\\bцена\\b|почем",
    re.IGNORECASE,
)
''',
    "mb",
)

must_replace(
    FAQ,
    '''_DISPLAY_STOCK_INTENT_RE = re.compile(
    r"\\bесть\\b|в\\s+наличии|нужн|ищу|интересу|подбер|поиск|"
    r"у\\s+тебя|у\\s+вас|имеется|остал|прода[её]|"
    r"для\\s+(?:айфон|iphone|\\d)|"
    r"на\\s+(?:айфон|iphone|\\d)",
    re.IGNORECASE,
)
''',
    '''_DISPLAY_STOCK_INTENT_RE = re.compile(
    r"\\bесть\\b|\\bнету?\\b|\\bнет\\b|в\\s+наличии|нужн|ищу|интересу|подбер|поиск|"
    r"у\\s+тебя|у\\s+вас|имеется|остал|прода[её]|случайно|"
    r"не\\s+найд[её]т|найд[её]тся|завалял|"
    r"для\\s+(?:айфон|iphone|\\d)|"
    r"на\\s+(?:айфон|iphone|\\d)",
    re.IGNORECASE,
)
''',
    "display",
)

must_replace(
    FAQ,
    '''_BATTERY_STOCK_INTENT_RE = re.compile(
    r"\\bесть\\b|в\\s+наличии|нужн|ищу|интересу|подбер|поиск|"
    r"у\\s+тебя|у\\s+вас|имеется|остал|прода[её]|"
    r"для\\s+(?:айфон|iphone|\\d)|"
    r"на\\s+(?:айфон|iphone|\\d)",
    re.IGNORECASE,
)
''',
    '''_BATTERY_STOCK_INTENT_RE = re.compile(
    r"\\bесть\\b|\\bнету?\\b|\\bнет\\b|в\\s+наличии|нужн|ищу|интересу|подбер|поиск|"
    r"у\\s+тебя|у\\s+вас|имеется|остал|прода[её]|случайно|"
    r"не\\s+найд[её]т|найд[её]тся|завалял|"
    r"для\\s+(?:айфон|iphone|\\d)|"
    r"на\\s+(?:айфон|iphone|\\d)",
    re.IGNORECASE,
)
''',
    "battery",
)

must_replace(
    FAQ,
    '''_HOUSING_STOCK_INTENT_RE = re.compile(
    r"\\bесть\\b|в\\s+наличии|нужн|ищу|интересу|подбер|поиск|"
    r"у\\s+тебя|у\\s+вас|имеется|остал|прода[её]|"
    r"данн\\w*\\s+корпус|этот\\s+корпус|такой\\s+корпус|"
    r"для\\s+(?:айфон|iphone|\\d)|"
    r"на\\s+(?:айфон|iphone|\\d)",
    re.IGNORECASE,
)
''',
    '''_HOUSING_STOCK_INTENT_RE = re.compile(
    r"\\bесть\\b|\\bнету?\\b|\\bнет\\b|в\\s+наличии|нужн|ищу|интересу|подбер|поиск|"
    r"у\\s+тебя|у\\s+вас|имеется|остал|прода[её]|случайно|"
    r"не\\s+найд[её]т|найд[её]тся|завалял|"
    r"данн\\w*\\s+корпус|этот\\s+корпус|такой\\s+корпус|"
    r"для\\s+(?:айфон|iphone|\\d)|"
    r"на\\s+(?:айфон|iphone|\\d)",
    re.IGNORECASE,
)
''',
    "housing",
)

# AVAILABILITY_Q_RE — append soft asks
faq = FAQ.read_text(encoding="utf-8")
old_tail = (
    r'|(?:камер|фронталк\w*|селфи).{0,30}(?:есть|наличи|имеется|прода)",'
    "\n"
    "    re.IGNORECASE,\n"
    ")\n"
)
new_tail = (
    r'|(?:камер|фронталк\w*|селфи).{0,30}(?:есть|наличи|имеется|прода)|'
    r'не\s+найд[её]т|найд[её]тся|завалял",'
    "\n"
    "    re.IGNORECASE,\n"
    ")\n"
)
if "завалял" in faq[faq.find("AVAILABILITY_Q_RE") : faq.find("AVAILABILITY_Q_RE") + 800]:
    print("skip availability already")
elif old_tail not in faq:
    raise SystemExit("FAIL availability tail not found")
else:
    FAQ.write_text(faq.replace(old_tail, new_tail, 1), encoding="utf-8")
    print("OK availability")

print("DONE")
