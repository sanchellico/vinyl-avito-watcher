#!/usr/bin/env python3
"""Tighten promise detector: only real deferred answers, not 90% offers / office hold."""
from pathlib import Path

p = Path("/root/avito-bot/app/services/pending_reply_watch.py")
t = p.read_text(encoding="utf-8")

old = r'''# Our commitment to return with an answer (bot or seller).
PROMISE_RE = re.compile(
    r"(?is)"
    r"вернусь\s+с\s+ответом|"
    r"вернусь\s+к\s+вам|"
    r"гляну\s+на\s+складе|"
    r"уточню\s+(?:у\s+мастера|у\s+продавца|у\s+руководства|на\s+складе)|"
    r"найду\s+на\s+складе(?:\s+и\s+сообщу)?|"
    r"сейчас\s+найду\s+на\s+складе|"
    r"чуть\s+позже\s+(?:глян\w*|верну|уточн)|"
    r"глянуть\s+и\s+верну|"
    r"(?:напишу|сообщу)\s+(?:вам|чуть|как\s+только|сразу)|"
    r"сейчас\s+посмотрю|"
    r"посмотрю\s+и\s+(?:напишу|сообщу|верну)|"
    r"уточню\s+и\s+(?:верну|напишу|сообщу)|"
    r"Хорошо,\s+сейчас\s+найду\s+на\s+складе"
)

# Client-facing «глянуть» that is NOT our promise.
PROMISE_FALSE_RE = re.compile(
    r"(?is)"
    r"можете\s+(?:сами\s+)?глянуть|"
    r"сами\s+глянуть|"
    r"глянуть,\s+если\s+нажм"
)
'''

new = r'''# Real deferred promise («вернусь / гляну позже»), not the 90% stock offer.
PROMISE_RE = re.compile(
    r"(?is)"
    r"вернусь\s+с\s+ответом|"
    r"вернусь\s+к\s+вам|"
    r"гляну\s+на\s+складе,\s+чуть\s+позже|"
    r"гляну\s+на\s+складе[^.!?\n]{0,60}верну|"
    r"гляну\s+на\s+складе,\s+что\s+есть|"
    r"уточню\s+у\s+(?:мастера|продавца|руководства)[^.!?\n]{0,60}верну|"
    r"уточню\s+на\s+складе[^.!?\n]{0,60}верну|"
    r"уточню\s+(?:по\s+\w+[^.!?\n]{0,40})?и\s+(?:чуть\s+позже\s+)?верну|"
    r"Хорошо,\s+сейчас\s+найду\s+на\s+складе\s+и\s+сообщу|"
    r"сейчас\s+найду\s+на\s+складе\s+и\s+сообщу|"
    r"чуть\s+позже\s+глянуть\s+и\s+верну|"
    r"смогу\s+чуть\s+позже\s+глянуть|"
    r"сейчас\s+посмотрю\s+и\s+(?:напишу|сообщу|верну)|"
    r"посмотрю\s+и\s+(?:напишу|сообщу|верну)|"
    r"сейчас\s+гляну(?:\s*[.!]|\s*$)|"
    r"гляну\s+что\s+есть|"
    r"вроде\s+что[- ]то\s+(?:было|есть).{0,80}сейчас\s+гляну"
)

# Not a deferred promise to the seller.
PROMISE_FALSE_RE = re.compile(
    r"(?is)"
    r"можете\s+(?:сами\s+)?глянуть|"
    r"сами\s+глянуть|"
    r"глянуть,\s+если\s+нажм|"
    r"на\s+90%\s+этот\s+товар|"
    r"с\s+вероятностью\s+90%|"
    r"уже\s+на\s+100%\s+есть|"
    r"напишу\s+сразу,\s+как\s+подтверд|"
    r"уточню,\s+можно\s+ли\s+вас\s+принять|"
    r"Секунду\s+[—\-]\s+уточню"
)
'''

if old not in t:
    raise SystemExit("FAIL: old PROMISE block not found")
p.write_text(t.replace(old, new), encoding="utf-8")
print("OK detector tightened")
