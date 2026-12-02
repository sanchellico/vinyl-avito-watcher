#!/usr/bin/env python3
from pathlib import Path

faq = Path("/root/avito-bot/app/services/faq_rules.py")
t = faq.read_text(encoding="utf-8")
old = '''def answer_on_site_repair(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
    last_bot_msg: Optional[str] = None,
    title: str = "",
) -> Optional[Dict[str, Any]]:
    """On-site repair: price quote and master call intake. Returns {text, notify_admin}."""
    if _on_site_flow_completed(history):
        return None'''
new = '''def answer_on_site_repair(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
    last_bot_msg: Optional[str] = None,
    title: str = "",
    description: str = "",
) -> Optional[Dict[str, Any]]:
    """On-site repair: price quote and master call intake. Returns {text, notify_admin}."""
    if is_panic_diagnostic_listing(title, description):
        return None
    if _on_site_flow_completed(history):
        return None'''
if "is_panic_diagnostic_listing(title, description)" not in t:
    if old not in t:
        raise SystemExit("FAIL faq")
    t = t.replace(old, new, 1)
    faq.write_text(t, encoding="utf-8")
    print("OK faq")
else:
    print("SKIP faq")

cs = Path("/root/avito-bot/app/services/conversation_service.py")
ct = cs.read_text(encoding="utf-8")
old_try = """        result = answer_on_site_repair(
            current_message,
            history=history,
            last_bot_msg=last_bot_msg,
            title=title,
        )"""
new_try = """        result = answer_on_site_repair(
            current_message,
            history=history,
            last_bot_msg=last_bot_msg,
            title=title,
            description=description,
        )"""
if "description=description,\n        )" not in ct and old_try in ct:
    # add param to wrapper method signature
    ct = ct.replace(
        "        avito_chat_id: str,\n    ) -> Optional[Dict[str, Any]]:\n        result = answer_on_site_repair(",
        "        avito_chat_id: str,\n        description: str = \"\",\n    ) -> Optional[Dict[str, Any]]:\n        result = answer_on_site_repair(",
        1,
    )
    ct = ct.replace(old_try, new_try, 1)
    ct = ct.replace(
        "            avito_chat_id,\n        )\n        if on_site_reply:",
        "            avito_chat_id,\n            description,\n        )\n        if on_site_reply:",
        1,
    )
    cs.write_text(ct, encoding="utf-8")
    print("OK cs")
else:
    print("SKIP cs")