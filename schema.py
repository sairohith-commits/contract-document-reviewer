import json
from dataclasses import dataclass, field
from enum import Enum


class RiskLevel(str, Enum):
    critical = "critical"
    high     = "high"
    medium   = "medium"
    low      = "low"


@dataclass
class RiskFlag:
    clause:         str   # exact text or summary of the risky clause
    risk_level:     str   # one of RiskLevel values
    category:       str   # e.g. "liability", "ip_ownership", "termination" …
    explanation:    str   # why this is risky, in plain English
    recommendation: str   # what the client should negotiate

    def to_dict(self) -> dict:
        return {
            "clause":         self.clause,
            "risk_level":     self.risk_level,
            "category":       self.category,
            "explanation":    self.explanation,
            "recommendation": self.recommendation,
        }


@dataclass
class KeyTerm:
    term_name: str   # e.g. "Payment Terms", "Contract Duration"
    value:     str   # e.g. "Net-60", "12 months"
    section:   str   # which section it was found in

    def to_dict(self) -> dict:
        return {
            "term_name": self.term_name,
            "value":     self.value,
            "section":   self.section,
        }


@dataclass
class ContractAnalysis:
    document_type:         str               # e.g. "Software Services Agreement"
    parties:               list[str]         # names of all parties
    effective_date:        str               # date string as found in the document
    summary:               str               # 2-3 sentence overview
    key_terms:             list[KeyTerm]     # extracted key commercial terms
    risk_flags:            list[RiskFlag]    # identified risky clauses
    overall_risk_score:    str               # low | medium | high | critical
    risk_score_explanation: str             # why this score was given
    total_value:           str               # contract dollar amount, or "Not specified"
    recommendation:        str               # proceed | proceed with caution | needs revision | do not sign

    def to_dict(self) -> dict:
        return {
            "document_type":          self.document_type,
            "parties":                self.parties,
            "effective_date":         self.effective_date,
            "summary":                self.summary,
            "key_terms":              [kt.to_dict() for kt in self.key_terms],
            "risk_flags":             [rf.to_dict() for rf in self.risk_flags],
            "overall_risk_score":     self.overall_risk_score,
            "risk_score_explanation": self.risk_score_explanation,
            "total_value":            self.total_value,
            "recommendation":         self.recommendation,
        }


if __name__ == "__main__":
    sample = ContractAnalysis(
        document_type="Software Services Agreement",
        parties=["Acme Corp", "TechVendor Solutions"],
        effective_date="January 15, 2025",
        summary=(
            "This agreement engages TechVendor Solutions to provide cloud migration and API "
            "development services to Acme Corp over a 12-month term for $150,000. "
            "The contract contains several clauses that are heavily weighted in the provider's "
            "favour, including IP ownership, a low liability cap, and one-sided termination rights."
        ),
        key_terms=[
            KeyTerm(
                term_name="Payment Terms",
                value="Net-60 monthly installments of $12,500",
                section="Section 3",
            ),
        ],
        risk_flags=[
            RiskFlag(
                clause=(
                    "All work product created during the project shall be the sole and exclusive "
                    "property of PROVIDER."
                ),
                risk_level=RiskLevel.critical.value,
                category="ip_ownership",
                explanation=(
                    "The client pays $150,000 for custom software but does not own it. "
                    "The provider retains all intellectual property rights, creating dangerous "
                    "vendor lock-in and leaving the client with only a revocable license."
                ),
                recommendation=(
                    "Negotiate for a full assignment of all work product IP to the client, "
                    "or at minimum a perpetual, irrevocable license that survives termination."
                ),
            ),
        ],
        overall_risk_score=RiskLevel.critical.value,
        risk_score_explanation=(
            "Four clauses present critical or high risk to the client: provider-owned IP on "
            "bespoke software, a $10,000 liability cap on a $150,000 contract, one-sided "
            "termination rights, and a 30-day auto-renewal window."
        ),
        total_value="$150,000",
        recommendation="needs revision",
    )

    print(json.dumps(sample.to_dict(), indent=2))
