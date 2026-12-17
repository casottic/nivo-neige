"""Test de l'API Skitour et de la profondeur d'historique des nivôses.

N'affiche que la STRUCTURE des réponses Skitour : les textes, noms d'auteurs et photos
ne sont jamais recopiés (licence CC BY-NC-ND), seulement leur type et leur longueur.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

MF = os.environ.get("METEOFRANCE_API_KEY", "").strip()
SK = os.environ.get("SKITOUR_API_KEY", "").strip()


def get(url, headers):
    req = urllib.request.Request(url, headers={**headers, "User-Agent": "nivo-neige"})
    time.sleep(1)
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.status, json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:200]
    except Exception as e:
        return 0, f"{type(e).__name__}: {e}"[:200]


SHOW = ("date", "massif", "massifs", "alti", "altitude", "denivele", "orientation", "ski", "skiabilite", "depart_alti",
        "id", "conditions", "cond", "titre", "nom", "sommets", "depart", "topos", "dif_ski", "dif", "expo", "risque", "bra", "meteo", "neige")


def shape(x, key="", depth=0):
    if isinstance(x, dict):
        return {k: shape(v, k, depth + 1) for k, v in x.items()} if depth < 5 else "{…}"
    if isinstance(x, list):
        return [shape(x[0], key, depth + 1), f"({len(x)} éléments)"] if x else []
    if isinstance(x, str) and (key.lower() not in SHOW or len(x) > 60):
        return f"<texte, {len(x)} car.>"
    return x


def main():
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    print("## Profondeur d'historique, Aigleton")
    for h in (1, 3, 4, 6, 8, 12, 18, 22, 23, 24, 25):
        t = (now - timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")
        q = urllib.parse.urlencode({"id_station": "38005402", "date": t, "format": "json"})
        code, d = get("https://public-api.meteofrance.fr/public/DPObs/v2/station/horaire?" + q, {"apikey": MF})
        row = d[0] if isinstance(d, list) and d else d
        print(f"-{h} h", code, row.get("sss") if isinstance(row, dict) else row)
    if not SK:
        sys.exit("Secret SKITOUR_API_KEY absent ou vide.")
    head = {"cle": SK}
    code, massifs = get("https://skitour.fr/api/massifs", head)
    print("\n## massifs", code, str(massifs)[:200].replace(SK, "***") if code != 200 else len(massifs))
    ids = []
    if code == 200:
        for m in (massifs if isinstance(massifs, list) else list(massifs.values())):
            if any(n in str(m.get("nom", "")).lower() for n in ("belledonne", "chartreuse", "vercors", "oisans", "rousses", "taillefer", "ecrins", "écrins", "pelvoux")):
                print(m)
                ids.append(str(m.get("id")))
    m = ",".join(ids)
    for name, q in (("sorties", f"m={m}&j=7&c=1&l=20"), ("conditions", f"m={m}")):
        code, d = get(f"https://skitour.fr/api/{name}?{q}", head)
        print(f"\n## {name}", code, "nombre :", len(d) if isinstance(d, (list, dict)) else d)
        if code == 200 and d:
            rows = d if isinstance(d, list) else list(d.values())
            print(json.dumps([shape(r) for r in rows[:3]], ensure_ascii=False, indent=1))
            if name == "sorties" and isinstance(rows[0], dict) and rows[0].get("id"):
                code, one = get(f"https://skitour.fr/api/sortie/{rows[0]['id']}", head)
                print("\n## une sortie", code, json.dumps(shape(one), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
