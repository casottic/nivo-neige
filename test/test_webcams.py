"""Cherche les adresses d'image des webcams dans les pages publiques des stations (aucune clé)."""
import re, urllib.request
PAGES = [
    "https://www.orcieres.com/en/live/webcams",
    "https://www.orcieres.com/live/webcams",
    "https://booking.les2alpes.com/webcams-2-alps.html",
    "https://www.les2alpes.com/hiver/live/webcams/",
    "https://www.chamrousse.com/webcams.html",
    "https://www.chamrousse.com/webcams-chamrousse.html",
    "https://en.chamrousse.com/webcams.html",
]
UA = {"User-Agent": "Mozilla/5.0 (Android 14; Mobile) nivo-neige"}
for url in PAGES:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
            body = r.read().decode("utf-8", "replace"); print("\n==", url, r.status, len(body))
    except Exception as e:
        print("\n==", url, "ERREUR", e); continue
    seen = set()
    for m in re.findall(r"""https?:[^"'\s<>()]+""", body.replace("\\/", "/")):
        if re.search(r"skaping|webcam|trinum|roundshot|panomax|viewsurf|\.jpe?g|livecam|iframe|camera|cam\.", m, re.I) and m not in seen:
            seen.add(m); print(m[:220])
    for m in re.findall(r"<iframe[^>]+src=[\"']([^\"']+)", body):
        print("IFRAME", m[:220])
