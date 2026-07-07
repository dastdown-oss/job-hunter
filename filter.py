"""
Filtre et score les offres par pertinence pour le profil recherche.
Retourne uniquement les offres qui matchent au moins un critère.
"""
from datetime import date, timedelta

# Mots-clés à chercher dans le titre/description (insensible à la casse)
MUST_MATCH = [
    # Design UI/UX
    "designer", "design", "ui", "ux", "graphiste", "graphisme",
    "web", "figma", "intégrateur", "maquette", "créatif", "numérique",
    # Accueil / Culturel
    "accueil", "hôte", "hôtesse", "médiathèque", "bibliothèque",
    "musée", "patrimoine", "culturel", "culture", "médiation",
    "animation", "événementiel", "spectacle",
    # Administratif
    "administratif", "assistant", "secrétaire", "coordination",
    "chargé de mission", "gestion", "back office",
    # Banque / Assurance
    "banque", "assurance", "conseiller", "mutuelle", "prévoyance",
    "chargé de clientèle", "relation client",
    # Fonction publique / Territorial
    "territorial", "collectivité", "mairie", "commune", "fonction publique",
    "agent", "rectorat", "académie",
    # Médias / Communication
    "communication", "médias", "rédacteur", "contenu", "réseaux sociaux",
    "community", "audiovisuel",
]

# Mots qui disqualifient une offre (trop éloigné du profil)
EXCLUDE = [
    # Métiers hors profil
    "infirmier", "infirmière", "aide-soignant", "médecin", "pharmacien",
    "chauffeur", "livreur", "maçon", "plombier", "électricien",
    "cuisinier", "chef de cuisine", "serveur", "barman",
    "développeur", "ingénieur", "data scientist", "devops",
    "commercial terrain", "vente directe", "téléprospecteur",
    "comptable", "expert-comptable",
    # Contrats exclus
    "alternance", "apprentissage", "apprenti", "contrat d'apprentissage",
    "stage non rémunéré", "stage obligatoire", "stage de découverte",
    "service civique", "bénévole", "bénévolat", "volontariat",
]

# Bonus si l'offre mentionne Lyon explicitement
LYON_KEYWORDS = ["lyon", "villeurbanne", "bron", "vénissieux", "caluire",
                 "décines", "saint-priest", "oullins", "69"]


def score_offer(offer: dict) -> int:
    """Retourne un score de 0 à 10. 0 = hors profil."""
    text = " ".join([
        offer.get("title", ""),
        offer.get("description", ""),
        offer.get("company", ""),
    ]).lower()

    # Exclusion immédiate
    for excl in EXCLUDE:
        if excl in text:
            return 0

    score = 0

    # Match mots-clés profil
    for kw in MUST_MATCH:
        if kw in text:
            score += 2
            break  # 1 match suffit pour valider, mais on continue pour le score

    for kw in MUST_MATCH:
        if kw in text:
            score += 1

    # Bonus Lyon
    loc = offer.get("location", "").lower()
    for lkw in LYON_KEYWORDS:
        if lkw in loc or lkw in text:
            score += 2
            break

    return min(score, 10)


def filter_offers(offers: list[dict]) -> list[dict]:
    from config import MAX_OFFER_AGE_DAYS
    cutoff = date.today() - timedelta(days=MAX_OFFER_AGE_DAYS)
    MIN_SCORE = 4
    scored = []
    too_old = 0

    for o in offers:
        # Filtre date
        offer_date = o.get("date", "")
        if offer_date:
            try:
                d = date.fromisoformat(offer_date[:10])
                if d < cutoff:
                    too_old += 1
                    continue
            except ValueError:
                pass

        s = score_offer(o)
        if s >= MIN_SCORE:
            o["_score"] = s
            scored.append(o)

    scored.sort(key=lambda x: x["_score"], reverse=True)

    print(f"[Filtre] {len(scored)}/{len(offers)} offres retenues ({too_old} trop anciennes, score >= {MIN_SCORE})")
    return scored
