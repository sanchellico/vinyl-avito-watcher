#!/usr/bin/env python3
from pathlib import Path

p = Path("/root/avito-bot/app/services/conversation_service.py")
t = p.read_text(encoding="utf-8")
broken = """        else:
                        self._remember_waitlist(
                avito_chat_id, query, source=\"seller_catalog_miss\"
            )
await self.telegram.send_to_all_admins(
"""
fixed = """        else:
            self._remember_waitlist(
                avito_chat_id, query, source=\"seller_catalog_miss\"
            )
            await self.telegram.send_to_all_admins(
"""
if broken not in t:
    raise SystemExit("broken snippet not found")
p.write_text(t.replace(broken, fixed, 1), encoding="utf-8")
print("OK fixed indent")
