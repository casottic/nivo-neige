"""Test des deux API Météo-France : stations Nivôse et bulletins avalanche (BRA).

Lit la clé dans la variable d'environnement METEOFRANCE_API_KEY et ne l'écrit nulle part.
Résultats : test/resultat/resultat.json et les bulletins XML bruts.
"""
import csv
import io
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE = "https://public-api.meteofrance.fr/public"
MASSIFS = {7: "Chartreuse", 8: "Belledonne", 14: "Vercors", 15: "Oisans"}
AIGLETON = "38005402"
OUT = Path("test/resultat")
KEY = os.environ.get("METEOFRANCE_API_KEY", "").strip()


def get(path, **params):
    """Renvoie (code HTTP, texte). La clé est effacée des messages d'erreur."""
    url = f"{BASE}/{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"apikey": KEY, "User-Agent": "nivo-relais"})
    time.sleep(0.7)  # sous les 100 requêtes par minute
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        return e.code, body.replace(KEY, "***")[:300]
    except Exception as e:  # réseau, délai dépassé
        return 0, f"{type(e).__name__}: {e}".replace(KEY, "***")[:300]


def hour(hours_ago):
    t = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    return (t - timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


def observation(version, station, hours_ago):
    code, text = get(f"DPObs/{version}/station/horaire", id_station=station, date=hour(hours_ago), format="json")
    if code != 200:
        return {"http": code, "erreur": text}
    try:
        data = json.loads(text)
    except ValueError:
        return {"http": code, "erreur": "réponse illisible : " + text[:200]}
    return {"http": code, "data": data[0] if isinstance(data, list) and data else data}


def main():
    if not KEY:
        sys.exit("Secret METEOFRANCE_API_KEY absent ou vide : à créer dans Settings > Secrets and variables > Actions.")
    OUT.mkdir(parents=True, exist_ok=True)
    res = {"execute_le": datetime.now(timezone.utc).isoformat(timespec="seconds")}

    # 1. Liste des stations, v2 puis v1 en secours
    version, nivoses = None, []
    for v in ("v2", "v1"):
        code, text = get(f"DPObs/{v}/liste-stations")
        res[f"liste_stations_{v}"] = {"http": code, "apercu": text[:200]}
        if code == 200:
            version = v
            rows = list(csv.DictReader(io.StringIO(text.lstrip("\ufeff")), delimiter=";"))
            nivoses = [r for r in rows if "NIVOSE" in " ".join(str(x) for x in r.values()).upper()]
            res["colonnes_stations"] = list(rows[0]) if rows else []
            res["nombre_stations"] = len(rows)
            break
    res["version_observations"] = version
    res["nivoses"] = nivoses

    # 2. Aigleton : réponse complète, puis profondeur d'historique
    v = version or "v2"
    res["aigleton"] = {f"-{h}h": observation(v, AIGLETON, h) for h in (1, 2, 24, 72)}

    # 3. Dernière mesure de chaque nivôse
    res["releves"] = {}
    for n in nivoses:
        sid = next((str(x).strip() for k, x in n.items() if k and "id_station" in k.lower()), None)
        if sid:
            o = observation(v, sid.zfill(8), 2)
            d = o.get("data") or {}
            res["releves"][sid] = {"station": n, "http": o["http"], "erreur": o.get("erreur"),
                                   **{k: d.get(k) for k in ("validity_time", "sss", "t", "u", "dd", "ff", "ddraf", "raf", "dxi", "fxi")}}

    # 4. Bulletins avalanche
    res["bra"] = {}
    for mid, name in MASSIFS.items():
        code, text = get("DPBRA/v1/massif/BRA", **{"id-massif": mid, "format": "xml"})
        item = {"massif": name, "http": code}
        if code == 200:
            (OUT / f"bra_{mid}.xml").write_text(text, encoding="utf-8")
            try:
                root = ET.fromstring(text.encode("utf-8"))
                risk = root.find(".//RISQUE")
                item.update(entete=dict(root.attrib), risque=dict(risk.attrib) if risk is not None else None)
            except ET.ParseError as e:
                item["erreur"] = f"XML illisible : {e}"
        else:
            item["erreur"] = text
        res["bra"][mid] = item

    (OUT / "resultat.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
