#!/usr/bin/env python3
"""
PDF ingestion script for VISA Dispute Resolution MCP.

Orchestrates the complete PDF processing pipeline:
1. Extract text from PDF
2. Parse metadata
3. Chunk text
4. Generate embeddings
5. Index in ChromaDB

Usage:
    python scripts/ingest_pdf.py --pdf_path data/pdfs/visa_dispute_rules.pdf --pdf_version v2023.4

    # With custom parameters
    python scripts/ingest_pdf.py \\
        --pdf_path data/pdfs/visa_rules.pdf \\
        --pdf_version v2023.4 \\
        --output_dir data/chroma_db \\
        --chunk_size 600 \\
        --chunk_overlap 75 \\
        --batch_size 64

    # Dry run (extract and parse only, don't index)
    python scripts/ingest_pdf.py --pdf_path data/pdfs/visa_rules.pdf --pdf_version v2023.4 --dry_run
"""

import argparse
import logging
import sys
import time
from pathlib import Path
from tqdm import tqdm

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.pdf_processor.extractor import extract_text_with_pages, PDFExtractionError
from src.pdf_processor.metadata_parser import extract_metadata_bulk
from src.pdf_processor.chunker import chunk_text, get_chunk_statistics
from src.pdf_processor.indexer import index_chunks, IndexingError
from src.config import (
    CHROMA_DB_DIR,
    CHROMA_COLLECTION_NAME,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
    EMBEDDING_BATCH_SIZE,
    PDF_VERSION
)


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('logs/ingest.log', mode='a')
    ]
)
logger = logging.getLogger(__name__)


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Ingest VISA PDF into ChromaDB vector index",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    parser.add_argument(
        '--pdf_path',
        type=str,
        required=True,
        help="Path to VISA PDF file"
    )

    parser.add_argument(
        '--pdf_version',
        type=str,
        default=PDF_VERSION,
        help=f"PDF version identifier (default: {PDF_VERSION})"
    )

    parser.add_argument(
        '--output_dir',
        type=str,
        default=str(CHROMA_DB_DIR),
        help=f"ChromaDB storage directory (default: {CHROMA_DB_DIR})"
    )

    parser.add_argument(
        '--collection_name',
        type=str,
        default=None,
        help=f"Collection name (default: auto-generated from PDF version)"
    )

    parser.add_argument(
        '--chunk_size',
        type=int,
        default=CHUNK_SIZE,
        help=f"Maximum tokens per chunk (default: {CHUNK_SIZE})"
    )

    parser.add_argument(
        '--chunk_overlap',
        type=int,
        default=CHUNK_OVERLAP,
        help=f"Overlap tokens between chunks (default: {CHUNK_OVERLAP})"
    )

    parser.add_argument(
        '--batch_size',
        type=int,
        default=EMBEDDING_BATCH_SIZE,
        help=f"Embedding batch size (default: {EMBEDDING_BATCH_SIZE})"
    )

    parser.add_argument(
        '--effective_date',
        type=str,
        default="",
        help="Default effective date if not found in PDF (format: YYYY-MM-DD)"
    )

    parser.add_argument(
        '--backend',
        type=str,
        choices=['auto', 'pdfplumber', 'pypdf'],
        default='auto',
        help="PDF extraction backend (default: auto)"
    )

    parser.add_argument(
        '--dry_run',
        action='store_true',
        help="Extract and parse only, don't index (for testing)"
    )

    parser.add_argument(
        '--force',
        action='store_true',
        help="Overwrite existing collection if it exists"
    )

    return parser.parse_args()


def main():
    """Main ingestion pipeline."""
    args = parse_args()

    # Ensure logs directory exists
    Path('logs').mkdir(exist_ok=True)

    logger.info("=" * 80)
    logger.info("VISA PDF Ingestion Pipeline")
    logger.info("=" * 80)
    logger.info(f"PDF: {args.pdf_path}")
    logger.info(f"Version: {args.pdf_version}")
    logger.info(f"Output: {args.output_dir}")
    logger.info(f"Dry run: {args.dry_run}")
    logger.info("=" * 80)

    start_time = time.time()

    try:
        # Step 1: Extract text from PDF
        logger.info("\n[1/5] Extracting text from PDF...")
        pages = extract_text_with_pages(args.pdf_path, backend=args.backend)
        logger.info(f"✓ Extracted {len(pages)} pages")

        # Step 2: Parse metadata
        logger.info("\n[2/5] Parsing metadata...")
        metadatas = extract_metadata_bulk(
            pages=pages,
            pdf_version=args.pdf_version,
            effective_date=args.effective_date
        )
        logger.info(f"✓ Parsed metadata for {len(metadatas)} pages")

        # Step 3: Chunk text
        logger.info(f"\n[3/5] Chunking text (size={args.chunk_size}, overlap={args.chunk_overlap})...")
        chunks = chunk_text(
            pages=pages,
            metadatas=metadatas,
            chunk_size=args.chunk_size,
            overlap=args.chunk_overlap
        )
        logger.info(f"✓ Created {len(chunks)} chunks")

        # Show statistics
        stats = get_chunk_statistics(chunks)
        logger.info(f"  Total chars: {stats['total_chars']:,}")
        logger.info(f"  Avg chunk size: {stats['avg_chunk_size']:.0f} chars")
        logger.info(f"  Min/Max: {stats['min_chunk_size']}/{stats['max_chunk_size']} chars")

        if args.dry_run:
            logger.info("\n✓ DRY RUN COMPLETE - No indexing performed")
            logger.info("=" * 80)
            return

        # Step 4: Determine collection name
        collection_name = args.collection_name or f"visa_dispute_rules_{args.pdf_version.replace('.', '_')}"
        logger.info(f"\n[4/5] Preparing collection: {collection_name}")

        # Check if collection exists
        from src.pdf_processor.indexer import list_collections, delete_collection

        existing_collections = list_collections(args.output_dir)
        if collection_name in existing_collections:
            if args.force:
                logger.warning(f"Deleting existing collection: {collection_name}")
                delete_collection(collection_name, args.output_dir)
            else:
                logger.error(f"Collection '{collection_name}' already exists. Use --force to overwrite.")
                sys.exit(1)

        # Step 5: Index in ChromaDB
        logger.info(f"\n[5/5] Indexing {len(chunks)} chunks in ChromaDB...")
        logger.info(f"  Batch size: {args.batch_size}")

        collection = index_chunks(
            chunks=chunks,
            collection_name=collection_name,
            chroma_db_path=args.output_dir,
            batch_size=args.batch_size
        )

        logger.info(f"✓ Indexed {collection.count()} chunks")

    except PDFExtractionError as e:
        logger.error(f"PDF extraction failed: {e}")
        sys.exit(1)
    except IndexingError as e:
        logger.error(f"Indexing failed: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        logger.warning("\nIngestion interrupted by user")
        sys.exit(130)
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        sys.exit(1)

    # Summary
    elapsed_time = time.time() - start_time
    logger.info("\n" + "=" * 80)
    logger.info("INGESTION COMPLETE")
    logger.info("=" * 80)
    logger.info(f"✓ Processed: {len(pages)} pages → {len(chunks)} chunks")
    logger.info(f"✓ Collection: {collection_name}")
    logger.info(f"✓ Location: {args.output_dir}")
    logger.info(f"✓ Time: {elapsed_time:.1f}s ({len(chunks)/elapsed_time:.1f} chunks/sec)")
    logger.info("=" * 80)

    # Next steps
    logger.info("\nNext steps:")
    logger.info(f"  1. Test search: python scripts/test_search.py --collection {collection_name}")
    logger.info(f"  2. Start MCP server: python -m src.server")
    logger.info("")


if __name__ == "__main__":
    main()
