"""Taille des dernières images des 3 webcams (aucune clé)."""
import re, struct, urllib.request
UA = {"User-Agent": "Mozilla/5.0 (Android 14; Mobile) nivo-neige"}
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read(), r.headers
def size(b):
    i = 2
    while i < len(b):
        if b[i] != 0xFF: i += 1; continue
        m = b[i+1]
        if m in (0xC0, 0xC1, 0xC2): h, w = struct.unpack(">HH", b[i+5:i+9]); return w, h
        i += 2 + struct.unpack(">H", b[i+2:i+4])[0]
for page, pat in [("https://www.skaping.com/chamrousse/la-croix", r"//skaping\.s3\.gra\.io\.cloud\.ovh\.net/chamrousse/la-croix/\d{4}/\d\d/\d\d/(?:large/)?\d\d-\d\d\.jpg"),
                  ("https://www.skaping.com/les2alpes/3400m", r"//skaping\.s3\.gra\.io\.cloud\.ovh\.net/les-2-alpes/3400/\d{4}/\d\d/\d\d/(?:large/)?\d\d-\d\d\.jpg"),
                  ("https://app.webcam-hd.com/orcieres-1850/le-drouvet", r"https://skol-webcams-archives\.s3\.fr-par\.scw\.cloud/archives/[\w-]+/(?:1080|small|mega)/\d{4}/\d\d/\d\d/[\w-]+\.jpg")]:
    body = get(page)[0].decode("utf-8", "replace").replace("\\/", "/")
    found = sorted(set(re.findall(pat, body)))
    print("\n==", page, len(body)); 
    for u in found:
        u = u if u.startswith("http") else "https:" + u
        b, h = get(u); print(u, h.get("content-type"), len(b), size(b), h.get("access-control-allow-origin"), h.get("cache-control"))
    i = body.find("le-drouvet"); 
    for m in re.findall(r'"(?:name|title|label)"\s*:\s*"([^"]{2,60})"', body)[:15]: print("NOM", m)
