"""
Envoi de l'email recap quotidien vers l'adresse configuree (GMAIL_ADDRESS).
Sections :
  1. Nouvelles offres du jour
  2. Relances a faire (sans reponse depuis 21+ jours)
  3. Tableau de bord global
"""
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import date
from config import GMAIL_ADDRESS, GMAIL_APP_PASSWORD
import tracker

STATUS_LABELS = {
    "postule": ("En attente", "#f4a261"),
    "relance": ("Relance envoyee", "#e9c46a"),
    "entretien": ("Entretien !", "#2a9d8f"),
    "refus": ("Refus", "#e63946"),
    "embauche": ("Embauche !", "#2a9d8f"),
    "abandonne": ("Abandonne", "#aaa"),
}

SOURCE_COLORS = {
    "France Travail": "#5271ff",
    "ProfilCulture": "#e63946",
    "Indeed": "#2164f3",
    "La Bonne Boite": "#2a9d8f",
    "APICIL": "#e76f51",
}


# ─────────────────────────────────────────────
#  Blocs HTML
# ─────────────────────────────────────────────

def _letter_block(offer_id: str, letters: dict | None) -> str:
    if not letters or offer_id not in letters:
        return ""
    letter = letters[offer_id].replace("\n", "<br>")
    return f"""
    <details style="margin-top:10px">
      <summary style="cursor:pointer;color:#5271ff;font-size:13px;font-weight:600">
        Voir la lettre de motivation generee
      </summary>
      <div style="margin-top:8px;padding:12px;background:#f8f9ff;border-left:3px solid #5271ff;
                  font-size:13px;line-height:1.6;color:#333;white-space:pre-wrap">
        {letter}
      </div>
    </details>"""


def _offers_section(offers: list[dict], letters: dict | None) -> str:
    """Section 1 — nouvelles offres du jour."""
    if not offers:
        return """
        <div style="padding:20px;text-align:center;color:#999;background:#fff;
                    border:1px solid #eee;border-radius:8px;margin-bottom:16px">
          Aucune nouvelle offre aujourd'hui.
        </div>"""

    applied_ids = set(tracker.load().keys())
    rows = ""
    for o in offers:
        color = SOURCE_COLORS.get(o["source"], "#555")
        score = o.get("_score", 0)
        stars = "★" * min(score // 2, 5)
        already = o["id"] in applied_ids

        badge = (
            f'<span style="background:{color};color:#fff;padding:2px 8px;'
            f'border-radius:12px;font-size:11px">{o["source"]}</span> '
            f'<span style="color:#f4a261;font-size:12px">{stars}</span>'
        )

        description = o.get("description", "").strip()
        summary_html = ""
        if description:
            summary = " ".join(description.replace("\n", " ").split())[:200]
            if len(description) > 200:
                summary += "..."
            summary_html = (
                f'<div style="color:#777;font-size:12px;margin-top:6px;'
                f'font-style:italic;line-height:1.4">{summary}</div>'
            )

        meta_parts = []
        if o.get("company"):   meta_parts.append(o["company"])
        if o.get("location"):  meta_parts.append(o["location"])
        if o.get("contract"):  meta_parts.append(f"<em>{o['contract']}</em>")
        if o.get("_km"):       meta_parts.append(f'<span style="color:#2a9d8f">{o["_km"]} km</span>')
        if o.get("date"):      meta_parts.append(f'<span style="color:#aaa">{o["date"]}</span>')
        meta_html = " &nbsp;·&nbsp; ".join(meta_parts)

        if already:
            action_btn = '<div style="color:#2a9d8f;font-size:12px;margin-top:4px">Deja postule</div>'
        else:
            # Lien mailto pour marquer comme postule depuis l'email
            title_enc = o["title"].replace(" ", "+").replace("'", "%27")
            company_enc = o.get("company", "").replace(" ", "+").replace("'", "%27")
            mailto = (
                f'mailto:{GMAIL_ADDRESS}'
                f'?subject=POSTULE:{o["id"]}'
                f'&body=Poste+:+{title_enc}%0AEntreprise+:+{company_enc}%0AStatut+:+postule'
            )
            action_btn = (
                f'<a href="{mailto}" style="display:inline-block;margin-top:6px;'
                f'background:#e8f5e9;color:#2a9d8f;padding:3px 10px;border-radius:4px;'
                f'text-decoration:none;font-size:11px;border:1px solid #2a9d8f">'
                f'J\'ai postule</a>'
            )

        rows += f"""
        <tr style="border-bottom:1px solid #eee;{'background:#f9fff9' if already else ''}">
          <td style="padding:14px 8px">
            {badge}
            <div style="margin-top:6px;font-weight:600;font-size:15px">
              <a href="{o['url']}" style="color:#1a1a2e;text-decoration:none">{o['title']}</a>
            </div>
            <div style="color:#555;font-size:13px;margin-top:3px">{meta_html}</div>
            {summary_html}
            {action_btn}
            {_letter_block(o["id"], letters)}
          </td>
          <td style="padding:14px 8px;text-align:right;vertical-align:top;white-space:nowrap">
            <a href="{o['url']}" style="background:#1a1a2e;color:#fff;padding:6px 14px;
               border-radius:6px;text-decoration:none;font-size:13px">
              Voir
            </a>
          </td>
        </tr>"""

    return f"""
    <div style="margin-bottom:24px">
      <h2 style="font-size:16px;color:#1a1a2e;margin:0 0 10px;padding-left:4px">
        Offres du jour ({len(offers)})
      </h2>
      <table style="width:100%;border-collapse:collapse;background:#fff;border:1px solid #eee;border-radius:8px;overflow:hidden">
        {rows}
      </table>
    </div>"""


def _relances_section(relances: list[dict]) -> str:
    """Section 2 — candidatures a relancer."""
    if not relances:
        return ""

    rows = ""
    for c in relances:
        label, color = STATUS_LABELS.get(c["status"], ("?", "#999"))
        # Mailto pre-rempli pour relancer facilement
        title_enc = c["title"].replace(" ", "+").replace("'", "%27")
        company_enc = c["company"].replace(" ", "+").replace("'", "%27")
        mailto_relance = (
            f'mailto:{GMAIL_ADDRESS}'
            f'?subject=RELANCE:{c["id"]}'
            f'&body=Relance+envoyee+pour+:+{title_enc}+@+{company_enc}'
        )
        mailto_refus = (
            f'mailto:{GMAIL_ADDRESS}'
            f'?subject=REFUS:{c["id"]}'
            f'&body=Refus+recu+pour+:+{title_enc}+@+{company_enc}'
        )
        rows += f"""
        <tr style="border-bottom:1px solid #fef3e2">
          <td style="padding:12px 8px">
            <div style="font-weight:600;font-size:14px">{c["title"]}</div>
            <div style="color:#666;font-size:13px">{c["company"]} &nbsp;·&nbsp; {c["location"]}</div>
            <div style="font-size:12px;color:#e76f51;margin-top:3px">
              Postule le {c["applied_date"]} &nbsp;·&nbsp; {c["days_ago"]} jours sans reponse
            </div>
          </td>
          <td style="padding:12px 8px;text-align:right;vertical-align:top;white-space:nowrap">
            <a href="{mailto_relance}" style="display:inline-block;background:#fff3cd;color:#856404;
               padding:4px 10px;border-radius:4px;text-decoration:none;font-size:11px;
               border:1px solid #e9c46a;margin-bottom:4px">
              J'ai relance
            </a><br>
            <a href="{mailto_refus}" style="display:inline-block;background:#f8d7da;color:#721c24;
               padding:4px 10px;border-radius:4px;text-decoration:none;font-size:11px;
               border:1px solid #f5c6cb">
              Refus recu
            </a>
          </td>
        </tr>"""

    return f"""
    <div style="margin-bottom:24px">
      <h2 style="font-size:16px;color:#e76f51;margin:0 0 10px;padding-left:4px">
        A relancer — {len(relances)} candidature(s) sans reponse depuis 21+ jours
      </h2>
      <table style="width:100%;border-collapse:collapse;background:#fffdf7;border:1px solid #f4a261;
                    border-radius:8px;overflow:hidden">
        {rows}
      </table>
    </div>"""


def _dashboard_section(stats: dict) -> str:
    """Section 3 — tableau de bord compact."""
    def kpi(label, value, color="#1a1a2e"):
        return f"""
        <td style="text-align:center;padding:12px 8px">
          <div style="font-size:24px;font-weight:700;color:{color}">{value}</div>
          <div style="font-size:11px;color:#888;margin-top:2px">{label}</div>
        </td>"""

    return f"""
    <div style="margin-bottom:16px">
      <h2 style="font-size:16px;color:#1a1a2e;margin:0 0 10px;padding-left:4px">Tableau de bord</h2>
      <table style="width:100%;border-collapse:collapse;background:#fff;border:1px solid #eee;
                    border-radius:8px;overflow:hidden">
        <tr style="border-bottom:1px solid #eee">
          {kpi("Candidatures totales", stats["total"])}
          {kpi("Cette semaine", stats["this_week"], "#5271ff")}
          {kpi("Taux de reponse", f'{stats["taux_reponse"]}%', "#2a9d8f")}
        </tr>
        <tr>
          {kpi("En attente", stats["postule"], "#f4a261")}
          {kpi("Entretiens", stats["entretien"], "#2a9d8f")}
          {kpi("Refus", stats["refus"], "#e63946")}
        </tr>
      </table>
    </div>"""


def build_html(offers: list[dict], letters: dict = None) -> str:
    today = date.today().strftime("%d/%m/%Y")
    relances = tracker.get_pending_relances()
    stats = tracker.get_stats()

    return f"""
    <html><body style="font-family:Arial,sans-serif;max-width:700px;margin:auto;color:#1a1a2e;padding:0 8px">

      <div style="background:#1a1a2e;padding:24px;border-radius:8px 8px 0 0;margin-bottom:16px">
        <h1 style="color:#fff;margin:0;font-size:20px">Job Hunter — {today}</h1>
        <p style="color:#aaa;margin:6px 0 0">
          {len(offers)} offre(s) selectionnee(s) aujourd'hui
          {'&nbsp;·&nbsp;<span style="color:#f4a261">' + str(len(relances)) + ' relance(s) a faire</span>' if relances else ''}
        </p>
      </div>

      {_relances_section(relances)}
      {_offers_section(offers, letters)}
      {_dashboard_section(stats)}

      <p style="color:#999;font-size:11px;text-align:center;margin-top:16px">
        Genere automatiquement · Job Hunter
      </p>
    </body></html>
    """


def send_email(offers: list[dict], letters: dict = None):
    if not GMAIL_APP_PASSWORD:
        print("[Email] GMAIL_APP_PASSWORD non configure — email non envoye.")
        return

    relances = tracker.get_pending_relances()
    today = date.today().strftime("%d/%m/%Y")

    subject_parts = [f"[Emploi] {len(offers)} offre(s) — {today}"]
    if relances:
        subject_parts.append(f"{len(relances)} relance(s) !")
    subject = " · ".join(subject_parts)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = GMAIL_ADDRESS
    msg["To"] = GMAIL_ADDRESS

    html_part = MIMEText(build_html(offers, letters), "html", "utf-8")
    msg.attach(html_part)

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
            server.sendmail(GMAIL_ADDRESS, GMAIL_ADDRESS, msg.as_string())
        print(f"[Email] Envoye OK ({len(offers)} offres, {len(relances)} relances)")
    except Exception as e:
        print(f"[Email] Erreur envoi: {e}")
