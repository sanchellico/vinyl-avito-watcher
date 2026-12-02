#!/usr/bin/env python3
from pathlib import Path

path = Path("/tmp/front-page.php")
src = path.read_text(encoding="utf-8")

if "dm-hero-04-iphone-duo.jpg" in src:
    print("already patched")
    raise SystemExit(0)

marker = "dm-hero-03-watch-airpods.jpg"
i = src.find(marker)
if i < 0:
    raise SystemExit("marker not found")

# Insert after the third slide's closing `),` that follows the marker.
# Pattern: ...watch-airpods...),\n        );
close_idx = src.find("\n        );", i)
if close_idx < 0:
    raise SystemExit("array close not found")

addition = """
            array(
                'src' => $dm_hero_uri . '/dm-hero-04-iphone-duo.jpg',
                'alt' => 'DeviceMe.ru и DeviceMe.pro — магазин и сервис Apple',
            ),"""

# Place addition before the closing `        );`
new_src = src[:close_idx] + addition + src[close_idx:]
path.write_text(new_src, encoding="utf-8")
print("OK patched front-page.php with dm-hero-04")
