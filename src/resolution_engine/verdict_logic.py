"""
Verdict Logic Engine for Dispute Resolution.

Applies VISA rules to case facts to determine verdicts and confidence levels.
"""

from typing import List, Tuple, Literal
from dataclasses import dataclass
from src.models import CaseFields, VisaRule


@dataclass
class VerdictResult:
    """Result of verdict determination."""
    verdict: Literal["favor_del_emisor", "favor_del_adquirente", "escalate_manual_review"]
    confidence_score: int  # 0-100
    confidence_level: Literal["high", "medium", "low"]
    rationale: List[str]  # Step-by-step reasoning
    applicable_rule_indices: List[int]  # Indices of rules used


def determine_verdict(
    case: CaseFields,
    rules: List[VisaRule]
) -> VerdictResult:
    """
    Determine verdict based on case facts and applicable VISA rules.

    Args:
        case: Parsed case fields
        rules: List of applicable VISA rules from search

    Returns:
        VerdictResult with verdict, confidence, and reasoning

    Logic:
    - Analyzes case facts against rule conditions
    - Determines liability based on rule application
    - Calculates confidence based on evidence completeness
    - Falls back to manual review if confidence < 95%
    """
    if not rules:
        # No applicable rules found - escalate
        return VerdictResult(
            verdict="escalate_manual_review",
            confidence_score=0,
            confidence_level="low",
            rationale=["No applicable VISA rules found for this case"],
            applicable_rule_indices=[]
        )

    # Analyze case and determine verdict
    verdict, rationale, rule_indices = _apply_rules_to_case(case, rules)

    # Calculate confidence
    confidence_score = _calculate_confidence(case, rules, verdict)

    # Determine confidence level
    if confidence_score >= 95:
        confidence_level = "high"
    elif confidence_score >= 70:
        confidence_level = "medium"
    else:
        confidence_level = "low"

    # Override verdict to manual review if confidence too low
    if confidence_score < 95:
        verdict = "escalate_manual_review"
        rationale.append(
            f"Confidence is {confidence_level} ({confidence_score}%). "
            "Manual review recommended for cases below 95% confidence."
        )

    return VerdictResult(
        verdict=verdict,
        confidence_score=confidence_score,
        confidence_level=confidence_level,
        rationale=rationale,
        applicable_rule_indices=rule_indices
    )


def _apply_rules_to_case(
    case: CaseFields,
    rules: List[VisaRule]
) -> Tuple[str, List[str], List[int]]:
    """
    Apply rules to case facts to determine verdict.

    Returns:
        Tuple of (verdict, rationale_steps, rule_indices)
    """
    rationale = []
    rule_indices = []

    # Reason code-based logic
    reason_code = case.reason_code

    # Track findings
    has_3ds = '3ds_authentication' in case.evidence_provided or '3ds' in case.evidence_provided
    has_tracking = 'tracking' in case.evidence_provided
    has_signature = 'signature' in case.evidence_provided
    has_receipt = 'receipt' in case.evidence_provided or 'invoice' in case.evidence_provided

    # Check narrative for additional context
    narrative_lower = case.narrative.lower() if case.narrative else ""
    mentions_fraud = any(word in narrative_lower for word in ['fraud', 'fraudulent', 'unauthorized'])
    mentions_cnp = any(word in narrative_lower for word in ['card-not-present', 'cnp', 'online', 'internet'])
    mentions_no_receipt = any(word in narrative_lower for word in ['did not receive', 'never received', 'not delivered'])

    rationale.append(f"Analyzing case with reason code {reason_code}")

    # Rule application logic based on reason codes
    if reason_code and reason_code.startswith("10"):
        # Fraud-related disputes (10.x series)
        rationale.append("Reason code 10.x indicates fraud-related dispute")

        if reason_code == "10.4":
            # Card-absent fraud
            rationale.append("Reason code 10.4: Card-Absent Fraud")
            rule_indices.append(0)  # First rule is typically the most relevant

            if not has_3ds:
                rationale.append("No 3D Secure authentication present - liability shifts to merchant")
                verdict = "favor_del_emisor"
            elif mentions_cnp and not has_tracking:
                rationale.append("Card-not-present transaction without tracking - favors issuer")
                verdict = "favor_del_emisor"
            else:
                rationale.append("3D Secure present - liability may shift to issuer")
                verdict = "favor_del_adquirente"

        elif reason_code == "10.1":
            # EMV Liability Shift
            rationale.append("Reason code 10.1: EMV Liability Shift")
            rationale.append("Chip-enabled card used at non-chip terminal")
            verdict = "favor_del_emisor"

        else:
            # Other fraud codes
            rationale.append(f"Fraud case ({reason_code}) - analyzing evidence")
            if mentions_fraud and not (has_3ds or has_signature):
                verdict = "favor_del_emisor"
            else:
                verdict = "escalate_manual_review"

    elif reason_code and reason_code.startswith("11"):
        # Authorization-related disputes (11.x series)
        rationale.append("Reason code 11.x indicates authorization issue")

        if has_receipt and has_signature:
            rationale.append("Valid authorization and proof of transaction present")
            verdict = "favor_del_adquirente"
        else:
            rationale.append("Authorization issue without proper evidence")
            verdict = "favor_del_emisor"

    elif reason_code and reason_code.startswith("12"):
        # Processing error disputes (12.x series)
        rationale.append("Reason code 12.x indicates processing error")
        rationale.append("Processing errors typically favor cardholder")
        verdict = "favor_del_emisor"

    elif reason_code and reason_code.startswith("13"):
        # Consumer disputes (13.x series)
        rationale.append("Reason code 13.x indicates consumer dispute")

        if reason_code == "13.1":
            # Merchandise/Service Not Received
            rationale.append("Reason code 13.1: Merchandise/Service Not Received")

            if has_tracking and has_signature:
                rationale.append("Tracking and signature confirm delivery")
                verdict = "favor_del_adquirente"
            elif has_tracking:
                rationale.append("Tracking shows delivery, but no signature")
                verdict = "escalate_manual_review"
            else:
                rationale.append("No proof of delivery provided")
                verdict = "favor_del_emisor"
        else:
            # Other consumer disputes
            if has_receipt and has_signature:
                verdict = "favor_del_adquirente"
            else:
                verdict = "escalate_manual_review"

    else:
        # Unknown or unsupported reason code
        rationale.append(f"Reason code {reason_code} requires manual analysis")
        verdict = "escalate_manual_review"

    return verdict, rationale, rule_indices


def _calculate_confidence(
    case: CaseFields,
    rules: List[VisaRule],
    verdict: str
) -> int:
    """
    Calculate confidence score (0-100) based on evidence completeness.

    High confidence (95%+): All required evidence present, clear rule match
    Medium confidence (70-94%): Some evidence missing, multiple rules apply
    Low confidence (<70%): Insufficient evidence, unclear rule application
    """
    confidence = 100  # Start at 100, deduct for issues

    # Check required fields
    if not case.reason_code:
        confidence -= 30

    if not case.transaction_amount:
        confidence -= 20

    if not case.transaction_date:
        confidence -= 5

    # Check evidence based on reason code
    reason_code = case.reason_code or ""

    if reason_code.startswith("10"):
        # Fraud cases need authentication evidence
        if '3ds_authentication' not in case.evidence_provided and '3ds' not in case.evidence_provided:
            confidence -= 10

    if reason_code == "13.1":
        # Delivery disputes need tracking
        if 'tracking' not in case.evidence_provided:
            confidence -= 15

    if reason_code.startswith("11"):
        # Authorization needs receipt/signature
        if 'receipt' not in case.evidence_provided and 'signature' not in case.evidence_provided:
            confidence -= 15

    # Check narrative quality
    if not case.narrative or len(case.narrative) < 20:
        confidence -= 10

    # Bonus for merchant history available
    if case.merchant_id:
        confidence += 5

    # Ensure confidence is in valid range
    confidence = max(0, min(100, confidence))

    return confidence


if __name__ == "__main__":
    """Test verdict logic with sample cases."""
    print("Testing Verdict Logic Engine")
    print("=" * 60)

    # Test case 1: Clear issuer favor (CNP fraud, no 3DS)
    case1 = CaseFields(
        transaction_amount=500.0,
        transaction_date="2024-06-15",
        dispute_date="2024-07-01",
        merchant_id="MERCH-12345",
        reason_code="10.4",
        evidence_provided=[],
        narrative="Cardholder claims fraudulent card-not-present transaction. No 3D Secure authentication."
    )

    # Mock rule
    rule1 = VisaRule(
        rule_code="10.4",
        section="4.2.3",
        page=47,
        rule_text="Merchant is liable for card-not-present transactions without authentication.",
        effective_date="2023-04-15",
        pdf_version="v2023.4",
        confidence_score=95
    )

    print("\nTest 1: CNP Fraud without 3DS (should favor issuer)")
    result1 = determine_verdict(case1, [rule1])
    print(f"  Verdict: {result1.verdict}")
    print(f"  Confidence: {result1.confidence_level} ({result1.confidence_score}%)")
    print(f"  Rationale:")
    for step in result1.rationale:
        print(f"    - {step}")

    # Test case 2: Delivery dispute with tracking (should favor acquirer)
    case2 = CaseFields(
        transaction_amount=250.0,
        transaction_date="2024-05-01",
        reason_code="13.1",
        evidence_provided=['tracking', 'signature'],
        narrative="Customer claims non-receipt. Tracking shows delivered and signed."
    )

    rule2 = VisaRule(
        rule_code="13.1",
        section="5.2.1",
        page=68,
        rule_text="Merchant must provide tracking for delivery disputes.",
        effective_date="2023-04-15",
        pdf_version="v2023.4",
        confidence_score=92
    )

    print("\nTest 2: Delivery dispute with tracking (should favor acquirer)")
    result2 = determine_verdict(case2, [rule2])
    print(f"  Verdict: {result2.verdict}")
    print(f"  Confidence: {result2.confidence_level} ({result2.confidence_score}%)")
    print(f"  Rationale:")
    for step in result2.rationale:
        print(f"    - {step}")

    # Test case 3: No rules found
    case3 = CaseFields(
        transaction_amount=100.0,
        reason_code="99.9",
        narrative="Unknown issue"
    )

    print("\nTest 3: No applicable rules (should escalate)")
    result3 = determine_verdict(case3, [])
    print(f"  Verdict: {result3.verdict}")
    print(f"  Confidence: {result3.confidence_level} ({result3.confidence_score}%)")

    print("\n" + "=" * 60)
    print("✓ Verdict logic tests complete")
