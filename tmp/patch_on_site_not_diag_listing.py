#!/usr/bin/env python3
"""Diagnostic panic listing: no on-site master intake; stricter on-site markers."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")

t = FAQ.read_text(encoding="utf-8")

listing_fn = '''

def is_panic_diagnostic_listing(title: str = "", description: str = "") -> bool:
    """Объявление «разбор panic-full» — без сценария выезда мастера."""
    blob = f"{title or ''} {description or ''}".lower()
    if not blob.strip():
        return False
    return bool(
        re.search(
            r"диагност\w*.{0,40}panic|panic[- ]?full.{0,40}(?:причин|ребут|диагност)|"
            r"причин\w*.{0,30}ребут.{0,40}panic|"
            r"разгадать\s+panic|расшифр\w*.{0,20}panic",
            blob,
            re.I,
        )
    )
'''

if "def is_panic_diagnostic_listing" not in t:
    anchor = "def answer_on_site_repair("
    t = t.replace(anchor, listing_fn + "\n" + anchor, 1)
    print("OK listing fn")

old_markers = """ON_SITE_INTAKE_MARKERS = (
    "модель iphone и что именно",
    "куда нужно подъехать",
    "в какое время вам",
    "информацию для выезда мастера записал",
)"""
new_markers = """ON_SITE_INTAKE_MARKERS = (
    "отлично. подскажите, пожалуйста, модель iphone",
    "куда нужно подъехать? напишите, где вы находитесь",
    "нужно сегодня или в другой день",
    "информацию для выезда мастера записал",
)"""
if old_markers in t:
    t = t.replace(old_markers, new_markers, 1)
    print("OK markers")

old_body = '''def answer_on_site_repair(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
    last_bot_msg: Optional[str] = None,
    title: str = "",
) -> Optional[Dict[str, Any]]:
    """On-site repair: price quote and master call intake. Returns {text, notify_admin}."""
    if _on_site_flow_completed(history):
        return None'''
new_body = '''def answer_on_site_repair(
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
if "is_panic_diagnostic_listing(title" not in t:
    if old_body not in t:
        raise SystemExit("FAIL answer_on_site_repair head")
    t = t.replace(old_body, new_body, 1)
    print("OK answer_on_site guard")

old_escape = '''    r"удаленн|panic[- ]?full|журнал\\s+диагност|"
    r"помочь\\s+выясн|выяснить\\s+причин|"
    r"сам\\s+приед|приеду\\s+сам|подъед\\w*\\s+сам|"
    r"лучше\\s+(?:сам\\s+)?приед|самовывоз|"
    r"такой\\s+вопрос|другой\\s+вопрос",'''
new_escape = '''    r"удаленн|panic[- ]?full|журнал\\s+диагност|"
    r"помочь\\s+выясн|выяснить\\s+причин|"
    r"перезагруз|ребут|boot\\s*loop|циклич\\w*\\s+перезагруз|"
    r"сам\\s+приед|приеду\\s+сам|подъед\\w*\\s+сам|"
    r"лучше\\s+(?:сам\\s+)?приед|самовывоз|"
    r"такой\\s+вопрос|другой\\s+вопрос",'''
if "перезагруз|ребут" in t[t.find("_ON_SITE_TOPIC_ESCAPE_RE"): t.find("_ON_SITE_TOPIC_ESCAPE_RE")+400]:
    print("SKIP escape")
elif old_escape in t:
    t = t.replace(old_escape, new_escape, 1)
    print("OK escape reboot")

# pass description into answer_on_site_repair from conversation_service
CS = Path("/root/avito-bot/app/services/conversation_service.py")
ct = CS.read_text(encoding="utf-8")
old_call = """        result = answer_on_site_repair(
            current_message,
            history=history,
            last_bot_msg=last_bot_msg,
            title=title,
        )"""
new_call = """        result = answer_on_site_repair(
            current_message,
            history=history,
            last_bot_msg=last_bot_msg,
            title=title,
            description=description,
        )"""
if "description=description" in ct and "answer_on_site_repair" in ct:
    # fix signature of _try_on_site_repair_response if needed
    pass
if old_call in ct:
    # add description param to method
    old_sig = """        result = answer_on_site_repair(
            current_message,
            history=history,
            last_bot_msg=last_bot_msg,
            title=title,
        )"""
    if old_sig in ct:
        # need description in _try_on_site_repair_response - check if available
        pass

# Simpler: patch _try_on_site_repair_response to accept description from caller
old_try = """    async def _try_on_site_repair_response(
        self,
        current_message: str,
        history: Optional[List[Dict]],
        title: str,
        last_bot_msg: Optional[str],
        greeting_prefix: str,
        client_name: str,
        avito_chat_id: str,
    ) -> Optional[Dict[str, Any]]:
        result = answer_on_site_repair(
            current_message,
            history=history,
            last_bot_msg=last_bot_msg,
            title=title,
        )"""
new_try = """    async def _try_on_site_repair_response(
        self,
        current_message: str,
        history: Optional[List[Dict]],
        title: str,
        last_bot_msg: Optional[str],
        greeting_prefix: str,
        client_name: str,
        avito_chat_id: str,
        description: str = "",
    ) -> Optional[Dict[str, Any]]:
        result = answer_on_site_repair(
            current_message,
            history=history,
            last_bot_msg=last_bot_msg,
            title=title,
            description=description,
        )"""
if new_try.split("description")[0] in ct and "description=description" not in ct:
    if old_try in ct:
        ct = ct.replace(old_try, new_try, 1)
        print("OK try_on_site signature")
    old_invoke = """        on_site_reply = await self._try_on_site_repair_response(
            current_message,
            history,
            title,
            last_bot_msg,
            greeting_prefix,
            client_name,
            avito_chat_id,
        )"""
    new_invoke = """        on_site_reply = await self._try_on_site_repair_response(
            current_message,
            history,
            title,
            last_bot_msg,
            greeting_prefix,
            client_name,
            avito_chat_id,
            description,
        )"""
    if old_invoke in ct:
        ct = ct.replace(old_invoke, new_invoke, 1)
        print("OK on_site invoke")
    CS.write_text(ct, encoding="utf-8")

FAQ.write_text(t, encoding="utf-8")
print("DONE")