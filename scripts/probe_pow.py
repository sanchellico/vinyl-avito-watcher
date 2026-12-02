from curl_cffi import requests
import re

proxy = "socks5://services0BLJt:75xb8geE9G@178.171.102.201:50100"
r = requests.get(
    "https://www.avito.ru/all/hobbi_i_otdyh/kollektsionirovanie/plastinki?q=%D0%B2%D0%B8%D0%BD%D0%B8%D0%BB&s=104",
    proxies={"http": proxy, "https": proxy},
    impersonate="chrome131",
    timeout=30,
)
print("status", r.status_code)
print("set-cookie", r.headers.get("set-cookie"))
text = r.text
open("/tmp/avito439.html", "w").write(text)
print("len", len(text))
for pat in [
    r"pow_challenge",
    r"firewallPow[^\"']*",
    r"/web/3/[^\"]+",
    r"src=\"(/[^\"]+\.js[^\"]*)\"",
]:
    ms = re.findall(pat, text)
    print(pat, "=>", ms[:10])
print("---HEAD---")
print(text[:3000])
print("---TAIL---")
print(text[-2000:])
