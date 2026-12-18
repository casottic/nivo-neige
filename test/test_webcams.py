"""Cherche comment obtenir la dernière image de chaque webcam (aucune clé)."""
import re, urllib.request
from datetime import datetime, timezone
UA = {"User-Agent": "Mozilla/5.0 (Android 14; Mobile) nivo-neige"}
def get(url, n=600):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
            b = r.read(); print("\n==", url, r.status, r.headers.get("content-type"), len(b)); return b.decode("utf-8", "replace")
    except Exception as e:
        print("\n==", url, "ERREUR", e); return ""
day = datetime.now(timezone.utc).strftime("%Y/%m/%d")
for page in ["https://www.skaping.com/les2alpes/3400m", "https://www.skaping.com/chamrousse/la-croix", "https://app.webcam-hd.com/orcieres-1850/le-drouvet"]:
    body = get(page).replace("\\/", "/")
    for m in sorted(set(re.findall(r"""https?:[^"'\s<>()]+""", body))):
        if re.search(r"\.jpe?g|api|json|latest|media|s3|cdn|stream|m3u8|thumb", m, re.I): print(m[:200])
    for m in sorted(set(re.findall(r"""["'](/[^"'\s]*(?:api|latest|json|media)[^"'\s]*)["']""", body)))[:30]: print("REL", m[:200])
for prefix in ["les2alpes/3400m", "chamrousse/la-croix", "ocieres/2", "orcieres/drouvet", "orcieres/le-drouvet"]:
    print(get(f"https://skaping.s3.gra.io.cloud.ovh.net/?prefix={prefix}/&delimiter=/&max-keys=50")[:900])
print(get(f"https://skaping.s3.gra.io.cloud.ovh.net/?prefix=ocieres/2/panorama/{day}/hd/&max-keys=1000")[-700:])
