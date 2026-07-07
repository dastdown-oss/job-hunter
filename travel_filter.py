"""
Filtre géographique par distance depuis le domicile.
Utilise l'API adresse data.gouv.fr (gratuit, sans clé) pour le géocodage,
puis calcule la distance à vol d'oiseau (haversine).

35 min en TCL depuis Lyon 9e ≈ rayon de 12 km.
"""
import requests
import math
import time
from config import HOME_ADDRESS, MAX_KM_RADIUS

GEOCODE_URL = "https://api-adresse.data.gouv.fr/search/"

_geocode_cache = {}
_home_coords = None


def geocode(address: str) -> tuple[float, float] | None:
    if address in _geocode_cache:
        return _geocode_cache[address]
    try:
        resp = requests.get(GEOCODE_URL, params={"q": address, "limit": 1}, timeout=5)
        features = resp.json().get("features", [])
        if features:
            lon, lat = features[0]["geometry"]["coordinates"]
            _geocode_cache[address] = (lat, lon)
            return (lat, lon)
    except Exception:
        pass
    _geocode_cache[address] = None
    return None


def haversine_km(lat1, lon1, lat2, lon2) -> float:
    R = 6371
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def get_home_coords() -> tuple[float, float] | None:
    global _home_coords
    if _home_coords is None:
        _home_coords = geocode(HOME_ADDRESS)
    return _home_coords


def apply_travel_filter(offers: list[dict]) -> list[dict]:
    home = get_home_coords()
    if not home:
        print("[GéoFiltre] Impossible de géocoder l'adresse domicile — filtre ignoré.")
        return offers

    filtered = []
    skipped = 0
    unknown = 0

    for o in offers:
        location = o.get("location", "").strip()

        if not location or location.lower() in ("", "non précisé", "france", "télétravail"):
            o["_km"] = None
            filtered.append(o)
            unknown += 1
            continue

        # Ajouter contexte Lyon si absent
        search_addr = location if any(
            x in location.lower() for x in ["lyon", "69", "villeurbanne", "bron", "caluire",
                                             "vénissieux", "décines", "saint-priest", "oullins"]
        ) else f"{location}, Rhône, France"

        coords = geocode(search_addr)
        time.sleep(0.1)

        if coords is None:
            o["_km"] = None
            filtered.append(o)
            unknown += 1
        else:
            km = haversine_km(home[0], home[1], coords[0], coords[1])
            o["_km"] = round(km, 1)
            if km <= MAX_KM_RADIUS:
                filtered.append(o)
            else:
                skipped += 1

    print(
        f"[GéoFiltre] {len(filtered)}/{len(offers)} offres dans les {MAX_KM_RADIUS} km "
        f"({skipped} trop loin, {unknown} lieu inconnu conservé)"
    )
    return filtered
