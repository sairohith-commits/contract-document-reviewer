"""
app.py — Flask web interface for the Contract Document Reviewer.
"""

import json
import os
import tempfile
import uuid

from flask import Flask, jsonify, render_template, request, send_file

import anthropic
import re
from dotenv import load_dotenv

load_dotenv(override=True)

from analyzer import analyze_contract
from pdf_parser import extract_sections, extract_text_from_pdf
from report_generator import generate_report
from risk_scorer import calculate_risk_score

# Stores the most recent analysis results so /download-report can retrieve them
_last_analysis   = None
_last_risk_score = None

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024  # 32 MB upload limit


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    # ── Validate upload ────────────────────────────────────
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded. Please attach a PDF."}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "No file selected."}), 400

    if not file.filename.lower().endswith(".pdf"):
        return jsonify({"error": "Only PDF files are supported."}), 400

    # ── Save to uploads/ with a unique name ───────────────
    safe_name = f"{uuid.uuid4().hex}.pdf"
    save_path = os.path.join(UPLOAD_FOLDER, safe_name)
    file.save(save_path)

    try:
        # ── Extract text ───────────────────────────────────
        try:
            extracted = extract_text_from_pdf(save_path)
        except FileNotFoundError as exc:
            return jsonify({"error": str(exc)}), 400
        except ValueError as exc:
            return jsonify({"error": f"Could not read PDF: {exc}"}), 400

        if not extracted["full_text"].strip():
            return jsonify({
                "error": "The PDF appears to contain no extractable text. "
                         "It may be a scanned image — please use a text-based PDF."
            }), 400

        # ── Analyse with Claude ────────────────────────────
        try:
            analysis = analyze_contract(extracted["full_text"])
        except ValueError as exc:
            return jsonify({"error": f"Analysis failed: {exc}"}), 500
        except Exception as exc:
            return jsonify({"error": f"Unexpected error during analysis: {exc}"}), 500

        # ── Score the risk flags ───────────────────────────
        score = calculate_risk_score(analysis.risk_flags)

        # ── Persist for /download-report ───────────────────
        global _last_analysis, _last_risk_score
        _last_analysis   = analysis
        _last_risk_score = score

        # ── Split into sections for deep-dive panel ────────
        sections = extract_sections(extracted["full_text"])

        return jsonify({
            "analysis":   analysis.to_dict(),
            "risk_score": score,
            "pages":      extracted["total_pages"],
            "sections":   sections,
        })

    finally:
        # ── Always clean up the uploaded file ─────────────
        if os.path.exists(save_path):
            os.remove(save_path)


@app.route("/analyze-section", methods=["POST"])
def analyze_section():
    body = request.get_json(force=True, silent=True) or {}
    section_text    = (body.get("section_text") or "").strip()
    section_title   = (body.get("section_title") or "This Section").strip()
    contract_context = (body.get("contract_context") or "").strip()

    if not section_text:
        return jsonify({"error": "section_text is required"}), 400

    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key or api_key == "your_key_here":
        return jsonify({"error": "ANTHROPIC_API_KEY not configured"}), 500

    system = (
        "You are an expert contract reviewer working for the CLIENT's legal team. "
        "You are reviewing one specific section of a contract. "
        "Return ONLY valid JSON — no markdown fences, no explanation outside the JSON."
    )

    user_msg = f"""The overall contract is: {contract_context}

Analyze the following contract section in detail and return a JSON object with EXACTLY these keys:

{{
  "section_title": "string",
  "plain_language_summary": "string — explain what this section means in simple English for a non-lawyer (3-5 sentences)",
  "risk_flags": [
    {{
      "clause": "string — the specific problematic text or summary",
      "risk_level": "critical | high | medium | low",
      "category": "liability | ip_ownership | termination | payment | auto_renewal | indemnification | other",
      "explanation": "string — why this is risky for the client (2-3 sentences)",
      "recommendation": "string — what the client should negotiate"
    }}
  ],
  "favorable_terms": ["string — list any terms in this section that benefit the client"],
  "missing_protections": ["string — what should be in this section but is absent"],
  "negotiation_priority": "must_negotiate | should_negotiate | nice_to_have | acceptable",
  "suggested_revision": "string — rewrite the most problematic clause in client-friendly language"
}}

SECTION TITLE: {section_title}

SECTION TEXT:
{section_text}"""

    try:
        client = anthropic.Anthropic(api_key=api_key)
        message = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=2048,
            temperature=0,
            system=system,
            messages=[{"role": "user", "content": user_msg}],
        )
        raw = message.content[0].text.strip()
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)
        data = json.loads(raw)
        return jsonify(data)
    except json.JSONDecodeError as exc:
        return jsonify({"error": f"Claude returned invalid JSON: {exc}"}), 500
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/download-report", methods=["GET"])
def download_report():
    if _last_analysis is None or _last_risk_score is None:
        return (
            "No analysis has been run yet. Upload and analyze a contract first.",
            404,
        )

    tmp = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
    tmp.close()

    try:
        generate_report(_last_analysis, _last_risk_score, tmp.name)
        return send_file(
            tmp.name,
            as_attachment=True,
            download_name="contract_analysis_report.pdf",
            mimetype="application/pdf",
        )
    except Exception as exc:
        return jsonify({"error": f"Failed to generate PDF: {exc}"}), 500


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(port=5000, debug=True)
