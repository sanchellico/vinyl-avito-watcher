from curl_cffi import requests
import json, re, sys
sys.path.insert(0, "/root/vinyl-avito-watcher")
from watcher.avito import _ensure_session, _cookie_header, _proxy_kwargs, UA

proxy = "socks5://services0BLJt:75xb8geE9G@178.171.102.201:50100"
cookies = _ensure_session(proxy)
headers = {
    "Accept": "text/html",
    "User-Agent": UA,
    "Cookie": _cookie_header(cookies),
}
url = "https://www.avito.ru/all/hobbi_i_otdyh/kollektsionirovanie/plastinki?s=104"
r = requests.get(url, impersonate="chrome131", timeout=30, headers=headers, **_proxy_kwargs(proxy))
print("status", r.status_code, "len", len(r.text))
# look for categoryId
for m in re.findall(r"categoryId[\"'=:\s]+(\d+)", r.text)[:20]:
    print("categoryId", m)
for m in re.findall(r'"id"\s*:\s*(\d{2,5}).{0,40}пластинок', r.text, re.I)[:10]:
    print("near", m)
# try embedded state
m = re.search(r"window\.__initialData__\s*=\s*(\{.+?\});\s*</script>", r.text, re.S)
if not m:
    m = re.search(r'"categoryId"\s*:\s*(\d+)', r.text)
    print("first categoryId", m.group(1) if m else None)
else:
    print("got initialData")
# also probe a few known IDs
from watcher.avito import fetch_search
for cid in [28, 36, 105, 106, 20, 38, 39, 612]:
    try:
        items = fetch_search("beatles", category_id=cid, proxy=proxy)
        sample = [(it.price, it.title[:50], it.url.split("?")[0]) for it in items[:3]]
        print("CID", cid, "n=", len(items), sample)
    except Exception as e:
        print("CID", cid, "ERR", e)
