"""
risk_scorer.py

Converts a list of RiskFlag objects into a numeric risk score with a
detailed breakdown, overall rating, and formatted report.
"""

from schema import RiskFlag

RISK_WEIGHTS: dict[str, int] = {
    "critical": 10,
    "high":      7,
    "medium":    4,
    "low":       1,
}

CATEGORY_MULTIPLIERS: dict[str, float] = {
    "ip_ownership":    1.5,
    "liability":       1.5,
    "termination":     1.3,
    "payment":         1.0,
    "auto_renewal":    1.0,
    "indemnification": 1.2,
    "other":           0.8,
}


def calculate_risk_score(risk_flags: list[RiskFlag]) -> dict:
    """
    Compute a weighted numeric risk score from a list of RiskFlag objects.

    Args:
        risk_flags: Flags returned by the contract analyser.

    Returns:
        A dict with total_score, max_single_risk, flag counts by level,
        overall_rating, recommendation, and a per-flag breakdown sorted
        by weighted_score descending.
    """
    total_score     = 0.0
    max_single_risk = 0.0
    num_critical = num_high = num_medium = num_low = 0
    breakdown: list[dict] = []

    for flag in risk_flags:
        level    = flag.risk_level.lower()
        category = flag.category.lower()

        base_weight  = RISK_WEIGHTS.get(level, 1)
        multiplier   = CATEGORY_MULTIPLIERS.get(category, CATEGORY_MULTIPLIERS["other"])
        weighted     = base_weight * multiplier

        total_score     += weighted
        max_single_risk  = max(max_single_risk, weighted)

        if level == "critical":
            num_critical += 1
        elif level == "high":
            num_high += 1
        elif level == "medium":
            num_medium += 1
        else:
            num_low += 1

        breakdown.append({
            "category":      flag.category,
            "risk_level":    flag.risk_level,
            "raw_score":     base_weight,
            "multiplier":    multiplier,
            "weighted_score": round(weighted, 1),
        })

    breakdown.sort(key=lambda x: x["weighted_score"], reverse=True)

    # Overall rating rules (evaluated in priority order)
    if num_critical > 0 or total_score >= 40:
        overall_rating = "critical"
    elif num_high >= 3 or total_score >= 25:
        overall_rating = "high"
    elif num_medium >= 3 or total_score >= 15:
        overall_rating = "medium"
    else:
        overall_rating = "low"

    recommendation_map = {
        "critical": "do_not_sign",
        "high":     "needs_revision",
        "medium":   "proceed_with_caution",
        "low":      "proceed",
    }

    return {
        "total_score":     round(total_score, 1),
        "max_single_risk": round(max_single_risk, 1),
        "num_flags":       len(risk_flags),
        "num_critical":    num_critical,
        "num_high":        num_high,
        "num_medium":      num_medium,
        "num_low":         num_low,
        "overall_rating":  overall_rating,
        "recommendation":  recommendation_map[overall_rating],
        "breakdown":       breakdown,
    }


def print_risk_report(score: dict) -> None:
    """
    Print a clean, formatted risk report to stdout.

    Args:
        score: The dict returned by calculate_risk_score.
    """
    rating         = score["overall_rating"].upper()
    recommendation = score["recommendation"].replace("_", " ").upper()
    width          = 60

    # Header
    print("=" * width)
    print(f"  CONTRACT RISK REPORT")
    print("=" * width)
    print(f"  Overall Rating   : {rating}")
    print(f"  Recommendation   : {recommendation}")
    print("-" * width)

    # Score summary
    print(f"  Total Risk Score : {score['total_score']}")
    print(f"  Max Single Risk  : {score['max_single_risk']}")
    print(f"  Total Flags      : {score['num_flags']}")
    print()
    print(f"  Critical  : {score['num_critical']}")
    print(f"  High      : {score['num_high']}")
    print(f"  Medium    : {score['num_medium']}")
    print(f"  Low       : {score['num_low']}")
    print("=" * width)

    # Breakdown table
    print(f"  {'CATEGORY':<22} {'LEVEL':<10} {'SCORE':>6}")
    print(f"  {'-'*22} {'-'*10} {'-'*6}")

    for item in score["breakdown"]:
        cat   = item["category"].replace("_", " ").title()
        level = item["risk_level"].capitalize()
        wscore = item["weighted_score"]
        print(f"  {cat:<22} {level:<10} {wscore:>6.1f}")

    print("=" * width)


if __name__ == "__main__":
    import os
    from analyzer import analyze_contract
    from pdf_parser import extract_text_from_pdf

    pdf_path = os.path.join("uploads", "sample_contract.pdf")
    print(f"Extracting text from {pdf_path}...")
    extracted = extract_text_from_pdf(pdf_path)

    print(f"Extracted {extracted['total_pages']} pages. Sending to Claude...\n")
    analysis = analyze_contract(extracted["full_text"])

    score = calculate_risk_score(analysis.risk_flags)
    print_risk_report(score)
