"""
analyzer.py

Sends contract text to Claude and returns a structured ContractAnalysis.
"""

import json
import os
import re

import anthropic
from dotenv import load_dotenv

from schema import ContractAnalysis, KeyTerm, RiskFlag

# Load ANTHROPIC_API_KEY from .env (override so .env always wins over shell env)
load_dotenv(override=True)

SYSTEM_PROMPT = """You are an expert contract reviewer working for the CLIENT's legal team. \
Your job is to protect the client's interests. Analyze the provided contract and return a JSON \
response matching the exact structure specified. Be thorough in identifying risks - look for \
unfavorable terms, missing protections, one-sided clauses, unusual conditions, and anything that \
could harm the client. Rate risks honestly. Do not sugarcoat findings. \
Keep risk flag explanations concise - 2-3 sentences max per field. Focus on the most important \
risks (aim for 5-8 flags, not 12+). This ensures the response stays within token limits."""

_JSON_SCHEMA = """\
{
  "document_type": "string - type of contract (e.g. Software Services Agreement)",
  "parties": ["string - party 1 name", "string - party 2 name"],
  "effective_date": "string - effective date as written in the contract",
  "summary": "string - 2-3 sentence overview of what this contract covers",
  "key_terms": [
    {
      "term_name": "string - name of the term (e.g. Payment Terms, Contract Duration)",
      "value": "string - the value or detail (e.g. Net-60, 12 months)",
      "section": "string - section where this was found (e.g. Section 3)"
    }
  ],
  "risk_flags": [
    {
      "clause": "string - exact text or clear summary of the risky clause",
      "risk_level": "string - one of: critical, high, medium, low",
      "category": "string - one of: liability, ip_ownership, termination, payment, auto_renewal, indemnification, other",
      "explanation": "string - plain-English explanation of why this clause is risky for the client",
      "recommendation": "string - concrete action the client should take to negotiate or fix this"
    }
  ],
  "overall_risk_score": "string - one of: low, medium, high, critical",
  "risk_score_explanation": "string - 1-2 sentences explaining why this overall score was given",
  "total_value": "string - contract dollar amount if stated, otherwise Not specified",
  "recommendation": "string - one of: proceed, proceed_with_caution, needs_revision, do_not_sign"
}"""


def analyze_contract(contract_text: str) -> ContractAnalysis:
    """
    Send contract text to Claude and return a structured ContractAnalysis.

    Args:
        contract_text: The full extracted text of the contract.

    Returns:
        A populated ContractAnalysis dataclass.

    Raises:
        ValueError: If the API key is missing or Claude's response cannot be parsed.
    """
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key or api_key == "your_key_here":
        raise ValueError(
            "ANTHROPIC_API_KEY is not set. Add your real key to the .env file."
        )

    client = anthropic.Anthropic(api_key=api_key)

    user_message = f"""Please analyze the following contract and return ONLY valid JSON.

IMPORTANT: Your response must be complete, valid JSON. If you are running long, reduce the number \
of risk flags to the most critical ones rather than producing incomplete JSON.

IMPORTANT RULES:
- Return ONLY the raw JSON object. No markdown, no backticks, no explanation outside the JSON.
- Every field in the schema below is required.
- risk_flags should include ALL identified risks - be comprehensive.
- key_terms should capture all important commercial terms (payment, duration, renewal, liability cap, etc.).

REQUIRED JSON STRUCTURE:
{_JSON_SCHEMA}

CONTRACT TEXT:
{contract_text}"""

    message = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=8192,
        temperature=0,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    raw = message.content[0].text.strip()

    # Strip markdown fences if Claude wraps the response despite instructions
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        print("=== RAW RESPONSE (parse failed) ===")
        print(raw)
        print("===================================")
        raise ValueError(f"Claude returned invalid JSON: {exc}") from exc

    key_terms = [
        KeyTerm(
            term_name=kt["term_name"],
            value=kt["value"],
            section=kt["section"],
        )
        for kt in data.get("key_terms", [])
    ]

    risk_flags = [
        RiskFlag(
            clause=rf["clause"],
            risk_level=rf["risk_level"],
            category=rf["category"],
            explanation=rf["explanation"],
            recommendation=rf["recommendation"],
        )
        for rf in data.get("risk_flags", [])
    ]

    return ContractAnalysis(
        document_type=data["document_type"],
        parties=data["parties"],
        effective_date=data["effective_date"],
        summary=data["summary"],
        key_terms=key_terms,
        risk_flags=risk_flags,
        overall_risk_score=data["overall_risk_score"],
        risk_score_explanation=data["risk_score_explanation"],
        total_value=data["total_value"],
        recommendation=data["recommendation"],
    )


if __name__ == "__main__":
    from pdf_parser import extract_text_from_pdf

    pdf_path = os.path.join("uploads", "sample_contract.pdf")
    print(f"Extracting text from {pdf_path}...")
    extracted = extract_text_from_pdf(pdf_path)
    print(f"Extracted {extracted['total_pages']} pages. Sending to Claude...\n")

    analysis = analyze_contract(extracted["full_text"])

    print(json.dumps(analysis.to_dict(), indent=2))

    print("\n" + "=" * 60)
    print(
        f"Overall Risk: {analysis.overall_risk_score.upper()} | "
        f"Recommendation: {analysis.recommendation} | "
        f"Risks Found: {len(analysis.risk_flags)}"
    )
    print("=" * 60)
