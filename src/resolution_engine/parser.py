"""
Markdown Parser for Dispute Case Input.

Extracts structured fields from markdown-formatted case descriptions.
"""

import re
from typing import Optional
from src.models import CaseFields


class ParserError(Exception):
    """Exception raised for parsing errors."""
    pass


def parse_case_markdown(markdown: str) -> CaseFields:
    """
    Parse markdown case description into structured fields.

    Args:
        markdown: Markdown-formatted case description

    Returns:
        CaseFields object with extracted data

    Raises:
        ParserError: If required fields are missing or invalid

    Examples:
        >>> markdown = '''
        ... ## Dispute Case
        ... **Transaction Amount**: $500.00
        ... **Reason Code**: 10.4
        ... **Narrative**: Cardholder claims fraud.
        ... '''
        >>> case = parse_case_markdown(markdown)
        >>> case.transaction_amount
        500.0
        >>> case.reason_code
        '10.4'
    """
    if not markdown or not markdown.strip():
        raise ParserError("Case markdown is empty")

    # Initialize case fields
    case = CaseFields()

    # Extract transaction amount
    case.transaction_amount = _extract_amount(markdown)

    # Extract dates
    case.transaction_date = _extract_transaction_date(markdown)
    case.dispute_date = _extract_dispute_date(markdown)

    # Extract merchant ID
    case.merchant_id = _extract_merchant_id(markdown)

    # Extract reason code
    case.reason_code = _extract_reason_code(markdown)

    # Extract evidence
    case.evidence_provided = _extract_evidence(markdown)

    # Extract narrative (full description or specific narrative section)
    case.narrative = _extract_narrative(markdown)

    # Validate required fields
    if not case.reason_code:
        raise ParserError("Missing required field: Reason Code")

    if not case.transaction_amount:
        raise ParserError("Missing required field: Transaction Amount")

    return case


def _extract_amount(text: str) -> Optional[float]:
    """
    Extract transaction amount from text.

    Patterns:
    - **Transaction Amount**: $500.00
    - **Amount**: 500
    - $500
    """
    # Try labeled pattern first
    patterns = [
        r'\*\*Transaction Amount\*\*:\s*\$?([\d,]+(?:\.\d{2})?)',
        r'\*\*Amount\*\*:\s*\$?([\d,]+(?:\.\d{2})?)',
        r'Amount:\s*\$?([\d,]+(?:\.\d{2})?)',
        r'Transaction Amount:\s*\$?([\d,]+(?:\.\d{2})?)',
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            amount_str = match.group(1).replace(',', '')
            try:
                return float(amount_str)
            except ValueError:
                continue

    # Try standalone dollar amount
    match = re.search(r'\$\s*([\d,]+(?:\.\d{2})?)', text)
    if match:
        amount_str = match.group(1).replace(',', '')
        try:
            return float(amount_str)
        except ValueError:
            pass

    return None


def _extract_transaction_date(text: str) -> Optional[str]:
    """
    Extract transaction date.

    Patterns:
    - **Transaction Date**: 2024-06-15
    - Transaction Date: 2024-06-15
    """
    patterns = [
        r'\*\*Transaction Date\*\*:\s*(\d{4}-\d{2}-\d{2})',
        r'Transaction Date:\s*(\d{4}-\d{2}-\d{2})',
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1)

    return None


def _extract_dispute_date(text: str) -> Optional[str]:
    """
    Extract dispute date.

    Patterns:
    - **Dispute Date**: 2024-07-01
    - Dispute Date: 2024-07-01
    """
    patterns = [
        r'\*\*Dispute Date\*\*:\s*(\d{4}-\d{2}-\d{2})',
        r'Dispute Date:\s*(\d{4}-\d{2}-\d{2})',
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1)

    return None


def _extract_merchant_id(text: str) -> Optional[str]:
    """
    Extract merchant ID.

    Patterns:
    - **Merchant ID**: MERCH-12345
    - Merchant ID: MERCH-12345
    - MERCH-12345 (standalone)
    """
    patterns = [
        r'\*\*Merchant ID\*\*:\s*(MERCH-\d+)',
        r'Merchant ID:\s*(MERCH-\d+)',
        r'\b(MERCH-\d+)\b',
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1)

    return None


def _extract_reason_code(text: str) -> Optional[str]:
    """
    Extract VISA reason code.

    Patterns:
    - **Reason Code**: 10.4
    - Reason Code: 10.4
    - 10.4 (standalone)
    """
    patterns = [
        r'\*\*Reason Code\*\*:\s*(\d{2}\.\d{1,2})',
        r'Reason Code:\s*(\d{2}\.\d{1,2})',
        r'\b(\d{2}\.\d{1,2})\b',
    ]

    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(1)

    return None


def _extract_evidence(text: str) -> list[str]:
    """
    Extract evidence keywords from text.

    Keywords:
    - tracking, tracking number, tracking info
    - 3DS, 3D Secure, authentication
    - signature, signed receipt
    - receipt, invoice
    - delivery confirmation
    - cardholder communication
    """
    evidence_keywords = {
        'tracking': ['tracking', 'tracking number', 'tracking info', 'shipment tracking'],
        '3ds_authentication': ['3DS', '3D Secure', '3-D Secure', 'authentication', 'secure authentication'],
        'signature': ['signature', 'signed receipt', 'cardholder signature'],
        'receipt': ['receipt', 'sales receipt', 'transaction receipt'],
        'invoice': ['invoice', 'sales invoice'],
        'delivery_confirmation': ['delivery confirmation', 'proof of delivery', 'delivery proof'],
        'cardholder_communication': ['cardholder communication', 'email correspondence', 'communication logs'],
    }

    evidence_found = []
    text_lower = text.lower()

    for evidence_type, keywords in evidence_keywords.items():
        for keyword in keywords:
            if keyword.lower() in text_lower:
                evidence_found.append(evidence_type)
                break  # Found this type, move to next

    # Also check for explicit "Evidence Provided" section
    evidence_match = re.search(r'\*\*Evidence Provided\*\*:\s*(.+)', text, re.IGNORECASE)
    if evidence_match:
        evidence_text = evidence_match.group(1).lower()
        if 'none' not in evidence_text and 'no evidence' not in evidence_text:
            # Parse comma-separated evidence
            items = [item.strip() for item in evidence_text.split(',')]
            for item in items:
                if item and item not in evidence_found:
                    evidence_found.append(item)

    return evidence_found


def _extract_narrative(text: str) -> str:
    """
    Extract narrative description.

    Tries to find dedicated narrative section, otherwise returns full text.
    """
    # Try to find explicit narrative section
    patterns = [
        r'\*\*Narrative\*\*:\s*(.+?)(?:\n\n|\*\*|$)',
        r'Narrative:\s*(.+?)(?:\n\n|\*\*|$)',
        r'\*\*Description\*\*:\s*(.+?)(?:\n\n|\*\*|$)',
        r'Description:\s*(.+?)(?:\n\n|\*\*|$)',
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
        if match:
            narrative = match.group(1).strip()
            if narrative:
                return narrative

    # If no explicit narrative, return cleaned full text
    # Remove markdown headers and field labels
    cleaned = re.sub(r'^#+\s+.*$', '', text, flags=re.MULTILINE)
    cleaned = re.sub(r'\*\*[^*]+\*\*:\s*[^\n]+', '', cleaned)
    cleaned = re.sub(r'\n{3,}', '\n\n', cleaned)
    cleaned = cleaned.strip()

    return cleaned if cleaned else text


if __name__ == "__main__":
    """Test parser with sample cases."""
    print("Testing Markdown Parser")
    print("=" * 60)

    # Test case 1: Well-formatted markdown
    test_case_1 = """
## Dispute Case

**Transaction Amount**: $500.00
**Transaction Date**: 2024-06-15
**Dispute Date**: 2024-07-01
**Merchant ID**: MERCH-12345
**Reason Code**: 10.4
**Evidence Provided**: None
**Narrative**: Cardholder claims fraudulent card-not-present transaction. No 3D Secure authentication. Merchant did not provide tracking number.
"""

    print("\nTest 1: Well-formatted case")
    try:
        case = parse_case_markdown(test_case_1)
        print(f"  ✓ Transaction Amount: ${case.transaction_amount}")
        print(f"  ✓ Reason Code: {case.reason_code}")
        print(f"  ✓ Merchant ID: {case.merchant_id}")
        print(f"  ✓ Transaction Date: {case.transaction_date}")
        print(f"  ✓ Evidence: {case.evidence_provided}")
        print(f"  ✓ Narrative: {case.narrative[:50]}...")
    except ParserError as e:
        print(f"  ✗ Error: {e}")

    # Test case 2: Minimal required fields
    test_case_2 = """
Transaction for $250
Reason code 13.1
Customer disputes the item quality.
"""

    print("\nTest 2: Minimal fields")
    try:
        case = parse_case_markdown(test_case_2)
        print(f"  ✓ Transaction Amount: ${case.transaction_amount}")
        print(f"  ✓ Reason Code: {case.reason_code}")
    except ParserError as e:
        print(f"  ✗ Error: {e}")

    # Test case 3: Missing required field
    test_case_3 = """
Some case without amount or reason code.
"""

    print("\nTest 3: Missing required fields (should fail)")
    try:
        case = parse_case_markdown(test_case_3)
        print(f"  ✗ Should have raised error")
    except ParserError as e:
        print(f"  ✓ Correctly raised error: {e}")

    print("\n" + "=" * 60)
    print("✓ Parser tests complete")
