"""
Scraper ProfilCulture — HTML statique, BeautifulSoup
URL cible : région Auvergne-Rhône-Alpes
"""
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.profilculture.com"
SEARCH_URL = f"{BASE_URL}/annonce/region/auvergne-rhone-alpes"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/123.0.0.0 Safari/537.36"
    )
}


def fetch_offers(max_pages=3):
    offers = []
    seen = set()

    for page in range(1, max_pages + 1):
        url = SEARCH_URL if page == 1 else f"{SEARCH_URL}-page{page}"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            resp.raise_for_status()
        except Exception as e:
            print(f"[ProfilCulture] Page {page} erreur: {e}")
            break

        soup = BeautifulSoup(resp.text, "html.parser")

        # Les offres sont dans des balises <article> ou <li> avec lien vers /annonce/
        job_links = soup.find_all("a", href=lambda h: h and "/annonce/" in h and h != SEARCH_URL)

        page_count = 0
        for link in job_links:
            href = link.get("href", "")
            if not href.startswith("http"):
                href = BASE_URL + href
            if href in seen or "/annonce/region" in href or "/annonce/category" in href:
                continue
            seen.add(href)

            title = link.get_text(strip=True)
            if len(title) < 5:
                continue

            # Cherche le bloc parent pour plus d'infos
            parent = link.find_parent(["article", "li", "div"])
            location = ""
            contract = ""
            company = ""
            date = ""
            if parent:
                text = parent.get_text(" ", strip=True)
                # Extraire les infos depuis le texte brut si pas de structure claire
                parts = [p.strip() for p in text.split("|") if p.strip()]
                if len(parts) > 1:
                    company = parts[1] if len(parts) > 1 else ""
                    location = parts[2] if len(parts) > 2 else ""

            offers.append({
                "id": f"pc_{abs(hash(href))}",
                "source": "ProfilCulture",
                "title": title,
                "company": company,
                "location": location or "Auvergne-Rhône-Alpes",
                "contract": contract,
                "url": href,
                "date": date,
                "description": "",
            })
            page_count += 1

        print(f"[ProfilCulture] Page {page}: {page_count} offres")
        if page_count == 0:
            break

    print(f"[ProfilCulture] Total: {len(offers)} offres")
    return offers
