"""Radar Fruit Factory : cherche chaque jour les vidéos IA qui cartonnent sur TikTok (via Apify)
et les enregistre dans radar.json, que lisent les logiciels Fruit Factory de tous les élèves.

Lancé automatiquement par GitHub (.github/workflows/radar.yml). La clé Apify est dans
les secrets du dépôt (APIFY_TOKEN) : elle n'apparaît jamais dans ce fichier ni dans le logiciel."""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

API = "https://api.apify.com/v2"
ACTEUR = "clockworks~tiktok-scraper"
TOKEN = os.environ.get("APIFY_TOKEN", "").strip()


def apify(methode, chemin, corps=None, params=None):
    q = urllib.parse.urlencode(dict(params or {}, token=TOKEN))
    data = json.dumps(corps).encode() if corps is not None else None
    req = urllib.request.Request(f"{API}{chemin}?{q}", data=data, method=methode,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def videos(brut, jours=7):
    limite = datetime.now(timezone.utc) - timedelta(days=jours, hours=6)
    vus, out = set(), []
    for it in brut if isinstance(brut, list) else []:
        url = it.get("webVideoUrl") or ""
        m = re.search(r"/video/(\d+)", url)
        vid = str(it.get("id") or (m.group(1) if m else ""))
        if not vid or vid in vus:
            continue
        try:
            date = datetime.fromisoformat(str(it.get("createTimeISO", "")).replace("Z", "+00:00"))
            if date < limite:
                continue
        except ValueError:
            date = None
        vus.add(vid)
        auteur = it.get("authorMeta") or {}
        out.append({
            "id": vid, "url": url or f"https://www.tiktok.com/video/{vid}",
            "titre": (it.get("text") or "").strip()[:200],
            "auteur": auteur.get("name") or "",
            "vues": int(it.get("playCount") or 0), "likes": int(it.get("diggCount") or 0),
            "date": date.isoformat() if date else "",
            "miniature": (it.get("videoMeta") or {}).get("coverUrl") or "",
        })
    out.sort(key=lambda x: x["vues"], reverse=True)
    return out[:500]


def main():
    if not TOKEN:
        sys.exit("Il manque la clé Apify : ajoute le secret APIFY_TOKEN dans les réglages du dépôt.")
    cfg = json.load(open("config.json"))
    mots = [m.strip() for m in cfg.get("hashtags", []) if m.strip()][:10]
    createurs = [c.strip().lstrip("@") for c in cfg.get("createurs", []) if c.strip().lstrip("@")][:30]
    n = max(2, min(30, int(cfg.get("videos_par_compte") or 3)))
    entree = {"searchSection": "/video", "shouldDownloadVideos": False, "shouldDownloadCovers": False,
              "resultsPerPage": n, "oldestPostDateUnified": "7 days"}
    if mots:
        entree.update(searchQueries=mots, videoSearchSorting="MOST_LIKED")
    if createurs:
        entree.update(profiles=createurs, profileScrapeSections=["videos"], profileSorting="latest", excludePinnedPosts=True)

    run = apify("POST", f"/acts/{ACTEUR}/runs", entree)["data"]
    print("Recherche lancée :", run["id"])
    debut = time.time()
    while run.get("status") in ("READY", "RUNNING"):
        if time.time() - debut > 40 * 60:
            sys.exit("Recherche trop longue, on réessaiera demain.")
        time.sleep(15)
        run = apify("GET", f"/actor-runs/{run['id']}")["data"]
    if run.get("status") != "SUCCEEDED":
        sys.exit(f"La recherche Apify a échoué : {run.get('status')}")
    brut = apify("GET", f"/datasets/{run['defaultDatasetId']}/items", params={"clean": "true", "format": "json"})
    items = videos(brut)
    try:
        avant = {t["id"] for t in json.load(open("radar.json")).get("items", [])}
    except (OSError, ValueError):
        avant = set()
    for t in items:
        t["nouveau"] = bool(avant) and t["id"] not in avant
    json.dump({"maj": time.time(), "vues_minimum": int(cfg.get("vues_minimum") or 0), "items": items},
              open("radar.json", "w"), ensure_ascii=False, indent=1)
    print(f"{len(items)} vidéos enregistrées ({len(brut)} trouvées).")


if __name__ == "__main__":
    main()
