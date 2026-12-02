#!/usr/bin/env python3
"""Wire the inbound voice line into the Avito bot Telegram menu and HTTP API."""

from pathlib import Path

ROOT = Path("/root/avito-bot")
webhook = ROOT / "app/api/webhook.py"
main = ROOT / "app/main.py"

wh = webhook.read_text()
mn = main.read_text()

old_help = '                "/catalog — обновить базу объявлений (пришли .xlsx автозагрузки)\\n"'
new_help = (
    '                "/call — репетиция звонка по каталогу\\n"\n'
    '                "/catalog — обновить базу объявлений (пришли .xlsx автозагрузки)\\n"'
)
if old_help not in wh:
    raise SystemExit("help anchor missing")
wh = wh.replace(old_help, new_help, 1)

old_cat = '        elif text.startswith("/catalog"):'
new_cat = '''        elif text.startswith("/call"):
            from app.services.voice_line import handle_admin_call

            await _send(await handle_admin_call(user_id, text))

        elif text.startswith("/catalog"):'''
if old_cat not in wh:
    raise SystemExit("catalog anchor missing")
wh = wh.replace(old_cat, new_cat, 1)

old_status = '''                f"{_sub_line}"
                f"{'🔇 Тихий режим (только важные)' if quiet_mode else '🔔 Все уведомления'}"'''
new_status = '''                f"{_sub_line}"
                f"{_voice_line}\\n"
                f"{'🔇 Тихий режим (только важные)' if quiet_mode else '🔔 Все уведомления'}"'''
if old_status not in wh:
    raise SystemExit("status anchor missing")
wh = wh.replace(old_status, new_status, 1)

old_sub = '''            except Exception:
                _sub_line = ""
            _catalog_line = ""'''
new_sub = '''            except Exception:
                _sub_line = ""
            try:
                from app.services.voice_line import line_status
                _voice_line = line_status()
            except Exception:
                _voice_line = ""
            _catalog_line = ""'''
if old_sub not in wh:
    raise SystemExit("sub anchor missing")
wh = wh.replace(old_sub, new_sub, 1)

old_call = '''@router.post("/webhook/avito/call")
async def avito_call_webhook(request: Request):
    data = await request.json()
    logger.info("avito_call_webhook", data=data)
    return {"status": "ok"}
'''
new_call = old_call + '''

@router.post("/voice/turn")
async def voice_turn(request: Request):
    """Phone bridge. Header X-Voice-Secret must match data/voice_line_secret."""
    from fastapi.responses import JSONResponse
    from app.services.voice_line import http_turn, secret_ok

    if not secret_ok(request.headers.get("x-voice-secret", "")):
        raise HTTPException(status_code=403, detail="forbidden")
    body = await request.json()
    call_id = str(body.get("call_id") or "").strip()
    if not call_id:
        return JSONResponse({"say": "", "done": False}, status_code=400)
    result = await http_turn(
        call_id,
        str(body.get("text") or ""),
        caller=str(body.get("caller") or ""),
    )
    return result
'''
if old_call not in wh:
    raise SystemExit("call webhook anchor missing")
wh = wh.replace(old_call, new_call, 1)

old_cmd = '        {"command": "catalog", "description": "Обновить каталог из XLSX автозагрузки"},'
new_cmd = '''        {"command": "call", "description": "Репетиция звонка по каталогу"},
        {"command": "catalog", "description": "Обновить каталог из XLSX автозагрузки"},'''
if old_cmd not in mn:
    raise SystemExit("command menu anchor missing")
mn = mn.replace(old_cmd, new_cmd, 1)

webhook.write_text(wh)
main.write_text(mn)
print("patched")
