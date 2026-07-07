"""
Suivi des candidatures — lecture/écriture du fichier candidatures.json
Structure enrichie :
  {
    "offer_id": {
      "title": str,
      "company": str,
      "url": str,
      "source": str,
      "location": str,
      "contract": str,
      "applied_date": "YYYY-MM-DD",
      "status": "postule" | "relance" | "refus" | "entretien" | "embauche" | "abandonne",
      "notes": str,
      "relance_date": "YYYY-MM-DD" | null,
      "last_update": "YYYY-MM-DD"
    }
  }
"""
import json
import os
from datetime import date, timedelta

TRACKING_FILE = "candidatures.json"

# Délai avant de signaler qu'une relance est utile
RELANCE_DAYS = 21


def load() -> dict:
    if os.path.exists(TRACKING_FILE):
        with open(TRACKING_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save(data: dict):
    with open(TRACKING_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def mark_applied(offer: dict):
    """Enregistre une candidature envoyée."""
    data = load()
    oid = offer["id"]
    today = date.today().isoformat()
    data[oid] = {
        "title": offer.get("title", ""),
        "company": offer.get("company", ""),
        "url": offer.get("url", ""),
        "source": offer.get("source", ""),
        "location": offer.get("location", ""),
        "contract": offer.get("contract", ""),
        "applied_date": today,
        "status": "postule",
        "notes": "",
        "relance_date": None,
        "last_update": today,
    }
    save(data)
    print(f"[Suivi] Candidature enregistree : {offer.get('title')} @ {offer.get('company')}")


def update_status(offer_id: str, status: str, notes: str = ""):
    """Met à jour le statut d'une candidature existante."""
    data = load()
    if offer_id not in data:
        print(f"[Suivi] ID inconnu : {offer_id}")
        return
    data[offer_id]["status"] = status
    data[offer_id]["last_update"] = date.today().isoformat()
    if notes:
        data[offer_id]["notes"] = notes
    save(data)


def get_pending_relances() -> list[dict]:
    """Retourne les candidatures sans réponse depuis RELANCE_DAYS jours."""
    data = load()
    cutoff = date.today() - timedelta(days=RELANCE_DAYS)
    result = []
    for oid, c in data.items():
        if c["status"] not in ("postule", "relance"):
            continue
        applied = date.fromisoformat(c["applied_date"])
        if applied <= cutoff:
            days_ago = (date.today() - applied).days
            result.append({**c, "id": oid, "days_ago": days_ago})
    result.sort(key=lambda x: x["applied_date"])
    return result


def get_stats() -> dict:
    """Retourne les statistiques globales."""
    data = load()
    stats = {
        "total": len(data),
        "postule": 0,
        "relance": 0,
        "entretien": 0,
        "refus": 0,
        "embauche": 0,
        "abandonne": 0,
    }
    for c in data.values():
        s = c.get("status", "postule")
        if s in stats:
            stats[s] += 1

    # Candidatures des 7 derniers jours
    cutoff_week = (date.today() - timedelta(days=7)).isoformat()
    stats["this_week"] = sum(
        1 for c in data.values() if c.get("applied_date", "") >= cutoff_week
    )
    # Taux de réponse (refus + entretien + embauche / total)
    responses = stats["refus"] + stats["entretien"] + stats["embauche"]
    stats["taux_reponse"] = round(responses / stats["total"] * 100) if stats["total"] else 0

    return stats


def get_recent(days: int = 7) -> list[dict]:
    """Candidatures des N derniers jours, triées par date desc."""
    data = load()
    cutoff = (date.today() - timedelta(days=days)).isoformat()
    result = [
        {**c, "id": oid}
        for oid, c in data.items()
        if c.get("applied_date", "") >= cutoff
    ]
    result.sort(key=lambda x: x["applied_date"], reverse=True)
    return result


def get_all_sorted() -> list[dict]:
    """Toutes les candidatures, triées par date desc."""
    data = load()
    result = [{**c, "id": oid} for oid, c in data.items()]
    result.sort(key=lambda x: x.get("applied_date", ""), reverse=True)
    return result
