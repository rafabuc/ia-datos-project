"""
Statistics Aggregator for Merchant Dispute History.

Calculates aggregate statistics from dispute records.
"""

from typing import List, Dict, Any
from collections import Counter
from src.models import DisputeCase


def calculate_statistics(disputes: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Calculate aggregate statistics from dispute records.

    Args:
        disputes: List of dispute dictionaries from warehouse

    Returns:
        Dictionary with statistics:
        - total_disputes: Total count
        - breakdown_by_reason_code: Dict of reason_code -> count
        - verdict_distribution: Dict of verdict -> count
        - win_rate_issuer: Fraction (0-1) of issuer wins
        - average_amount: Mean transaction amount
        - recent_cases: List of DisputeCase objects (top 5 most recent)

    Examples:
        >>> disputes = [
        ...     {"reason_code": "10.4", "verdict": "issuer", "transaction_amount": 100.0},
        ...     {"reason_code": "10.4", "verdict": "acquirer", "transaction_amount": 200.0},
        ... ]
        >>> stats = calculate_statistics(disputes)
        >>> stats["total_disputes"]
        2
        >>> stats["win_rate_issuer"]
        0.5
    """
    # Handle empty input
    if not disputes:
        return {
            "total_disputes": 0,
            "breakdown_by_reason_code": {},
            "verdict_distribution": {},
            "win_rate_issuer": 0.0,
            "average_amount": 0.0,
            "recent_cases": [],
        }

    # Total count
    total_disputes = len(disputes)

    # Breakdown by reason code
    reason_codes = [d.get("reason_code", "unknown") for d in disputes]
    breakdown_by_reason_code = dict(Counter(reason_codes))

    # Verdict distribution (only count resolved cases)
    resolved_disputes = [d for d in disputes if d.get("status") == "resolved" and d.get("verdict")]
    verdicts = [d.get("verdict", "pending") for d in resolved_disputes]
    verdict_distribution = dict(Counter(verdicts))

    # Win rate for issuer (issuer wins / total resolved)
    issuer_wins = verdict_distribution.get("issuer", 0)
    total_resolved = len(resolved_disputes)
    win_rate_issuer = issuer_wins / total_resolved if total_resolved > 0 else 0.0

    # Average amount
    amounts = [d.get("transaction_amount", 0.0) for d in disputes]
    average_amount = sum(amounts) / len(amounts) if amounts else 0.0

    # Recent cases (top 5, sorted by resolution date or dispute date)
    recent_cases = _format_recent_cases(disputes, limit=5)

    return {
        "total_disputes": total_disputes,
        "breakdown_by_reason_code": breakdown_by_reason_code,
        "verdict_distribution": verdict_distribution,
        "win_rate_issuer": round(win_rate_issuer, 4),  # Round to 4 decimals
        "average_amount": round(average_amount, 2),    # Round to cents
        "recent_cases": recent_cases,
    }


def _format_recent_cases(disputes: List[Dict[str, Any]], limit: int = 5) -> List[DisputeCase]:
    """
    Format recent dispute cases for output.

    Args:
        disputes: List of dispute dictionaries
        limit: Maximum number of cases to return

    Returns:
        List of DisputeCase objects
    """
    # Sort by resolution date (or dispute date if not resolved), most recent first
    sorted_disputes = sorted(
        disputes,
        key=lambda d: (
            d.get("resolution_date") or d.get("dispute_date") or "1900-01-01",
            d.get("case_id", "")
        ),
        reverse=True
    )

    # Take top N
    recent = sorted_disputes[:limit]

    # Convert to DisputeCase objects
    cases = []
    for d in recent:
        # Use resolution date if available, otherwise dispute date
        date = d.get("resolution_date") or d.get("dispute_date") or "unknown"

        cases.append(DisputeCase(
            case_id=d.get("case_id", "unknown"),
            reason_code=d.get("reason_code", "unknown"),
            amount=d.get("transaction_amount", 0.0),
            verdict=d.get("verdict") or "pending",
            resolution_date=date,
        ))

    return cases


def get_merchant_summary(disputes: List[Dict[str, Any]]) -> str:
    """
    Generate a human-readable summary of merchant dispute history.

    Args:
        disputes: List of dispute dictionaries

    Returns:
        Multi-line summary string

    Examples:
        >>> disputes = [{"reason_code": "10.4", "verdict": "issuer", "transaction_amount": 100.0}]
        >>> summary = get_merchant_summary(disputes)
        >>> "1 dispute" in summary
        True
    """
    if not disputes:
        return "No dispute history found."

    stats = calculate_statistics(disputes)

    lines = []
    lines.append(f"Total Disputes: {stats['total_disputes']}")

    # Win rate
    win_rate_pct = stats['win_rate_issuer'] * 100
    lines.append(f"Issuer Win Rate: {win_rate_pct:.1f}%")

    # Average amount
    lines.append(f"Average Dispute Amount: ${stats['average_amount']:.2f}")

    # Top reason codes
    top_codes = sorted(
        stats['breakdown_by_reason_code'].items(),
        key=lambda x: x[1],
        reverse=True
    )[:3]

    if top_codes:
        lines.append("Top Reason Codes:")
        for code, count in top_codes:
            pct = (count / stats['total_disputes']) * 100
            lines.append(f"  - {code}: {count} ({pct:.1f}%)")

    return "\n".join(lines)


def get_warning_flags(disputes: List[Dict[str, Any]]) -> List[str]:
    """
    Identify warning flags based on dispute patterns.

    Args:
        disputes: List of dispute dictionaries

    Returns:
        List of warning messages

    Examples:
        >>> # High issuer win rate should trigger warning
        >>> disputes = [{"verdict": "issuer"} for _ in range(10)]
        >>> warnings = get_warning_flags(disputes)
        >>> len(warnings) > 0
        True
    """
    if not disputes:
        return []

    warnings = []
    stats = calculate_statistics(disputes)

    # High issuer win rate (merchant losing many disputes)
    if stats['win_rate_issuer'] > 0.70:
        warnings.append(
            f"High issuer win rate ({stats['win_rate_issuer']*100:.0f}%) - "
            f"Merchant loses most disputes"
        )

    # Fraud-heavy disputes
    fraud_codes = ["10.1", "10.2", "10.3", "10.4", "10.5"]
    fraud_count = sum(
        stats['breakdown_by_reason_code'].get(code, 0)
        for code in fraud_codes
    )
    fraud_ratio = fraud_count / stats['total_disputes'] if stats['total_disputes'] > 0 else 0

    if fraud_ratio > 0.50:
        warnings.append(
            f"High fraud rate ({fraud_ratio*100:.0f}% of disputes) - "
            f"Recommend increased scrutiny"
        )

    # High volume
    if stats['total_disputes'] > 20:
        warnings.append(
            f"High dispute volume ({stats['total_disputes']} disputes) - "
            f"Pattern suggests systemic issues"
        )

    return warnings


if __name__ == "__main__":
    """Test aggregator functions."""
    print("Testing Statistics Aggregator")
    print("=" * 60)

    # Sample data
    sample_disputes = [
        {
            "case_id": "CASE-001",
            "reason_code": "10.4",
            "transaction_amount": 100.0,
            "status": "resolved",
            "verdict": "issuer",
            "dispute_date": "2024-01-01",
            "resolution_date": "2024-01-15",
        },
        {
            "case_id": "CASE-002",
            "reason_code": "10.4",
            "transaction_amount": 200.0,
            "status": "resolved",
            "verdict": "acquirer",
            "dispute_date": "2024-01-02",
            "resolution_date": "2024-01-16",
        },
        {
            "case_id": "CASE-003",
            "reason_code": "13.1",
            "transaction_amount": 150.0,
            "status": "resolved",
            "verdict": "issuer",
            "dispute_date": "2024-01-03",
            "resolution_date": "2024-01-17",
        },
    ]

    print("\nTest 1: Calculate statistics...")
    stats = calculate_statistics(sample_disputes)
    print(f"  Total disputes: {stats['total_disputes']}")
    print(f"  Reason code breakdown: {stats['breakdown_by_reason_code']}")
    print(f"  Verdict distribution: {stats['verdict_distribution']}")
    print(f"  Issuer win rate: {stats['win_rate_issuer']:.2%}")
    print(f"  Average amount: ${stats['average_amount']:.2f}")
    print(f"  Recent cases: {len(stats['recent_cases'])}")

    print("\nTest 2: Generate summary...")
    summary = get_merchant_summary(sample_disputes)
    print(summary)

    print("\nTest 3: Check warning flags...")
    warnings = get_warning_flags(sample_disputes)
    if warnings:
        print("  Warnings:")
        for w in warnings:
            print(f"    - {w}")
    else:
        print("  No warnings")

    print("\nTest 4: Empty input...")
    empty_stats = calculate_statistics([])
    print(f"  Total disputes: {empty_stats['total_disputes']}")
    print(f"  Win rate: {empty_stats['win_rate_issuer']}")

    print("\n" + "=" * 60)
    print("✓ All tests complete")
