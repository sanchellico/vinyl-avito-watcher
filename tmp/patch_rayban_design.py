"""Apply the approved Ray-Ban layout and add its menu button."""
from pathlib import Path

ROOT = Path("/root/price_bot")

STYLE = '''
def style_rayban_line(model: str, price: str) -> str:
    """Brand stays in the header. Bold model, generation, size, and price."""
    name = re.sub(r"^(?:Ray-Ban Meta\\s+)+", "", model.strip(), flags=re.I)
    name = re.sub(r"^Ray[- ]?Ban\\s+", "", name, flags=re.I).strip()
    parts = re.match(
        r"^(?P<model>.+?)\\s+Gen\\s+(?P<gen>\\d+)\\s+(?P<rest>.+?)\\s+(?P<size>[SML])$",
        name,
    )
    if not parts:
        return f"{name} **{price} ₽**"
    return (
        f"**{parts.group('model')} Gen {parts.group('gen')}** "
        f"{parts.group('rest')} **{parts.group('size')}** **{price} ₽**"
    )


'''

ray_path = ROOT / "merge_rayban.py"
ray = ray_path.read_text()
if "def style_rayban_line" not in ray:
    needle = "def merge_rayban(items):"
    if needle not in ray:
        raise SystemExit("merge_rayban function missing")
    ray = ray.replace(needle, STYLE + needle, 1)
ray = ray.replace(
    '        disp = f"{model} {fmt} ₽"\n',
    '        disp = style_rayban_line(model, fmt)\n',
)
old_append = '        lines.append(f"**{disp}**")\n'
new_append = '        lines.append(disp)\n'
if old_append not in ray:
    if new_append not in ray:
        raise SystemExit("bold wrap line missing")
else:
    ray = ray.replace(old_append, new_append, 1)
ray_path.write_text(ray)
print("patched merge_rayban.py")

menu_path = ROOT / "update_menu.py"
menu = menu_path.read_text()
if "MSG_RAYBAN" not in menu:
    menu = menu.replace(
        "    MSG_DYSON,\n",
        "    MSG_DYSON,\n    MSG_RAYBAN,\n",
        1,
    )
old_row = '''        [
            Button.url("💨 Dyson", f"{LINK}/{MSG_DYSON}"),
            Button.url("🏷️ Уценка", f"{LINK}/{MSG_UCENKA}"),
        ],'''
new_row = '''        [
            Button.url("💨 Dyson", f"{LINK}/{MSG_DYSON}"),
            Button.url("🕶️ Ray-Ban", f"{LINK}/{MSG_RAYBAN}"),
            Button.url("🏷️ Уценка", f"{LINK}/{MSG_UCENKA}"),
        ],'''
if old_row not in menu:
    if "Ray-Ban" in menu:
        print("menu already has Ray-Ban")
    else:
        raise SystemExit("dyson row missing")
else:
    menu = menu.replace(old_row, new_row, 1)
    menu = menu.replace(
        "    # RayBan msg 117 missing — dropped from menu.\n",
        "",
    )
menu_path.write_text(menu)
print("patched update_menu.py")
