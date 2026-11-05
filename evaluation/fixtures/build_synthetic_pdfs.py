"""Generate synthetic, non-proprietary PDFs for repeatable local evaluation.

Only requires reportlab (development extra). Do not commit generated PDFs.
"""
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

SYNTHETIC = {
    "synthetic-complaints-2025.pdf": [
        [
            "Synthetic Regulatory Circular RC/COMPLAINTS/2025/01", "Issued: 10 January 2025",
            "Scope: registered financial intermediaries handling investor complaints.",
            "1. Receipt and acknowledgement", "Each complaint shall receive a tracking number.",
            "An acknowledgement must be sent within three working days of receipt.",
            "The acknowledgement must state the complaint tracking number and contact channel.",
        ],
        [
            "2. Resolution and escalation", "Complaints must be resolved within fifteen working days.",
            "Any complaint unresolved after fifteen working days must be escalated to a compliance officer.",
            "The compliance officer shall record the reason for delay.",
            "3. Record retention", "Complaint records shall be retained for five years.",
        ],
    ],
    "synthetic-kyc-2025.pdf": [
        [
            "Synthetic KYC Guideline RC/KYC/2025/02", "Issued: 20 February 2025",
            "1. Identity verification", "Identity proof and address proof are required for onboarding.",
            "Digital verification is permitted when an audit trail is retained.",
            "The audit trail must identify the verification timestamp and responsible agent.",
        ],
        [
            "2. Review and remediation", "High-risk accounts require annual KYC review.",
            "Standard-risk accounts require KYC review every three years.",
            "Missing proof must be flagged for remediation and documented.",
            "3. Data minimization", "Only information necessary for verification may be retained.",
        ],
    ],
    "synthetic-reporting-2025.pdf": [
        [
            "Synthetic Reporting Circular RC/REPORTS/2025/03", "Issued: 3 March 2025",
            "1. Quarterly reporting", "Intermediaries must file quarterly compliance reports.",
            "Reports are due within ten calendar days after quarter end.",
            "Reports must include the number of unresolved investor complaints.",
        ],
        [
            "2. Incident notifications", "Material data security incidents must be reported within 48 hours.",
            "Incident reports must describe affected systems and mitigation steps.",
            "3. Governance", "The compliance officer shall approve each quarterly report.",
            "A copy of each report must be archived for five years.",
        ],
    ],
}


def main() -> None:
    folder = Path(__file__).resolve().parent
    folder.mkdir(parents=True, exist_ok=True)
    for filename, pages in SYNTHETIC.items():
        pdf = canvas.Canvas(str(folder / filename), pagesize=A4)
        for i, lines in enumerate(pages):
            y = 785
            pdf.setFont("Helvetica", 11)
            for line in lines:
                pdf.drawString(48, y, line)
                y -= 30
            pdf.setFont("Helvetica", 9)
            pdf.drawString(48, 42, f"Synthetic evaluation fixture — page {i + 1}")
            pdf.showPage()
        pdf.save()
        print(f"Created {folder / filename}")


if __name__ == "__main__":
    main()
