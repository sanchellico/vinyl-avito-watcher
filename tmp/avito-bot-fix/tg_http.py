"""HTTP helpers for Telegram via Cloudflare Workers proxy.

TLS 1.3 handshakes to tg-proxy.sanchellico.workers.dev hang in this
Docker/OpenSSL environment; force TLS 1.2 for reliable connectivity.
"""
from __future__ import annotations

import ssl

import httpx


def tg_ssl_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    ctx.maximum_version = ssl.TLSVersion.TLSv1_2
    return ctx


def tg_async_client(**kwargs) -> httpx.AsyncClient:
    kwargs.setdefault("verify", tg_ssl_context())
    return httpx.AsyncClient(**kwargs)
