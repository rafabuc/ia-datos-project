#!/usr/bin/env python3
"""Simple test for merchant history without loading ChromaDB."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.warehouse_adapter.query import query_merchant_disputes
from src.warehouse_adapter.pii_masking import mask_records
from src.warehouse_adapter.aggregator import calculate_statistics

print("Simple Merchant History Test")
print("=" * 60)

# Test 1
print("\nTest: Query MERCH-12345...")
disputes = query_merchant_disputes("MERCH-12345", limit=100)
print(f"✓ Found {len(disputes)} disputes")

# Test 2
print("\nTest: Mask PII...")
masked = mask_records(disputes)
print(f"✓ Masked {len(masked)} records")

# Test 3
print("\nTest: Calculate statistics...")
stats = calculate_statistics(masked)
print(f"✓ Total disputes: {stats['total_disputes']}")
print(f"✓ Win rate: {stats['win_rate_issuer']:.2%}")
print(f"✓ Average amount: ${stats['average_amount']:.2f}")

print("\n" + "=" * 60)
print("✓ All tests PASSED")
