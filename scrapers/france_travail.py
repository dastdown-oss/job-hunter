"""
Scraper France Travail via API officielle francetravail.io
- Offres d'emploi v2
- La Bonne Boite v2 (entreprises qui recrutent probablement)
- ROMEO v2 (conversion intitulé → code ROME pour meilleure recherche)
"""
import requests
import time
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import FT_CLIENT_ID, FT_CLIENT_SECRET, KEYWORDS, LOCATION_CODE

TOKEN_URL = "https://entreprise.francetravail.fr/connexion/oauth2/access_token"
OFFRES_URL = "https://api.francetravail.io/partenaire/offresdemploi/v2/offres/search"
ROMEO_URL  = "https://api.francetravail.io/partenaire/romeo/v2/predictionMetiers"
LBB_URL    = "https://api.francetravail.io/partenaire/labonneboite/v2/company/"

# Coordonnées GPS de Lyon centre
LYON_LAT = 45.748
LYON_LON = 4.847

SCOPES = "api_offresdemploiv2 o2dsoffre"


def get_token():
    resp = requests.post(
        TOKEN_URL,
        params={"realm": "/partenaire"},
        data={
            "grant_type": "client_credentials",
            "client_id": FT_CLIENT_ID,
            "client_secret": FT_CLIENT_SECRET,
            "scope": SCOPES,
        },
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def get_rome_codes(token: str, keywords: list[str]) -> list[str]:
    """Utilise ROMEO pour convertir les mots-clés en codes ROME."""
    headers = {"Authorization": f"Bearer {token}"}
    codes = set()
    for kw in keywords:
        try:
            resp = requests.post(
                ROMEO_URL,
                headers=headers,
                json={"appellationCourante": kw, "nombreResultats": 3},
                timeout=10,
            )
            if resp.status_code == 200:
                for metier in resp.json():
                    code = metier.get("codeRome", "")
                    if code:
                        codes.add(code)
            time.sleep(0.4)  # 3 appels/sec max
        except Exception as e:
            print(f"[ROMEO] '{kw}': {e}")
    print(f"[ROMEO] {len(codes)} codes ROME trouvés: {', '.join(sorted(codes))}")
    return list(codes)


def fetch_offres(token: str, rome_codes: list[str]) -> list[dict]:
    """Recherche d'offres par codes ROME + département Lyon."""
    headers = {"Authorization": f"Bearer {token}"}
    offers = []
    seen = set()

    # Recherche par codes ROME (plus précis)
    for code in rome_codes:
        try:
            resp = requests.get(
                OFFRES_URL,
                headers=headers,
                params={
                    "codeROME": code,
                    "departement": LOCATION_CODE,
                    "distance": 30,
                    "range": "0-14",
                    "typeContrat": "CDI,CDD,MIS,SAI",  # exclut ALT (alternance) et STA (stage)
                },
                timeout=10,
            )
            if resp.status_code in (200, 206):
                for o in resp.json().get("resultats", []):
                    oid = o.get("id", "")
                    if oid in seen:
                        continue
                    seen.add(oid)
                    offers.append({
                        "id": f"ft_{oid}",
                        "source": "France Travail",
                        "title": o.get("intitule", ""),
                        "company": o.get("entreprise", {}).get("nom", "Non précisé"),
                        "location": o.get("lieuTravail", {}).get("libelle", ""),
                        "contract": o.get("typeContratLibelle", ""),
                        "url": o.get("origineOffre", {}).get("urlOrigine")
                               or f"https://www.francetravail.fr/offres/recherche/detail/{oid}",
                        "date": (o.get("dateCreation") or "")[:10],
                        "description": (o.get("description") or "")[:500],
                    })
            time.sleep(0.15)
        except Exception as e:
            print(f"[FranceTravail] ROME {code}: {e}")

    # Fallback : recherche par mots-clés si peu de résultats
    if len(offers) < 5:
        for kw in KEYWORDS[:5]:
            try:
                resp = requests.get(
                    OFFRES_URL,
                    headers=headers,
                    params={
                        "motsCles": kw,
                        "departement": LOCATION_CODE,
                        "distance": 30,
                        "range": "0-9",
                        "typeContrat": "CDI,CDD,MIS,SAI",
                    },
                    timeout=10,
                )
                if resp.status_code in (200, 206):
                    for o in resp.json().get("resultats", []):
                        oid = o.get("id", "")
                        if oid in seen:
                            continue
                        seen.add(oid)
                        offers.append({
                            "id": f"ft_{oid}",
                            "source": "France Travail",
                            "title": o.get("intitule", ""),
                            "company": o.get("entreprise", {}).get("nom", "Non précisé"),
                            "location": o.get("lieuTravail", {}).get("libelle", ""),
                            "contract": o.get("typeContratLibelle", ""),
                            "url": o.get("origineOffre", {}).get("urlOrigine")
                                   or f"https://www.francetravail.fr/offres/recherche/detail/{oid}",
                            "date": (o.get("dateCreation") or "")[:10],
                            "description": (o.get("description") or "")[:500],
                        })
                time.sleep(0.15)
            except Exception as e:
                print(f"[FranceTravail] '{kw}': {e}")

    print(f"[FranceTravail] {len(offers)} offres trouvées")
    return offers


def fetch_bonne_boite(token: str) -> list[dict]:
    """La Bonne Boite : entreprises à fort potentiel d'embauche à Lyon."""
    headers = {"Authorization": f"Bearer {token}"}
    companies = []

    # On cherche pour chaque secteur pertinent
    rome_targets = ["M1805", "E1205", "K1601", "K1401", "K2101", "C1301"]  # UI/UX, accueil, admin, biblio, banque

    seen = set()
    for code in rome_targets:
        try:
            resp = requests.get(
                LBB_URL,
                headers=headers,
                params={
                    "rome_codes": code,
                    "latitude": LYON_LAT,
                    "longitude": LYON_LON,
                    "distance": 20,
                    "from": 0,
                    "size": 5,
                },
                timeout=10,
            )
            if resp.status_code == 200:
                for c in resp.json().get("companies", []):
                    siret = c.get("siret", "")
                    if siret in seen:
                        continue
                    seen.add(siret)
                    companies.append({
                        "id": f"lbb_{siret}",
                        "source": "La Bonne Boite",
                        "title": f"Candidature spontanée — {c.get('name', '')}",
                        "company": c.get("name", ""),
                        "location": f"{c.get('city', '')} ({c.get('zipcode', '')})",
                        "contract": "Candidature spontanée",
                        "url": c.get("url") or f"https://labonneboite.francetravail.fr/",
                        "date": "",
                        "description": f"Score recrutement : {c.get('stars', '')} ⭐ | Secteur : {c.get('naf_text', '')}",
                    })
            time.sleep(0.6)  # 2 appels/sec max
        except Exception as e:
            print(f"[LaBonneBoite] ROME {code}: {e}")

    print(f"[La Bonne Boite] {len(companies)} entreprises trouvées")
    return companies


def fetch_offers() -> list[dict]:
    if not FT_CLIENT_ID or not FT_CLIENT_SECRET:
        print("[FranceTravail] Clés API manquantes — section ignorée.")
        return []

    try:
        token = get_token()
    except Exception as e:
        print(f"[FranceTravail] Erreur auth: {e}")
        return []

    # Offres d'emploi (recherche par mots-clés)
    offres = fetch_offres(token, [])

    return offres
