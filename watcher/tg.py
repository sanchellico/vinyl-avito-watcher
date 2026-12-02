from __future__ import annotations

import json
import logging
from typing import Any
from urllib.parse import quote

import httpx

log = logging.getLogger("vinyl.tg")


class Telegram:
    def __init__(self, token: str, proxy_base: str | None = None) -> None:
        self.token = token.strip()
        # proxy like https://tg-proxy.../bot  →  {proxy}/{token}/METHOD
        self.proxy_base = (proxy_base or "").rstrip("/")
        self._offset = 0

    def _url(self, method: str) -> str:
        if self.proxy_base:
            # Workers proxy expects .../bot{TOKEN}/{method} (no slash after "bot")
            base = self.proxy_base
            if base.endswith("/bot"):
                return f"{base}{self.token}/{method}"
            return f"{base}/{self.token}/{method}"
        return f"https://api.telegram.org/bot{self.token}/{method}"

    def api(self, method: str, **payload: Any) -> dict:
        url = self._url(method)
        with httpx.Client(timeout=60.0) as client:
            if payload:
                r = client.post(url, json=payload)
            else:
                r = client.get(url)
            r.raise_for_status()
            data = r.json()
        if not data.get("ok"):
            raise RuntimeError(f"Telegram {method} failed: {data}")
        return data

    def send_message(
        self,
        chat_id: str | int,
        text: str,
        *,
        disable_preview: bool = False,
        disable_notification: bool = False,
        reply_markup: dict | None = None,
    ) -> dict:
        payload: dict[str, Any] = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": disable_preview,
            "disable_notification": disable_notification,
        }
        if reply_markup:
            payload["reply_markup"] = reply_markup
        return self.api("sendMessage", **payload)

    def pin_chat_message(
        self,
        chat_id: str | int,
        message_id: int,
        *,
        disable_notification: bool = False,
    ) -> dict:
        return self.api(
            "pinChatMessage",
            chat_id=chat_id,
            message_id=int(message_id),
            disable_notification=disable_notification,
        )

    def send_photo(
        self,
        chat_id: str | int,
        photo: str,
        caption: str,
        *,
        reply_markup: dict | None = None,
    ) -> dict:
        payload: dict[str, Any] = {
            "chat_id": chat_id,
            "photo": photo,
            "caption": caption[:1024],
            "parse_mode": "HTML",
        }
        if reply_markup:
            payload["reply_markup"] = reply_markup
        return self.api("sendPhoto", **payload)

    def get_updates(self, timeout: int = 25) -> list[dict]:
        data = self.api(
            "getUpdates",
            offset=self._offset,
            timeout=timeout,
            allowed_updates=[
                "message",
                "my_chat_member",
                "channel_post",
                "callback_query",
            ],
        )
        updates = data.get("result") or []
        for u in updates:
            self._offset = max(self._offset, int(u["update_id"]) + 1)
        return updates

    def answer_callback_query(
        self,
        callback_query_id: str,
        text: str | None = None,
        *,
        show_alert: bool = False,
    ) -> dict:
        payload: dict[str, Any] = {"callback_query_id": callback_query_id}
        if text:
            payload["text"] = text[:200]
            payload["show_alert"] = show_alert
        return self.api("answerCallbackQuery", **payload)

    def get_me(self) -> dict:
        return self.api("getMe")["result"]
