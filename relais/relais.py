"""Relais Météo-France -> fichiers JSON publics, pour un widget de ski de randonnée.

- data/historique.json : relevés horaires des nivôses sur 8 jours (l'API ne garde que quelques heures)
- data/neige.json      : dernier état des nivôses et des bulletins avalanche (BERA)

La clé est lue dans METEOFRANCE_API_KEY et n'est jamais écrite.
Source des données : Météo-France, Licence Ouverte 2.0.
"""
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
MASSIFS = {"8": "Belledonne", "7": "Chartreuse", "14": "Vercors", "15": "Oisans"}
STATIONS = {  # identifiant: (nom, altitude, massif du bulletin ou None)
    "38005402": ("Aigleton", 2240, "8"), "38395403": ("Saint-Hilaire", 1756, "7"), "38472403": ("Col de Porte", 1325, "7"),
    "38187400": ("Le Gua", 1646, "14"), "05063402": ("La Meije", 3093, "15"), "38375402": ("Les Écrins", 2970, "15"),
    "05079402": ("Galibier", 2559, None), "73306401": ("Les Rochilles", 2444, None), "73139401": ("Allant", 1684, None),
    "05096404": ("Orcières", 2280, None), "73071403": ("Bellecôte", 2992, None), "73093001": ("Grande Parei", 2260, None),
    "73296406": ("Le Chevril", 2559, None), "73040402": ("Bonneval", 2741, None), "74056405": ("Aiguilles Rouges", 2365, None),
    "74056421": ("Le Couvercle", 2758, None),
}
CATCH_UP = 4        # heures relues à chaque passage, pour combler un passage manqué
KEEP_DAYS = 8
DATA = Path("data")
KEY = os.environ.get("METEOFRANCE_API_KEY", "").strip()
FMT = "%Y-%m-%dT%H:%MZ"


def get(path, **params):
    """Renvoie (code HTTP, texte), avec deux nouveaux essais si la connexion est refusée."""
    req = urllib.request.Request(f"{BASE}/{path}?{urllib.parse.urlencode(params)}", headers={"apikey": KEY, "User-Agent": "nivo-neige"})
    code, text = 0, ""
    for attempt in range(3):
        time.sleep(0.7 + 3 * attempt)  # sous les 100 requêtes par minute
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            code, text = e.code, f"HTTP {e.code}"
            if e.code in (400, 401, 403, 404):
                break
        except Exception as e:
            code, text = 0, type(e).__name__
    return code, text


def num(x, factor=1.0, digits=0):
    if x is None or x == "":
        return None
    v = round(float(x) * factor, digits)
    return int(v) if digits == 0 else v


def read_hour(station, t):
    """Un relevé horaire : [neige cm, temp. °C, vent km/h, dir. vent, rafale km/h, dir. rafale]."""
    code, text = get("DPObs/v2/station/horaire", id_station=station, date=t.strftime("%Y-%m-%dT%H:%M:%SZ"), format="json")
    if code != 200:
        return None
    try:
        rows = json.loads(text)
    except ValueError:
        return None
    o = rows[0] if isinstance(rows, list) and rows else rows
    if not isinstance(o, dict) or not str(o.get("validity_time", "")).startswith(t.strftime("%Y-%m-%dT%H")):
        return None
    temp = o.get("t")
    return [num(o.get("sss"), 100), None if temp is None else round(temp - 273.15, 1), num(o.get("ff"), 3.6), o.get("dd"), num(o.get("raf"), 3.6), o.get("ddraf")]


def update_history(hist, now):
    for sid in STATIONS:
        known = hist.setdefault(sid, {})
        for h in range(CATCH_UP, -1, -1):
            t = now - timedelta(hours=h)
            k = t.strftime(FMT)
            if known.get(k) is None:
                row = read_hour(sid, t)
                if row and any(x is not None for x in row):
                    known[k] = row
        limit = (now - timedelta(days=KEEP_DAYS)).strftime(FMT)
        hist[sid] = {k: known[k] for k in sorted(known) if k >= limit}
    return hist


def station_state(sid, rows, now):
    name, alt, massif = STATIONS[sid]
    out = {"id": sid, "nom": name, "alt": alt, "massif": massif}
    if not rows:
        return {**out, "heure": None}
    last = max(rows)
    t0 = datetime.strptime(last, FMT).replace(tzinfo=timezone.utc)
    snow, temp, wind, wind_dir, gust, gust_dir = rows[last]

    def delta(hours):
        """Écart de hauteur avec le relevé le plus proche, à 2 h près, sinon rien."""
        for shift in (0, 1, -1, 2, -2):
            old = rows.get((t0 - timedelta(hours=hours + shift)).strftime(FMT))
            if old and old[0] is not None and snow is not None:
                return snow - old[0]
        return None

    day = {k: r for k, r in rows.items() if k > (t0 - timedelta(hours=24)).strftime(FMT)}
    gusts = [(r[4], r[5]) for r in day.values() if r[4] is not None]
    temps = [r[1] for r in day.values() if r[1] is not None]
    top = max(gusts, default=(None, None), key=lambda g: g[0])
    series = []
    for h in range(168, -1, -6):
        r = rows.get((t0 - timedelta(hours=h)).strftime(FMT))
        series.append(r[0] if r else None)
    return {**out, "heure": last, "neige": snow, "d24": delta(24), "d72": delta(72), "t": temp, "vent": wind, "dir": wind_dir,
            "raf": gust, "raf_dir": gust_dir, "raf24": top[0], "raf24_dir": top[1], "tmin24": min(temps, default=None),
            "tmax24": max(temps, default=None), "heures24": len(day), "serie_6h": series}


def text_of(root, path):
    e = root.find(path)
    return " ".join((e.text or "").split()) if e is not None else ""


def parse_bulletin(xml):
    root = ET.fromstring(xml.encode("utf-8"))
    risk, slope = root.find(".//CARTOUCHERISQUE/RISQUE").attrib, root.find(".//CARTOUCHERISQUE/PENTE")
    sat, cover, fresh, meteo = root.find(".//SitAvalTyp"), root.find("./ENNEIGEMENT"), root.find("./NEIGEFRAICHE"), root.find("./METEO")
    i = lambda x: int(x) if x not in (None, "", "-1") else None
    return {
        "massif": root.get("MASSIF"), "diffuse": root.get("DATEDIFFUSION") or root.get("DATEBULLETIN"), "valide": root.get("DATEVALIDITE"), "amende": root.get("AMENDEMENT") == "true",
        "r1": i(risk.get("RISQUE1")), "evol1": i(risk.get("EVOLURISQUE1")), "alt": i(risk.get("ALTITUDE")), "loc1": risk.get("LOC1"), "loc2": risk.get("LOC2"),
        "r2": i(risk.get("RISQUE2")), "evol2": i(risk.get("EVOLURISQUE2")), "max": i(risk.get("RISQUEMAXI")), "j2": i(risk.get("RISQUEMAXIJ2")), "j2_date": (risk.get("DATE_RISQUE_J2") or "")[:10],
        "commentaire": risk.get("COMMENTAIRE", ""), "j2_texte": text_of(root, ".//CommentaireRisqueJ2"),
        "pentes": [d for d in ("N", "NE", "E", "SE", "S", "SW", "W", "NW") if slope is not None and slope.get(d) == "true"], "pentes_texte": slope.get("COMMENTAIRE", "") if slope is not None else "",
        "situations": [int(sat.get(k)) for k in ("SAT1", "SAT2") if sat is not None and (sat.get(k) or "").isdigit()],
        "spontane": text_of(root, ".//NATUREL"), "skieur": text_of(root, ".//ACCIDENTEL"), "stabilite": text_of(root, "./STABILITE/TEXTE"), "qualite": text_of(root, "./QUALITE/TEXTE"), "avis": text_of(root, ".//AVIS"),
        "neige": None if cover is None else {"limite_n": i(cover.get("LimiteNord")), "limite_s": i(cover.get("LimiteSud")), "niveaux": [[int(n.get("ALTI")), i(n.get("N")), i(n.get("S"))] for n in cover.findall("NIVEAU")]},
        "fraiche": None if fresh is None else {"alt": i(fresh.get("ALTITUDESS")), "jours": [[n.get("DATE")[:10], i(n.get("SS24Min")), i(n.get("SS24Max"))] for n in fresh.findall("NEIGE24H")]},
        "meteo": None if meteo is None else {"alt1": i(meteo.get("ALTITUDEVENT1")), "alt2": i(meteo.get("ALTITUDEVENT2")), "texte": " ".join(text_of(root, "./METEO/COMMENTAIRE").split()),
                                             "echeances": [{"date": e.get("DATE"), "iso0": i(e.get("ISO0")), "pluie_neige": i(e.get("PLUIENEIGE")), "v1": i(e.get("FF1")), "d1": e.get("DD1"), "v2": i(e.get("FF2")), "d2": e.get("DD2"), "ciel": i(e.get("TEMPSSENSIBLE"))} for e in meteo.findall("ECHEANCE")]},
        "risques7j": [[e.get("DATE")[:10], i(e.get("RISQUEMAXI"))] for e in root.findall("./BSH/RISQUES/RISQUE")],
    }


def load(name, default):
    try:
        return json.loads((DATA / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def save(name, value):
    DATA.mkdir(exist_ok=True)
    (DATA / name).write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def main():
    if not KEY:
        sys.exit("Secret METEOFRANCE_API_KEY absent ou vide.")
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    hist = update_history(load("historique.json", {}), now)
    bulletins = load("neige.json", {}).get("bera", {})   # un bulletin non relu garde ses propres dates de validité
    read = 0
    for mid in MASSIFS:
        code, xml = get("DPBRA/v1/massif/BRA", **{"id-massif": mid, "format": "xml"})
        try:
            if code != 200:
                raise ValueError(xml)
            bulletins[mid] = parse_bulletin(xml)
            read += 1
        except Exception as e:
            print(f"Bulletin {MASSIFS[mid]} non relu : {type(e).__name__} {e}"[:200])
    nivoses = [station_state(sid, hist.get(sid, {}), now) for sid in STATIONS]
    fresh = sum(1 for n in nivoses if n["heure"] and n["heure"] >= (now - timedelta(hours=3)).strftime(FMT))
    print(f"{fresh}/{len(STATIONS)} nivôses à jour, {read}/{len(MASSIFS)} bulletins relus")
    if not fresh and not read:
        sys.exit("Rien n'a pu être lu : les fichiers restent tels quels.")
    save("historique.json", hist)
    save("neige.json", {"maj": datetime.now(timezone.utc).strftime(FMT), "source": "Météo-France, Licence Ouverte 2.0", "nivoses": nivoses, "bera": bulletins})


if __name__ == "__main__":
    main()
