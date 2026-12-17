"""Liste les massifs Skitour proches et l'étendue des notes de skiabilité. N'affiche aucun texte de membre."""
import json, os, time, urllib.request
from collections import Counter

SK = os.environ["SKITOUR_API_KEY"].strip()


def get(path):
    time.sleep(1)
    req = urllib.request.Request("https://skitour.fr/api/" + path, headers={"cle": SK, "User-Agent": "nivo-neige"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


massifs = get("massifs")
massifs = massifs if isinstance(massifs, list) else list(massifs.values())
for m in massifs:
    if any(g in m["groupe"] for g in ("Isère", "Alpes", "Savoie", "Drôme")):
        print(m["id"], "|", m["nom"], "|", m["groupe"])
rows = get("sorties?l=1000")
rows = rows if isinstance(rows, list) else list(rows.values())
print("sorties", len(rows), "skiabilite", Counter(r.get("skiabilite") for r in rows))
print("orientation", Counter(r.get("orientation") for r in rows))
print("dif_ski", Counter(r.get("dif_ski") for r in rows))
print("sans dénivelé", sum(not r.get("denivele") for r in rows))
for mid in ("7", "12"):
    s = get(f"sorties?m={mid}&c=1&l=30")
    s = s if isinstance(s, list) else list(s.values())
    print(mid, len(s), [(x["date"], len(x.get("sommets") or []), type(x.get("sommets")).__name__, (x.get("depart") or {}).get("depart"), [(p.get("sommet"), p.get("altitude")) for p in (x["sommets"] if isinstance(x["sommets"], list) else x["sommets"].values())]) for x in s[:12]])
