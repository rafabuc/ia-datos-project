#!/usr/bin/env python3
"""
Seed the warehouse database with test dispute data.

Creates SQLite database and populates it with realistic test cases
for multiple merchants with various dispute scenarios.
"""

import sqlite3
import json
from datetime import datetime, timedelta
from pathlib import Path
import random

# Add src to path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import WAREHOUSE_DB_PATH


def create_database():
    """Create database and execute schema."""
    print("Creating warehouse database...")

    # Ensure parent directory exists
    WAREHOUSE_DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Delete existing database
    if WAREHOUSE_DB_PATH.exists():
        WAREHOUSE_DB_PATH.unlink()
        print(f"  Deleted existing database: {WAREHOUSE_DB_PATH}")

    # Create new database
    conn = sqlite3.connect(WAREHOUSE_DB_PATH)

    # Read and execute schema
    schema_path = Path(__file__).parent / "create_warehouse_schema.sql"
    with open(schema_path, 'r') as f:
        schema_sql = f.read()

    conn.executescript(schema_sql)
    conn.commit()

    print(f"  ✓ Database created: {WAREHOUSE_DB_PATH}")
    return conn


def generate_merchant_disputes(merchant_id, num_disputes, base_date, config):
    """
    Generate dispute records for a single merchant.

    Args:
        merchant_id: Merchant identifier
        num_disputes: Number of disputes to generate
        base_date: Base date for disputes
        config: Configuration dict with reason_code_dist, verdict_dist, evidence_types

    Returns:
        List of dispute tuples for SQL insertion
    """
    disputes = []

    reason_code_dist = config.get('reason_code_dist', {
        '10.4': 0.40,  # Fraud - Card-Absent
        '10.1': 0.10,  # EMV liability shift
        '10.2': 0.05,  # Fraud - Card-Present
        '11.1': 0.10,  # Authorization - Card not present
        '11.2': 0.05,  # Authorization - Amount exceeded
        '11.3': 0.05,  # Authorization - No authorization
        '12.1': 0.10,  # Processing error - Duplicate processing
        '12.2': 0.05,  # Processing error - Incorrect amount
        '13.1': 0.10,  # Consumer dispute - Not as described
    })

    verdict_dist = config.get('verdict_dist', {
        'issuer': 0.60,
        'acquirer': 0.30,
        'split': 0.05,
        'pending': 0.05,
    })

    evidence_types = config.get('evidence_types', [
        'tracking',
        'signature',
        '3ds_authentication',
        'receipt',
        'invoice',
        'delivery_confirmation',
        'cardholder_communication',
    ])

    for i in range(num_disputes):
        # Generate dates
        transaction_date = base_date - timedelta(days=random.randint(30, 180))
        dispute_date = transaction_date + timedelta(days=random.randint(15, 60))
        resolution_date = dispute_date + timedelta(days=random.randint(7, 45))
        created_at = dispute_date
        updated_at = resolution_date

        # Select reason code
        reason_code = random.choices(
            list(reason_code_dist.keys()),
            weights=list(reason_code_dist.values())
        )[0]

        # Select verdict
        verdict = random.choices(
            list(verdict_dist.keys()),
            weights=list(verdict_dist.values())
        )[0]

        # Status based on verdict
        status = 'resolved' if verdict != 'pending' else 'open'

        # Generate evidence (random 0-3 pieces)
        num_evidence = random.randint(0, 3)
        evidence = random.sample(evidence_types, min(num_evidence, len(evidence_types)))
        evidence_json = json.dumps(evidence) if evidence else '[]'

        # Applied rules (typically just the reason code, sometimes multiple)
        applied_rules = [reason_code]
        if random.random() < 0.1:  # 10% chance of multiple rules
            # Add related rule
            if reason_code.startswith('10'):
                applied_rules.append('10.1')
            elif reason_code.startswith('11'):
                applied_rules.append('11.1')
        applied_rules_json = json.dumps(applied_rules)

        # Generate masked PII
        card_last_four = f"{random.randint(1000, 9999)}"
        card_number = f"****{card_last_four}"

        cardholder_names = ["John D****", "Sarah M****", "Mike W****", "Lisa K****", "David B****"]
        cardholder_name = random.choice(cardholder_names)

        cardholder_id = f"CH-****{random.randint(1000, 9999)}"

        # Generate amount (typical dispute range $50-$1000)
        transaction_amount = round(random.uniform(50, 1000), 2)

        # Resolver identity
        resolver = "SYSTEM" if random.random() < 0.3 else f"ANALYST-{random.randint(100, 999)}"

        # Internal notes (not returned to MCP tools)
        notes = f"Dispute for {merchant_id} - Reason {reason_code} - Resolved as {verdict}"

        # Create case ID
        case_id = f"CASE-{transaction_date.year}-{merchant_id}-{i+1:04d}"

        disputes.append((
            case_id,
            merchant_id,
            cardholder_id,
            card_number,
            cardholder_name,
            transaction_amount,
            transaction_date.strftime('%Y-%m-%d'),
            dispute_date.strftime('%Y-%m-%d'),
            reason_code,
            status,
            verdict if status == 'resolved' else None,
            applied_rules_json,
            resolution_date.strftime('%Y-%m-%d') if status == 'resolved' else None,
            resolver if status == 'resolved' else None,
            evidence_json,
            notes,
            created_at.strftime('%Y-%m-%dT%H:%M:%SZ'),
            updated_at.strftime('%Y-%m-%dT%H:%M:%SZ'),
        ))

    return disputes


def seed_data(conn):
    """Seed the database with test data."""
    print("\nSeeding test data...")

    base_date = datetime.now()

    # Merchant 1: High volume, fraud-heavy, poor win rate
    print("  Generating MERCH-12345 (15 disputes, fraud-heavy)...")
    disputes_merch1 = generate_merchant_disputes(
        merchant_id="MERCH-12345",
        num_disputes=15,
        base_date=base_date,
        config={
            'reason_code_dist': {
                '10.4': 0.67,  # 67% fraud
                '10.1': 0.13,
                '13.1': 0.13,
                '12.1': 0.07,
            },
            'verdict_dist': {
                'issuer': 0.60,  # 60% issuer wins (merchant loses)
                'acquirer': 0.40,
            },
        }
    )

    # Merchant 2: Medium volume, varied reason codes, better win rate
    print("  Generating MERCH-67890 (8 disputes, varied)...")
    disputes_merch2 = generate_merchant_disputes(
        merchant_id="MERCH-67890",
        num_disputes=8,
        base_date=base_date,
        config={
            'reason_code_dist': {
                '10.4': 0.25,
                '11.1': 0.25,
                '12.1': 0.25,
                '13.1': 0.25,
            },
            'verdict_dist': {
                'issuer': 0.375,  # 37.5% issuer wins (better for merchant)
                'acquirer': 0.625,
            },
        }
    )

    # Merchant 3: New merchant, minimal history
    print("  Generating MERCH-NEWBIE (1 dispute, edge case)...")
    disputes_merch3 = generate_merchant_disputes(
        merchant_id="MERCH-NEWBIE",
        num_disputes=1,
        base_date=base_date,
        config={
            'reason_code_dist': {'10.4': 1.0},
            'verdict_dist': {'pending': 1.0},
        }
    )

    # Insert all disputes
    all_disputes = disputes_merch1 + disputes_merch2 + disputes_merch3

    conn.executemany("""
        INSERT INTO disputes (
            case_id, merchant_id, cardholder_id, card_number, cardholder_name,
            transaction_amount, transaction_date, dispute_date,
            reason_code, status, verdict, applied_rules,
            resolution_date, resolver_identity, evidence_provided,
            notes, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, all_disputes)

    conn.commit()

    print(f"  ✓ Inserted {len(all_disputes)} disputes")
    return len(all_disputes)


def verify_data(conn):
    """Verify seeded data."""
    print("\nVerifying data...")

    # Total count
    cursor = conn.execute("SELECT COUNT(*) FROM disputes")
    total = cursor.fetchone()[0]
    print(f"  Total disputes: {total}")

    # By merchant
    cursor = conn.execute("""
        SELECT merchant_id, COUNT(*) as count
        FROM disputes
        GROUP BY merchant_id
        ORDER BY count DESC
    """)

    print("  Disputes by merchant:")
    for row in cursor:
        print(f"    {row[0]}: {row[1]}")

    # By reason code
    cursor = conn.execute("""
        SELECT reason_code, COUNT(*) as count
        FROM disputes
        GROUP BY reason_code
        ORDER BY count DESC
    """)

    print("  Disputes by reason code:")
    for row in cursor:
        print(f"    {row[0]}: {row[1]}")

    # Verdict distribution
    cursor = conn.execute("""
        SELECT verdict, COUNT(*) as count
        FROM disputes
        WHERE verdict IS NOT NULL
        GROUP BY verdict
        ORDER BY count DESC
    """)

    print("  Verdict distribution:")
    for row in cursor:
        print(f"    {row[0]}: {row[1]}")

    # Check PII masking
    cursor = conn.execute("SELECT card_number, cardholder_name FROM disputes LIMIT 3")
    print("\n  Sample PII (should be masked):")
    for row in cursor:
        print(f"    Card: {row[0]}, Name: {row[1]}")

    # Verify no unmasked cards
    cursor = conn.execute("SELECT COUNT(*) FROM disputes WHERE card_number NOT LIKE '****%'")
    unmasked = cursor.fetchone()[0]
    if unmasked > 0:
        print(f"  ⚠️  WARNING: {unmasked} records with unmasked card numbers")
    else:
        print("  ✓ All card numbers properly masked")

    print("\n✓ Data verification complete")


def main():
    """Main seeding workflow."""
    print("=" * 60)
    print("Warehouse Database Seeding")
    print("=" * 60)

    try:
        # Create database
        conn = create_database()

        # Seed data
        total_records = seed_data(conn)

        # Verify data
        verify_data(conn)

        # Close connection
        conn.close()

        print("\n" + "=" * 60)
        print(f"✓ Warehouse seeded successfully: {total_records} disputes")
        print(f"  Database: {WAREHOUSE_DB_PATH}")
        print("=" * 60)

        return 0

    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())
