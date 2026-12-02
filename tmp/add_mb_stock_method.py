#!/usr/bin/env python3
from pathlib import Path

CONV = Path("/root/avito-bot/app/services/conversation_service.py")
FAQ = Path("/root/avito-bot/app/services/faq_rules.py")

# Fix any doubled-backslash regex in the new MB block
faq = FAQ.read_text(encoding="utf-8")
# Ensure working regex has proper \s and \b
import re

# Show MB working regex lines
for i, line in enumerate(faq.splitlines(), 1):
    if "_MB_WORKING_YES_RE" in line or "_MB_SWAP_YES_RE" in line or "_MB_STOCK_PART_RE" in line:
        print(i, repr(line[:120]))
    if i > 5470 and "жи trace" in line:
        print("BAD TYPO", i, line)

method = '''
    async def _try_motherboard_stock_flow(
        self,
        *,
        current_message: str,
        history,
        greeting_prefix: str,
        avito_chat_id: str,
        item_id=None,
    ):
        """Плата + модель → каталог; затем рабочая / swap follow-up."""
        purpose = answer_motherboard_purpose_followup(current_message, history)
        if purpose == MOTHERBOARD_WORKING_REPLY:
            clear_motherboard_catalog_pending(avito_chat_id)
            return {"text": f"{greeting_prefix}{purpose}"}
        if purpose == "__SWAP__":
            pending = get_motherboard_catalog_pending(avito_chat_id)
            results = (pending or {}).get("results") or []
            query = (pending or {}).get("query")
            if not results:
                query = motherboard_catalog_query(current_message, history)
                if query:
                    results = await self.avito.search_items(
                        query, limit=CATALOG_SEARCH_LIMIT
                    )
            cheapest = pick_cheapest_catalog_item(results)
            clear_motherboard_catalog_pending(avito_chat_id)
            if not cheapest or not cheapest.get("url"):
                return {
                    "text": (
                        f"{greeting_prefix}"
                        "Для swap сейчас не вижу однозначного лота с ценой — "
                        "гляну ещё и вернусь."
                    )
                }
            price = cheapest.get("price")
            price_s = f"{price}₽" if price is not None else ""
            title_s = cheapest.get("title") or "лот"
            link_msg = (
                f"{MOTHERBOARD_SWAP_PICK_LINE}\\n"
                f"{title_s}"
                + (f" — {price_s}" if price_s else "")
                + f"\\n{cheapest.get('url')}"
            )
            # fix newlines below without double escape
            link_msg = (
                f"{MOTHERBOARD_SWAP_PICK_LINE}\\n"
                f"{title_s}"
            )
            return {"text": "PLACEHOLDER"}

'''

# Write method cleanly without escape hell
method = '''
    async def _try_motherboard_stock_flow(
        self,
        *,
        current_message: str,
        history,
        greeting_prefix: str,
        avito_chat_id: str,
        item_id=None,
    ):
        """Плата + модель → каталог; затем рабочая / swap follow-up."""
        purpose = answer_motherboard_purpose_followup(current_message, history)
        if purpose == MOTHERBOARD_WORKING_REPLY:
            clear_motherboard_catalog_pending(avito_chat_id)
            return {"text": f"{greeting_prefix}{purpose}"}
        if purpose == "__SWAP__":
            pending = get_motherboard_catalog_pending(avito_chat_id)
            results = (pending or {}).get("results") or []
            if not results:
                query = motherboard_catalog_query(current_message, history)
                if query:
                    results = await self.avito.search_items(
                        query, limit=CATALOG_SEARCH_LIMIT
                    )
            cheapest = pick_cheapest_catalog_item(results)
            clear_motherboard_catalog_pending(avito_chat_id)
            if not cheapest or not cheapest.get("url"):
                return {
                    "text": (
                        f"{greeting_prefix}"
                        "Для swap сейчас не вижу однозначного лота с ценой — "
                        "гляну ещё и вернусь."
                    )
                }
            price = cheapest.get("price")
            price_s = f"{price}₽" if price is not None else ""
            title_s = cheapest.get("title") or "лот"
            lines = [MOTHERBOARD_SWAP_PICK_LINE, title_s]
            if price_s:
                lines[1] = f"{title_s} — {price_s}"
            lines.append(str(cheapest.get("url")))
            return {"text": f"{greeting_prefix}" + "\\n".join(lines)}

        if not is_motherboard_stock_request(current_message):
            return None

        query = motherboard_catalog_query(current_message, history)
        if not query:
            return {"text": f"{greeting_prefix}{MOTHERBOARD_NEED_MODEL}"}

        search_results = await self.avito.search_items(
            query, limit=CATALOG_SEARCH_LIMIT
        )
        if item_id:
            search_results = [
                r
                for r in (search_results or [])
                if str(r.get("avito_item_id")) != str(item_id)
            ]
        if not search_results:
            return {"text": f"{greeting_prefix}{MOTHERBOARD_NOT_FOUND}"}

        set_motherboard_catalog_pending(
            avito_chat_id, query=query, results=search_results
        )
        block = format_motherboard_catalog_block(search_results)
        return {"text": f"{greeting_prefix}{block}"}

'''

# Fix the "\\n".join to real newline join in the written file
method = method.replace('"\\n".join(lines)', '"\\n".join(lines)')
# Actually in this non-raw string, "\\n".join becomes "\n".join in the value - correct for source!

conv = CONV.read_text(encoding="utf-8")
if "async def _try_motherboard_stock_flow(" in conv:
    print("method exists")
else:
    anchor = "    async def seller_catalog_search_reply("
    if anchor not in conv:
        raise SystemExit("anchor missing")
    conv = conv.replace(anchor, method + "\n" + anchor, 1)
    CONV.write_text(conv, encoding="utf-8")
    print("OK method inserted")

# Verify join line
conv = CONV.read_text(encoding="utf-8")
idx = conv.index("async def _try_motherboard_stock_flow")
snippet = conv[idx:idx+1800]
print("--- snippet join ---")
for line in snippet.splitlines():
    if "join" in line or "SWAP_PICK" in line:
        print(repr(line))

# Fix faq regex escapes with chr
faq = FAQ.read_text(encoding="utf-8")
# Find _MB_STOCK_PART_RE block - ensure (?<![оа])\b works
start = faq.index("_MB_STOCK_PART_RE = re.compile")
end = faq.index("MOTHERBOARD_PURPOSE_Q =", start)
chunk = faq[start:end]
print("part_re chunk has backspace?", "\x08" in chunk)
print(repr(chunk[:200]))

# Compile check
import ast
ast.parse(FAQ.read_text())
ast.parse(CONV.read_text())
print("AST OK")
