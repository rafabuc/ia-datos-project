"""
SQLite Query Builder for Warehouse Database.

Provides read-only access to dispute records with filtering capabilities.
"""

import sqlite3
from typing import Optional, List, Dict, Any
from pathlib import Path

from src.config import WAREHOUSE_DB_PATH


class WarehouseQueryError(Exception):
    """Exception raised for warehouse query errors."""
    pass


def get_readonly_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    """
    Open SQLite database in read-only mode.

    Args:
        db_path: Path to database file (defaults to config value)

    Returns:
        SQLite connection in read-only mode

    Raises:
        WarehouseQueryError: If database cannot be opened

    Examples:
        >>> conn = get_readonly_connection()
        >>> # Use connection for queries
        >>> conn.close()
    """
    if db_path is None:
        db_path = WAREHOUSE_DB_PATH

    if not db_path.exists():
        raise WarehouseQueryError(f"Database not found: {db_path}")

    try:
        # Open in read-only mode
        uri = f"file:{db_path}?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=5.0)

        # Return results as dictionaries
        conn.row_factory = sqlite3.Row

        return conn

    except Exception as e:
        raise WarehouseQueryError(f"Failed to open database: {e}")


def close_connection(conn: sqlite3.Connection):
    """
    Close database connection.

    Args:
        conn: SQLite connection to close
    """
    if conn:
        try:
            conn.close()
        except Exception:
            pass  # Ignore close errors


def query_merchant_disputes(
    merchant_id: str,
    reason_code: Optional[str] = None,
    limit: int = 100,
    status: Optional[str] = None,
    conn: Optional[sqlite3.Connection] = None
) -> List[Dict[str, Any]]:
    """
    Query disputes for a specific merchant.

    Args:
        merchant_id: Merchant identifier
        reason_code: Optional filter by reason code
        limit: Maximum number of results
        status: Optional filter by status (open, resolved, appealed)
        conn: Optional existing connection (will create new if None)

    Returns:
        List of dispute records as dictionaries

    Raises:
        WarehouseQueryError: If query fails

    Examples:
        >>> disputes = query_merchant_disputes("MERCH-12345")
        >>> len(disputes) > 0
        True
        >>> disputes = query_merchant_disputes("MERCH-12345", reason_code="10.4")
        >>> all(d["reason_code"] == "10.4" for d in disputes)
        True
    """
    # Create connection if not provided
    close_after = False
    if conn is None:
        conn = get_readonly_connection()
        close_after = True

    try:
        # Build query with parameterized inputs
        query = """
            SELECT
                case_id,
                merchant_id,
                cardholder_id,
                card_number,
                cardholder_name,
                transaction_amount,
                transaction_date,
                dispute_date,
                reason_code,
                status,
                verdict,
                applied_rules,
                resolution_date,
                resolver_identity,
                evidence_provided,
                created_at,
                updated_at
            FROM disputes
            WHERE merchant_id = ?
        """

        params: List[Any] = [merchant_id]

        # Add optional filters
        if reason_code:
            query += " AND reason_code = ?"
            params.append(reason_code)

        if status:
            query += " AND status = ?"
            params.append(status)

        # Order by most recent first
        query += " ORDER BY dispute_date DESC, case_id DESC"

        # Apply limit
        query += " LIMIT ?"
        params.append(limit)

        # Execute query
        cursor = conn.execute(query, params)

        # Convert rows to dictionaries
        results = []
        for row in cursor:
            results.append(dict(row))

        return results

    except Exception as e:
        raise WarehouseQueryError(f"Query failed: {e}")

    finally:
        if close_after:
            close_connection(conn)


def get_merchant_exists(merchant_id: str, conn: Optional[sqlite3.Connection] = None) -> bool:
    """
    Check if merchant has any dispute records.

    Args:
        merchant_id: Merchant identifier
        conn: Optional existing connection

    Returns:
        True if merchant has disputes, False otherwise
    """
    close_after = False
    if conn is None:
        conn = get_readonly_connection()
        close_after = True

    try:
        cursor = conn.execute(
            "SELECT COUNT(*) FROM disputes WHERE merchant_id = ?",
            (merchant_id,)
        )
        count = cursor.fetchone()[0]
        return count > 0

    finally:
        if close_after:
            close_connection(conn)


def get_merchant_dispute_count(merchant_id: str, conn: Optional[sqlite3.Connection] = None) -> int:
    """
    Get total dispute count for merchant.

    Args:
        merchant_id: Merchant identifier
        conn: Optional existing connection

    Returns:
        Total dispute count
    """
    close_after = False
    if conn is None:
        conn = get_readonly_connection()
        close_after = True

    try:
        cursor = conn.execute(
            "SELECT COUNT(*) FROM disputes WHERE merchant_id = ?",
            (merchant_id,)
        )
        count = cursor.fetchone()[0]
        return count

    finally:
        if close_after:
            close_connection(conn)


def get_distinct_reason_codes(merchant_id: str, conn: Optional[sqlite3.Connection] = None) -> List[str]:
    """
    Get distinct reason codes for merchant.

    Args:
        merchant_id: Merchant identifier
        conn: Optional existing connection

    Returns:
        List of distinct reason codes
    """
    close_after = False
    if conn is None:
        conn = get_readonly_connection()
        close_after = True

    try:
        cursor = conn.execute(
            "SELECT DISTINCT reason_code FROM disputes WHERE merchant_id = ? ORDER BY reason_code",
            (merchant_id,)
        )
        return [row[0] for row in cursor]

    finally:
        if close_after:
            close_connection(conn)


if __name__ == "__main__":
    """Test query functions."""
    import sys

    print("Testing Warehouse Query Functions")
    print("=" * 60)

    try:
        # Test connection
        print("\nTest 1: Opening read-only connection...")
        conn = get_readonly_connection()
        print("  ✓ Connection opened")

        # Test query
        print("\nTest 2: Querying MERCH-12345 disputes...")
        disputes = query_merchant_disputes("MERCH-12345", conn=conn)
        print(f"  ✓ Found {len(disputes)} disputes")

        if disputes:
            first = disputes[0]
            print(f"  Sample: {first['case_id']} - {first['reason_code']} - ${first['transaction_amount']}")

        # Test filtered query
        print("\nTest 3: Querying with reason code filter...")
        filtered = query_merchant_disputes("MERCH-12345", reason_code="10.4", conn=conn)
        print(f"  ✓ Found {len(filtered)} disputes with reason code 10.4")

        # Test merchant exists
        print("\nTest 4: Checking merchant exists...")
        exists = get_merchant_exists("MERCH-12345", conn=conn)
        print(f"  ✓ MERCH-12345 exists: {exists}")

        exists_fake = get_merchant_exists("FAKE-MERCHANT", conn=conn)
        print(f"  ✓ FAKE-MERCHANT exists: {exists_fake}")

        # Test distinct reason codes
        print("\nTest 5: Getting distinct reason codes...")
        codes = get_distinct_reason_codes("MERCH-12345", conn=conn)
        print(f"  ✓ Reason codes: {', '.join(codes)}")

        # Close connection
        close_connection(conn)
        print("\n  ✓ Connection closed")

        print("\n" + "=" * 60)
        print("✓ All tests PASSED")
        print("=" * 60)

    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
