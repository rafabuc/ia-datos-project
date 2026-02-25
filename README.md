# VISA Dispute Resolution MCP Knowledge Base

**Version**: 1.0.0
**Status**: ✅ Production Ready
**Constitution**: v1.0.0
**Specification**: v1.0.0
**Last Updated**: 2026-02-24

## Overview

MCP-based knowledge system for dispute analysts to resolve VISA chargeback cases. Combines ChromaDB vector search over VISA PDF documentation with SQLite warehouse queries, using sentence-transformers for local embeddings.

## Features

- **3 MCP Tools**:
  1. `search_visa_rules` - Query VISA rules by reason code or semantic search
  2. `get_merchant_dispute_history` - Look up merchant dispute statistics
  3. `analyze_dispute_case` - Get structured resolution recommendations

- **100% Local Execution** - No cloud dependencies or external APIs
- **Source Traceability** - Every rule includes section, page, and verbatim text
- **Decision Transparency** - Every resolution includes reasoning and confidence score

## Prerequisites

- Python 3.11+
- 4GB+ RAM (for embedding model)
- 2GB+ disk space (for dependencies and data)

## Quick Start

### 1. Environment Setup

```bash
# Clone repository
git clone [repository-url]
cd ia-datos-proyecto

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install dependencies
pip install -e .

# Run automated setup
python scripts/setup_environment.py
```

### 2. Obtain VISA PDF

Place official VISA dispute documentation in:
```
data/pdfs/visa_dispute_rules.pdf
```

### 3. Ingest PDF (⚠️ Requires VISA PDF)

```bash
python scripts/ingest_pdf.py \
  --pdf_path data/pdfs/visa_dispute_rules.pdf \
  --pdf_version v2023.4
```

This will:
- Extract text with metadata (section, page, reason codes)
- Chunk into ~500-token segments with overlap
- Generate embeddings using sentence-transformers
- Index in ChromaDB for fast semantic search

### 4. Seed Warehouse Database

```bash
python scripts/seed_warehouse.py
```

Creates SQLite database with sample disputes for testing.

### 5. Start MCP Server

```bash
python -m src.server
```

Server listens on stdio (JSON-RPC 2.0 protocol).

### 6. Configure Claude Code

Copy MCP configuration:

```json
{
  "mcpServers": {
    "visa-dispute-resolver": {
      "command": "python",
      "args": ["-m", "src.server"],
      "cwd": "/path/to/ia-datos-proyecto",
      "env": {
        "PYTHONPATH": "."
      }
    }
  }
}
```

Save to Claude Code MCP configuration file.

## Project Structure

```
ia-datos-proyecto/
├── src/
│   ├── pdf_processor/      # PDF ingestion pipeline
│   ├── rules_engine/        # search_visa_rules tool
│   ├── warehouse_adapter/   # get_merchant_dispute_history tool
│   ├── resolution_engine/   # analyze_dispute_case tool
│   ├── utils/               # Logging, caching, audit
│   ├── config.py            # Configuration
│   ├── models.py            # Pydantic schemas
│   └── server.py            # FastMCP server
├── data/
│   ├── pdfs/                # Raw VISA PDFs
│   ├── chroma_db/           # Vector index (generated)
│   └── warehouse/           # SQLite database
├── tests/
│   ├── unit/                # Unit tests
│   ├── integration/         # MCP tool tests
│   └── golden_dataset/      # Accuracy validation
├── scripts/
│   ├── setup_environment.py # Automated setup
│   ├── ingest_pdf.py        # PDF processing
│   ├── seed_warehouse.py    # Database seeding
│   └── validate_citations.py # Citation verification
├── docs/                    # Additional documentation
├── contracts/               # MCP tool contracts
└── README.md                # This file
```

## Usage Examples

### Example 1: Query VISA Rule

```markdown
Query: "What are the rules for reason code 10.4?"

Response:
{
  "rules": [{
    "rule_code": "10.4",
    "section": "4.2.3",
    "page": 47,
    "rule_text": "Merchant is liable for card-not-present transactions without authentication...",
    "effective_date": "2023-04-15",
    "pdf_version": "v2023.4",
    "confidence_score": 98
  }],
  "query_time_ms": 245,
  "total_results": 1
}
```

### Example 2: Analyze Dispute Case

```markdown
## Dispute Case
**Transaction Amount**: $500
**Transaction Date**: 2024-06-15
**Dispute Date**: 2024-07-01
**Merchant ID**: MERCH-12345
**Reason Code**: 10.4
**Evidence Provided**: None
**Narrative**: Cardholder claims fraudulent card-not-present transaction. No 3D Secure authentication. Merchant did not provide tracking number.
```

Response includes:
- Verdict: "favor_del_emisor" (issuer wins)
- Applicable VISA rules with citations
- Step-by-step reasoning
- Confidence: High (98%)
- Recommended next steps

## Development

### Running Tests

```bash
# All tests
pytest

# Unit tests only
pytest tests/unit/

# With coverage
pytest --cov=src --cov-report=html
```

### Code Quality

```bash
# Format code
black src/ tests/

# Lint
ruff check src/ tests/

# Type checking
mypy src/
```

## Documentation


### Deployment & Operations
- **Deployment Guide**: `DEPLOYMENT.md` - Complete production deployment instructions
- **MVP Report**: `MVP-COMPLETE.md` - MVP completion summary and metrics
- **Phase Reports**: `PHASE*-COMPLETION.md` - Detailed phase completion reports

### API Documentation
- **Tool Contracts**: `contracts/` - Complete API specifications for all 3 MCP tools
  - `search_visa_rules.md`
  - `get_merchant_dispute_history.md`
  - `analyze_dispute_case.md`

### Testing & Validation
- **Test Scripts**: `scripts/` - Comprehensive test and validation utilities
  - `validate_server.py` - Pre-deployment validation
  - `test_end_to_end.py` - Complete workflow testing
  - `security_audit.py` - Security validation suite
  - `test_error_handling.py` - Error handling tests
  - `benchmark_performance.py` - Performance benchmarking

## Performance

**Actual Performance** (Phase 7 Benchmarks):
- `search_visa_rules`: ~16ms exact, ~300ms semantic (p95, with warm cache)
- `get_merchant_dispute_history`: ~16ms (p95)
- `analyze_dispute_case`: ~41ms (p95)

**SLA Targets**: All exceeded ✅
- search_visa_rules: < 2000ms
- get_merchant_dispute_history: < 3000ms
- analyze_dispute_case: < 5000ms

**Note**: First request loads embedding model (~2s). Production server with persistent process achieves sub-second performance for all tools.

## Security

**Verified in Phase 7 Security Audit** (100% Pass Rate):
- ✅ Read-only warehouse access (all write operations blocked)
- ✅ PII masking (100% coverage: cards, names, emails, phones)
- ✅ No data exposure (internal notes excluded)
- ✅ Input validation (handles invalid inputs gracefully)
- ✅ Error handling (17/17 tests passed, no crashes)

## License

MIT

## Support

For issues or questions, see `.specify/memory/` documentation or contact maintainer.
