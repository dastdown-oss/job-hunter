"""
Rapport hebdomadaire de recherche d'emploi — format PDF.
Destine a prouver la recherche active a France Travail / conseiller.

Le nom / email / telephone sont lus depuis les variables d'environnement
CANDIDATE_NAME / CANDIDATE_EMAIL / CANDIDATE_PHONE (ou GMAIL_ADDRESS a defaut).

Usage :
  python rapport_pdf.py            -> genere le PDF de la semaine courante
  python rapport_pdf.py --envoyer  -> genere + envoie par email
  python rapport_pdf.py --mois     -> couvre le mois courant (30 jours)
"""
import os
import sys
import smtplib
from datetime import date, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT

import tracker
from config import GMAIL_ADDRESS, GMAIL_APP_PASSWORD

# Identite du candidat (pour l'en-tete et l'attestation)
CANDIDATE_NAME = os.environ.get("CANDIDATE_NAME", "Prénom NOM")
CANDIDATE_EMAIL = os.environ.get("CANDIDATE_EMAIL", GMAIL_ADDRESS or "")
CANDIDATE_PHONE = os.environ.get("CANDIDATE_PHONE", "")

STATUS_FR = {
    "postule":   "En attente de reponse",
    "relance":   "Relance envoyee",
    "entretien": "Entretien obtenu",
    "refus":     "Refus recu",
    "embauche":  "Proposition d'embauche",
    "abandonne": "Abandonnee",
}

STATUS_COLORS = {
    "postule":   colors.HexColor("#f4a261"),
    "relance":   colors.HexColor("#e9c46a"),
    "entretien": colors.HexColor("#2a9d8f"),
    "refus":     colors.HexColor("#e63946"),
    "embauche":  colors.HexColor("#2a9d8f"),
    "abandonne": colors.HexColor("#aaa"),
}


def _output_path(period_label: str) -> str:
    reports_dir = os.path.join(os.path.dirname(__file__), "rapports")
    os.makedirs(reports_dir, exist_ok=True)
    filename = f"recherche_emploi_{period_label}.pdf"
    return os.path.join(reports_dir, filename)


def generate_pdf(days: int = 7) -> str:
    """
    Genere le PDF couvrant les N derniers jours.
    Retourne le chemin du fichier genere.
    """
    today = date.today()
    period_start = today - timedelta(days=days)
    period_label = f"{period_start.strftime('%Y-%m-%d')}_au_{today.strftime('%Y-%m-%d')}"
    output_path = _output_path(period_label)

    # Donnees
    all_cands = tracker.get_all_sorted()
    period_cands = [
        c for c in all_cands
        if c.get("applied_date", "") >= period_start.isoformat()
    ]
    stats = tracker.get_stats()

    # ── Document ──────────────────────────────────
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "Title2", parent=styles["Title"],
        fontSize=18, spaceAfter=6, textColor=colors.HexColor("#1a1a2e")
    )
    subtitle_style = ParagraphStyle(
        "Subtitle", parent=styles["Normal"],
        fontSize=10, textColor=colors.HexColor("#666"), spaceAfter=4
    )
    heading_style = ParagraphStyle(
        "Heading2b", parent=styles["Heading2"],
        fontSize=13, textColor=colors.HexColor("#1a1a2e"),
        spaceBefore=16, spaceAfter=8
    )
    cell_style = ParagraphStyle(
        "Cell", parent=styles["Normal"],
        fontSize=9, leading=12
    )
    small_style = ParagraphStyle(
        "Small", parent=styles["Normal"],
        fontSize=8, textColor=colors.HexColor("#666")
    )
    note_style = ParagraphStyle(
        "Note", parent=styles["Normal"],
        fontSize=9, textColor=colors.HexColor("#444"),
        leftIndent=12, spaceBefore=4
    )

    story = []

    # ── En-tete ───────────────────────────────────
    story.append(Paragraph("Rapport de Recherche d'Emploi", title_style))
    contact_bits = [f"Candidat : {CANDIDATE_NAME}"]
    if CANDIDATE_EMAIL:
        contact_bits.append(f"Email : {CANDIDATE_EMAIL}")
    if CANDIDATE_PHONE:
        contact_bits.append(f"Tel : {CANDIDATE_PHONE}")
    story.append(Paragraph(" &nbsp;|&nbsp; ".join(contact_bits), subtitle_style))
    story.append(Paragraph(
        f"Periode couverte : du {period_start.strftime('%d/%m/%Y')} au {today.strftime('%d/%m/%Y')} "
        f"({days} jours) &nbsp;|&nbsp; Document genere le {today.strftime('%d/%m/%Y')}",
        subtitle_style
    ))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#1a1a2e"), spaceAfter=12))

    # ── Attestation ───────────────────────────────
    story.append(Paragraph("Declaration sur l'honneur", heading_style))
    story.append(Paragraph(
        f"Je soussigne(e) {CANDIDATE_NAME} atteste sur l'honneur avoir effectue "
        "les demarches de recherche d'emploi listees dans ce document. Ce rapport "
        "a ete genere automatiquement a partir de mes enregistrements de candidatures.",
        note_style
    ))
    story.append(Spacer(1, 0.5*cm))

    # ── Statistiques de la periode ─────────────────
    story.append(Paragraph(
        f"Synthese de la periode ({len(period_cands)} candidature(s))",
        heading_style
    ))

    kpi_data = [
        ["Indicateur", "Valeur"],
        ["Candidatures envoyees sur la periode", str(len(period_cands))],
        ["Total candidatures depuis le debut", str(stats["total"])],
        ["Candidatures en attente de reponse", str(stats["postule"])],
        ["Entretiens obtenus", str(stats["entretien"])],
        ["Refus recus", str(stats["refus"])],
        ["Taux de reponse global", f'{stats["taux_reponse"]}%'],
    ]
    kpi_table = Table(kpi_data, colWidths=[12*cm, 4*cm])
    kpi_table.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (-1, 0), colors.HexColor("#1a1a2e")),
        ("TEXTCOLOR",    (0, 0), (-1, 0), colors.white),
        ("FONTNAME",     (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",     (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8f8f8")]),
        ("GRID",         (0, 0), (-1, -1), 0.5, colors.HexColor("#ddd")),
        ("TOPPADDING",   (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 6),
        ("LEFTPADDING",  (0, 0), (-1, -1), 8),
        ("ALIGN",        (1, 0), (1, -1), "CENTER"),
        ("FONTNAME",     (0, 1), (-1, -1), "Helvetica"),
    ]))
    story.append(kpi_table)
    story.append(Spacer(1, 0.5*cm))

    # ── Detail des candidatures ────────────────────
    story.append(Paragraph(
        f"Detail des candidatures (periode du rapport)",
        heading_style
    ))

    if not period_cands:
        story.append(Paragraph("Aucune candidature sur cette periode.", note_style))
    else:
        header = ["Date", "Poste", "Entreprise", "Source", "Statut"]
        rows = [header]
        for c in period_cands:
            applied = date.fromisoformat(c["applied_date"]).strftime("%d/%m/%Y")
            status_fr = STATUS_FR.get(c.get("status", "postule"), c.get("status", ""))
            rows.append([
                applied,
                Paragraph(c.get("title", ""), cell_style),
                Paragraph(c.get("company", ""), cell_style),
                c.get("source", ""),
                status_fr,
            ])

        col_w = [2.2*cm, 5.5*cm, 4*cm, 2.8*cm, 3.5*cm]
        t = Table(rows, colWidths=col_w, repeatRows=1)

        # Couleurs de statut par ligne
        ts = TableStyle([
            ("BACKGROUND",    (0, 0), (-1, 0), colors.HexColor("#1a1a2e")),
            ("TEXTCOLOR",     (0, 0), (-1, 0), colors.white),
            ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",      (0, 0), (-1, -1), 8),
            ("GRID",          (0, 0), (-1, -1), 0.5, colors.HexColor("#ddd")),
            ("TOPPADDING",    (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING",   (0, 0), (-1, -1), 6),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
            ("FONTNAME",      (0, 1), (-1, -1), "Helvetica"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8f8f8")]),
        ])
        # Colore la colonne statut
        for i, c in enumerate(period_cands, start=1):
            sc = STATUS_COLORS.get(c.get("status", "postule"), colors.HexColor("#999"))
            ts.add("TEXTCOLOR", (4, i), (4, i), sc)
            ts.add("FONTNAME", (4, i), (4, i), "Helvetica-Bold")

        t.setStyle(ts)
        story.append(t)

    story.append(Spacer(1, 1*cm))

    # ── Historique complet (si periode < total) ───
    if len(period_cands) < len(all_cands):
        story.append(Paragraph(
            f"Historique complet ({len(all_cands)} candidatures depuis le debut)",
            heading_style
        ))
        story.append(Paragraph(
            "Liste exhaustive de toutes les candidatures enregistrees.",
            small_style
        ))
        story.append(Spacer(1, 0.3*cm))

        header2 = ["Date", "Poste", "Entreprise", "Statut"]
        rows2 = [header2]
        for c in all_cands:
            applied = date.fromisoformat(c["applied_date"]).strftime("%d/%m/%Y")
            status_fr = STATUS_FR.get(c.get("status", "postule"), c.get("status", ""))
            rows2.append([
                applied,
                Paragraph(c.get("title", ""), cell_style),
                Paragraph(c.get("company", ""), cell_style),
                status_fr,
            ])

        col_w2 = [2.2*cm, 6.5*cm, 4.5*cm, 4.8*cm]
        t2 = Table(rows2, colWidths=col_w2, repeatRows=1)
        ts2 = TableStyle([
            ("BACKGROUND",    (0, 0), (-1, 0), colors.HexColor("#444")),
            ("TEXTCOLOR",     (0, 0), (-1, 0), colors.white),
            ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",      (0, 0), (-1, -1), 8),
            ("GRID",          (0, 0), (-1, -1), 0.3, colors.HexColor("#ddd")),
            ("TOPPADDING",    (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING",   (0, 0), (-1, -1), 5),
            ("FONTNAME",      (0, 1), (-1, -1), "Helvetica"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f5f5")]),
        ])
        for i, c in enumerate(all_cands, start=1):
            sc = STATUS_COLORS.get(c.get("status", "postule"), colors.HexColor("#999"))
            ts2.add("TEXTCOLOR", (3, i), (3, i), sc)
        t2.setStyle(ts2)
        story.append(t2)

    story.append(Spacer(1, 1*cm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#ccc"), spaceAfter=6))
    story.append(Paragraph(
        f"Document genere automatiquement le {today.strftime('%d/%m/%Y')} — Job Hunter",
        small_style
    ))

    doc.build(story)
    print(f"[PDF] Rapport genere : {output_path}")
    return output_path


def send_report_by_email(pdf_path: str, days: int = 7):
    """Envoie le PDF par email."""
    if not GMAIL_APP_PASSWORD:
        print("[PDF] GMAIL_APP_PASSWORD non configure.")
        return

    today = date.today()
    period_start = today - timedelta(days=days)
    stats = tracker.get_stats()

    subject = (
        f"[Rapport Emploi] Semaine du {period_start.strftime('%d/%m')} "
        f"au {today.strftime('%d/%m/%Y')} — {stats['this_week']} candidature(s)"
    )

    body_html = f"""
    <html><body style="font-family:Arial,sans-serif;max-width:600px;margin:auto;color:#1a1a2e">
      <div style="background:#1a1a2e;padding:20px;border-radius:8px 8px 0 0">
        <h1 style="color:#fff;margin:0;font-size:18px">Rapport de recherche d'emploi</h1>
        <p style="color:#aaa;margin:4px 0 0">
          {period_start.strftime('%d/%m/%Y')} au {today.strftime('%d/%m/%Y')}
        </p>
      </div>
      <div style="border:1px solid #eee;border-top:none;padding:20px;border-radius:0 0 8px 8px">
        <p>Bonjour,</p>
        <p>Voici le rapport de recherche d'emploi de la semaine. Le PDF est en piece jointe.</p>
        <table style="width:100%;border-collapse:collapse;margin:16px 0">
          <tr>
            <td style="padding:10px;background:#f8f8f8;border-radius:6px;text-align:center">
              <div style="font-size:28px;font-weight:700;color:#5271ff">{stats["this_week"]}</div>
              <div style="font-size:11px;color:#888">Cette semaine</div>
            </td>
            <td style="width:12px"></td>
            <td style="padding:10px;background:#f8f8f8;border-radius:6px;text-align:center">
              <div style="font-size:28px;font-weight:700;color:#1a1a2e">{stats["total"]}</div>
              <div style="font-size:11px;color:#888">Total</div>
            </td>
            <td style="width:12px"></td>
            <td style="padding:10px;background:#f8f8f8;border-radius:6px;text-align:center">
              <div style="font-size:28px;font-weight:700;color:#2a9d8f">{stats["entretien"]}</div>
              <div style="font-size:11px;color:#888">Entretiens</div>
            </td>
          </tr>
        </table>
        <p style="font-size:12px;color:#999">
          Ce rapport peut etre transmis a ton conseiller France Travail comme justificatif de recherche active.
        </p>
      </div>
    </body></html>
    """

    msg = MIMEMultipart("mixed")
    msg["Subject"] = subject
    msg["From"] = GMAIL_ADDRESS
    msg["To"] = GMAIL_ADDRESS
    msg.attach(MIMEText(body_html, "html", "utf-8"))

    with open(pdf_path, "rb") as f:
        part = MIMEBase("application", "octet-stream")
        part.set_payload(f.read())
    encoders.encode_base64(part)
    part.add_header(
        "Content-Disposition",
        f'attachment; filename="{os.path.basename(pdf_path)}"'
    )
    msg.attach(part)

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
            server.sendmail(GMAIL_ADDRESS, GMAIL_ADDRESS, msg.as_string())
        print(f"[PDF] Email envoye avec le rapport en PJ")
    except Exception as e:
        print(f"[PDF] Erreur envoi email: {e}")


if __name__ == "__main__":
    envoyer = "--envoyer" in sys.argv
    mois = "--mois" in sys.argv
    days = 30 if mois else 7

    pdf_path = generate_pdf(days=days)

    if envoyer:
        send_report_by_email(pdf_path, days=days)
    else:
        print(f"[PDF] Pour envoyer par email : python rapport_pdf.py --envoyer")
        print(f"[PDF] Fichier disponible : {pdf_path}")
