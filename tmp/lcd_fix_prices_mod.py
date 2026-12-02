"""Load lcd-fix.ru glass prices from /app/data/lcd_fix_prices.json."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Optional

_PRICE_PATHS = (
    Path("/app/data/lcd_fix_prices.json"),
    Path("/root/avito-bot/data/lcd_fix_prices.json"),
)


@lru_cache(maxsize=1)
def _load_prices() -> Dict[str, Any]:
    for p in _PRICE_PATHS:
        try:
            if p.is_file():
                return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
    return {"models": {}}


def reload_prices() -> None:
    _load_prices.cache_clear()


def _norm_model_key(model: str) -> str:
    s = (model or "").lower().replace("ё", "е")
    s = s.replace("айфон", "iphone")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\biphone\s+", "iphone ", s)
    return s


def lookup_model_prices(model: str) -> Optional[Dict[str, Any]]:
    """Return price dict for model or None."""
    key = _norm_model_key(model)
    if not key:
        return None
    models = _load_prices().get("models") or {}
    if key in models:
        return models[key]
    # try without trailing variant mismatches
    for k, v in models.items():
        if key == k or key.startswith(k + " ") or k.startswith(key + " "):
            return v
    # strip 'iphone ' and fuzzy
    bare = key.replace("iphone ", "")
    for k, v in models.items():
        if k.replace("iphone ", "") == bare:
            return v
    return None


def format_rub(n: int) -> str:
    return f"{int(n):,}".replace(",", " ")


def front_glass_quote_parts(model: str) -> Optional[Dict[str, int]]:
    row = lookup_model_prices(model)
    if not row or not row.get("front_glass"):
        return None
    return {
        "glass": int(row["front_glass"]),
        "assembly": int(row.get("front_assembly_extra") or 0),
    }


def rear_glass_quote(model: str) -> Optional[int]:
    row = lookup_model_prices(model)
    if not row or not row.get("rear_glass"):
        return None
    return int(row["rear_glass"])
