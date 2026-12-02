#!/usr/bin/env python3
import json
from pathlib import Path

from watcher.tg import Telegram

ROOT = Path(__file__).resolve().parents[1]
cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
tg = Telegram(cfg["token"], proxy=cfg.get("proxy") or None)
print("me", tg.get_me())
print("config channel", cfg.get("channel_id"))
print("config want", cfg.get("wantlist_channel_id"))

for chat in [
    "https://t.me/+kHLe3jguGGc0ZWEy",
    "t.me/+kHLe3jguGGc0ZWEy",
    "+kHLe3jguGGc0ZWEy",
]:
    try:
        r = tg._call("getChat", {"chat_id": chat})
        print("getChat OK", chat, r)
    except Exception as e:
        print("getChat fail", chat, str(e)[:160])
