#!/usr/bin/env python3
"""Add preferred color to waitlist remember/match/message."""
from pathlib import Path

ROOT = Path("/root/avito-bot")

# --- part_waitlist_service.py patches via rewrite of key functions ---
wl = ROOT / "app/services/part_waitlist_service.py"
wt = wl.read_text(encoding="utf-8")

# 1) remember_request: add color param + store
old_sig = '''def remember_request(
    *,
    avito_chat_id: str,
    query: str = "",
    part: str = "",
    model: str = "",
    client_name: str = "",
    source: str = "catalog_miss",
    extra: Optional[Dict[str, Any]] = None,
) -> Optional[Dict[str, Any]]:
    """Store unmet demand. Dedupes open entries by chat+part+model."""
'''
new_sig = '''def remember_request(
    *,
    avito_chat_id: str,
    query: str = "",
    part: str = "",
    model: str = "",
    color: str = "",
    client_name: str = "",
    source: str = "catalog_miss",
    extra: Optional[Dict[str, Any]] = None,
) -> Optional[Dict[str, Any]]:
    """Store unmet demand. Dedupes open entries by chat+part+model(+color)."""
'''
if "color: str = \"\"," not in wt.split("def remember_request")[1][:400]:
    if old_sig not in wt:
        raise SystemExit("remember_request sig not found")
    wt = wt.replace(old_sig, new_sig, 1)
    print("OK remember sig")
else:
    print("SKIP remember sig")

# After model normalize, also normalize color from query/message
old_norm = '''    m = _norm_model(m) if m else ""
    if not p or not m:
'''
new_norm = '''    m = _norm_model(m) if m else ""
    c = (color or "").strip().lower()
    if not c:
        try:
            from app.services.faq_rules import extract_requested_housing_color

            c = extract_requested_housing_color(query) or ""
        except Exception:
            c = ""
    if not p or not m:
'''
if "extract_requested_housing_color\n\n            c = extract" not in wt and "c = (color or \"\").strip()" not in wt:
    if old_norm not in wt:
        raise SystemExit("norm block not found")
    wt = wt.replace(old_norm, new_norm, 1)
    print("OK color from query")
else:
    print("SKIP color from query")

# Dedupe key includes color
old_dedupe = '''        if (
            r.get("status") == "open"
            and r.get("avito_chat_id") == chat
            and (r.get("part") or "").lower() == p.lower()
            and _norm_model(r.get("model") or "") == m
        ):
            r["query"] = query or r.get("query") or f"{p} {m}"
            r["updated_at"] = _iso()
            r["source"] = source
            if client_name:
                r["client_name"] = client_name
            if extra:
                r["extra"] = {**(r.get("extra") or {}), **extra}
            _save_active(rows)
            _log.info("waitlist_refreshed", id=r.get("id"), chat_id=chat, part=p, model=m)
            return r
'''
new_dedupe = '''        if (
            r.get("status") == "open"
            and r.get("avito_chat_id") == chat
            and (r.get("part") or "").lower() == p.lower()
            and _norm_model(r.get("model") or "") == m
            and (r.get("color") or "").lower() == c
        ):
            r["query"] = query or r.get("query") or f"{p} {m}"
            r["color"] = c
            r["updated_at"] = _iso()
            r["source"] = source
            if client_name:
                r["client_name"] = client_name
            if extra:
                r["extra"] = {**(r.get("extra") or {}), **extra}
            _save_active(rows)
            _log.info(
                "waitlist_refreshed",
                id=r.get("id"),
                chat_id=chat,
                part=p,
                model=m,
                color=c,
            )
            return r
'''
if 'and (r.get("color") or "").lower() == c' not in wt:
    if old_dedupe not in wt:
        raise SystemExit("dedupe block not found")
    wt = wt.replace(old_dedupe, new_dedupe, 1)
    print("OK dedupe color")
else:
    print("SKIP dedupe")

old_row = '''    row = {
        "id": str(uuid.uuid4())[:12],
        "avito_chat_id": chat,
        "part": p,
        "model": m,
        "query": query or f"{p} {m}",
        "client_name": client_name or "",
        "source": source,
'''
new_row = '''    row = {
        "id": str(uuid.uuid4())[:12],
        "avito_chat_id": chat,
        "part": p,
        "model": m,
        "color": c,
        "query": query or f"{p} {m}",
        "client_name": client_name or "",
        "source": source,
'''
if '"color": c,' not in wt:
    if old_row not in wt:
        raise SystemExit("row dict not found")
    wt = wt.replace(old_row, new_row, 1)
    print("OK row color field")
else:
    print("SKIP row color")

old_log = '''    _log.info("waitlist_remembered", id=row["id"], chat_id=chat, part=p, model=m)
    return row
'''
new_log = '''    _log.info(
        "waitlist_remembered",
        id=row["id"],
        chat_id=chat,
        part=p,
        model=m,
        color=c,
    )
    return row
'''
if "color=c," not in wt.split("waitlist_remembered")[1][:200] if "waitlist_remembered" in wt else True:
    if old_log in wt:
        wt = wt.replace(old_log, new_log, 1)
        print("OK remember log")
    else:
        print("SKIP remember log")

# item_fingerprint: include description
old_fp = '''def item_fingerprint(item: Dict[str, Any]) -> Dict[str, Any]:
    title = (item.get("title") or "").strip()
    part = _detect_part(title)
    model = _norm_model(title) or None
    return {
        "avito_item_id": item.get("avito_item_id"),
        "title": title,
        "url": item.get("url") or "",
        "price_rub": item.get("price_rub"),
        "part": part,
        "model": model,
        "is_active": item.get("is_active", 1),
    }
'''
new_fp = '''def item_fingerprint(item: Dict[str, Any]) -> Dict[str, Any]:
    title = (item.get("title") or "").strip()
    description = (item.get("description") or "").strip()
    part = _detect_part(f"{title} {description}")
    model = _norm_model(title) or _norm_model(description) or None
    return {
        "avito_item_id": item.get("avito_item_id"),
        "title": title,
        "description": description,
        "url": item.get("url") or "",
        "price_rub": item.get("price_rub"),
        "part": part,
        "model": model,
        "is_active": item.get("is_active", 1),
    }
'''
if '"description": description,' not in wt:
    if old_fp not in wt:
        raise SystemExit("item_fingerprint not found")
    wt = wt.replace(old_fp, new_fp, 1)
    print("OK fingerprint description")
else:
    print("SKIP fingerprint")

# find_matches: color filter
old_match = '''        if not parts_match(r.get("part") or "", fp.get("part"), fp.get("title") or ""):
            continue
        if not models_match(r.get("model") or "", fp.get("model")):
            continue
        hits.append(r)
'''
new_match = '''        if not parts_match(
            r.get("part") or "",
            fp.get("part"),
            f"{fp.get('title') or ''} {fp.get('description') or ''}",
        ):
            continue
        if not models_match(r.get("model") or "", fp.get("model")):
            continue
        want_color = (r.get("color") or "").strip().lower()
        if want_color:
            try:
                from app.services.faq_rules import _listing_matches_color

                if not _listing_matches_color(
                    fp.get("title") or "",
                    fp.get("description") or "",
                    want_color,
                ):
                    continue
            except Exception:
                # Fallback: substring in title/description
                blob = f"{fp.get('title') or ''} {fp.get('description') or ''}".lower()
                if want_color not in blob:
                    continue
        hits.append(r)
'''
if "want_color = (r.get(\"color\")" not in wt:
    if old_match not in wt:
        raise SystemExit("find_matches block not found")
    wt = wt.replace(old_match, new_match, 1)
    print("OK color match filter")
else:
    print("SKIP color match")

# build_client_message with color
old_msg = '''def build_client_message(req: Dict[str, Any], item: Dict[str, Any]) -> str:
    part = req.get("part") or "запчасть"
    model = req.get("model") or ""
    # pretty model
    pretty = model
    if pretty.lower().startswith("iphone"):
        pretty = "iPhone" + pretty[6:]
    title = (item.get("title") or "").strip()
    url = (item.get("url") or "").strip()
    price = item.get("price_rub")
    price_s = f"{int(price)} ₽" if price is not None else ""
    lines = [
        f"Здравствуйте! Ранее вы интересовались: {part} {pretty}.",
        "Появилось объявление — актуально ещё?",
    ]
    if title:
        bit = title
        if price_s:
            bit = f"{title} — {price_s}"
        lines.append(bit)
    if url:
        lines.append(url)
    return "\\n".join(lines)
'''
new_msg = '''def build_client_message(req: Dict[str, Any], item: Dict[str, Any]) -> str:
    part = req.get("part") or "запчасть"
    model = req.get("model") or ""
    color = (req.get("color") or "").strip()
    # pretty model
    pretty = model
    if pretty.lower().startswith("iphone"):
        pretty = "iPhone" + pretty[6:]
    title = (item.get("title") or "").strip()
    url = (item.get("url") or "").strip()
    price = item.get("price_rub")
    price_s = f"{int(price)} ₽" if price is not None else ""
    what = f"{part} {pretty}"
    if color:
        what = f"{part} {pretty} ({color})"
    if color:
        lines = [
            f"Добрый день! Актуально ли ещё по корпусу {pretty} — "
            f"есть вот такой вариант в {color} цвете?"
            if part in ("корпус", "крышк")
            else f"Добрый день! Ранее вы интересовались: {what}. "
            f"Появился вариант — актуально ещё?",
        ]
        # Fix: the ternary above is awkward for non-housing — rebuild cleanly
    lines = []
    if color and part in ("корпус", "крышк"):
        lines.append(
            f"Добрый день! Актуально ли ещё по корпусу {pretty} — "
            f"есть вот такой вариант в {color} цвете?"
        )
    elif color:
        lines.append(
            f"Добрый день! Ранее вы интересовались: {what}. "
            f"Появился вариант — актуально ещё?"
        )
    else:
        lines.append(
            f"Здравствуйте! Ранее вы интересовались: {part} {pretty}."
        )
        lines.append("Появилось объявление — актуально ещё?")
    if title:
        bit = title
        if price_s:
            bit = f"{title} — {price_s}"
        lines.append(bit)
    if url:
        lines.append(url)
    return "\\n".join(lines)
'''
# The new_msg has a messy dead branch - let me write a cleaner version
new_msg = '''def build_client_message(req: Dict[str, Any], item: Dict[str, Any]) -> str:
    part = req.get("part") or "запчасть"
    model = req.get("model") or ""
    color = (req.get("color") or "").strip()
    pretty = model
    if pretty.lower().startswith("iphone"):
        pretty = "iPhone" + pretty[6:]
    title = (item.get("title") or "").strip()
    url = (item.get("url") or "").strip()
    price = item.get("price_rub")
    price_s = f"{int(price)} ₽" if price is not None else ""

    if color and part in ("корпус", "крышк"):
        lines = [
            f"Добрый день! Актуально ли ещё по корпусу {pretty} — "
            f"есть вот такой вариант в {color} цвете?"
        ]
    elif color:
        lines = [
            f"Добрый день! Ранее вы интересовались: {part} {pretty} ({color}). "
            f"Появился вариант — актуально ещё?"
        ]
    else:
        lines = [
            f"Здравствуйте! Ранее вы интересовались: {part} {pretty}.",
            "Появилось объявление — актуально ещё?",
        ]
    if title:
        bit = f"{title} — {price_s}" if price_s else title
        lines.append(bit)
    if url:
        lines.append(url)
    return "\\n".join(lines)
'''
if "в {color} цвете" not in wt:
    if old_msg not in wt:
        # try with actual newlines already in file
        raise SystemExit("build_client_message not found exactly")
    wt = wt.replace(old_msg, new_msg, 1)
    print("OK client message color")
else:
    print("SKIP client message")

wl.write_text(wt, encoding="utf-8")

# --- conversation_service: pass color on housing miss + history ---
cs = ROOT / "app/services/conversation_service.py"
ct = cs.read_text(encoding="utf-8")

old_helper = '''    def _remember_waitlist(
        self,
        avito_chat_id: str,
        query: str,
        *,
        part: str = "",
        model: str = "",
        source: str = "catalog_miss",
    ) -> None:
        """Remember unmet part request for later catalog match."""
        try:
            from app.services.part_waitlist_service import remember_request

            remember_request(
                avito_chat_id=avito_chat_id,
                query=query or "",
                part=part or "",
                model=model or "",
                source=source,
            )
'''
new_helper = '''    def _remember_waitlist(
        self,
        avito_chat_id: str,
        query: str,
        *,
        part: str = "",
        model: str = "",
        color: str = "",
        source: str = "catalog_miss",
        history=None,
        current_message: str = "",
    ) -> None:
        """Remember unmet part request for later catalog match."""
        try:
            from app.services.part_waitlist_service import remember_request
            from app.services.faq_rules import extract_requested_housing_color

            c = (color or "").strip()
            if not c:
                c = extract_requested_housing_color(current_message) or ""
            if not c:
                for m in reversed(history or []):
                    if m.get("role") != "user":
                        continue
                    c = extract_requested_housing_color(m.get("content") or "") or ""
                    if c:
                        break

            remember_request(
                avito_chat_id=avito_chat_id,
                query=query or "",
                part=part or "",
                model=model or "",
                color=c,
                source=source,
            )
'''
if "color: str = \"\"," not in ct.split("def _remember_waitlist")[1][:350]:
    if old_helper not in ct:
        raise SystemExit("_remember_waitlist helper not found")
    ct = ct.replace(old_helper, new_helper, 1)
    print("OK helper color")
else:
    print("SKIP helper")

# housing miss: pass color + history + message
old_h = '''            if not search_results:
                text = f"{greeting_prefix}{HOUSING_NOT_FOUND}"
                self._remember_waitlist(
                    avito_chat_id, query, source="housing_miss"
                )
'''
new_h = '''            if not search_results:
                text = f"{greeting_prefix}{HOUSING_NOT_FOUND}"
                self._remember_waitlist(
                    avito_chat_id,
                    query,
                    color=color or "",
                    source="housing_miss",
                    history=history,
                    current_message=current_message,
                )
'''
if "color=color or" not in ct:
    if old_h not in ct:
        raise SystemExit("housing remember call not found")
    ct = ct.replace(old_h, new_h, 1)
    print("OK housing pass color")
else:
    print("SKIP housing pass")

cs.write_text(ct, encoding="utf-8")

# --- catalog import: include description in fresh_items ---
ci = ROOT / "app/services/catalog_import_service.py"
it = ci.read_text(encoding="utf-8")

# two places where fresh_items.append
it2 = it.replace(
    '''                        fresh_items.append(
                            {
                                "avito_item_id": avito_item_id,
                                "title": data["title"],
                                "url": row.url or data.get("url") or "",
                                "price_rub": data.get("price_rub"),
                                "is_active": 1,
                            }
                        )''',
    '''                        fresh_items.append(
                            {
                                "avito_item_id": avito_item_id,
                                "title": data["title"],
                                "description": data.get("description") or "",
                                "url": row.url or data.get("url") or "",
                                "price_rub": data.get("price_rub"),
                                "is_active": 1,
                            }
                        )''',
    1,
)
it2 = it2.replace(
    '''                        fresh_items.append(
                            {
                                "avito_item_id": avito_item_id,
                                "title": data["title"],
                                "url": data.get("url") or "",
                                "price_rub": data.get("price_rub"),
                                "is_active": 1,
                            }
                        )''',
    '''                        fresh_items.append(
                            {
                                "avito_item_id": avito_item_id,
                                "title": data["title"],
                                "description": data.get("description") or "",
                                "url": data.get("url") or "",
                                "price_rub": data.get("price_rub"),
                                "is_active": 1,
                            }
                        )''',
    1,
)
if it2 == it:
    if "description\": data.get(\"description\")" in it:
        print("SKIP fresh_items description already")
    else:
        raise SystemExit("fresh_items blocks not found")
else:
    ci.write_text(it2, encoding="utf-8")
    print("OK fresh_items description")

# /waitlist show color
wh = ROOT / "app/api/webhook.py"
wht = wh.read_text(encoding="utf-8")
old_wl_line = '''                    lines.append(
                        f"• {r.get('part')} {r.get('model')} — "
                        f"<code>reply:{r.get('avito_chat_id')}</code>"
                    )
'''
new_wl_line = '''                    col = r.get("color") or ""
                    col_s = f" ({col})" if col else ""
                    lines.append(
                        f"• {r.get('part')} {r.get('model')}{col_s} — "
                        f"<code>reply:{r.get('avito_chat_id')}</code>"
                    )
'''
if 'col = r.get("color")' not in wht:
    if old_wl_line not in wht:
        print("WARN waitlist list line not found")
    else:
        wh.write_text(wht.replace(old_wl_line, new_wl_line, 1), encoding="utf-8")
        print("OK /waitlist color")
else:
    print("SKIP /waitlist color")

print("DONE")
