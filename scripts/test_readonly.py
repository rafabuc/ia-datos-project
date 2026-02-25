#!/usr/bin/env python3
"""
Test read-only mode for SQLite warehouse database.

Verifies that database opened in read-only mode cannot be modified.
"""

import sqlite3
from pathlib import Path
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import WAREHOUSE_DB_PATH


def test_readonly_connection():
    """Test opening database in read-only mode."""
    print("Testing read-only connection...")

    # Open in read-only mode
    uri = f"file:{WAREHOUSE_DB_PATH}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)

    print(f"  ✓ Opened database in read-only mode: {WAREHOUSE_DB_PATH}")
    return conn


def test_read_operations(conn):
    """Test that read operations work."""
    print("\nTesting read operations...")

    # Count disputes
    cursor = conn.execute("SELECT COUNT(*) FROM disputes")
    count = cursor.fetchone()[0]
    print(f"  ✓ Read operation successful: {count} disputes found")

    # Query merchant
    cursor = conn.execute("SELECT * FROM disputes WHERE merchant_id = ? LIMIT 1", ("MERCH-12345",))
    row = cursor.fetchone()
    if row:
        print(f"  ✓ Query operation successful: Found case {row[0]}")
    else:
        print("  ⚠️  No data found for MERCH-12345")

    return True


def test_write_operations_fail(conn):
    """Test that write operations fail."""
    print("\nTesting write operations (should fail)...")

    test_cases = [
        ("INSERT", "INSERT INTO disputes (case_id, merchant_id, transaction_amount, transaction_date, dispute_date, reason_code, status, created_at, updated_at) VALUES ('TEST-001', 'TEST-MERCH', 100.00, '2024-01-01', '2024-01-02', '10.4', 'open', '2024-01-01T00:00:00Z', '2024-01-01T00:00:00Z')"),
        ("UPDATE", "UPDATE disputes SET transaction_amount = 999.99 WHERE case_id = 'CASE-2024-001'"),
        ("DELETE", "DELETE FROM disputes WHERE merchant_id = 'TEST-MERCH'"),
    ]

    failures = []

    for op_name, sql in test_cases:
        try:
            conn.execute(sql)
            conn.commit()
            print(f"  ✗ {op_name}: Write operation succeeded (SHOULD HAVE FAILED)")
            failures.append(op_name)
        except sqlite3.OperationalError as e:
            if "readonly" in str(e).lower() or "attempt to write" in str(e).lower():
                print(f"  ✓ {op_name}: Correctly rejected (readonly database)")
            else:
                print(f"  ⚠️  {op_name}: Failed with unexpected error: {e}")
                failures.append(op_name)

    return len(failures) == 0


def verify_database_unchanged():
    """Verify database file was not modified."""
    print("\nVerifying database unchanged...")

    # Get file modification time
    mtime_before = WAREHOUSE_DB_PATH.stat().st_mtime

    # Try to write
    try:
        uri = f"file:{WAREHOUSE_DB_PATH}?mode=ro"
        conn = sqlite3.connect(uri, uri=True)
        conn.execute("UPDATE disputes SET notes = 'MODIFIED'")
        conn.commit()
        conn.close()
    except sqlite3.OperationalError:
        pass  # Expected

    # Check modification time
    mtime_after = WAREHOUSE_DB_PATH.stat().st_mtime

    if mtime_before == mtime_after:
        print("  ✓ Database file unchanged after write attempt")
        return True
    else:
        print("  ✗ Database file was modified")
        return False


def main():
    """Run all read-only tests."""
    print("=" * 60)
    print("SQLite Read-Only Mode Test")
    print("=" * 60)

    # Check database exists
    if not WAREHOUSE_DB_PATH.exists():
        print(f"✗ Database not found: {WAREHOUSE_DB_PATH}")
        print("  Run: python scripts/seed_warehouse.py")
        return 1

    try:
        # Test read-only connection
        conn = test_readonly_connection()

        # Test read operations work
        read_ok = test_read_operations(conn)

        # Test write operations fail
        write_blocked = test_write_operations_fail(conn)

        # Close connection
        conn.close()

        # Verify database unchanged
        unchanged = verify_database_unchanged()

        # Summary
        print("\n" + "=" * 60)
        print("Test Summary")
        print("=" * 60)
        print(f"  Read operations: {'✓ PASS' if read_ok else '✗ FAIL'}")
        print(f"  Write blocking: {'✓ PASS' if write_blocked else '✗ FAIL'}")
        print(f"  File unchanged: {'✓ PASS' if unchanged else '✗ FAIL'}")

        if read_ok and write_blocked and unchanged:
            print("\n✓ All tests PASSED - Read-only mode working correctly")
            return 0
        else:
            print("\n✗ Some tests FAILED")
            return 1

    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())
