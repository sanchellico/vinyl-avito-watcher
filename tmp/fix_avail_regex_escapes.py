#!/usr/bin/env python3
from pathlib import Path

p = Path("/root/avito-bot/app/services/faq_rules.py")
t = p.read_text(encoding="utf-8")

# In source file we need r"...\bакб\b..." (one backslash before b)
# and r"...сам\s+забер..." (one backslash before s)

batt_wrong = 'r"аккумулятор|\\bакб\\b|батаре"'  # what may be in file: \\b as two chars each? 
# Print actual occurrences
import re as _re
for m in _re.finditer(r'аккумулятор\|.*?батаре', t):
    print("found batt fragment:", repr(m.group(0)))

for m in _re.finditer(r'самовывоз\|забер.*?забер"', t):
    print("found pickup fragment:", repr(m.group(0)))

# Replace any doubled-backslash versions with correct single-backslash in source
# File bytes for wrong: backslash backslash b
wrong_batt = 'аккумулятор|\\\\bакб\\\\b|батаре'
right_batt = 'аккумулятор|\\bакб\\b|батаре'
# In this Python script string:
# wrong_batt value is: аккумулятор|\bакб\b with DOUBLE backslashes? 
# '\\\\b' in normal string → '\\b' (backslash + b) in value
# We need file to contain backslash-b which is one backslash.

# Let's be explicit with chr:
right_batt_frag = "аккумулятор|" + chr(92) + "bакб" + chr(92) + "b|батаре"
wrong_batt_frag = "аккумулятор|" + chr(92) + chr(92) + "bакб" + chr(92) + chr(92) + "b|батаре"

print("right_batt_frag", repr(right_batt_frag))
print("wrong in file?", wrong_batt_frag in t)
print("right in file?", right_batt_frag in t)

if wrong_batt_frag in t:
    t = t.replace(wrong_batt_frag, right_batt_frag)
    print("replaced wrong batt")
elif right_batt_frag in t:
    print("batt already correct")
else:
    raise SystemExit("batt fragment not found in either form")

right_pick_frag = "сам" + chr(92) + "s+забер"
wrong_pick_frag = "сам" + chr(92) + chr(92) + "s+забер"
print("wrong pick?", wrong_pick_frag in t)
print("right pick?", right_pick_frag in t)
if wrong_pick_frag in t:
    t = t.replace(wrong_pick_frag, right_pick_frag)
    print("replaced wrong pick")
elif right_pick_frag in t:
    print("pick already correct")
else:
    # maybe missing entirely
    print("WARN pick fragment not found")

p.write_text(t, encoding="utf-8")

# Runtime check
import ast
ast.parse(t)
code = (
    "import re\n"
    f"pat = re.compile(r\"{right_batt_frag}\")\n"
    "assert pat.search('акб')\n"
    "assert pat.search('аккумулятор')\n"
    f"pat2 = re.compile(r\"самовывоз|забер|приед|подъед|лично|{right_pick_frag}\")\n"
    "assert pat2.search('сам заберу')\n"
    "print('regex runtime OK')\n"
)
# right_batt_frag already has single backslashes - embedding in r\"...\" via f-string
# safer exec:
ns = {}
exec(
    "import re\n"
    "pat = re.compile(" + repr(right_batt_frag) + ")\n"
    "assert pat.search('акб'), pat.pattern\n"
    "pat2 = re.compile(" + repr("самовывоз|забер|приед|подъед|лично|" + right_pick_frag) + ")\n"
    "assert pat2.search('сам заберу')\n"
    "print('regex runtime OK')\n",
    ns,
)
print("FILE OK")
