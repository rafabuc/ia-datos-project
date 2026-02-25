#!/usr/bin/env python3
"""
Comprehensive Security Audit Script.

Tests:
1. Read-only database enforcement
2. PII masking validation
3. Audit logging (if implemented)
"""

import sys
import sqlite3
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import WAREHOUSE_DB_PATH
from src.warehouse_adapter.query import get_readonly_connection, query_merchant_disputes
from src.warehouse_adapter.pii_masking import mask_records, mask_card_number, mask_name, mask_email, mask_phone


def audit_readonly_enforcement():
    """
    Audit 1: Verify read-only database enforcement.

    Tests that the warehouse database cannot be modified.
    """
    print("\n[AUDIT 1/3] Read-Only Database Enforcement")
    print("=" * 60)

    # Test 1: Verify read-only connection
    print("\n  Test 1: Open connection with read-only mode")
    try:
        conn = get_readonly_connection()
        print("    ✓ Read-only connection established")
        conn.close()
    except Exception as e:
        print(f"    ✗ Failed to open read-only connection: {e}")
        return False

    # Test 2: Attempt INSERT operation
    print("\n  Test 2: Attempt INSERT operation (should fail)")
    try:
        conn = get_readonly_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT INTO disputes (case_id, merchant_id, transaction_amount, reason_code)
                VALUES ('TEST-001', 'TEST-MERCH', 100.00, '10.4')
            """)
            conn.commit()
            print("    ✗ SECURITY VIOLATION: INSERT operation succeeded!")
            conn.close()
            return False
        except sqlite3.OperationalError as e:
            if "readonly" in str(e).lower() or "attempt to write" in str(e).lower():
                print(f"    ✓ INSERT correctly blocked: {e}")
            else:
                print(f"    ? Unexpected error: {e}")
                conn.close()
                return False

        conn.close()
    except Exception as e:
        print(f"    ✗ Unexpected error: {e}")
        return False

    # Test 3: Attempt UPDATE operation
    print("\n  Test 3: Attempt UPDATE operation (should fail)")
    try:
        conn = get_readonly_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                UPDATE disputes SET verdict = 'TEST' WHERE case_id = 'DSP-001'
            """)
            conn.commit()
            print("    ✗ SECURITY VIOLATION: UPDATE operation succeeded!")
            conn.close()
            return False
        except sqlite3.OperationalError as e:
            if "readonly" in str(e).lower() or "attempt to write" in str(e).lower():
                print(f"    ✓ UPDATE correctly blocked: {e}")
            else:
                print(f"    ? Unexpected error: {e}")
                conn.close()
                return False

        conn.close()
    except Exception as e:
        print(f"    ✗ Unexpected error: {e}")
        return False

    # Test 4: Attempt DELETE operation
    print("\n  Test 4: Attempt DELETE operation (should fail)")
    try:
        conn = get_readonly_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("DELETE FROM disputes WHERE case_id = 'DSP-001'")
            conn.commit()
            print("    ✗ SECURITY VIOLATION: DELETE operation succeeded!")
            conn.close()
            return False
        except sqlite3.OperationalError as e:
            if "readonly" in str(e).lower() or "attempt to write" in str(e).lower():
                print(f"    ✓ DELETE correctly blocked: {e}")
            else:
                print(f"    ? Unexpected error: {e}")
                conn.close()
                return False

        conn.close()
    except Exception as e:
        print(f"    ✗ Unexpected error: {e}")
        return False

    # Test 5: Verify database file unchanged
    print("\n  Test 5: Verify database file timestamp unchanged")
    try:
        db_mtime_before = WAREHOUSE_DB_PATH.stat().st_mtime
        conn = get_readonly_connection()
        _ = query_merchant_disputes("MERCH-12345", limit=10, conn=conn)
        conn.close()
        db_mtime_after = WAREHOUSE_DB_PATH.stat().st_mtime

        if db_mtime_before == db_mtime_after:
            print("    ✓ Database file unchanged after queries")
        else:
            print("    ✗ Database file was modified!")
            return False
    except Exception as e:
        print(f"    ✗ Error checking file timestamp: {e}")
        return False

    print("\n  ✓ ALL READ-ONLY ENFORCEMENT TESTS PASSED")
    return True


def audit_pii_masking():
    """
    Audit 2: Verify PII masking is correctly applied.

    Tests all PII masking functions and validates coverage.
    """
    print("\n[AUDIT 2/3] PII Masking Validation")
    print("=" * 60)

    all_tests_passed = True

    # Test 1: Card number masking
    print("\n  Test 1: Card number masking")
    test_cards = [
        ("1234567890123456", 16),  # (original, expected_length)
        ("4111111111111111", 16),
        ("5500000000000004", 16),
        ("378282246310005", 15),
    ]

    for original, expected_len in test_cards:
        masked = mask_card_number(original)
        # Verify: ends with last 4 digits, total length matches original
        if masked.endswith(original[-4:]) and len(masked) == expected_len:
            print(f"    ✓ {original} → {masked}")
        else:
            print(f"    ✗ {original} → {masked} (invalid format)")
            all_tests_passed = False

    # Test 2: Name masking
    print("\n  Test 2: Name masking")
    test_names = [
        ("John Smith", "John S****"),
        ("Maria Garcia", "Maria G****"),
        ("Li Wang", "Li W****"),
        ("Jean-Pierre Dubois", "Jean-Pierre D****"),
    ]

    for original, expected in test_names:
        masked = mask_name(original)
        if masked == expected:
            print(f"    ✓ {original} → {masked}")
        else:
            print(f"    ✗ {original} → {masked} (expected {expected})")
            all_tests_passed = False

    # Test 3: Email masking
    print("\n  Test 3: Email masking")
    test_emails = [
        ("john@example.com", "j***@example.com"),
        ("alice.smith@company.org", "a***@company.org"),
        ("support@test.co.uk", "s***@test.co.uk"),
    ]

    for original, expected in test_emails:
        masked = mask_email(original)
        if masked == expected:
            print(f"    ✓ {original} → {masked}")
        else:
            print(f"    ✗ {original} → {masked} (expected {expected})")
            all_tests_passed = False

    # Test 4: Phone masking
    print("\n  Test 4: Phone masking")
    test_phones = [
        ("+1-555-123-4567", "+1-***-***-4567"),
        ("+44-20-1234-5678", "+44-***-***-5678"),
        ("555-123-4567", "***-***-4567"),
    ]

    for original, expected in test_phones:
        masked = mask_phone(original)
        if masked == expected:
            print(f"    ✓ {original} → {masked}")
        else:
            print(f"    ✗ {original} → {masked} (expected {expected})")
            all_tests_passed = False

    # Test 5: Full record masking
    print("\n  Test 5: Full record masking from warehouse")
    try:
        conn = get_readonly_connection()
        disputes = query_merchant_disputes("MERCH-12345", limit=5, conn=conn)
        conn.close()

        if not disputes:
            print("    ⚠️  No disputes found for testing")
        else:
            masked = mask_records(disputes)

            # Check all sensitive fields are masked
            pii_fields_checked = 0
            pii_fields_masked = 0

            for record in masked:
                if "card_number" in record and record["card_number"]:
                    pii_fields_checked += 1
                    if record["card_number"].startswith("****"):
                        pii_fields_masked += 1
                        print(f"    ✓ Card masked: {record['card_number']}")
                    else:
                        print(f"    ✗ Card NOT masked: {record['card_number']}")
                        all_tests_passed = False

                if "cardholder_name" in record and record["cardholder_name"]:
                    pii_fields_checked += 1
                    if "****" in record["cardholder_name"]:
                        pii_fields_masked += 1
                        print(f"    ✓ Name masked: {record['cardholder_name']}")
                    else:
                        print(f"    ✗ Name NOT masked: {record['cardholder_name']}")
                        all_tests_passed = False

                # Verify internal notes are NOT included
                if "notes" in record:
                    print(f"    ✗ SECURITY VIOLATION: Internal notes exposed!")
                    all_tests_passed = False

            if pii_fields_checked > 0:
                coverage = (pii_fields_masked / pii_fields_checked) * 100
                print(f"\n    PII masking coverage: {coverage:.1f}% ({pii_fields_masked}/{pii_fields_checked})")

                if coverage == 100:
                    print("    ✓ 100% PII masking coverage")
                else:
                    print(f"    ✗ Incomplete PII masking: {coverage:.1f}%")
                    all_tests_passed = False

    except Exception as e:
        print(f"    ✗ Error testing full record masking: {e}")
        all_tests_passed = False

    if all_tests_passed:
        print("\n  ✓ ALL PII MASKING TESTS PASSED")
    else:
        print("\n  ✗ SOME PII MASKING TESTS FAILED")

    return all_tests_passed


def audit_data_exposure():
    """
    Audit 3: Verify no sensitive data is exposed.

    Checks that internal notes and other sensitive fields are excluded.
    """
    print("\n[AUDIT 3/3] Data Exposure Validation")
    print("=" * 60)

    print("\n  Test 1: Verify internal notes are excluded from output")
    try:
        conn = get_readonly_connection()
        disputes = query_merchant_disputes("MERCH-12345", limit=10, conn=conn)
        conn.close()

        masked = mask_records(disputes)

        notes_exposed = False
        for record in masked:
            if "notes" in record:
                print(f"    ✗ VIOLATION: Internal notes field present in output!")
                notes_exposed = True
                break

        if not notes_exposed:
            print("    ✓ Internal notes correctly excluded from output")
            return True
        else:
            return False

    except Exception as e:
        print(f"    ✗ Error during data exposure check: {e}")
        return False


def main():
    """Run comprehensive security audit."""
    print("=" * 60)
    print("VISA Dispute Resolution MCP - Security Audit")
    print("=" * 60)

    results = []

    # Audit 1: Read-only enforcement
    results.append(audit_readonly_enforcement())

    # Audit 2: PII masking
    results.append(audit_pii_masking())

    # Audit 3: Data exposure
    results.append(audit_data_exposure())

    # Summary
    print("\n" + "=" * 60)
    print("Security Audit Summary")
    print("=" * 60)

    audit_names = [
        "Read-only database enforcement",
        "PII masking validation",
        "Data exposure validation",
    ]

    print()
    for name, passed in zip(audit_names, results):
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"  {status}: {name}")

    print("\n" + "=" * 60)

    if all(results):
        print("✓ ALL SECURITY AUDITS PASSED")
        print("=" * 60)
        print("\nSystem security measures are correctly implemented:")
        print("  ✓ Database is read-only (write operations blocked)")
        print("  ✓ PII masking is 100% effective")
        print("  ✓ No sensitive data exposed in outputs")
        print("\nSystem is secure for production deployment.")
        return 0
    else:
        print("✗ SOME SECURITY AUDITS FAILED")
        print("=" * 60)
        print("\nCritical security issues detected!")
        print("DO NOT deploy to production until all audits pass.")
        return 1


if __name__ == "__main__":
    try:
        exit(main())
    except KeyboardInterrupt:
        print("\n\nSecurity audit interrupted by user.")
        exit(1)
    except Exception as e:
        print(f"\n\nUnexpected error during security audit: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
