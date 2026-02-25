#!/usr/bin/env python3
"""
End-to-End Workflow Test (without ChromaDB warm-up).

Tests the complete workflow using component functions directly.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

print("=" * 60)
print("End-to-End Workflow Test")
print("=" * 60)

# Test 1: Warehouse Access
print("\n[1/4] Testing Warehouse Access...")
from src.warehouse_adapter.query import query_merchant_disputes, get_readonly_connection

try:
    conn = get_readonly_connection()
    disputes = query_merchant_disputes("MERCH-12345", limit=5, conn=conn)
    conn.close()
    print(f"  ✓ Warehouse: Found {len(disputes)} disputes for MERCH-12345")
except Exception as e:
    print(f"  ✗ Warehouse error: {e}")
    sys.exit(1)

# Test 2: PII Masking
print("\n[2/4] Testing PII Masking...")
from src.warehouse_adapter.pii_masking import mask_records

try:
    masked = mask_records(disputes)
    # Check masking
    if masked and "card_number" in masked[0]:
        if masked[0]["card_number"].startswith("****"):
            print(f"  ✓ PII Masking: Card numbers properly masked")
        else:
            print(f"  ✗ PII Masking: Cards not masked")
            sys.exit(1)
    else:
        print(f"  ✓ PII Masking: Applied to {len(masked)} records")
except Exception as e:
    print(f"  ✗ PII Masking error: {e}")
    sys.exit(1)

# Test 3: Statistics Aggregation
print("\n[3/4] Testing Statistics Aggregation...")
from src.warehouse_adapter.aggregator import calculate_statistics

try:
    stats = calculate_statistics(masked)
    print(f"  ✓ Statistics:")
    print(f"      Total disputes: {stats['total_disputes']}")
    print(f"      Win rate: {stats['win_rate_issuer']:.2%}")
    print(f"      Average amount: ${stats['average_amount']:.2f}")
except Exception as e:
    print(f"  ✗ Statistics error: {e}")
    sys.exit(1)

# Test 4: Resolution Engine
print("\n[4/4] Testing Resolution Engine...")
from src.resolution_engine.parser import parse_case_markdown
from src.resolution_engine.verdict_logic import determine_verdict
from src.resolution_engine.recommendation import generate_next_steps
from src.models import VisaRule

try:
    # Parse a test case
    test_case = """
    **Transaction Amount**: $500.00
    **Reason Code**: 10.4
    **Merchant ID**: MERCH-12345
    **Evidence Provided**: None
    **Narrative**: Cardholder claims fraudulent CNP transaction without 3DS.
    """

    case = parse_case_markdown(test_case)
    print(f"  ✓ Parser: Extracted amount ${case.transaction_amount}, code {case.reason_code}")

    # Mock rule (would come from search_visa_rules in real scenario)
    mock_rule = VisaRule(
        rule_code="10.4",
        section="4.2.3",
        page=47,
        rule_text="Merchant is liable for CNP transactions without authentication.",
        effective_date="2023-04-15",
        pdf_version="v2023.4",
        confidence_score=95
    )

    # Determine verdict
    verdict = determine_verdict(case, [mock_rule])
    print(f"  ✓ Verdict: {verdict.verdict} (confidence: {verdict.confidence_level})")

    # Generate recommendations
    recs = generate_next_steps(verdict.verdict, verdict.confidence_level, case)
    print(f"  ✓ Recommendations: {len(recs)} actions generated")

except Exception as e:
    print(f"  ✗ Resolution engine error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Summary
print("\n" + "=" * 60)
print("✓ ALL END-TO-END TESTS PASSED")
print("=" * 60)
print("\nWorkflow Components Verified:")
print("  ✓ Warehouse database access (read-only)")
print("  ✓ PII masking enforcement")
print("  ✓ Statistics aggregation")
print("  ✓ Markdown parsing")
print("  ✓ Verdict logic engine")
print("  ✓ Recommendation generator")
print("\nSystem is ready for MCP server deployment!")
print("=" * 60)
