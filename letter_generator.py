"""
Génération de lettres de motivation personnalisées via l'API Claude.
- Uniquement pour les offres score >= LETTER_MIN_SCORE
- Top 5 max par jour
- Cache dans letters_cache.json (évite de régénérer)
- Skip les offres déjà dans candidatures.json

Le profil du candidat est lu depuis profile.txt (copie profile.example.txt).
"""
import json
import os
import anthropic
from config import ANTHROPIC_API_KEY, LETTER_MIN_SCORE, LETTER_MAX_PER_DAY

CACHE_FILE = "letters_cache.json"
TRACKING_FILE = "candidatures.json"
PROFILE_FILE = "profile.txt"
PROFILE_EXAMPLE = "profile.example.txt"


def load_profile() -> str:
    """Charge le profil candidat. Retombe sur l'exemple si profile.txt absent."""
    for path in (PROFILE_FILE, PROFILE_EXAMPLE):
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return f.read().strip()
    return ""


def load_cache() -> dict:
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_cache(cache: dict):
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)


def load_applied() -> set:
    if os.path.exists(TRACKING_FILE):
        with open(TRACKING_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f).keys())
    return set()


def generate_letter(offer: dict, profile: str) -> str:
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    prompt = f"""Tu es un expert en rédaction de lettres de motivation en français.
Rédige une lettre de motivation professionnelle et personnalisée pour ce candidat.

PROFIL DU CANDIDAT :
{profile}

OFFRE D'EMPLOI :
Poste : {offer.get('title', '')}
Entreprise : {offer.get('company', 'Non précisé')}
Lieu : {offer.get('location', '')}
Type de contrat : {offer.get('contract', '')}
Description : {offer.get('description', 'Non disponible')}

CONSIGNES :
- Longueur : 3 paragraphes, environ 250-300 mots
- Ton : professionnel mais chaleureux, sincère
- Mets en avant les compétences et expériences les plus pertinentes POUR CE POSTE SPÉCIFIQUE
- Ne pas inventer d'expériences qui ne sont pas dans le profil
- Commence par "Madame, Monsieur," et termine par une formule de politesse classique
- Pas de mention de date ni de lieu dans la lettre (sera ajouté manuellement)
- Rédige UNIQUEMENT la lettre, sans commentaire ni explication autour"""

    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=600,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text.strip()


def generate_letters(offers: list[dict]) -> dict:
    """
    Génère les lettres pour les meilleures offres éligibles.
    Retourne un dict {offer_id: lettre}.
    """
    if not ANTHROPIC_API_KEY:
        print("[Lettres] Clé API manquante — génération ignorée.")
        return {}

    profile = load_profile()
    if not profile:
        print("[Lettres] Aucun profil (profile.txt) — génération ignorée.")
        return {}

    cache = load_cache()
    applied = load_applied()

    # Sélectionne les offres éligibles : score >= min, pas déjà postulé, pas en cache
    eligible = [
        o for o in offers
        if o.get("_score", 0) >= LETTER_MIN_SCORE
        and o["id"] not in applied
    ]

    # Trie par score et prend le top N
    eligible.sort(key=lambda x: x["_score"], reverse=True)
    to_generate = [o for o in eligible if o["id"] not in cache][:LETTER_MAX_PER_DAY]
    from_cache = {o["id"]: cache[o["id"]] for o in eligible if o["id"] in cache}

    letters = dict(from_cache)
    generated = 0

    for o in to_generate:
        try:
            print(f"[Lettres] Génération pour : {o['title']} @ {o.get('company', '?')}")
            letter = generate_letter(o, profile)
            cache[o["id"]] = letter
            letters[o["id"]] = letter
            generated += 1
        except Exception as e:
            print(f"[Lettres] Erreur pour '{o['title']}': {e}")

    if generated > 0:
        save_cache(cache)

    print(f"[Lettres] {generated} générées, {len(from_cache)} depuis cache, {len(letters)} au total")
    return letters
