"""
Job Hunter — Point d'entrée principal
Lance tous les scrapers, déduplique, envoie l'email récap
"""
import json
import os
from datetime import date
from config import SEEN_IDS_FILE
from scrapers.france_travail import fetch_offers as ft_offers
from scrapers.profilculture import fetch_offers as pc_offers
from scrapers.indeed import fetch_offers as indeed_offers
from scrapers.apicil import fetch_offers as apicil_offers
from filter import filter_offers
from travel_filter import apply_travel_filter
from letter_generator import generate_letters
from email_sender import send_email


def load_seen() -> set:
    if os.path.exists(SEEN_IDS_FILE):
        with open(SEEN_IDS_FILE, "r") as f:
            return set(json.load(f))
    return set()


def save_seen(seen: set):
    with open(SEEN_IDS_FILE, "w") as f:
        json.dump(list(seen), f)


def run():
    print(f"\n{'='*50}")
    print(f"  Job Hunter — {date.today()}")
    print(f"{'='*50}\n")

    seen = load_seen()
    all_offers = []

    # --- Scrapers ---
    for fetch_fn, name in [
        (ft_offers, "France Travail"),
        (pc_offers, "ProfilCulture"),
        (indeed_offers, "Indeed"),
        (apicil_offers, "APICIL"),
    ]:
        try:
            offers = fetch_fn()
            all_offers.extend(offers)
        except Exception as e:
            print(f"[{name}] Erreur inattendue: {e}")

    # --- Déduplication (global + déjà vus) ---
    new_offers = []
    global_seen = set()
    for o in all_offers:
        oid = o["id"]
        if oid not in seen and oid not in global_seen:
            global_seen.add(oid)
            new_offers.append(o)

    # --- Filtrage par pertinence ---
    new_offers = filter_offers(new_offers)

    # --- Filtrage géographique (TC depuis domicile) ---
    new_offers = apply_travel_filter(new_offers)

    print(f"\n-> {len(new_offers)} nouvelles offres retenues (sur {len(all_offers)} totales)")

    # --- Mise à jour des IDs vus ---
    seen.update(global_seen)
    # Limite à 5000 IDs max pour ne pas grossir indéfiniment
    if len(seen) > 5000:
        seen = set(list(seen)[-4000:])
    save_seen(seen)

    # --- Génération lettres de motivation (top 5, score >= 7) ---
    letters = generate_letters(new_offers)

    # --- Envoi email ---
    send_email(new_offers, letters)

    print("\nTerminé.\n")


if __name__ == "__main__":
    run()
