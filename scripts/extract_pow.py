import re

text = open("/tmp/avito439.html").read()
# extract script body
m = re.search(r"<script>\s*(.*?)\s*</script>\s*</body>", text, re.S)
if not m:
    print("no script")
else:
    open("/tmp/avito_pow.js", "w").write(m.group(1))
    print(m.group(1))
