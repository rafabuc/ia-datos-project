"""
Metadata parsing module for VISA PDF documents.

Extracts structured metadata from PDF text:
- Section numbers (e.g., "4.2.3", "Section 4.2.3")
- Reason codes (e.g., "10.4", "Reason Code 10.4")
- Titles and headings
- Effective dates
"""

import re
import logging
from typing import Optional
from datetime import datetime

from src.models import PageText, Metadata

logger = logging.getLogger(__name__)


# Regex patterns for metadata extraction
SECTION_PATTERNS = [
    r'Section\s+(\d+(?:\.\d+)+)',  # "Section 4.2.3"
    r'^(\d+(?:\.\d+)+)\s+[A-Z]',   # "4.2.3 Title" at start of line
    r'\n(\d+(?:\.\d+)+)\s+[A-Z]',  # "\n4.2.3 Title" after newline
]

REASON_CODE_PATTERNS = [
    r'Reason\s+Code\s+(\d{2}\.\d{1,2})',  # "Reason Code 10.4"
    r'Code\s+(\d{2}\.\d{1,2})',           # "Code 10.4"
    r'\b(\d{2}\.\d{1,2})\b',              # "10.4" as standalone number
]

# Pattern for titles (ALL CAPS or Title Case at start of line)
TITLE_PATTERNS = [
    r'^([A-Z][A-Z\s]{10,80})$',           # ALL CAPS LINE
    r'^([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)', # Title Case
]

# Date patterns
DATE_PATTERNS = [
    r'Effective[:\s]+(\d{4}-\d{2}-\d{2})',      # "Effective: 2023-04-15"
    r'Effective[:\s]+(\w+\s+\d{1,2},\s+\d{4})', # "Effective: April 15, 2023"
    r'(\d{4}-\d{2}-\d{2})',                      # ISO date anywhere
]


def parse_metadata(page_text: PageText, pdf_version: str, effective_date: str = "") -> Metadata:
    """
    Parse metadata from page text.

    Args:
        page_text: PageText object with page number and text
        pdf_version: PDF version identifier (e.g., "v2023.4")
        effective_date: Default effective date if not found in text

    Returns:
        Metadata object with extracted fields

    Note:
        - Returns best-effort metadata; some fields may be empty
        - Section and reason_code extraction uses regex patterns
        - Title extraction looks for capitalized headings
    """
    text = page_text.text
    page_num = page_text.page_num

    # Extract section number
    section = _extract_section(text)

    # Extract reason code
    reason_code = _extract_reason_code(text)

    # Extract title
    title = _extract_title(text)

    # Extract effective date
    extracted_date = _extract_date(text)
    final_date = extracted_date if extracted_date else effective_date

    metadata = Metadata(
        section=section,
        page=page_num,
        reason_code=reason_code,
        title=title,
        effective_date=final_date,
        pdf_version=pdf_version
    )

    logger.debug(
        f"Page {page_num} metadata: section={section}, reason_code={reason_code}, title={title[:30] if title else 'None'}"
    )

    return metadata


def _extract_section(text: str) -> str:
    """Extract section number from text."""
    for pattern in SECTION_PATTERNS:
        match = re.search(pattern, text, re.MULTILINE)
        if match:
            section = match.group(1)
            logger.debug(f"Found section: {section}")
            return section
    return ""


def _extract_reason_code(text: str) -> str:
    """Extract VISA reason code from text."""
    # Try explicit patterns first (higher confidence)
    for pattern in REASON_CODE_PATTERNS[:2]:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            code = match.group(1)
            logger.debug(f"Found reason code: {code}")
            return code

    # Try standalone number pattern (lower confidence)
    # Only accept if it appears in a context suggesting it's a reason code
    code_context_pattern = r'(?:dispute|chargeback|reason|code|liability|merchant|cardholder).*?(\d{2}\.\d{1,2})'
    match = re.search(code_context_pattern, text, re.IGNORECASE | re.DOTALL)
    if match:
        code = match.group(1)
        logger.debug(f"Found reason code (contextual): {code}")
        return code

    return ""


def _extract_title(text: str) -> str:
    """Extract title/heading from text."""
    lines = text.split('\n')

    for line in lines[:10]:  # Check first 10 lines
        line = line.strip()

        if not line or len(line) < 5:
            continue

        # Check for ALL CAPS (likely a heading)
        if line.isupper() and 10 <= len(line) <= 80:
            logger.debug(f"Found title (ALL CAPS): {line[:50]}")
            return line

        # Check for Title Case
        for pattern in TITLE_PATTERNS:
            match = re.match(pattern, line)
            if match:
                title = match.group(1).strip()
                if len(title) > 10:  # Minimum length for valid title
                    logger.debug(f"Found title (Title Case): {title[:50]}")
                    return title

    return ""


def _extract_date(text: str) -> str:
    """Extract effective date from text."""
    for pattern in DATE_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            date_str = match.group(1)
            # Try to normalize to ISO format
            normalized = _normalize_date(date_str)
            if normalized:
                logger.debug(f"Found date: {normalized}")
                return normalized

    return ""


def _normalize_date(date_str: str) -> str:
    """
    Normalize date string to ISO format (YYYY-MM-DD).

    Args:
        date_str: Date string in various formats

    Returns:
        ISO formatted date string, or original if parsing fails
    """
    # Already in ISO format
    if re.match(r'^\d{4}-\d{2}-\d{2}$', date_str):
        return date_str

    # Try parsing common formats
    formats = [
        '%B %d, %Y',      # April 15, 2023
        '%b %d, %Y',      # Apr 15, 2023
        '%m/%d/%Y',       # 04/15/2023
        '%d/%m/%Y',       # 15/04/2023
    ]

    for fmt in formats:
        try:
            dt = datetime.strptime(date_str, fmt)
            return dt.strftime('%Y-%m-%d')
        except ValueError:
            continue

    # Return original if no format matches
    return date_str


def extract_metadata_bulk(
    pages: list[PageText],
    pdf_version: str,
    effective_date: str = ""
) -> list[Metadata]:
    """
    Extract metadata from multiple pages.

    Args:
        pages: List of PageText objects
        pdf_version: PDF version identifier
        effective_date: Default effective date

    Returns:
        List of Metadata objects (one per page)
    """
    metadatas = []

    for page in pages:
        metadata = parse_metadata(page, pdf_version, effective_date)
        metadatas.append(metadata)

    logger.info(f"Extracted metadata for {len(metadatas)} pages")

    # Log statistics
    sections_found = sum(1 for m in metadatas if m.section)
    codes_found = sum(1 for m in metadatas if m.reason_code)
    titles_found = sum(1 for m in metadatas if m.title)

    logger.info(
        f"Metadata stats: {sections_found} sections, "
        f"{codes_found} reason codes, {titles_found} titles"
    )

    return metadatas
