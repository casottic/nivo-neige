"""Coordonnées des nivôses (Météo-France) et prévision de neige à 24 h (Open-Meteo, sans clé)."""
import json, os, urllib.request
KEY = os.environ["METEOFRANCE_API_KEY"].strip()
req = urllib.request.Request("https://public-api.meteofrance.fr/public/DPObs/v2/liste-stations", headers={"apikey": KEY, "accept": "*/*"})
try:
    body = urllib.request.urlopen(req, timeout=60).read().decode()
    print("LISTE", body[:300])
    for line in body.splitlines():
        if any(s in line for s in ("38005402", "05096404", "38375402", "05063402")): print("ST", line)
except Exception as e:
    print("liste ERREUR", e)
url = ("https://api.open-meteo.com/v1/forecast?latitude=45.21,44.68&longitude=5.97,6.32&elevation=2240,2280"
       "&hourly=snowfall,temperature_2m&current=temperature_2m&forecast_hours=24&models=meteofrance_seamless&timezone=UTC")
r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "HomeScreenWidget/1.0 (Android)"}), timeout=30)
b = r.read().decode(); print("OM", r.status, len(b)); d = json.loads(b)
for x in d: print("OM1", json.dumps(x)[:700])
