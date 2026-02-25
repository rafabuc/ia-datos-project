# ChromaDB Data Model - VISA Dispute Rules

## Overview

This document describes the ChromaDB schema used for storing and querying VISA dispute resolution rules.

## Collection Structure

### Collection Name Format
```
visa_dispute_rules_{version}
```

Example: `visa_dispute_rules_v2023_4`

### Collection Metadata
- **Description**: VISA dispute rules vector index
- **Embedding Model**: `all-MiniLM-L6-v2` (384 dimensions)
- **Distance Metric**: Cosine similarity

## Document Schema

### Chunk Structure

Each document in ChromaDB represents a text chunk from the VISA PDF with associated metadata.

```python
{
    "id": str,           # Unique chunk identifier (format: "chunk_{index}")
    "document": str,     # Chunk text content (500 tokens avg with 50 token overlap)
    "embedding": List[float],  # 384-dimensional vector from sentence-transformers
    "metadata": {
        "section": str,         # Section number (e.g., "4.2.3", "")
        "page": int,            # Page number (1-indexed)
        "reason_code": str,     # VISA reason code (e.g., "10.4", "")
        "title": str,           # Section title (e.g., "Other Fraud", "")
        "effective_date": str,  # Rule effective date (ISO 8601 or "")
        "pdf_version": str,     # Source PDF version (e.g., "v2023.4")
        "chunk_index": int      # Sequential chunk number
    }
}
```

### Field Specifications

| Field | Type | Required | Description | Example |
|-------|------|----------|-------------|---------|
| `id` | string | Yes | Unique identifier | `"chunk_42"` |
| `document` | string | Yes | Chunk text (min 1 char) | `"3 Dispute Conditions\nCondition 10.4..."` |
| `embedding` | float[] | Yes | 384-dim vector | `[0.123, -0.456, ...]` |
| `metadata.section` | string | No | Section number | `"4.2.3"` or `""` |
| `metadata.page` | int | Yes | Page number (≥1) | `26` |
| `metadata.reason_code` | string | No | Reason code | `"10.4"` or `""` |
| `metadata.title` | string | No | Section title | `"Other Fraud"` or `""` |
| `metadata.effective_date` | string | No | Effective date | `"2023-04-15"` or `""` |
| `metadata.pdf_version` | string | Yes | PDF version | `"v2023.4"` |
| `metadata.chunk_index` | int | Yes | Chunk sequence | `42` |

### Metadata Field Details

#### `section`
- **Format**: Numeric hierarchy (e.g., "4.2.3", "10.1")
- **Extraction**: Regex pattern matching from PDF text
- **Empty if**: Section not detected in chunk

#### `reason_code`
- **Format**: `XX.X` or `XX.XX` (e.g., "10.4", "13.11")
- **Validation**: Regex `^\d{2}\.\d{1,2}$`
- **Extraction**: Context-aware pattern matching
- **Empty if**: No reason code found in chunk

#### `title`
- **Format**: Free text (typically ALL CAPS or Title Case)
- **Extraction**: First 10 lines, capitalized headings
- **Examples**: "OTHER FRAUD", "Authorization Issues"
- **Empty if**: No title detected

#### `effective_date`
- **Format**: ISO 8601 (YYYY-MM-DD) or original format
- **Extraction**: Date pattern matching and normalization
- **Empty if**: No date found

## Example Chunk

```json
{
    "id": "chunk_26",
    "document": "3 Dispute Conditions\nCondition 10.4\nOther Fraud – Card-Absent Environment\nYour card processor has notified you that a cardholder is disputing a transaction...",
    "embedding": [0.0234, -0.1456, 0.0892, ...],
    "metadata": {
        "section": "",
        "page": 26,
        "reason_code": "10.4",
        "title": "Other Fraud – Card-Absent Environment",
        "effective_date": "2023-04-15",
        "pdf_version": "v2023.4",
        "chunk_index": 26
    }
}
```

## Query Patterns

### 1. Exact Reason Code Lookup

```python
from src.rules_engine.search import search_rules

# Exact match by reason code
results, search_type = search_rules(
    query="Reason code 10.4",
    reason_code="10.4",
    limit=10
)
# Returns: exact match results with 100% confidence
# search_type: "exact"
```

**ChromaDB Query**:
```python
collection.get(
    where={"reason_code": "10.4"},
    limit=10,
    include=["documents", "metadatas"]
)
```

### 2. Semantic Search

```python
# Semantic similarity search
results, search_type = search_rules(
    query="fraudulent card-not-present transaction",
    reason_code=None,
    limit=10
)
# Returns: semantically similar chunks with confidence scores
# search_type: "semantic"
```

**ChromaDB Query**:
```python
# Embed query using sentence-transformers
query_embedding = model.encode([query])[0].tolist()

# Query by similarity
collection.query(
    query_embeddings=[query_embedding],
    n_results=10,
    include=["documents", "metadatas", "distances"]
)
```

### 3. Hybrid Search

```python
# Try exact first, fall back to semantic
results, search_type = search_rules(
    query="authorization issues",
    reason_code="99.9",  # Non-existent code
    limit=10
)
# Returns: semantic results (exact failed)
# search_type: "hybrid"
```

### 4. Filtered Semantic Search (Future)

```python
# Semantic search within specific section
collection.query(
    query_embeddings=[embedding],
    n_results=10,
    where={"section": {"$regex": "^4\\..*"}},  # Section 4.x
    include=["documents", "metadatas", "distances"]
)
```

## Indexing Strategy

### Primary Indexes

1. **Vector Index** (default): Cosine similarity on embeddings
2. **Metadata Index**: `reason_code` field for exact lookups

### Query Performance

- **Exact lookup**: O(1) with metadata index (~10ms)
- **Semantic search**: O(n) with HNSW approximation (~100ms for 74 chunks)
- **Hybrid search**: Sequential (exact first, semantic fallback) (~110ms worst case)

## Statistics (Current Dataset)

From collection `visa_dispute_rules_v2023_4`:

```
Total chunks: 74
Unique reason codes: 24
Unique sections: 47
Unique pages: 67
Source: visa_dispute_rules.pdf (67 pages)
Chunk size: avg 500 tokens, 50 token overlap
Indexing time: 38.1s (1.9 chunks/sec)
```

### Reason Code Distribution

Common reason codes found:
- 10.1, 10.2, 10.3, 10.4, 10.5 (Fraud)
- 11.1, 11.2, 11.3 (Authorization)
- 12.1, 12.2, 12.3 (Processing Errors)
- 13.1, 13.2 (Consumer Disputes)

## Data Quality

### Validation

Citation validation script: `scripts/validate_citations.py`

```bash
python scripts/validate_citations.py \
    --collection visa_dispute_rules_v2023_4 \
    --pdf_path data/pdfs/visa_dispute_rules.pdf
```

### Known Limitations

1. **Empty metadata**: Some chunks may have empty `section`, `reason_code`, or `title` if extraction patterns don't match
2. **Chunking boundaries**: Chunks may split mid-sentence for very long sections
3. **OCR quality**: Depends on source PDF text quality (pdfplumber extraction)

## Schema Evolution

### Version History

- **v1.0** (2026-02-24): Initial schema with 7 metadata fields
  - Fields: section, page, reason_code, title, effective_date, pdf_version, chunk_index

### Future Enhancements

Potential schema additions:
- `confidence_extraction`: Metadata extraction confidence scores
- `chunk_type`: Distinguish rule text vs table vs diagram
- `related_codes`: Cross-references to other reason codes
- `language`: Multi-language support
- `region`: Regional rule variations

## Usage in MCP Tools

### search_visa_rules Tool

The `search_visa_rules` MCP tool uses this schema to:

1. Accept queries with optional `reason_code` filter
2. Perform exact, semantic, or hybrid search
3. Return results with:
   - `rule_code`: From `metadata.reason_code` or `metadata.section`
   - `section`: From `metadata.section`
   - `page`: From `metadata.page`
   - `rule_text`: From `document`
   - `effective_date`: From `metadata.effective_date`
   - `pdf_version`: From `metadata.pdf_version`
   - `confidence_score`: Computed from ChromaDB distance

### Example Tool Response

```json
{
    "rules": [
        {
            "rule_code": "10.4",
            "section": "",
            "page": 26,
            "rule_text": "3 Dispute Conditions\nCondition 10.4...",
            "effective_date": "2023-04-15",
            "pdf_version": "v2023.4",
            "confidence_score": 100
        }
    ],
    "query_time_ms": 125,
    "total_results": 1,
    "search_type": "exact",
    "error": null
}
```

## Maintenance

### Re-indexing

To update the index with a new PDF version:

```bash
# 1. Ingest new PDF
python scripts/ingest_pdf.py \
    --pdf_path data/pdfs/visa_rules_v2024_1.pdf \
    --pdf_version v2024.1

# 2. Validate citations
python scripts/validate_citations.py \
    --collection visa_dispute_rules_v2024_1 \
    --pdf_path data/pdfs/visa_rules_v2024_1.pdf

# 3. Update config
# Edit src/config.py: PDF_VERSION = "v2024.1"
```

### Backup

ChromaDB data location: `data/chroma_db/`

```bash
# Backup
tar -czf chroma_backup_$(date +%Y%m%d).tar.gz data/chroma_db/

# Restore
tar -xzf chroma_backup_20260224.tar.gz
```

## References

- ChromaDB Documentation: https://docs.trychroma.com/
- Sentence Transformers: https://www.sbert.net/
- VISA Dispute Rules: (confidential)
