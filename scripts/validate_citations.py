#!/usr/bin/env python3
"""
Citation validation script for ChromaDB indexed chunks.

Validates that chunk metadata (page, section) correctly references the source PDF.

Usage:
    python scripts/validate_citations.py
    python scripts/validate_citations.py --collection visa_dispute_rules_v2023_4
    python scripts/validate_citations.py --pdf_path data/pdfs/visa_dispute_rules.pdf
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.pdf_processor.indexer import get_collection
from src.pdf_processor.extractor import extract_text_with_pages
from src.config import CHROMA_COLLECTION_NAME, CHROMA_DB_DIR, PDF_DIR


def validate_citations(collection_name=None, pdf_path=None, sample_size=None):
    """
    Validate that chunk citations match source PDF.
    
    Args:
        collection_name: ChromaDB collection name
        pdf_path: Path to source PDF
        sample_size: Number of chunks to validate (None = all)
    """
    collection_name = collection_name or CHROMA_COLLECTION_NAME
    
    print("=" * 80)
    print("CITATION VALIDATION")
    print("=" * 80)
    print(f"Collection: {collection_name}")
    
    # Get collection
    try:
        collection = get_collection(collection_name, str(CHROMA_DB_DIR))
        total_chunks = collection.count()
        print(f"Total chunks: {total_chunks}")
    except Exception as e:
        print(f"Error loading collection: {e}")
        return False
    
    # Get all chunks
    results = collection.get(include=["documents", "metadatas"])
    
    if not results or not results['ids']:
        print("No chunks found in collection")
        return False
    
    # Limit sample size if specified
    if sample_size:
        sample_size = min(sample_size, len(results['ids']))
        print(f"Validating sample of {sample_size} chunks...")
    else:
        sample_size = len(results['ids'])
        print(f"Validating all {sample_size} chunks...")
    
    # Load PDF if path provided
    pdf_pages = None
    if pdf_path:
        print(f"\nLoading PDF: {pdf_path}")
        try:
            pdf_pages = extract_text_with_pages(pdf_path)
            print(f"Loaded {len(pdf_pages)} pages from PDF")
        except Exception as e:
            print(f"Warning: Could not load PDF: {e}")
    
    # Validate chunks
    print("\nValidating chunks...")
    validated = 0
    failed = 0
    failures = []
    
    for i in range(sample_size):
        chunk_id = results['ids'][i]
        text = results['documents'][i]
        metadata = results['metadatas'][i]
        
        page = metadata.get('page')
        section = metadata.get('section', '')
        reason_code = metadata.get('reason_code', '')
        
        # Basic metadata validation
        if not page or page < 1:
            failed += 1
            failures.append({
                'chunk_id': chunk_id,
                'reason': 'Invalid page number',
                'page': page
            })
            continue
        
        # Validate against PDF if available
        if pdf_pages:
            if page > len(pdf_pages):
                failed += 1
                failures.append({
                    'chunk_id': chunk_id,
                    'reason': f'Page {page} exceeds PDF length ({len(pdf_pages)})',
                    'page': page
                })
                continue
            
            # Check if chunk text appears in claimed page
            page_text = pdf_pages[page - 1].text
            
            # Use first 100 chars of chunk for matching
            chunk_sample = text[:100].strip()
            
            if chunk_sample not in page_text:
                # Try with normalized whitespace
                chunk_normalized = ' '.join(chunk_sample.split())
                page_normalized = ' '.join(page_text.split())
                
                if chunk_normalized not in page_normalized:
                    failed += 1
                    failures.append({
                        'chunk_id': chunk_id,
                        'reason': f'Chunk text not found on page {page}',
                        'page': page,
                        'section': section,
                        'text_preview': chunk_sample[:50]
                    })
                    continue
        
        validated += 1
        
        # Progress indicator
        if (i + 1) % 10 == 0:
            print(f"  Validated {i + 1}/{sample_size} chunks...")
    
    # Report results
    print("\n" + "=" * 80)
    print("VALIDATION RESULTS")
    print("=" * 80)
    print(f"Total validated: {validated}/{sample_size}")
    print(f"Failed: {failed}/{sample_size}")
    
    if failed > 0:
        success_rate = (validated / sample_size) * 100
        print(f"Success rate: {success_rate:.1f}%")
        
        print(f"\nFailures ({min(10, len(failures))} shown):")
        for failure in failures[:10]:
            print(f"  - Chunk {failure['chunk_id']}: {failure['reason']}")
            if 'text_preview' in failure:
                print(f"    Preview: {failure['text_preview']}...")
    else:
        print("All chunks validated successfully!")
    
    return failed == 0


def parse_args():
    parser = argparse.ArgumentParser(description="Validate chunk citations")
    
    parser.add_argument(
        '--collection',
        type=str,
        help="Collection name"
    )
    
    parser.add_argument(
        '--pdf_path',
        type=str,
        help="Path to source PDF"
    )
    
    parser.add_argument(
        '--sample',
        type=int,
        help="Number of chunks to validate (default: all)"
    )
    
    return parser.parse_args()


def main():
    args = parse_args()
    
    success = validate_citations(
        collection_name=args.collection,
        pdf_path=args.pdf_path,
        sample_size=args.sample
    )
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
