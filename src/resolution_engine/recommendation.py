"""
Recommendation Generator for Dispute Resolution.

Generates actionable next steps based on verdict and case context.
"""

from typing import List, Optional
from src.models import CaseFields


def generate_next_steps(
    verdict: str,
    confidence_level: str,
    case: CaseFields,
    merchant_context: Optional[str] = None
) -> List[str]:
    """
    Generate recommended next steps based on verdict and confidence.

    Args:
        verdict: Final verdict (favor_del_emisor, favor_del_adquirente, escalate_manual_review)
        confidence_level: Confidence level (high, medium, low)
        case: Case fields for context
        merchant_context: Optional merchant history summary

    Returns:
        List of 3-5 actionable recommendations
    """
    recommendations = []

    # Base recommendations by verdict
    if verdict == "favor_del_emisor":
        recommendations.extend([
            "Close case in favor of cardholder/issuer",
            "Document ruling in dispute management system",
            "Notify merchant of decision and applicable VISA rules",
        ])

        # Add context-specific steps
        if case.reason_code and case.reason_code.startswith("10"):
            recommendations.append("Flag transaction as fraudulent in fraud prevention system")

        if case.transaction_amount and case.transaction_amount > 1000:
            recommendations.append("High-value transaction - review for patterns of similar fraud")

    elif verdict == "favor_del_adquirente":
        recommendations.extend([
            "Reject chargeback in favor of merchant/acquirer",
            "Request cardholder to contact merchant directly for resolution",
            "Close case with acquirer favor and document decision",
        ])

        # Add context-specific steps
        if case.reason_code == "13.1":
            recommendations.append("Confirm delivery tracking information is valid and matches transaction")

        if confidence_level == "medium":
            recommendations.append("Monitor for potential follow-up dispute from cardholder")

    elif verdict == "escalate_manual_review":
        recommendations.extend([
            "Escalate to senior analyst for manual review",
            "Request additional evidence from merchant",
        ])

        # Context-specific escalation steps
        if confidence_level == "low":
            recommendations.append("Insufficient evidence - request comprehensive documentation from both parties")

        missing_evidence = _identify_missing_evidence(case)
        if missing_evidence:
            recommendations.append(f"Specifically request: {', '.join(missing_evidence)}")

        if case.transaction_amount and case.transaction_amount > 500:
            recommendations.append("High-value dispute - priority review recommended")

    # Add merchant-specific recommendations
    if merchant_context:
        if "high" in merchant_context.lower() and "fraud" in merchant_context.lower():
            recommendations.append("⚠️ Merchant has high fraud dispute rate - recommend increased scrutiny")

        if "win rate" in merchant_context.lower():
            # Parse win rate if mentioned
            if any(word in merchant_context.lower() for word in ["60%", "70%", "80%", "90%"]):
                recommendations.append("Note: Merchant has elevated dispute loss rate - consider pattern analysis")

    # Generic closing recommendation
    if verdict != "escalate_manual_review":
        recommendations.append("Archive case with final verdict and supporting documentation")

    # Limit to reasonable number (3-6 recommendations)
    return recommendations[:6]


def _identify_missing_evidence(case: CaseFields) -> List[str]:
    """
    Identify what evidence is missing based on reason code.

    Returns:
        List of missing evidence types
    """
    missing = []

    if not case.reason_code:
        return missing

    reason_code = case.reason_code

    # Fraud cases (10.x)
    if reason_code.startswith("10"):
        if '3ds_authentication' not in case.evidence_provided:
            missing.append("3D Secure authentication logs")
        if 'receipt' not in case.evidence_provided:
            missing.append("transaction receipt")

    # Authorization cases (11.x)
    if reason_code.startswith("11"):
        if 'signature' not in case.evidence_provided:
            missing.append("cardholder signature")
        if 'receipt' not in case.evidence_provided:
            missing.append("authorization receipt")

    # Delivery disputes (13.1)
    if reason_code == "13.1":
        if 'tracking' not in case.evidence_provided:
            missing.append("shipment tracking number")
        if 'signature' not in case.evidence_provided:
            missing.append("delivery signature")
        if 'delivery_confirmation' not in case.evidence_provided:
            missing.append("delivery confirmation")

    return missing


def generate_limitations(case: CaseFields, merchant_context: Optional[str]) -> List[str]:
    """
    Generate list of limitations or missing information.

    Args:
        case: Case fields
        merchant_context: Merchant history context

    Returns:
        List of limitations
    """
    limitations = []

    # Missing critical fields
    if not case.transaction_date:
        limitations.append("Transaction date not provided - cannot verify dispute timeline")

    if not case.dispute_date:
        limitations.append("Dispute date not provided - cannot assess timeliness")

    if not case.merchant_id:
        limitations.append("Merchant ID not provided - no merchant history context available")

    # Missing evidence
    missing_evidence = _identify_missing_evidence(case)
    if missing_evidence:
        limitations.append(f"Missing evidence: {', '.join(missing_evidence)}")

    # Narrative quality
    if not case.narrative or len(case.narrative) < 50:
        limitations.append("Limited case narrative - full context may not be captured")

    # Merchant context
    if not merchant_context and case.merchant_id:
        limitations.append("Merchant history unavailable - unable to assess dispute patterns")

    return limitations


if __name__ == "__main__":
    """Test recommendation generator."""
    print("Testing Recommendation Generator")
    print("=" * 60)

    # Test case 1: Issuer favor
    case1 = CaseFields(
        transaction_amount=500.0,
        transaction_date="2024-06-15",
        dispute_date="2024-07-01",
        merchant_id="MERCH-12345",
        reason_code="10.4",
        evidence_provided=[],
        narrative="Fraud case"
    )

    print("\nTest 1: Issuer Favor (High Confidence)")
    recommendations1 = generate_next_steps(
        verdict="favor_del_emisor",
        confidence_level="high",
        case=case1,
        merchant_context="Merchant has high fraud rate (70%)"
    )
    print("  Recommendations:")
    for i, rec in enumerate(recommendations1, 1):
        print(f"    {i}. {rec}")

    # Test case 2: Manual review
    case2 = CaseFields(
        transaction_amount=1500.0,
        reason_code="13.1",
        evidence_provided=['tracking'],
        narrative="Unclear delivery status"
    )

    print("\nTest 2: Manual Review (Low Confidence)")
    recommendations2 = generate_next_steps(
        verdict="escalate_manual_review",
        confidence_level="low",
        case=case2
    )
    print("  Recommendations:")
    for i, rec in enumerate(recommendations2, 1):
        print(f"    {i}. {rec}")

    # Test case 3: Limitations
    case3 = CaseFields(
        transaction_amount=250.0,
        reason_code="13.1",
        narrative="Short"
    )

    print("\nTest 3: Identify Limitations")
    limitations = generate_limitations(case3, None)
    print("  Limitations:")
    for i, lim in enumerate(limitations, 1):
        print(f"    {i}. {lim}")

    print("\n" + "=" * 60)
    print("✓ Recommendation generator tests complete")
