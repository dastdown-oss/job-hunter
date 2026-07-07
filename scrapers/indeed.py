"""
Scraper Indeed.fr — Playwright (anti-bot)
Cible : offres APICIL + mots-clés généralistes à Lyon
"""
import time
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import KEYWORDS, LOCATION

try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_OK = True
except ImportError:
    PLAYWRIGHT_OK = False

BASE_URL = "https://fr.indeed.com"

# Recherches spécifiques Indeed (en plus des KEYWORDS généraux)
INDEED_SEARCHES = [
    ("APICIL", "Lyon"),
    ("designer UI Lyon", ""),
    ("agent accueil Lyon", ""),
    ("administratif Lyon", ""),
    ("bibliothèque Lyon", ""),
    ("banque assurance Lyon", ""),
]


def _scrape_search(page, query, location):
    offers = []
    url = f"{BASE_URL}/jobs?q={query.replace(' ', '+')}&l={location.replace(' ', '+')}"
    try:
        page.goto(url, timeout=20000)
        page.wait_for_timeout(2000)

        cards = page.query_selector_all("a[id^='job_']")
        if not cards:
            # Fallback sélecteur alternatif
            cards = page.query_selector_all(".jobsearch-SerpJobCard a, .job_seen_beacon a")

        for card in cards[:15]:
            try:
                href = card.get_attribute("href") or ""
                if not href.startswith("http"):
                    href = BASE_URL + href
                title_el = card.query_selector("h2 span, .jobTitle span")
                title = title_el.inner_text().strip() if title_el else card.inner_text().strip()[:80]
                company_el = card.query_selector(".companyName, [data-testid='company-name']")
                company = company_el.inner_text().strip() if company_el else ""
                location_el = card.query_selector(".companyLocation, [data-testid='text-location']")
                loc = location_el.inner_text().strip() if location_el else location

                if title and href:
                    offers.append({
                        "id": f"indeed_{abs(hash(href))}",
                        "source": "Indeed",
                        "title": title,
                        "company": company,
                        "location": loc,
                        "contract": "",
                        "url": href,
                        "date": "",
                        "description": "",
                    })
            except Exception:
                continue
    except Exception as e:
        print(f"[Indeed] Erreur '{query}': {e}")
    return offers


def fetch_offers():
    if not PLAYWRIGHT_OK:
        print("[Indeed] Playwright non installé — section ignorée.")
        return []

    offers = []
    seen = set()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/123.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1280, "height": 800},
        )
        page = context.new_page()

        for query, loc in INDEED_SEARCHES:
            results = _scrape_search(page, query, loc or LOCATION)
            time.sleep(2)
            for o in results:
                if o["id"] not in seen:
                    seen.add(o["id"])
                    offers.append(o)

        browser.close()

    print(f"[Indeed] {len(offers)} offres trouvées")
    return offers
