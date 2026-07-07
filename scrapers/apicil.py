"""
Scraper APICIL Recrutement — Playwright
URL : https://www.apicil-recrute.com/offres-demplois/
Filtre : offres Lyon uniquement
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

APICIL_URL = "https://www.apicil-recrute.com/offres-demplois/"
LYON_KEYWORDS = ["lyon", "villeurbanne", "bron", "caluire", "vénissieux",
                 "décines", "oullins", "saint-priest", "69"]

try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_OK = True
except ImportError:
    PLAYWRIGHT_OK = False


def fetch_offers():
    if not PLAYWRIGHT_OK:
        print("[APICIL] Playwright non installé — section ignorée.")
        return []

    offers = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/123.0.0.0 Safari/537.36"
            )
        )

        try:
            page.goto(APICIL_URL, timeout=30000, wait_until="domcontentloaded")
            page.wait_for_timeout(4000)

            items = page.query_selector_all("li.wp-block-groupe-recrute-job-list__item")

            for item in items:
                try:
                    title_el = item.query_selector("h3.wp-block-groupe-recrute-job-list__link__title")
                    link_el  = item.query_selector("a.wp-block-groupe-recrute-job-list__link")
                    metas    = item.query_selector_all(".wp-block-groupe-recrute-job-list__link__meta-item")

                    if not title_el:
                        continue

                    title = title_el.inner_text().strip()
                    url   = link_el.get_attribute("href") if link_el else APICIL_URL

                    # Les metas sont : contrat, lieu, date (dans cet ordre)
                    meta_texts = [m.inner_text().strip() for m in metas]
                    contract = meta_texts[0] if len(meta_texts) > 0 else ""
                    location = meta_texts[1] if len(meta_texts) > 1 else ""
                    date_str = meta_texts[2] if len(meta_texts) > 2 else ""

                    # Reformate la date DD/MM/YYYY → YYYY-MM-DD
                    if date_str and "/" in date_str:
                        parts = date_str.split("/")
                        if len(parts) == 3:
                            date_str = f"{parts[2]}-{parts[1]}-{parts[0]}"

                    # Filtre Lyon
                    combined = (title + " " + location).lower()
                    if not any(kw in combined for kw in LYON_KEYWORDS):
                        continue

                    # Exclut alternance/stage
                    if any(x in contract.lower() for x in ["alternance", "stage"]):
                        continue

                    offers.append({
                        "id": f"apicil_{abs(hash(url + title))}",
                        "source": "APICIL",
                        "title": title,
                        "company": "Groupe APICIL",
                        "location": location or "Lyon",
                        "contract": contract,
                        "url": url,
                        "date": date_str,
                        "description": "",
                    })

                except Exception:
                    continue

        except Exception as e:
            print(f"[APICIL] Erreur: {e}")
        finally:
            browser.close()

    print(f"[APICIL] {len(offers)} offres trouvées à Lyon")
    return offers
