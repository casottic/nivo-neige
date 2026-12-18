"""Enregistre les pages des 3 webcams, lues avec l'identité du téléphone (aucune clé)."""
import json, urllib.request
out = {}
for url in ["https://www.skaping.com/chamrousse/la-croix", "https://www.skaping.com/les2alpes/3400m", "https://app.webcam-hd.com/orcieres-1850/le-drouvet"]:
    req = urllib.request.Request(url, headers={"User-Agent": "HomeScreenWidget/1.0 (Android)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read().decode("utf-8", "replace"); print(url, r.status, r.geturl(), len(body)); out[url] = body
import os; os.makedirs("pages", exist_ok=True); json.dump(out, open("pages/replies.json", "w"), ensure_ascii=False)
import base64, gzip
blob = base64.b64encode(gzip.compress(json.dumps(out, ensure_ascii=False).encode())).decode()
print("BLOB-START"); [print("B", blob[i:i + 4000]) for i in range(0, len(blob), 4000)]; print("BLOB-END")
