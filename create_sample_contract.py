"""
create_sample_contract.py

Generates a realistic (but intentionally flawed) Software Services Agreement
as a PDF at uploads/sample_contract.pdf, then verifies it with pdf_parser.py.
"""

import os
from fpdf import FPDF

OUTPUT_PATH = os.path.join("uploads", "sample_contract.pdf")


# ── Helpers ────────────────────────────────────────────────────────────────────

def _safe(text: str) -> str:
    """Normalise Unicode punctuation to Latin-1-safe ASCII equivalents."""
    replacements = {
        "—": " - ",   # em dash
        "–": "-",     # en dash
        "‘": "'",     # left single quote
        "’": "'",     # right single quote
        "“": '"',     # left double quote
        "”": '"',     # right double quote
        "…": "...",   # ellipsis
    }
    for char, sub in replacements.items():
        text = text.replace(char, sub)
    # Drop anything still outside Latin-1
    return text.encode("latin-1", errors="replace").decode("latin-1")


class ContractPDF(FPDF):
    """FPDF subclass with helpers for contract formatting."""

    LEFT   = 20   # left margin (mm)
    RIGHT  = 20   # right margin (mm)
    LINE_H = 6    # normal line height (mm)

    def setup(self):
        self.set_margins(self.LEFT, 20, self.RIGHT)
        self.set_auto_page_break(auto=True, margin=20)
        self.add_page()

    # ── Typography wrappers ────────────────────────────────
    def title_block(self, text: str):
        self.set_font("Helvetica", "B", 16)
        self.cell(0, 10, _safe(text), align="C", new_x="LMARGIN", new_y="NEXT")
        self.ln(2)

    def subtitle(self, text: str):
        self.set_font("Helvetica", "", 11)
        self.cell(0, 8, _safe(text), align="C", new_x="LMARGIN", new_y="NEXT")

    def section_heading(self, text: str):
        self.ln(5)
        self.set_font("Helvetica", "B", 11)
        self.cell(0, 8, _safe(text), new_x="LMARGIN", new_y="NEXT")

    def body(self, text: str):
        self.set_font("Helvetica", "", 10)
        self.multi_cell(0, self.LINE_H, _safe(text))

    def risk_note(self, text: str):
        """Inline risk marker - bold italic, indented."""
        self.set_font("Helvetica", "BI", 9)
        self.set_x(self.LEFT + 6)
        self.set_text_color(180, 0, 0)
        self.multi_cell(0, 5, _safe(f"[RISK NOTE: {text}]"))
        self.set_text_color(0, 0, 0)

    def signature_row(self, label_a: str, label_b: str):
        self.ln(14)
        self.set_font("Helvetica", "", 10)
        col = (self.w - self.LEFT - self.RIGHT) / 2
        # Left sig block
        self.set_x(self.LEFT)
        self.cell(col, 6, "_" * 38)
        # Right sig block
        self.cell(col, 6, "_" * 38, new_x="LMARGIN", new_y="NEXT")
        self.set_x(self.LEFT)
        self.cell(col, 6, _safe(label_a))
        self.cell(col, 6, _safe(label_b), new_x="LMARGIN", new_y="NEXT")

    def divider(self):
        self.ln(3)
        self.set_draw_color(180, 180, 180)
        self.line(self.LEFT, self.get_y(), self.w - self.RIGHT, self.get_y())
        self.ln(3)


# ── Contract content ───────────────────────────────────────────────────────────

def build_contract(pdf: ContractPDF):

    # ── Cover / header ────────────────────────────────────
    pdf.title_block("SOFTWARE SERVICES AGREEMENT")
    pdf.subtitle("Effective Date: January 15, 2025")
    pdf.divider()

    pdf.section_heading("PARTIES")
    pdf.body(
        "This Software Services Agreement (\"Agreement\") is entered into as of January 15, 2025 "
        "(\"Effective Date\"), by and between:\n\n"
        "CLIENT:   Acme Corp, a Delaware corporation with its principal place of business at "
        "500 Innovation Drive, Wilmington, DE 19801 (\"Client\"); and\n\n"
        "PROVIDER: TechVendor Solutions, Inc., a California corporation with its principal place "
        "of business at 1200 Startup Blvd, Suite 400, San Francisco, CA 94105 (\"Provider\").\n\n"
        "Client and Provider are each referred to herein individually as a \"Party\" and collectively "
        "as the \"Parties.\""
    )

    # ── Section 1 ─────────────────────────────────────────
    pdf.section_heading("SECTION 1  -  SCOPE OF SERVICES")
    pdf.body(
        "1.1  Provider agrees to perform the following professional software services for Client "
        "(collectively, the \"Services\"):\n\n"
        "     (a) Cloud Migration Services: Assessment, planning, and execution of the migration of "
        "Client's existing on-premises infrastructure to a cloud-based environment, including but not "
        "limited to database migration, application containerisation, and environment configuration.\n\n"
        "     (b) API Development Services: Design, development, testing, and documentation of RESTful "
        "APIs to integrate Client's internal systems with third-party platforms as mutually agreed in "
        "writing by the Parties.\n\n"
        "1.2  Provider shall deliver the Services in accordance with the project milestones and "
        "deliverable specifications set forth in Exhibit A (Statement of Work), which is incorporated "
        "herein by reference. Any changes to the scope of Services must be agreed upon in writing "
        "via a signed Change Order executed by both Parties."
    )

    # ── Section 2 ─────────────────────────────────────────
    pdf.section_heading("SECTION 2  -  TERM")
    pdf.body(
        "2.1  Initial Term. This Agreement shall commence on February 1, 2025 and shall continue "
        "for a period of twelve (12) months, expiring on January 31, 2026 (\"Initial Term\"), "
        "unless earlier terminated in accordance with Section 6.\n\n"
        "2.2  Automatic Renewal. Upon expiration of the Initial Term, this Agreement shall "
        "AUTOMATICALLY RENEW for successive twelve (12) month renewal terms (each a \"Renewal Term\") "
        "unless either Party provides written notice of non-renewal to the other Party no later than "
        "thirty (30) days prior to the end of the then-current term."
    )
    pdf.risk_note(
        "SHORT AUTO-RENEWAL NOTICE WINDOW  -  30 days is an unusually short notice period for a "
        "$150,000 annual contract. Industry standard is 60–90 days. Client risks being locked into "
        "another 12-month term if they miss this narrow window."
    )

    # ── Section 3 ─────────────────────────────────────────
    pdf.section_heading("SECTION 3  -  PAYMENT TERMS")
    pdf.body(
        "3.1  Fees. Client shall pay Provider a total contract value of ONE HUNDRED FIFTY THOUSAND "
        "DOLLARS (USD $150,000) for the Services during the Initial Term, payable in equal monthly "
        "installments of TWELVE THOUSAND FIVE HUNDRED DOLLARS (USD $12,500) per month.\n\n"
        "3.2  Invoicing. Provider shall issue invoices on the first business day of each calendar "
        "month. Client shall remit payment within sixty (60) days of the invoice date (\"Net-60\").\n\n"
        "3.3  Late Payment. Any amounts not received by Provider within sixty (60) days of the invoice "
        "date shall accrue interest at a rate of 1.5% per month (18% per annum) from the due date "
        "until paid in full. Client shall also reimburse Provider for all reasonable costs of "
        "collection, including attorneys' fees."
    )
    pdf.risk_note(
        "NET-60 PAYMENT TERMS  -  Client retains cash for up to 60 days, but the 1.5%/month late "
        "fee is aggressive. More critically, Net-60 is unusually long from Provider's perspective "
        "and may indicate cash-flow pressure. Recommend negotiating to Net-30."
    )

    # ── Section 4 ─────────────────────────────────────────
    pdf.section_heading("SECTION 4  -  INTELLECTUAL PROPERTY")
    pdf.body(
        "4.1  Pre-Existing IP. Each Party retains all right, title, and interest in and to any "
        "intellectual property owned or developed prior to the Effective Date (\"Pre-Existing IP\"). "
        "Nothing in this Agreement shall be construed to transfer ownership of any Pre-Existing IP.\n\n"
        "4.2  Work Product Ownership. Notwithstanding anything to the contrary, all work product, "
        "deliverables, software, code, documentation, inventions, and other materials created, "
        "conceived, or developed by Provider in connection with the Services (\"Work Product\") "
        "shall be and remain the sole and exclusive property of PROVIDER. Client is hereby granted "
        "a non-exclusive, non-transferable, royalty-free license to use the Work Product solely for "
        "Client's internal business operations during the term of this Agreement.\n\n"
        "4.3  License Termination. The license granted in Section 4.2 shall terminate immediately "
        "upon expiration or termination of this Agreement for any reason."
    )
    pdf.risk_note(
        "CRITICAL IP RISK  -  Client pays $150,000 but does NOT own the code, APIs, or deliverables. "
        "Provider retains all IP. If the contract ends, Client loses access to custom software built "
        "for their systems. Standard practice for bespoke development is for Client to own the Work "
        "Product. This clause creates dangerous vendor lock-in and should be renegotiated."
    )

    # ── Section 5 ─────────────────────────────────────────
    pdf.section_heading("SECTION 5  -  LIMITATION OF LIABILITY")
    pdf.body(
        "5.1  Exclusion of Consequential Damages. IN NO EVENT SHALL EITHER PARTY BE LIABLE TO THE "
        "OTHER FOR ANY INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, CONSEQUENTIAL, OR PUNITIVE DAMAGES, "
        "INCLUDING LOSS OF PROFITS, LOSS OF DATA, BUSINESS INTERRUPTION, OR LOSS OF GOODWILL, "
        "REGARDLESS OF THE THEORY OF LIABILITY AND EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGES.\n\n"
        "5.2  Aggregate Liability Cap. PROVIDER'S TOTAL CUMULATIVE LIABILITY ARISING OUT OF OR "
        "RELATED TO THIS AGREEMENT, WHETHER IN CONTRACT, TORT, STRICT LIABILITY, OR OTHERWISE, "
        "SHALL NOT EXCEED TEN THOUSAND DOLLARS (USD $10,000), REGARDLESS OF THE NATURE OR NUMBER "
        "OF CLAIMS."
    )
    pdf.risk_note(
        "SEVERELY INADEQUATE LIABILITY CAP  -  Provider's liability is capped at $10,000 on a "
        "$150,000 contract (6.7% of contract value). If Provider causes a catastrophic failure  -  "
        "data loss, extended downtime, security breach  -  Client's maximum recovery is $10,000. "
        "Industry standard caps liability at 12 months of fees paid ($150,000) or at minimum "
        "the total contract value. This cap is 15x below standard practice."
    )

    # ── Section 6 ─────────────────────────────────────────
    pdf.section_heading("SECTION 6  -  TERMINATION")
    pdf.body(
        "6.1  Termination for Cause by Client. Client may terminate this Agreement upon written "
        "notice if Provider materially breaches this Agreement and fails to cure such breach within "
        "thirty (30) days after receiving written notice specifying the breach in reasonable detail.\n\n"
        "6.2  Termination for Convenience by Provider. Provider may terminate this Agreement for "
        "any reason or no reason upon fifteen (15) days' written notice to Client.\n\n"
        "6.3  Effect of Termination. Upon termination: (a) Client shall pay all outstanding invoices "
        "for Services rendered through the termination date; (b) the IP license granted in Section 4.2 "
        "shall immediately terminate; and (c) each Party shall return or destroy the other Party's "
        "Confidential Information within ten (10) business days."
    )
    pdf.risk_note(
        "ONE-SIDED TERMINATION RIGHTS  -  Provider can walk away with only 15 days' notice for any "
        "reason (or no reason), leaving Client scrambling mid-project. Client has NO termination for "
        "convenience right and can only exit for cause after a 30-day cure period. Combined with the "
        "IP clause, Provider could terminate, retain all code, and leave Client with no recourse. "
        "Client should negotiate mutual termination-for-convenience rights with at least 60 days' notice."
    )

    # ── Section 7 ─────────────────────────────────────────
    pdf.section_heading("SECTION 7  -  CONFIDENTIALITY")
    pdf.body(
        "7.1  Obligations. Each Party (\"Receiving Party\") agrees to hold in strict confidence all "
        "non-public, proprietary, or confidential information disclosed by the other Party "
        "(\"Disclosing Party\") in connection with this Agreement (\"Confidential Information\"), "
        "and shall not disclose such information to any third party without the Disclosing Party's "
        "prior written consent.\n\n"
        "7.2  Standard of Care. Each Party shall protect the other's Confidential Information using "
        "at least the same degree of care it uses to protect its own confidential information, but "
        "in no event less than reasonable care.\n\n"
        "7.3  Permitted Disclosures. Confidential Information may be disclosed to a Party's employees, "
        "contractors, or advisors on a need-to-know basis, provided such persons are bound by "
        "confidentiality obligations at least as protective as those set forth herein.\n\n"
        "7.4  Duration. The obligations of this Section 7 shall survive termination or expiration "
        "of this Agreement for a period of two (2) years."
    )

    # ── Section 8 ─────────────────────────────────────────
    pdf.section_heading("SECTION 8  -  GOVERNING LAW AND DISPUTE RESOLUTION")
    pdf.body(
        "8.1  Governing Law. This Agreement shall be governed by and construed in accordance with "
        "the laws of the State of Delaware, without regard to its conflict-of-laws principles.\n\n"
        "8.2  Dispute Resolution. Any dispute, controversy, or claim arising out of or relating to "
        "this Agreement, or the breach thereof, shall first be submitted to non-binding mediation "
        "administered by a mutually agreed mediator. If mediation fails to resolve the dispute within "
        "sixty (60) days, either Party may pursue its rights in a court of competent jurisdiction "
        "located in New Castle County, Delaware. Each Party hereby consents to personal jurisdiction "
        "in such courts.\n\n"
        "8.3  Prevailing Party. In any litigation arising under this Agreement, the prevailing Party "
        "shall be entitled to recover its reasonable attorneys' fees and court costs."
    )

    # ── General provisions ────────────────────────────────
    pdf.section_heading("SECTION 9  -  GENERAL PROVISIONS")
    pdf.body(
        "9.1  Entire Agreement. This Agreement, together with all Exhibits attached hereto, "
        "constitutes the entire agreement between the Parties with respect to its subject matter "
        "and supersedes all prior negotiations, representations, or agreements.\n\n"
        "9.2  Amendments. No modification or amendment of this Agreement shall be binding unless "
        "made in writing and duly executed by authorised representatives of both Parties.\n\n"
        "9.3  Severability. If any provision of this Agreement is held invalid or unenforceable, "
        "the remaining provisions shall remain in full force and effect.\n\n"
        "9.4  Waiver. No failure or delay by either Party in exercising any right shall constitute "
        "a waiver of that right.\n\n"
        "9.5  Notices. All notices shall be in writing and delivered by email (with read receipt), "
        "overnight courier, or certified mail to the addresses set forth in the preamble."
    )

    # ── Signatures ────────────────────────────────────────
    pdf.section_heading("SIGNATURES")
    pdf.body(
        "IN WITNESS WHEREOF, the Parties have executed this Agreement as of the Effective Date "
        "first written above."
    )
    pdf.signature_row(
        "Authorised Signatory  -  Acme Corp",
        "Authorised Signatory  -  TechVendor Solutions"
    )
    pdf.signature_row("Name / Title", "Name / Title")
    pdf.signature_row("Date", "Date")


# ── Entry point ────────────────────────────────────────────────────────────────

def create_sample_contract(output_path: str = OUTPUT_PATH) -> str:
    """Build the sample contract PDF and return the output path."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    pdf = ContractPDF()
    pdf.setup()
    build_contract(pdf)
    pdf.output(output_path)
    return output_path


if __name__ == "__main__":
    print("Generating sample contract PDF...")
    path = create_sample_contract()
    print(f"Saved to: {path}\n")

    # Verify with pdf_parser
    from pdf_parser import extract_text_from_pdf
    result = extract_text_from_pdf(path)
    print(f"Total pages: {result['total_pages']}")
    print("\n--- Preview (first 500 characters) ---")
    print(result["full_text"][:500])
