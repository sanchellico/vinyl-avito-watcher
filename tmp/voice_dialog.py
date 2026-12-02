"""Spoken answers for one inbound call. Prices come only from the catalog rows
passed in — this module never invents a lot or a price."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional


OPENING = (
    "Здравствуйте, это Айдасервис. Разговор записывается. "
    "Назовите модель телефона и какая деталь нужна."
)

_OFF_PLATFORM = re.compile(
    r"(напрямую|минуя авито|мимо авито|без авито|в обход|обойд\w* авито)"
    r".{0,40}(деньг|перевод|оплат|скин|карт|наличн|расч[её]т|плачу)"
    r"|"
    r"(деньг|перевод|оплат|скин|карт|наличн).{0,40}"
    r"(напрямую|минуя авито|мимо авито|без авито|в обход)",
    re.IGNORECASE,
)
_VISIT = re.compile(
    r"самовывоз|приехать|приеду|подъед|в офис|к вам в",
    re.IGNORECASE,
)
_PICK = {
    "1": 0,
    "первый": 0,
    "первое": 0,
    "первого": 0,
    "2": 1,
    "второй": 1,
    "второе": 1,
    "второго": 1,
    "3": 2,
    "третий": 2,
    "третье": 2,
    "третьего": 2,
}
_PHONE = re.compile(r"(?:\+7|8|7)[\s\-()]*\d[\d\s\-()]{8,}")
_PART = re.compile(
    r"айфон|iphone|диспл|акб|аккум|батаре|шлейф|камер|крышк|корпус|"
    r"стекл|динамик|разъ[её]м|тач|матриц|нижн|верхн",
    re.IGNORECASE,
)


@dataclass
class LineSession:
    stage: str = "part"  # part | pick | phone | done
    matches: list = field(default_factory=list)
    chosen: Optional[dict] = None
    query: str = ""
    caller_phone: str = ""
    transcript: list = field(default_factory=list)
    misses: int = 0


def opening() -> str:
    return OPENING


def _price(item: dict) -> str:
    price = item.get("price")
    if isinstance(price, int) and price > 0:
        grouped = f"{price:,}".replace(",", " ")
        return f"Цена {grouped} рублей."
    return "Цену подтвердим при перезвоне, в каталоге она не указана."


def _one(item: dict, office_phrase: Optional[str]) -> str:
    bind = item.get("bind_status")
    bind_bit = f" В объявлении указано: {bind}." if bind else ""
    visit = ""
    if office_phrase:
        visit = f" Самовывоз сейчас недоступен, возвращение {office_phrase}."
    return (
        f"В каталоге есть: {item.get('title')}. {_price(item)}{bind_bit} "
        "Перед отправкой наличие сверим на складе. Оформление через Авито."
        f"{visit} Продиктуйте номер, по которому перезвонить."
    )


def _many(items: list, office_phrase: Optional[str]) -> str:
    words = ("Первый", "Второй", "Третий")
    bits = []
    for i, item in enumerate(items[:3]):
        price = item.get("price")
        if isinstance(price, int) and price > 0:
            grouped = f"{price:,}".replace(",", " ")
            price_bit = f", {grouped} рублей"
        else:
            price_bit = ""
        bind = item.get("bind_status")
        bind_bit = f", {bind}" if bind else ""
        bits.append(f"{words[i]}: {item.get('title')}{price_bit}{bind_bit}")
    visit = ""
    if office_phrase:
        visit = f" Самовывоз сейчас недоступен, возвращение {office_phrase}."
    return (
        "Нашёл несколько лотов. "
        + ". ".join(bits)
        + ". Назовите номер варианта: первый, второй или третий."
        + visit
    )


def _digits(text: str) -> str:
    match = _PHONE.search(text or "")
    if not match:
        return ""
    digits = re.sub(r"\D", "", match.group(0))
    if len(digits) == 11 and digits[0] in "78":
        return "8" + digits[1:]
    if len(digits) == 10:
        return "8" + digits
    return ""


def _pick_index(text: str, n: int) -> Optional[int]:
    cleaned = re.sub(r"[^\w\d]+", " ", (text or "").lower()).strip()
    if cleaned in _PICK and _PICK[cleaned] < n:
        return _PICK[cleaned]
    tokens = cleaned.split()
    if len(tokens) <= 3:
        for token in tokens:
            if token in _PICK and _PICK[token] < n:
                return _PICK[token]
    return None


def note_buyer(session: LineSession, text: str) -> None:
    heard = (text or "").strip()
    if heard:
        session.transcript.append(("покупатель", heard))


def note_line(session: LineSession, phrase: str) -> None:
    session.transcript.append(("линия", phrase))


def reply(
    session: LineSession,
    text: str,
    matches: Optional[list],
    office_phrase: Optional[str] = None,
) -> str:
    """Advance the call. `matches` is used only when the utterance is a new search."""
    heard = (text or "").strip()
    if not heard:
        session.misses += 1
        if session.misses >= 2:
            session.stage = "phone"
            return (
                "Плохо слышно. Назовите номер телефона для перезвона, "
                "десятью или одиннадцатью цифрами."
            )
        return "Повторите, пожалуйста, модель и какая деталь нужна."

    if _OFF_PLATFORM.search(heard):
        return (
            "Сделки проводим только через Авито Доставку или самовывоз. "
            "Расчёт напрямую, в обход площадки, не делаем."
        )

    if session.stage == "pick":
        index = _pick_index(heard, len(session.matches))
        if index is not None:
            session.chosen = session.matches[index]
            session.stage = "phone"
            return _one(session.chosen, office_phrase)
        if not _PART.search(heard):
            return "Назовите номер варианта: первый, второй или третий. Либо уточните модель."

    if session.stage == "phone":
        phone = _digits(heard)
        if phone:
            session.caller_phone = phone
            session.stage = "done"
            title = (session.chosen or {}).get("title") or session.query or "запрос"
            return (
                f"Записал номер { ' '.join(phone) }. "
                f"Перезвоним по лоту: {title}. До свидания."
            )
        if _PART.search(heard):
            session.stage = "part"
        else:
            return "Назовите номер телефона цифрами, начиная с восьмёрки."

    if session.stage in ("part", "pick"):
        found = list(matches or [])
        if not found and not _PART.search(heard):
            session.misses += 1
            if session.misses >= 2:
                session.stage = "phone"
                return (
                    "Плохо разобрал запрос. Назовите номер телефона для перезвона, "
                    "десятью или одиннадцатью цифрами."
                )
            return "Назовите модель телефона и какая деталь нужна. Например: дисплей на айфон тринадцать."
        session.query = heard
        session.matches = found
        session.chosen = None
        if not found:
            session.stage = "phone"
            return (
                "В актуальном каталоге такого лота нет. "
                "Продиктуйте номер, перезвоним и проверим склад."
            )
        if len(found) == 1:
            session.chosen = found[0]
            session.stage = "phone"
            return _one(found[0], office_phrase)
        session.stage = "pick"
        return _many(found, office_phrase)

    return "До свидания."
