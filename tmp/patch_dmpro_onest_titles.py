#!/usr/bin/env python3
from pathlib import Path

theme = Path(
    "/var/lib/docker/volumes/deviceme-pro_pro_wp_data/_data/wp-content/themes/deviceme-pro"
)

fn = theme / "functions.php"
src = fn.read_text()
old = "family=IBM+Plex+Sans:wght@500;600;700&family=Manrope"
new = "family=Onest:wght@500;600;700&family=Manrope"
if old not in src:
    raise SystemExit("FAIL fonts url")
src = src.replace(old, new, 1)
for v in ("1.2.6", "1.2.5", "1.2.4"):
    if f"'{v}'" in src:
        src = src.replace(f"'{v}'", "'1.2.7'", 1)
        break
else:
    raise SystemExit("FAIL version")
fn.write_text(src)
print("functions OK")

css = theme / "assets/css/pro.css"
c = css.read_text()
if not c.lstrip().startswith(":root"):
    raise SystemExit("FAIL css dirty: " + repr(c[:60]))
old_var = '--dmpro-product-title: "IBM Plex Sans", "Manrope", system-ui, sans-serif;'
new_var = '--dmpro-product-title: "Onest", "Manrope", system-ui, sans-serif;'
if old_var not in c:
    raise SystemExit("FAIL product-title var missing")
css.write_text(c.replace(old_var, new_var, 1))
print("css OK")
