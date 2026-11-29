# Radar Fruit Factory

Chaque jour à midi (heure de Paris), GitHub lance `radar.py` : il cherche sur TikTok, via Apify,
les vidéos IA qui cartonnent et les enregistre dans `radar.json`.
Le logiciel Fruit Factory de chaque élève lit ce fichier : le radar est le même pour tout le monde.

- **Clé Apify** : dans *Settings → Secrets and variables → Actions*, secret `APIFY_TOKEN`.
- **Actualiser à la main** : onglet *Actions* → *Radar du jour* → *Run workflow*.
- **Changer les hashtags ou les créateurs surveillés** : modifier `config.json`.
- **Coût** : une seule recherche par jour pour tous les élèves (environ 4,90 $ par mois de crédit Apify).
