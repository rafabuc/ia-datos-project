"""
Text chunking module with overlap for semantic search.

Creates text chunks optimized for embedding:
- Preserves semantic coherence (split on section/paragraph boundaries)
- Configurable chunk size with overlap
- Inherits metadata from source pages
"""

import logging
import re
from typing import List

from src.models import PageText, Metadata, Chunk
from src.config import CHUNK_SIZE, CHUNK_OVERLAP

logger = logging.getLogger(__name__)


def chunk_text(
    pages: List[PageText],
    metadatas: List[Metadata],
    chunk_size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP
) -> List[Chunk]:
    """
    Chunk text from pages with overlap, preserving metadata.

    Strategy:
    1. Split on section boundaries first (preserve semantic units)
    2. If section > chunk_size, split on paragraph boundaries
    3. Apply sliding window with overlap for large sections
    4. Each chunk inherits metadata from source page

    Args:
        pages: List of PageText objects
        metadatas: List of Metadata objects (aligned with pages)
        chunk_size: Maximum tokens per chunk (approximate)
        overlap: Number of tokens to overlap between chunks

    Returns:
        List of Chunk objects with text and metadata

    Note:
        - Token counting is approximate (uses word count * 1.3)
        - Chunks may slightly exceed chunk_size to avoid mid-sentence splits
    """
    if len(pages) != len(metadatas):
        raise ValueError(
            f"Pages ({len(pages)}) and metadatas ({len(metadatas)}) must have same length"
        )

    all_chunks = []
    chunk_index = 0

    for page, metadata in zip(pages, metadatas):
        page_chunks = _chunk_page(
            page_text=page.text,
            metadata=metadata,
            chunk_size=chunk_size,
            overlap=overlap,
            start_index=chunk_index
        )

        all_chunks.extend(page_chunks)
        chunk_index += len(page_chunks)

        logger.debug(
            f"Page {page.page_num}: {len(page_chunks)} chunks "
            f"({len(page.text)} chars -> {sum(len(c.text) for c in page_chunks)} chars chunked)"
        )

    logger.info(
        f"Created {len(all_chunks)} chunks from {len(pages)} pages "
        f"(avg {len(all_chunks) / len(pages):.1f} chunks/page)"
    )

    return all_chunks


def _chunk_page(
    page_text: str,
    metadata: Metadata,
    chunk_size: int,
    overlap: int,
    start_index: int
) -> List[Chunk]:
    """Chunk a single page's text."""
    if not page_text or not page_text.strip():
        return []

    # Try section-based chunking first
    sections = _split_by_sections(page_text)

    chunks = []
    current_index = start_index

    for section_text in sections:
        # Estimate tokens (word count * 1.3 as approximation)
        estimated_tokens = len(section_text.split()) * 1.3

        if estimated_tokens <= chunk_size:
            # Section fits in one chunk
            chunk = Chunk(
                text=section_text.strip(),
                metadata=metadata,
                chunk_index=current_index
            )
            chunks.append(chunk)
            current_index += 1
        else:
            # Section too large, split with overlap
            section_chunks = _split_with_overlap(
                text=section_text,
                chunk_size=chunk_size,
                overlap=overlap,
                metadata=metadata,
                start_index=current_index
            )
            chunks.extend(section_chunks)
            current_index += len(section_chunks)

    return chunks


def _split_by_sections(text: str) -> List[str]:
    """
    Split text by section boundaries.

    Section indicators:
    - Lines starting with numbers (e.g., "4.2.3 Title")
    - Double newlines (paragraph breaks)
    - Headers in ALL CAPS

    Returns:
        List of section texts
    """
    # Pattern for section headers
    section_pattern = r'(?=\n\d+(?:\.\d+)+\s+[A-Z])|(?=\n[A-Z][A-Z\s]{10,80}\n)'

    sections = re.split(section_pattern, text)

    # Filter out empty sections
    sections = [s.strip() for s in sections if s.strip()]

    # If no sections found, split by double newlines (paragraphs)
    if len(sections) <= 1:
        sections = re.split(r'\n\s*\n', text)
        sections = [s.strip() for s in sections if s.strip()]

    # If still one large block, return as-is
    if not sections:
        sections = [text]

    return sections


def _split_with_overlap(
    text: str,
    chunk_size: int,
    overlap: int,
    metadata: Metadata,
    start_index: int
) -> List[Chunk]:
    """
    Split large text into chunks with overlap.

    Uses sliding window approach:
    - Window size = chunk_size tokens
    - Step size = chunk_size - overlap tokens
    - Tries to break at sentence boundaries

    Args:
        text: Text to chunk
        chunk_size: Maximum tokens per chunk
        overlap: Overlap in tokens
        metadata: Metadata to attach
        start_index: Starting chunk index

    Returns:
        List of overlapping chunks
    """
    # Split into sentences
    sentences = _split_into_sentences(text)

    chunks = []
    current_chunk_words = []
    current_index = start_index

    for sentence in sentences:
        sentence_words = sentence.split()
        estimated_tokens = len(sentence_words) * 1.3

        current_tokens = len(current_chunk_words) * 1.3

        if current_tokens + estimated_tokens > chunk_size and current_chunk_words:
            # Create chunk from accumulated sentences
            chunk_text = ' '.join(current_chunk_words)
            chunk = Chunk(
                text=chunk_text.strip(),
                metadata=metadata,
                chunk_index=current_index
            )
            chunks.append(chunk)
            current_index += 1

            # Keep overlap words for next chunk
            overlap_word_count = int(overlap / 1.3)  # Convert tokens to words
            if overlap_word_count > 0:
                current_chunk_words = current_chunk_words[-overlap_word_count:]
            else:
                current_chunk_words = []

        current_chunk_words.extend(sentence_words)

    # Add final chunk if any text remains
    if current_chunk_words:
        chunk_text = ' '.join(current_chunk_words)
        chunk = Chunk(
            text=chunk_text.strip(),
            metadata=metadata,
            chunk_index=current_index
        )
        chunks.append(chunk)

    return chunks


def _split_into_sentences(text: str) -> List[str]:
    """
    Split text into sentences.

    Uses regex to split on:
    - Period followed by space and capital letter
    - Question mark or exclamation mark
    - Newlines

    Args:
        text: Text to split

    Returns:
        List of sentences
    """
    # Pattern for sentence boundaries
    sentence_pattern = r'(?<=[.!?])\s+(?=[A-Z])|(?<=\n)'

    sentences = re.split(sentence_pattern, text)

    # Filter and clean
    sentences = [s.strip() for s in sentences if s.strip()]

    return sentences


def get_chunk_statistics(chunks: List[Chunk]) -> dict:
    """
    Calculate statistics about chunks.

    Args:
        chunks: List of Chunk objects

    Returns:
        Dictionary with statistics:
        - total_chunks: Number of chunks
        - total_chars: Total characters
        - avg_chunk_size: Average chunk size in characters
        - min_chunk_size: Minimum chunk size
        - max_chunk_size: Maximum chunk size
        - unique_pages: Number of unique source pages
    """
    if not chunks:
        return {
            "total_chunks": 0,
            "total_chars": 0,
            "avg_chunk_size": 0,
            "min_chunk_size": 0,
            "max_chunk_size": 0,
            "unique_pages": 0
        }

    chunk_sizes = [len(c.text) for c in chunks]
    unique_pages = len(set(c.metadata.page for c in chunks))

    stats = {
        "total_chunks": len(chunks),
        "total_chars": sum(chunk_sizes),
        "avg_chunk_size": sum(chunk_sizes) / len(chunks),
        "min_chunk_size": min(chunk_sizes),
        "max_chunk_size": max(chunk_sizes),
        "unique_pages": unique_pages
    }

    logger.info(
        f"Chunk statistics: {stats['total_chunks']} chunks, "
        f"avg size {stats['avg_chunk_size']:.0f} chars, "
        f"from {stats['unique_pages']} pages"
    )

    return stats
