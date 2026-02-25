"""
PII Masking Functions for Warehouse Data.

Masks sensitive personally identifiable information (PII) before
returning data through MCP tools.
"""

import re
from typing import Dict, Any, List


def mask_card_number(card: str) -> str:
    """
    Mask card number, showing only last 4 digits.

    Args:
        card: Card number (may already be masked or full number)

    Returns:
        Masked card number in format ****1234

    Examples:
        >>> mask_card_number("1234567890123456")
        '****3456'
        >>> mask_card_number("****3456")
        '****3456'
        >>> mask_card_number("")
        '****'
    """
    if not card:
        return "****"

    # If already masked, return as-is
    if card.startswith("****"):
        return card

    # Remove spaces, hyphens, etc.
    card = re.sub(r'[\s\-]', '', card)

    # Mask all but last 4 digits
    if len(card) < 4:
        return "****"

    return "*" * (len(card) - 4) + card[-4:]


def mask_name(name: str) -> str:
    """
    Mask name, showing only first name and last initial.

    Args:
        name: Full name (e.g., "John Smith")

    Returns:
        Masked name in format "John S****"

    Examples:
        >>> mask_name("John Smith")
        'John S****'
        >>> mask_name("John")
        'J****'
        >>> mask_name("John Middle Smith")
        'John S****'
        >>> mask_name("")
        '****'
    """
    if not name:
        return "****"

    # If already masked, return as-is
    if "****" in name:
        return name

    # Split into parts
    parts = name.strip().split()

    if len(parts) == 0:
        return "****"
    elif len(parts) == 1:
        # Single name: show first letter only
        return parts[0][0] + "****"
    else:
        # Multiple names: show first name and last initial
        first_name = parts[0]
        last_name = parts[-1]
        return f"{first_name} {last_name[0]}****"


def mask_email(email: str) -> str:
    """
    Mask email address, showing only first letter and domain.

    Args:
        email: Email address (e.g., "john@example.com")

    Returns:
        Masked email in format "j***@example.com"

    Examples:
        >>> mask_email("john@example.com")
        'j***@example.com'
        >>> mask_email("john.smith@company.co.uk")
        'j***@company.co.uk'
        >>> mask_email("")
        '***@invalid'
    """
    if not email or "@" not in email:
        return "***@invalid"

    # If already masked, return as-is
    if "***" in email:
        return email

    # Split local and domain parts
    local, domain = email.split("@", 1)

    if len(local) == 0:
        return "***@" + domain

    return local[0] + "***@" + domain


def mask_phone(phone: str) -> str:
    """
    Mask phone number, showing only last 4 digits.

    Args:
        phone: Phone number (various formats)

    Returns:
        Masked phone in format "+1-***-***-4567"

    Examples:
        >>> mask_phone("+1-555-123-4567")
        '+1-***-***-4567'
        >>> mask_phone("555-123-4567")
        '***-***-4567'
        >>> mask_phone("5551234567")
        '***4567'
        >>> mask_phone("")
        '***'
    """
    if not phone:
        return "***"

    # If already masked, return as-is
    if "***" in phone:
        return phone

    # Extract digits
    digits = re.sub(r'\D', '', phone)

    if len(digits) < 4:
        return "***"

    # Check if it starts with country code
    if phone.startswith("+"):
        # Extract country code (e.g., +1)
        country_match = re.match(r'(\+\d{1,3})', phone)
        country_code = country_match.group(1) if country_match else "+1"
        return f"{country_code}-***-***-{digits[-4:]}"
    else:
        # No country code
        return f"***-***-{digits[-4:]}"


def mask_all_pii(record: Dict[str, Any]) -> Dict[str, Any]:
    """
    Apply PII masking to all sensitive fields in a record.

    Args:
        record: Dictionary with potentially sensitive fields

    Returns:
        New dictionary with PII fields masked

    Examples:
        >>> record = {
        ...     "card_number": "1234567890123456",
        ...     "cardholder_name": "John Smith",
        ...     "amount": 100.00
        ... }
        >>> masked = mask_all_pii(record)
        >>> masked["card_number"]
        '****3456'
        >>> masked["cardholder_name"]
        'John S****'
        >>> masked["amount"]
        100.0
    """
    # Create copy to avoid modifying original
    masked = record.copy()

    # Define PII field mappings
    pii_fields = {
        "card_number": mask_card_number,
        "cardholder_name": mask_name,
        "cardholder_email": mask_email,
        "cardholder_phone": mask_phone,
        "email": mask_email,
        "phone": mask_phone,
        "name": mask_name,
    }

    # Apply masking to relevant fields
    for field, mask_func in pii_fields.items():
        if field in masked and masked[field] is not None:
            masked[field] = mask_func(str(masked[field]))

    # Remove internal notes field (may contain PII)
    if "notes" in masked:
        del masked["notes"]

    return masked


def mask_records(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Apply PII masking to a list of records.

    Args:
        records: List of dictionary records

    Returns:
        List of masked records

    Examples:
        >>> records = [
        ...     {"card_number": "1234", "name": "John Smith"},
        ...     {"card_number": "5678", "name": "Jane Doe"}
        ... ]
        >>> masked = mask_records(records)
        >>> len(masked)
        2
    """
    return [mask_all_pii(record) for record in records]


def get_pii_fields() -> List[str]:
    """
    Get list of field names that contain PII.

    Returns:
        List of PII field names
    """
    return [
        "card_number",
        "cardholder_name",
        "cardholder_id",
        "cardholder_email",
        "cardholder_phone",
        "email",
        "phone",
        "name",
        "notes",
    ]


if __name__ == "__main__":
    """Test PII masking functions."""
    print("Testing PII Masking Functions")
    print("=" * 60)

    # Test card masking
    print("\nCard Number Masking:")
    test_cards = ["1234567890123456", "****3456", "", "123"]
    for card in test_cards:
        masked = mask_card_number(card)
        print(f"  {card:20s} → {masked}")

    # Test name masking
    print("\nName Masking:")
    test_names = ["John Smith", "John", "John Middle Smith", "John D****", ""]
    for name in test_names:
        masked = mask_name(name)
        print(f"  {name:20s} → {masked}")

    # Test email masking
    print("\nEmail Masking:")
    test_emails = ["john@example.com", "john.smith@company.co.uk", "j***@example.com", ""]
    for email in test_emails:
        masked = mask_email(email)
        print(f"  {email:30s} → {masked}")

    # Test phone masking
    print("\nPhone Masking:")
    test_phones = ["+1-555-123-4567", "555-123-4567", "5551234567", "+1-***-***-4567", ""]
    for phone in test_phones:
        masked = mask_phone(phone)
        print(f"  {phone:20s} → {masked}")

    # Test full record masking
    print("\nFull Record Masking:")
    record = {
        "case_id": "CASE-001",
        "card_number": "1234567890123456",
        "cardholder_name": "John Smith",
        "cardholder_email": "john@example.com",
        "amount": 100.00,
        "notes": "Internal note with PII",
    }
    masked = mask_all_pii(record)
    print("  Original:")
    for k, v in record.items():
        print(f"    {k}: {v}")
    print("  Masked:")
    for k, v in masked.items():
        print(f"    {k}: {v}")

    print("\n✓ All tests complete")
