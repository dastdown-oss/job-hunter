# ============================================================
#  CONFIGURATION
#  Aucun secret dans ce fichier : tout est lu depuis
#  l'environnement (ou un fichier .env — voir .env.example).
#  Copie .env.example vers .env et remplis-le, ou définis
#  directement les variables d'environnement.
# ============================================================
import os

# Charge un éventuel fichier .env (facultatif : si python-dotenv
# n'est pas installé, on lit simplement les variables système).
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def _env(key: str, default: str = "") -> str:
    return os.environ.get(key, default)


# --- France Travail API (francetravail.io) ---
# Crée une application sur https://francetravail.io pour obtenir ces clés.
FT_CLIENT_ID = _env("FT_CLIENT_ID")
FT_CLIENT_SECRET = _env("FT_CLIENT_SECRET")

# --- Claude API (lettres de motivation) ---
# Clé sur https://console.anthropic.com
ANTHROPIC_API_KEY = _env("ANTHROPIC_API_KEY")
LETTER_MIN_SCORE = int(_env("LETTER_MIN_SCORE", "6"))   # score minimum pour générer une lettre
LETTER_MAX_PER_DAY = int(_env("LETTER_MAX_PER_DAY", "5"))  # max lettres générées par jour

# --- Gmail ---
# Utilise un "mot de passe d'application" Gmail (pas ton mot de passe principal) :
# https://myaccount.google.com/apppasswords  (nécessite la validation en 2 étapes)
GMAIL_ADDRESS = _env("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = _env("GMAIL_APP_PASSWORD")
GMAIL_LABEL = _env("GMAIL_LABEL", "Emploi")

# --- Recherche (adapte à ta situation) ---
LOCATION = _env("LOCATION", "Lyon")
LOCATION_CODE = _env("LOCATION_CODE", "69")    # code département pour France Travail

KEYWORDS = [
    "designer UI",
    "designer UX",
    "graphiste",
    "agent d'accueil",
    "hôte d'accueil",
    "chargé d'accueil",
    "administratif",
    "assistant administratif",
    "bibliothèque",
    "médiathèque",
    "musée",
    "banque",
    "assurance",
    "agent territorial",
    "culturel",
]

# --- Filtre géographique (sans clé API) ---
HOME_ADDRESS = _env("HOME_ADDRESS", "Place Bellecour, 69002 Lyon")
MAX_KM_RADIUS = int(_env("MAX_KM_RADIUS", "20"))      # rayon max en km
MAX_OFFER_AGE_DAYS = int(_env("MAX_OFFER_AGE_DAYS", "45"))  # ignore les offres plus vieilles

# Offres déjà vues (évite les doublons d'un jour à l'autre)
SEEN_IDS_FILE = "seen_ids.json"
