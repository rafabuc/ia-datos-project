"""
PDF text extraction module.

Extracts text from PDF files page-by-page with error handling.
Supports both pypdf and pdfplumber backends.
"""

from typing import List
from pathlib import Path
import logging

try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False

try:
    from pypdf import PdfReader
    PYPDF_AVAILABLE = True
except ImportError:
    PYPDF_AVAILABLE = False

from src.models import PageText

logger = logging.getLogger(__name__)


class PDFExtractionError(Exception):
    """Raised when PDF extraction fails."""
    pass


def extract_text_with_pages(pdf_path: str, backend: str = "auto") -> List[PageText]:
    """
    Extract text from PDF file page-by-page.

    Args:
        pdf_path: Path to PDF file
        backend: Extraction backend ('pdfplumber', 'pypdf', or 'auto')

    Returns:
        List of PageText objects with page numbers and text content

    Raises:
        PDFExtractionError: If PDF cannot be read or is corrupted
        FileNotFoundError: If PDF file does not exist
    """
    pdf_file = Path(pdf_path)

    if not pdf_file.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    # Select backend
    if backend == "auto":
        if PDFPLUMBER_AVAILABLE:
            backend = "pdfplumber"
            logger.info("Using pdfplumber backend (auto-selected)")
        elif PYPDF_AVAILABLE:
            backend = "pypdf"
            logger.info("Using pypdf backend (auto-selected)")
        else:
            raise PDFExtractionError(
                "No PDF library available. Install: pip install pdfplumber or pip install pypdf"
            )

    # Extract using selected backend
    if backend == "pdfplumber":
        if not PDFPLUMBER_AVAILABLE:
            raise PDFExtractionError("pdfplumber not installed. Run: pip install pdfplumber")
        return _extract_with_pdfplumber(pdf_file)
    elif backend == "pypdf":
        if not PYPDF_AVAILABLE:
            raise PDFExtractionError("pypdf not installed. Run: pip install pypdf")
        return _extract_with_pypdf(pdf_file)
    else:
        raise ValueError(f"Invalid backend: {backend}. Choose 'pdfplumber', 'pypdf', or 'auto'")


def _extract_with_pdfplumber(pdf_path: Path) -> List[PageText]:
    """Extract text using pdfplumber (better quality, slower)."""
    pages = []

    try:
        with pdfplumber.open(pdf_path) as pdf:
            total_pages = len(pdf.pages)
            logger.info(f"Extracting {total_pages} pages from {pdf_path.name} using pdfplumber")

            for page_num, page in enumerate(pdf.pages, start=1):
                try:
                    text = page.extract_text()

                    if text and text.strip():
                        pages.append(PageText(page_num=page_num, text=text))
                        logger.debug(f"Extracted page {page_num}/{total_pages} ({len(text)} chars)")
                    else:
                        logger.warning(f"Page {page_num} is empty or unreadable")
                        # Add empty page to maintain page numbering
                        pages.append(PageText(page_num=page_num, text=""))

                except Exception as e:
                    logger.error(f"Error extracting page {page_num}: {e}")
                    # Add placeholder for corrupted page
                    pages.append(PageText(page_num=page_num, text=f"[ERROR: Page {page_num} unreadable]"))

    except Exception as e:
        raise PDFExtractionError(f"Failed to open PDF with pdfplumber: {e}")

    if not pages:
        raise PDFExtractionError(f"No text extracted from PDF: {pdf_path}")

    logger.info(f"Successfully extracted {len(pages)} pages")
    return pages


def _extract_with_pypdf(pdf_path: Path) -> List[PageText]:
    """Extract text using pypdf (faster, lower quality)."""
    pages = []

    try:
        reader = PdfReader(pdf_path)
        total_pages = len(reader.pages)
        logger.info(f"Extracting {total_pages} pages from {pdf_path.name} using pypdf")

        for page_num, page in enumerate(reader.pages, start=1):
            try:
                text = page.extract_text()

                if text and text.strip():
                    pages.append(PageText(page_num=page_num, text=text))
                    logger.debug(f"Extracted page {page_num}/{total_pages} ({len(text)} chars)")
                else:
                    logger.warning(f"Page {page_num} is empty or unreadable")
                    pages.append(PageText(page_num=page_num, text=""))

            except Exception as e:
                logger.error(f"Error extracting page {page_num}: {e}")
                pages.append(PageText(page_num=page_num, text=f"[ERROR: Page {page_num} unreadable]"))

    except Exception as e:
        raise PDFExtractionError(f"Failed to open PDF with pypdf: {e}")

    if not pages:
        raise PDFExtractionError(f"No text extracted from PDF: {pdf_path}")

    logger.info(f"Successfully extracted {len(pages)} pages")
    return pages


def get_pdf_page_count(pdf_path: str) -> int:
    """
    Get total number of pages in PDF without extracting text.

    Args:
        pdf_path: Path to PDF file

    Returns:
        Number of pages in PDF

    Raises:
        PDFExtractionError: If PDF cannot be read
    """
    pdf_file = Path(pdf_path)

    if not pdf_file.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    try:
        if PDFPLUMBER_AVAILABLE:
            with pdfplumber.open(pdf_file) as pdf:
                return len(pdf.pages)
        elif PYPDF_AVAILABLE:
            reader = PdfReader(pdf_file)
            return len(reader.pages)
        else:
            raise PDFExtractionError("No PDF library available")
    except Exception as e:
        raise PDFExtractionError(f"Failed to get page count: {e}")
