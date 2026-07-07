"""
Exemple : génération d'un CV / d'une lettre adapté(e) à UNE offre précise, à la demande.

Contrairement à la boucle quotidienne (main.py) qui génère les lettres de motivation
du top des offres, ce script est un utilitaire manuel : tu lui passes une offre (ou tu
colles sa description) et il produit un document ciblé via l'API Claude, puis l'exporte
en PDF.

C'est le squelette générique — à toi de l'étoffer (mise en page, sections, photo…).
Le profil est lu depuis profile.txt (voir profile.example.txt).

Usage :
  python gen_cv_example.py "Intitulé du poste" "Nom entreprise"
"""
import os
import sys
import anthropic

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib import colors

from config import ANTHROPIC_API_KEY
from letter_generator import load_profile

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "documents")


def generate_text(profile: str, poste: str, entreprise: str) -> str:
    """Demande à Claude un CV textuel reformulé pour cibler l'offre."""
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    prompt = f"""À partir du profil ci-dessous, rédige un CV clair et structuré,
reformulé pour mettre en avant ce qui est pertinent pour le poste visé.
N'invente aucune expérience absente du profil.

PROFIL :
{profile}

POSTE VISÉ : {poste}
ENTREPRISE : {entreprise}

Rends le CV en texte structuré (sections : Profil, Expériences, Formations, Compétences)."""
    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1200,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text.strip()


def export_pdf(text: str, poste: str) -> str:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    safe = "".join(c if c.isalnum() else "_" for c in poste)[:40]
    path = os.path.join(OUTPUT_DIR, f"CV_{safe}.pdf")

    doc = SimpleDocTemplate(path, pagesize=A4,
                            leftMargin=2.2 * cm, rightMargin=2.2 * cm,
                            topMargin=2 * cm, bottomMargin=2 * cm)
    styles = getSampleStyleSheet()
    body = ParagraphStyle("Body", parent=styles["Normal"], fontSize=10,
                          leading=15, alignment=TA_JUSTIFY, spaceAfter=8)
    story = []
    for block in text.split("\n\n"):
        story.append(Paragraph(block.replace("\n", "<br/>"), body))
        story.append(Spacer(1, 0.2 * cm))
    doc.build(story)
    print(f"[CV] Généré : {path}")
    return path


def main():
    if not ANTHROPIC_API_KEY:
        print("Clé ANTHROPIC_API_KEY manquante (voir .env.example).")
        return
    poste = sys.argv[1] if len(sys.argv) > 1 else "Poste visé"
    entreprise = sys.argv[2] if len(sys.argv) > 2 else "Entreprise"
    profile = load_profile()
    if not profile:
        print("Aucun profil (profile.txt) — copie profile.example.txt et remplis-le.")
        return
    text = generate_text(profile, poste, entreprise)
    export_pdf(text, poste)


if __name__ == "__main__":
    main()
