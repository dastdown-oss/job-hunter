# Job Hunter

Un petit script Python (écrit avec l'aide de Claude) qui automatise une recherche
d'emploi : il scanne chaque jour des offres sur plusieurs plateformes, les classe par
pertinence, et envoie un email récap. Il génère aussi des lettres de motivation ciblées,
suit les candidatures, rappelle les relances, et produit un rapport PDF hebdomadaire
(utile comme justificatif de recherche active pour France Travail).

> Projet personnel partagé « tel quel ». Les mots-clés, filtres et le profil sont
> configurés pour **un** profil précis (design / accueil / culturel, région lyonnaise) :
> adapte-les à ta situation. Ce n'est pas un produit fini, c'est un point de départ à bidouiller.

## Ce que ça fait

- **Scan multi-sources** chaque matin (tâche planifiée 7h) :
  - **France Travail** via l'**API officielle** (offres + La Bonne Boîte). Robuste.
  - **ProfilCulture** (scraping HTML léger).
  - **Indeed** et **APICIL** (scraping navigateur Playwright).
- **Filtrage + score de pertinence** (0-10) par mots-clés, avec exclusions, puis tri.
- **Filtre géographique** : distance à vol d'oiseau depuis ton adresse (géocodage
  gratuit via l'API adresse data.gouv.fr, sans clé).
- **Email récap quotidien** : offres du jour classées, relances à faire, tableau de bord.
- **Lettres de motivation** générées via l'API Claude pour le top des offres (avec cache).
- **Suivi des candidatures** (`candidatures.json`) : statut, relances après 21 jours.
- **Rapport PDF hebdomadaire** avec déclaration sur l'honneur + statistiques.

## Honnêteté sur les limites

- **Le CV n'est PAS régénéré automatiquement à chaque offre dans la boucle quotidienne.**
  La boucle génère les *lettres*. Pour un CV ciblé, voir `gen_cv_example.py` (lancement
  manuel, un document par offre). C'est volontairement un squelette générique à étoffer.
- **Indeed / APICIL reposent sur du scraping** : Indeed détecte et bloque les bots. Le
  scraper Playwright fonctionne « quand il fonctionne » et **casse au moindre changement
  de leur front ou anti-bot**. C'est la partie fragile et non fiable du projet. La source
  vraiment solide est **France Travail (API officielle)**. Prends les scrapers comme des
  bonus best-effort, pas comme une garantie.
- Respecte les CGU des sites et un rythme de requêtes raisonnable.

## Installation

```bash
# 1. Dépendances (+ navigateur Chromium pour Playwright)
setup.bat            # Windows
# ou :  pip install -r requirements.txt && playwright install chromium

# 2. Secrets — copie et remplis (JAMAIS commité)
copy .env.example .env

# 3. Profil candidat — copie et remplis
copy profile.example.txt profile.txt

# 4. Lancement
python main.py
```

### Clés nécessaires (toutes dans `.env`)

| Variable | Où l'obtenir |
|---|---|
| `FT_CLIENT_ID` / `FT_CLIENT_SECRET` | Application sur https://francetravail.io |
| `ANTHROPIC_API_KEY` | https://console.anthropic.com |
| `GMAIL_ADDRESS` / `GMAIL_APP_PASSWORD` | **Mot de passe d'application** Gmail (validation 2 étapes requise) : https://myaccount.google.com/apppasswords |

> Le mot de passe d'application Gmail n'est **pas** ton mot de passe principal. Ne partage
> jamais ton `.env`.

## Planifier le lancement quotidien

```bash
schedule_task.bat    # crée une tâche Windows « JobHunter » à 7h00
```

## Rapport PDF

```bash
python rapport_pdf.py            # semaine courante -> rapports/*.pdf
python rapport_pdf.py --envoyer  # génère + envoie par email
python rapport_pdf.py --mois     # sur 30 jours
```

## Structure

```
main.py             Point d'entrée : scan -> dédup -> filtre -> géo -> lettres -> email
config.py           Configuration (lit tout depuis l'environnement / .env)
filter.py           Score de pertinence + exclusions
travel_filter.py    Filtre distance domicile (haversine, géocodage data.gouv.fr)
letter_generator.py Lettres de motivation via l'API Claude
email_sender.py     Email HTML quotidien
tracker.py          Suivi des candidatures (candidatures.json)
rapport_pdf.py      Rapport PDF hebdomadaire
gen_cv_example.py   CV ciblé à la demande (manuel, exemple)
scrapers/           france_travail (API), profilculture, indeed, apicil
```

## Licence

Fais-en ce que tu veux. Fourni sans garantie.
