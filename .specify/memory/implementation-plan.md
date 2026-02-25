# Implementation Plan: VISA Dispute Resolution MCP Knowledge Base

**Branch**: `001-visa-dispute-resolution-mcp` | **Date**: 2026-02-23 | **Spec**: `.specify/memory/specification.md`
**Constitution Version**: 1.0.0 | **Specification Version**: 1.0.0

## Summary

Build a fully local MCP-based knowledge system using FastMCP that exposes three tools (`search_visa_rules`, `get_merchant_dispute_history`, `analyze_dispute_case`) to help dispute analysts resolve VISA chargeback cases. The system combines ChromaDB vector search over VISA PDF documentation with SQLite warehouse queries, using sentence-transformers for local embeddings and no external API dependencies.

**Technical Approach**:
- FastMCP server with 3 MCP tools exposed via JSON-RPC 2.0
- PDF processing pipeline: pypdf/pdfplumber → chunking → sentence-transformers embeddings → ChromaDB indexing
- SQLite warehouse with disputes table (merchant_id, case_id, reason_code, amount, resolution, date)
- `analyze_dispute_case` orchestrates calls to other tools for integrated dispute resolution
- Claude Code as MCP client for testing and demonstration
- 100% local execution, no cloud dependencies

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**:
- FastMCP (`mcp[fastmcp]`) - MCP server framework
- ChromaDB - Local vector database for semantic search
- sentence-transformers (`all-MiniLM-L6-v2`) - Local embedding model
- pypdf or pdfplumber - PDF text extraction
- SQLite (stdlib) - Warehouse database
- pytest - Testing framework

**Storage**:
- ChromaDB persistent directory for VISA rule embeddings
- SQLite database file (disputes.db) for warehouse
- Raw VISA PDF(s) in `data/pdfs/` directory (version-controlled)

**Testing**: pytest with fixtures for:
- Unit tests (90% coverage target)
- Integration tests (MCP tool end-to-end)
- Golden dataset tests (100+ VISA rule queries)

**Target Platform**: Linux/macOS/Windows (Python cross-platform)

**Project Type**: MCP Server (library exposing tools via Model Context Protocol)

**Performance Goals**:
- `search_visa_rules`: < 2s for semantic search (p95)
- `get_merchant_dispute_history`: < 3s for typical queries (p95)
- `analyze_dispute_case`: < 5s for full resolution (p95)
- ChromaDB vector search: < 500ms for similarity query

**Constraints**:
- 100% local execution (no OpenAI API, no cloud services)
- Read-only warehouse access (SQLite opened with read-only flag)
- PDF embedding model must fit in memory (< 500MB model size)
- MCP protocol compliance (JSON-RPC 2.0, schema introspection)

**Scale/Scope**:
- VISA PDF: ~200-500 pages, ~1000-2000 rule chunks after processing
- Warehouse: 10K-100K dispute records (test scale)
- Concurrent queries: 10-50 simultaneous MCP tool calls
- Embedding dimension: 384 (all-MiniLM-L6-v2)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### NON-NEGOTIABLE Principles (Critical Gates)

✅ **Principle I: Accuracy and Reliability**
- Golden dataset with 100+ VISA rule queries required before deployment
- `search_visa_rules` must return explicit error for non-existent reason codes (no hallucination)
- Confidence thresholding: < 95% confidence triggers escalation in `analyze_dispute_case`
- **Implementation**: Validate retrieved chunks against source PDF (page/section verification)

✅ **Principle II: Source Traceability**
- Every rule result must include: section, page, rule_code, rule_text, effective_date, pdf_version
- **Implementation**: Store metadata with each ChromaDB document (section, page extracted during PDF processing)
- Automated test: Script validates all returned citations against source PDF

✅ **Principle VII: Decision Transparency**
- `analyze_dispute_case` output must include: verdict, applicable_rules (with citations), reasoning (step-by-step), confidence, limitations, next_steps
- **Implementation**: Structured JSON schema with all required fields enforced by Pydantic models

### Core Principles (Must Comply)

✅ **Principle III: Data Source Separation**
- `search_visa_rules` (ChromaDB) and `get_merchant_dispute_history` (SQLite) are separate tools
- No cross-source joins: `analyze_dispute_case` calls tools independently and merges results in-memory
- **Implementation**: Separate modules (`src/rules_engine/`, `src/warehouse_adapter/`)

✅ **Principle IV: MCP Protocol Compliance**
- FastMCP provides JSON-RPC 2.0 compliance out-of-box
- Tool schemas defined via FastMCP decorators (auto-generates JSON schemas)
- **Implementation**: Use `@mcp.tool()` decorator with type hints for automatic schema generation

✅ **Principle V: Security Constraints**
- SQLite opened with `uri=True, check_same_thread=False, isolation_level=None, readonly=True` (read-only mode)
- PII masking function for card numbers, names, emails (implemented in warehouse adapter)
- Audit logging: Log all tool calls with timestamp, tool_name, parameters (excluding PII)
- **Implementation**: Decorator-based audit logger, PII masking utility functions

✅ **Principle VI: Performance Standards**
- Caching: LRU cache for frequently accessed VISA rules (in-memory, 1000 entries)
- Timeout handling: 30s timeout on all tool calls (FastMCP supports timeout parameter)
- Monitoring: Metrics emitted via Python logging (structured JSON logs)
- **Implementation**: `functools.lru_cache`, timeout wrapper, logging with extra fields

### Compliance Status: ✅ ALL GATES PASSED

No complexity violations. All constitution requirements can be satisfied with chosen tech stack.

## Project Structure

### Documentation (this feature)

```text
.specify/memory/
├── constitution.md                    # Constitution v1.0.0
├── specification.md                   # Feature specification v1.0.0
├── constitution-compliance-checklist.md
├── project-summary.md
├── implementation-plan.md             # This file
└── (future) tasks.md                  # Generated by /speckit.tasks
```

### Source Code (repository root)

```text
visa-dispute-mcp/
├── src/
│   ├── __init__.py
│   ├── server.py                      # FastMCP server entry point, registers tools
│   ├── config.py                      # Configuration (paths, model names, thresholds)
│   ├── models.py                      # Pydantic models for tool inputs/outputs
│   │
│   ├── pdf_processor/                 # Phase 1: PDF ingestion pipeline
│   │   ├── __init__.py
│   │   ├── extractor.py               # PDF text extraction (pypdf/pdfplumber)
│   │   ├── chunker.py                 # Text chunking with overlap
│   │   ├── metadata_parser.py         # Extract section, page, reason codes
│   │   └── indexer.py                 # Embed + store in ChromaDB
│   │
│   ├── rules_engine/                  # Phase 2: search_visa_rules tool
│   │   ├── __init__.py
│   │   ├── search.py                  # Vector search + exact match logic
│   │   ├── validator.py               # Validate retrieved chunks (accuracy checks)
│   │   └── formatter.py               # Format results with traceability metadata
│   │
│   ├── warehouse_adapter/             # Phase 3: get_merchant_dispute_history tool
│   │   ├── __init__.py
│   │   ├── query.py                   # SQLite query builder (read-only)
│   │   ├── pii_masking.py             # PII masking functions
│   │   └── aggregator.py              # Calculate statistics (win rate, breakdown)
│   │
│   ├── resolution_engine/             # Phase 4: analyze_dispute_case tool
│   │   ├── __init__.py
│   │   ├── parser.py                  # Parse markdown case input
│   │   ├── analyzer.py                # Orchestrate rules + history + reasoning
│   │   ├── verdict_logic.py           # Apply rules to facts, determine verdict
│   │   └── recommendation.py          # Generate next steps
│   │
│   └── utils/
│       ├── __init__.py
│       ├── logging_config.py          # Structured logging setup
│       ├── audit.py                   # Audit logging decorator
│       └── cache.py                   # LRU cache utilities
│
├── data/
│   ├── pdfs/                          # Raw VISA PDF documentation
│   │   └── visa_dispute_rules_v2023.4.pdf
│   ├── chroma_db/                     # ChromaDB persistent directory (generated)
│   └── warehouse/
│       └── disputes.db                # SQLite database (seed data)
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py                    # Pytest fixtures (mock ChromaDB, SQLite)
│   │
│   ├── unit/                          # Unit tests (90% coverage target)
│   │   ├── test_pdf_processor.py
│   │   ├── test_rules_engine.py
│   │   ├── test_warehouse_adapter.py
│   │   ├── test_resolution_engine.py
│   │   └── test_pii_masking.py
│   │
│   ├── integration/                   # End-to-end MCP tool tests
│   │   ├── test_search_visa_rules.py
│   │   ├── test_get_merchant_history.py
│   │   └── test_analyze_dispute_case.py
│   │
│   └── golden_dataset/                # Accuracy validation tests
│       ├── test_golden_rules.py       # 100+ known VISA rule queries
│       └── golden_queries.json        # Test data (reason code → expected result)
│
├── scripts/
│   ├── setup_environment.py           # Download models, initialize ChromaDB
│   ├── ingest_pdf.py                  # Run PDF processing pipeline
│   ├── seed_warehouse.py              # Populate SQLite with test data
│   └── validate_citations.py         # Verify all citations against source PDF
│
├── pyproject.toml                     # Project dependencies (PEP 621)
├── README.md                          # Quickstart, architecture overview
├── .env.example                       # Configuration template
└── .gitignore
```

**Structure Decision**: Single project layout with modular `src/` structure. Each of the three MCP tools maps to a dedicated module (rules_engine, warehouse_adapter, resolution_engine). PDF processing is a separate pipeline module since it runs offline (not part of MCP server runtime). This structure supports:
- Clear separation of concerns (Constitution Principle III)
- Independent testing of each tool
- Phased implementation (PDF pipeline → individual tools → orchestration)

## Complexity Tracking

No violations. This implementation adheres to all constitution principles without requiring exceptions.

## Implementation Phases

### Phase 0: Environment Setup & Research

**Duration**: 1 day
**Goal**: Validate tech stack, set up development environment, verify all dependencies work locally

**Tasks**:
1. Create virtual environment, install dependencies (`pip install mcp[fastmcp] chromadb sentence-transformers pypdf pytest`)
2. Verify sentence-transformers model (`all-MiniLM-L6-v2`) downloads and runs locally
3. Test ChromaDB embedded mode (create collection, add vectors, query)
4. Test FastMCP hello-world tool (ensure MCP server starts, Claude Code can connect)
5. Create SQLite test database with sample disputes table
6. Document baseline performance metrics (model load time, embedding speed, vector search latency)

**Deliverables**:
- `scripts/setup_environment.py` - Automated setup script
- `README.md` - Quickstart instructions
- `research.md` - Tech stack validation results, performance baselines

**Constitution Check**: Verify MCP protocol compliance (FastMCP JSON-RPC 2.0 output)

---

### Phase 1: PDF Processing Pipeline

**Duration**: 3 days
**Goal**: Ingest VISA PDF, extract text with metadata, chunk, embed, and index in ChromaDB

**Tasks**:
1. **Text Extraction** (`pdf_processor/extractor.py`):
   - Load PDF using pypdf or pdfplumber (choose based on PDF quality during research)
   - Extract text page-by-page with page numbers preserved
   - Handle tables, multi-column layouts (validate with VISA PDF structure)

2. **Metadata Parsing** (`pdf_processor/metadata_parser.py`):
   - Regex patterns to extract:
     - Section numbers (e.g., "Section 4.2.3")
     - Reason codes (e.g., "10.4", "13.1")
     - Rule titles/headings
   - Store effective date from PDF metadata or header
   - Validate: Spot-check 10 sections manually against PDF

3. **Chunking** (`pdf_processor/chunker.py`):
   - Split text into semantic chunks (~300-500 tokens each)
   - Use sliding window with 50-token overlap (preserve context across boundaries)
   - Each chunk inherits metadata from its source section
   - Strategy: Split on section boundaries first, then paragraph boundaries if section too large

4. **Embedding & Indexing** (`pdf_processor/indexer.py`):
   - Load `all-MiniLM-L6-v2` model from sentence-transformers
   - Embed all chunks (batch processing, 32 chunks per batch)
   - Store in ChromaDB with metadata: `{section, page, reason_code, chunk_text, pdf_version}`
   - Index reason codes separately for exact lookup (ChromaDB metadata filtering)

5. **Pipeline Script** (`scripts/ingest_pdf.py`):
   - CLI tool: `python scripts/ingest_pdf.py data/pdfs/visa_rules.pdf --output data/chroma_db`
   - Progress bar, error handling, dry-run mode
   - Output: ChromaDB collection with N documents, metadata statistics

**Tests**:
- Unit: Test chunker with sample text (verify overlap, chunk size)
- Unit: Test metadata parser with known section text
- Integration: Ingest 10-page PDF sample, verify ChromaDB contains expected chunks
- Validation: `scripts/validate_citations.py` - Verify all extracted metadata matches source PDF

**Deliverables**:
- `src/pdf_processor/` module (all components)
- `scripts/ingest_pdf.py` - Runnable pipeline
- `data/chroma_db/` - Indexed VISA rules (generated)
- `tests/unit/test_pdf_processor.py` - Unit tests
- `data-model.md` - Document ChromaDB schema, chunk structure

**Constitution Gates**:
- ✅ Principle II: Verify all chunks have complete metadata (section, page, reason_code, pdf_version)
- ✅ Principle I: Validate parsing accuracy on sample sections (manual review)

---

### Phase 2: `search_visa_rules` Tool

**Duration**: 2 days
**Goal**: Implement first MCP tool for querying VISA rules via semantic search or exact lookup

**Tasks**:
1. **Search Logic** (`rules_engine/search.py`):
   - Semantic search: Query ChromaDB with embedded query string, return top-k results (k=10)
   - Exact lookup: Filter ChromaDB by reason_code metadata (e.g., `where={"reason_code": "10.4"}`)
   - Hybrid mode: If reason code provided, exact match first; if not found, fall back to semantic search
   - Confidence scoring: Use ChromaDB similarity scores (0-1 scale, convert to 0-100 percentage)

2. **Validator** (`rules_engine/validator.py`):
   - Check retrieved chunks for completeness (all required metadata fields present)
   - Verify reason code format (regex: `\d{2}\.\d{1,2}`)
   - Flag low-confidence results (< 0.5 similarity) with warning

3. **Formatter** (`rules_engine/formatter.py`):
   - Transform ChromaDB results to specification-compliant output:
     ```python
     {
       "rule_code": "10.4",
       "section": "Section 4.2.3",
       "page": 47,
       "rule_text": "Verbatim chunk text...",
       "effective_date": "2023-04-15",
       "pdf_version": "v2023.4",
       "confidence_score": 95
     }
     ```
   - Handle errors: Return `{"error": "Reason code X not found", "results": []}`

4. **MCP Tool Registration** (`server.py`):
   - Define tool with FastMCP:
     ```python
     @mcp.tool()
     def search_visa_rules(query: str, reason_code: str = None, max_results: int = 10) -> dict:
         """Search VISA dispute rules by semantic query or exact reason code."""
         # Implementation calls rules_engine.search
     ```
   - Input validation: Pydantic models for parameters
   - Timeout: 2 seconds (FastMCP timeout parameter)

**Tests**:
- Unit: Test search logic with mock ChromaDB (known embeddings)
- Unit: Test formatter with sample ChromaDB results
- Integration: End-to-end MCP tool call (start server, invoke via MCP client, verify response schema)
- Golden dataset: Test with 20+ known reason codes, verify 100% retrieval accuracy

**Deliverables**:
- `src/rules_engine/` module
- `src/server.py` - Tool registered with FastMCP
- `tests/integration/test_search_visa_rules.py` - MCP tool tests
- `contracts/search_visa_rules.md` - Tool contract (input/output schemas, examples)

**Constitution Gates**:
- ✅ Principle I: Test explicit error for non-existent reason code (no hallucination)
- ✅ Principle II: Verify all results include complete source citation
- ✅ Principle IV: Validate MCP JSON-RPC 2.0 compliance (test with Claude Code)
- ✅ Principle VI: Measure latency (target < 2s p95)

---

### Phase 3: `get_merchant_dispute_history` Tool

**Duration**: 2 days
**Goal**: Implement warehouse query tool with PII masking and read-only enforcement

**Tasks**:
1. **Query Builder** (`warehouse_adapter/query.py`):
   - SQLite queries with parameterized inputs (prevent SQL injection)
   - Filters: `merchant_id`, `reason_code`, `date_range`, `verdict`
   - Aggregations:
     ```sql
     SELECT reason_code, COUNT(*) as count FROM disputes WHERE merchant_id = ? GROUP BY reason_code
     ```
   - Read-only enforcement: Open SQLite with `uri=True` and `?mode=ro` flag
   - Timeout: 3 seconds (use SQLite `timeout` parameter)

2. **PII Masking** (`warehouse_adapter/pii_masking.py`):
   - Functions:
     - `mask_card_number(card: str) -> str`: "1234567890123456" → "****3456"
     - `mask_name(name: str) -> str`: "John Smith" → "John S****"
     - `mask_email(email: str) -> str`: "john@example.com" → "j***@example.com"
   - Apply to all query results before returning

3. **Aggregator** (`warehouse_adapter/aggregator.py`):
   - Calculate statistics from query results:
     ```python
     {
       "total_disputes": 15,
       "breakdown_by_reason_code": {"10.4": 10, "13.1": 5},
       "verdict_distribution": {"issuer": 9, "acquirer": 6},
       "win_rate_issuer": 0.6,
       "average_amount": 250.0,
       "recent_cases": [...]  # Top 5 most recent
     }
     ```

4. **MCP Tool Registration** (`server.py`):
   ```python
   @mcp.tool()
   def get_merchant_dispute_history(merchant_id: str, reason_code: str = None, limit: int = 100) -> dict:
       """Retrieve historical dispute data for a merchant."""
       # Implementation calls warehouse_adapter
   ```

**Tests**:
- Unit: Test PII masking functions (various formats)
- Unit: Test aggregator with sample query results
- Unit: Test query builder generates correct SQL (parameterized)
- Integration: End-to-end MCP tool call with test SQLite database
- Security: Verify read-only mode (attempt write operation, expect failure)

**Deliverables**:
- `src/warehouse_adapter/` module
- `scripts/seed_warehouse.py` - Populate test database with sample disputes
- `tests/unit/test_pii_masking.py` - PII masking tests
- `tests/integration/test_get_merchant_history.py` - MCP tool tests
- `contracts/get_merchant_dispute_history.md` - Tool contract

**Constitution Gates**:
- ✅ Principle V: Verify read-only enforcement (automated test)
- ✅ Principle V: Verify 100% PII masking (automated test with sample data)
- ✅ Principle III: Confirm no cross-source queries (separate from ChromaDB)
- ✅ Principle VI: Measure latency (target < 3s p95)

---

### Phase 4: `analyze_dispute_case` Tool (Orchestration)

**Duration**: 3 days
**Goal**: Implement resolution orchestration tool that combines rules + history → structured recommendation

**Tasks**:
1. **Markdown Parser** (`resolution_engine/parser.py`):
   - Extract structured fields from markdown case description:
     - Transaction amount (regex: `\$?\d+(\.\d{2})?`)
     - Reason code (regex: `\d{2}\.\d{1,2}`)
     - Merchant ID (regex: `MERCH-\d+` or similar)
     - Evidence mentions (keywords: "tracking", "3DS", "signature", "receipt")
   - Validation: Return error if required fields missing (reason_code, amount)

2. **Analyzer** (`resolution_engine/analyzer.py`):
   - Orchestration logic:
     1. Parse markdown case → extract fields
     2. Call `search_visa_rules(reason_code=extracted_code)` → get applicable rules
     3. Optionally call `get_merchant_dispute_history(merchant_id=extracted_id)` → get context
     4. Pass rules + case facts + merchant context → verdict logic
     5. Generate reasoning, confidence, next steps

3. **Verdict Logic** (`resolution_engine/verdict_logic.py`):
   - Rule-based decision tree:
     - Match case facts against rule conditions (e.g., "CNP + no 3DS → merchant liable")
     - Handle multiple rules: prioritize by specificity, flag conflicts
     - Confidence calculation:
       - High (95%+): Single clear rule, all required evidence present
       - Medium (70-94%): Multiple rules apply, some evidence missing
       - Low (<70%): Conflicting rules or insufficient information → escalate
   - Output: `{"verdict": "favor_del_emisor", "confidence_score": 95, "rationale": [...]}`

4. **Recommendation Generator** (`resolution_engine/recommendation.py`):
   - Generate 3-5 actionable next steps based on verdict:
     - Issuer favor: ["Close case in favor of cardholder", "Document ruling in system", "Notify merchant"]
     - Acquirer favor: ["Reject chargeback", "Request cardholder to contact merchant", "Close case"]
     - Escalate: ["Request additional evidence", "Review with senior analyst", "Schedule merchant call"]
   - Contextual steps: Include merchant history notes if relevant

5. **MCP Tool Registration** (`server.py`):
   ```python
   @mcp.tool()
   def analyze_dispute_case(case_markdown: str) -> dict:
       """Analyze a dispute case and generate resolution recommendation."""
       # Implementation calls resolution_engine.analyzer
   ```

**Tests**:
- Unit: Test parser with various markdown formats
- Unit: Test verdict logic with known case scenarios (rule conditions)
- Unit: Test recommendation generator (verify step relevance)
- Integration: End-to-end MCP tool call with realistic case markdown
- Golden dataset: Test with 10+ known case outcomes (expected verdicts)

**Deliverables**:
- `src/resolution_engine/` module
- `tests/integration/test_analyze_dispute_case.py` - MCP tool tests
- `contracts/analyze_dispute_case.md` - Tool contract
- `quickstart.md` - User guide with example case markdown → resolution walkthrough

**Constitution Gates**:
- ✅ Principle VII: Verify all required output fields present (verdict, rules, reasoning, confidence, limitations, next_steps)
- ✅ Principle I: Test confidence thresholding (< 95% triggers escalation)
- ✅ Principle VI: Measure latency (target < 5s p95)
- ✅ Principle III: Verify tool calls `search_visa_rules` and `get_merchant_dispute_history` independently (no direct DB access)

---

### Phase 5: Testing & Validation

**Duration**: 2 days
**Goal**: Comprehensive testing, golden dataset validation, constitution compliance verification

**Tasks**:
1. **Golden Dataset Tests** (`tests/golden_dataset/`):
   - Create `golden_queries.json` with 100+ known VISA rule queries:
     ```json
     [
       {"reason_code": "10.4", "expected_section": "4.2.3", "expected_page": 47},
       {"query": "fraudulent CNP", "expected_codes": ["10.4", "10.1"]},
       ...
     ]
     ```
   - Test runner: `pytest tests/golden_dataset/` must achieve 100% pass rate
   - Constitution Principle I gate

2. **Citation Validation** (`scripts/validate_citations.py`):
   - For each rule in ChromaDB, verify section/page metadata matches source PDF
   - Use PyPDF to extract text at claimed page, search for rule text
   - Report: "X/Y rules validated successfully"
   - Constitution Principle II gate

3. **Performance Benchmarking**:
   - Load test: 100 concurrent MCP tool calls
   - Measure p50, p95, p99 latencies for each tool
   - Verify < 2s/3s/5s targets met
   - Constitution Principle VI gate

4. **Security Audit**:
   - Attempt write operation on SQLite (expect failure)
   - Verify PII masking on 100 sample warehouse queries
   - Check audit logs for all test tool calls
   - Constitution Principle V gate

5. **MCP Protocol Conformance**:
   - Test with Claude Code MCP client (manual)
   - Verify tool introspection works (list tools, get schemas)
   - Test error handling (invalid inputs, timeouts)
   - Constitution Principle IV gate

**Tests**:
- All unit tests passing (90% coverage target)
- All integration tests passing
- Golden dataset: 100% pass rate
- Performance: All tools meet latency SLAs
- Security: All gates passed

**Deliverables**:
- `tests/golden_dataset/test_golden_rules.py` - Golden dataset test runner
- `scripts/validate_citations.py` - Citation validation script
- `performance_report.md` - Benchmark results
- `security_audit.md` - Security validation report

**Constitution Gates**: ✅ ALL GATES VALIDATED

---

### Phase 6: Documentation & Deployment

**Duration**: 1 day
**Goal**: Complete documentation, deployment guide, runbook

**Tasks**:
1. **API Documentation** (`contracts/*.md`):
   - Complete contracts for all 3 MCP tools (input/output schemas, examples, error codes)
   - Copy from specification + add implementation-specific details

2. **README.md**:
   - Quickstart: Installation, setup, run MCP server, connect Claude Code
   - Architecture overview diagram (ASCII art)
   - Project structure explanation
   - Link to all contracts

3. **Runbook** (`RUNBOOK.md`):
   - Common issues & solutions (ChromaDB not found, SQLite locked, model download fails)
   - Performance troubleshooting (slow queries, memory usage)
   - How to update VISA PDF (re-run ingestion pipeline)

4. **Deployment Guide**:
   - Environment variables (`.env.example` → `.env`)
   - Initial setup steps (run `scripts/setup_environment.py`)
   - How to start MCP server (`python -m src.server`)
   - How to configure Claude Code to connect

5. **Architecture Diagram** (ASCII or Mermaid):
   ```
   Claude Code (MCP Client)
       ↓ JSON-RPC 2.0
   FastMCP Server
       ├─ search_visa_rules → ChromaDB → VISA PDF (embedded)
       ├─ get_merchant_dispute_history → SQLite (read-only)
       └─ analyze_dispute_case → orchestrates above tools
   ```

**Deliverables**:
- `README.md` - Complete quickstart
- `contracts/` - All tool contracts
- `RUNBOOK.md` - Operational guide
- `architecture.md` - System architecture documentation

**Constitution Gates**: ✅ Documentation standards (Principle VII requires complete API docs)

---

## Data Models

### ChromaDB Document Schema

```python
{
  "id": "chunk_0001",  # Unique chunk ID
  "document": "The merchant is liable for card-not-present transactions...",  # Chunk text
  "embedding": [0.123, -0.456, ...],  # 384-dim vector (all-MiniLM-L6-v2)
  "metadata": {
    "section": "4.2.3",          # Section number
    "page": 47,                  # Page number in PDF
    "reason_code": "10.4",       # VISA reason code (if applicable)
    "pdf_version": "v2023.4",    # PDF version identifier
    "effective_date": "2023-04-15",  # Rule effective date
    "chunk_index": 0,            # Chunk order within section
    "rule_title": "Card-Not-Present Fraud"  # Optional heading
  }
}
```

**Indexing Strategy**:
- Primary: Vector similarity search on `embedding` field
- Secondary: Metadata filtering on `reason_code`, `section`, `pdf_version`
- ChromaDB collection name: `visa_dispute_rules_v2023_4` (versioned)

### SQLite Warehouse Schema

```sql
CREATE TABLE disputes (
    case_id TEXT PRIMARY KEY,           -- Unique case identifier
    merchant_id TEXT NOT NULL,          -- Merchant/acquirer ID
    cardholder_id TEXT,                 -- Masked cardholder ID (PII protected)
    card_number TEXT,                   -- Masked card number (e.g., "****1234")
    cardholder_name TEXT,               -- Masked name (e.g., "John D****")
    transaction_amount REAL NOT NULL,   -- Dispute amount (USD)
    transaction_date TEXT NOT NULL,     -- ISO 8601 date
    dispute_date TEXT NOT NULL,         -- ISO 8601 date
    reason_code TEXT NOT NULL,          -- VISA reason code
    status TEXT NOT NULL,               -- open, resolved, appealed
    verdict TEXT,                       -- issuer, acquirer, split, pending
    applied_rules TEXT,                 -- JSON array of rule codes, e.g., '["10.4", "13.1"]'
    resolution_date TEXT,               -- ISO 8601 date
    resolver_identity TEXT,             -- Analyst or system
    evidence_provided TEXT,             -- JSON array, e.g., '["tracking", "signature"]'
    notes TEXT,                         -- Free-text (may contain PII, not returned)
    created_at TEXT NOT NULL,           -- ISO 8601 timestamp
    updated_at TEXT NOT NULL            -- ISO 8601 timestamp
);

CREATE INDEX idx_merchant_id ON disputes(merchant_id);
CREATE INDEX idx_reason_code ON disputes(reason_code);
CREATE INDEX idx_verdict ON disputes(verdict);
CREATE INDEX idx_resolution_date ON disputes(resolution_date);
```

**Read-Only Enforcement**: Open with `sqlite3.connect('file:disputes.db?mode=ro', uri=True)`

### MCP Tool Input/Output Models (Pydantic)

```python
# search_visa_rules
class SearchVisaRulesInput(BaseModel):
    query: str = Field(..., description="Natural language query or reason code")
    reason_code: Optional[str] = Field(None, pattern=r"^\d{2}\.\d{1,2}$")
    max_results: int = Field(10, ge=1, le=50)

class VisaRule(BaseModel):
    rule_code: str
    section: str
    page: int
    rule_text: str
    effective_date: str  # ISO 8601
    pdf_version: str
    confidence_score: int  # 0-100

class SearchVisaRulesOutput(BaseModel):
    rules: List[VisaRule]
    query_time_ms: int
    total_results: int

# get_merchant_dispute_history
class GetMerchantHistoryInput(BaseModel):
    merchant_id: str = Field(..., min_length=1)
    reason_code: Optional[str] = None
    limit: int = Field(100, ge=1, le=1000)

class DisputeCase(BaseModel):
    case_id: str
    reason_code: str
    amount: float
    verdict: str  # issuer, acquirer, split
    resolution_date: str  # ISO 8601

class MerchantHistoryOutput(BaseModel):
    merchant_id: str
    total_disputes: int
    breakdown_by_reason_code: Dict[str, int]
    verdict_distribution: Dict[str, int]
    win_rate_issuer: float  # 0.0-1.0
    average_amount: float
    recent_cases: List[DisputeCase]

# analyze_dispute_case
class AnalyzeDisputeCaseInput(BaseModel):
    case_markdown: str = Field(..., min_length=50)

class ApplicableRule(BaseModel):
    rule_code: str
    section: str
    page: int
    rule_text: str
    relevance_explanation: str

class AnalyzeDisputeCaseOutput(BaseModel):
    verdict: Literal["favor_del_emisor", "favor_del_adquirente", "escalate_manual_review"]
    confidence_level: Literal["high", "medium", "low"]
    confidence_score: int  # 0-100
    applicable_rules: List[ApplicableRule]
    reasoning: List[str]  # Step-by-step logic
    merchant_context: Optional[str]  # If merchant_id found in case
    limitations: List[str]
    recommended_actions: List[str]  # 3-5 next steps
    analysis_time_ms: int
```

## Testing Strategy

### Test Pyramid

```
         /\
        /  \       E2E MCP Tests (10)
       /____\      - Full tool workflows via Claude Code client
      /      \
     /        \    Integration Tests (30)
    /__________\   - Each tool end-to-end with real ChromaDB/SQLite
   /            \
  /              \ Unit Tests (150+)
 /________________\ - Individual functions, 90% coverage
```

### Test Categories

1. **Unit Tests** (90% coverage target):
   - PDF processing: chunker, metadata parser, text extraction
   - PII masking: all formats (cards, names, emails)
   - Verdict logic: rule matching, confidence calculation
   - Query builders: SQL generation, parameter sanitization
   - Utilities: caching, logging, validators

2. **Integration Tests** (end-to-end per tool):
   - `test_search_visa_rules.py`: Real ChromaDB queries, verify schema
   - `test_get_merchant_history.py`: Real SQLite queries, verify PII masking
   - `test_analyze_dispute_case.py`: Full orchestration with mocked tools

3. **Golden Dataset Tests** (accuracy validation):
   - `test_golden_rules.py`: 100+ known queries → expected results
   - Reason code exact matches (100% precision required)
   - Semantic search queries (95% recall target)

4. **Performance Tests** (benchmarking):
   - Load test: 100 concurrent tool calls
   - Latency measurement: p50, p95, p99 per tool
   - Memory profiling: Track ChromaDB/model memory usage

5. **Security Tests**:
   - `test_readonly_enforcement.py`: Attempt SQLite write, expect failure
   - `test_pii_masking_comprehensive.py`: 100 sample records, 100% masking
   - `test_sql_injection.py`: Malicious inputs, verify parameterization

### Pytest Fixtures

```python
# conftest.py
@pytest.fixture
def mock_chromadb():
    """In-memory ChromaDB for testing."""
    client = chromadb.Client(Settings(is_persistent=False))
    collection = client.create_collection("test_rules")
    # Seed with known test data
    yield collection
    client.delete_collection("test_rules")

@pytest.fixture
def test_sqlite_db(tmp_path):
    """Temporary SQLite database with seed data."""
    db_path = tmp_path / "test_disputes.db"
    conn = sqlite3.connect(db_path)
    # Create schema, insert test data
    yield db_path
    conn.close()

@pytest.fixture
def sample_visa_pdf():
    """Path to sample VISA PDF (10 pages)."""
    return "tests/fixtures/sample_visa_rules.pdf"
```

### CI/CD Pipeline (GitHub Actions)

```yaml
name: Test & Validate

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - run: pip install -e .[dev]
      - run: pytest tests/unit/ --cov=src --cov-report=xml
      - run: pytest tests/integration/
      - run: pytest tests/golden_dataset/  # Must pass 100%
      - run: python scripts/validate_citations.py
      - uses: codecov/codecov-action@v3
        with:
          file: ./coverage.xml
          fail_ci_if_error: true
```

## Performance Optimization

### Caching Strategy

1. **VISA Rule Caching** (LRU in-memory):
   ```python
   @lru_cache(maxsize=1000)
   def get_rule_by_reason_code(reason_code: str) -> VisaRule:
       # Cached for frequently accessed codes (e.g., 10.4, 13.1)
   ```
   - Cache hit rate target: > 70%
   - Invalidation: Manual clear on PDF update

2. **Embedding Model Caching**:
   - Load sentence-transformers model once at server startup
   - Keep in memory for lifetime of server process
   - Avoid re-loading on each query (significant startup cost)

3. **ChromaDB Query Optimization**:
   - Use `n_results=10` limit (avoid over-fetching)
   - Metadata filtering before similarity search (reduce search space)
   - Persistent storage mode (disk-backed, faster than in-memory for large datasets)

### Latency Budget Breakdown

**`search_visa_rules` (2s budget)**:
- Query embedding: ~50ms (sentence-transformers)
- ChromaDB similarity search: ~200ms (10K documents)
- Metadata filtering: ~50ms
- Result formatting: ~10ms
- Network overhead: ~100ms
- **Total**: ~410ms (well under 2s budget)

**`get_merchant_dispute_history` (3s budget)**:
- SQLite query: ~500ms (indexed, 100K records)
- Aggregation calculations: ~200ms
- PII masking: ~100ms (100 records)
- Result formatting: ~50ms
- **Total**: ~850ms (well under 3s budget)

**`analyze_dispute_case` (5s budget)**:
- Markdown parsing: ~50ms
- `search_visa_rules` call: ~500ms
- `get_merchant_dispute_history` call: ~800ms (optional)
- Verdict logic: ~200ms
- Recommendation generation: ~100ms
- Result formatting: ~50ms
- **Total**: ~1.7s (well under 5s budget)

### Memory Optimization

- **Sentence-transformers model**: ~120MB (all-MiniLM-L6-v2)
- **ChromaDB index**: ~50MB (10K documents, 384-dim vectors)
- **SQLite database**: ~10MB (100K disputes)
- **Python process overhead**: ~100MB
- **Total memory footprint**: ~280MB (acceptable for local deployment)

## Security Considerations

### Read-Only Enforcement

```python
# warehouse_adapter/query.py
def get_readonly_connection(db_path: str) -> sqlite3.Connection:
    """Open SQLite database in read-only mode."""
    uri = f"file:{db_path}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, check_same_thread=False)
    # Additional safeguard: Remove write methods
    conn.execute = None  # Prevent direct SQL execution
    return conn
```

### PII Masking Implementation

```python
# warehouse_adapter/pii_masking.py
import re

def mask_card_number(card: str) -> str:
    """Mask all but last 4 digits."""
    if not card or len(card) < 4:
        return "****"
    return "*" * (len(card) - 4) + card[-4:]

def mask_name(name: str) -> str:
    """Mask all but first name and last initial."""
    parts = name.split()
    if len(parts) == 1:
        return parts[0][0] + "***"
    return parts[0] + " " + parts[-1][0] + "***"

def mask_email(email: str) -> str:
    """Mask local part, preserve domain."""
    if "@" not in email:
        return "***@invalid"
    local, domain = email.split("@")
    return local[0] + "***@" + domain

def mask_all_pii(record: dict) -> dict:
    """Apply PII masking to all sensitive fields."""
    masked = record.copy()
    if "card_number" in masked:
        masked["card_number"] = mask_card_number(masked["card_number"])
    if "cardholder_name" in masked:
        masked["cardholder_name"] = mask_name(masked["cardholder_name"])
    # ... apply to all PII fields
    return masked
```

### Audit Logging

```python
# utils/audit.py
import logging
import json
from functools import wraps
from datetime import datetime

logger = logging.getLogger("audit")

def audit_tool_call(func):
    """Decorator to log all MCP tool invocations."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = datetime.utcnow()
        tool_name = func.__name__

        # Log invocation (exclude PII from kwargs)
        safe_kwargs = {k: v for k, v in kwargs.items() if k not in ["case_markdown", "notes"]}
        logger.info(json.dumps({
            "event": "tool_invocation",
            "tool": tool_name,
            "timestamp": start_time.isoformat(),
            "parameters": safe_kwargs
        }))

        try:
            result = func(*args, **kwargs)
            duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
            logger.info(json.dumps({
                "event": "tool_completion",
                "tool": tool_name,
                "duration_ms": duration_ms,
                "status": "success"
            }))
            return result
        except Exception as e:
            logger.error(json.dumps({
                "event": "tool_error",
                "tool": tool_name,
                "error": str(e),
                "status": "failure"
            }))
            raise

    return wrapper
```

## Monitoring & Observability

### Structured Logging

```python
# utils/logging_config.py
import logging
import json

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_obj = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if hasattr(record, "extra"):
            log_obj.update(record.extra)
        return json.dumps(log_obj)

def setup_logging():
    handler = logging.StreamHandler()
    handler.setFormatter(JSONFormatter())

    root_logger = logging.getLogger()
    root_logger.addHandler(handler)
    root_logger.setLevel(logging.INFO)

    # Audit logger (separate file)
    audit_logger = logging.getLogger("audit")
    audit_handler = logging.FileHandler("logs/audit.log")
    audit_handler.setFormatter(JSONFormatter())
    audit_logger.addHandler(audit_handler)
```

### Metrics Collection

```python
# utils/metrics.py
from collections import defaultdict
from datetime import datetime

class MetricsCollector:
    def __init__(self):
        self.latencies = defaultdict(list)  # tool_name -> [latency_ms]
        self.error_counts = defaultdict(int)  # tool_name -> count
        self.cache_hits = 0
        self.cache_misses = 0

    def record_latency(self, tool_name: str, latency_ms: int):
        self.latencies[tool_name].append(latency_ms)

    def record_error(self, tool_name: str):
        self.error_counts[tool_name] += 1

    def record_cache_hit(self):
        self.cache_hits += 1

    def record_cache_miss(self):
        self.cache_misses += 1

    def get_percentile(self, tool_name: str, percentile: int) -> float:
        """Calculate latency percentile (e.g., p95)."""
        latencies = sorted(self.latencies[tool_name])
        if not latencies:
            return 0.0
        idx = int(len(latencies) * (percentile / 100))
        return latencies[min(idx, len(latencies) - 1)]

    def get_cache_hit_rate(self) -> float:
        total = self.cache_hits + self.cache_misses
        if total == 0:
            return 0.0
        return self.cache_hits / total

# Global metrics instance
metrics = MetricsCollector()
```

### Health Check Endpoint

```python
# server.py
@mcp.tool()
def health_check() -> dict:
    """MCP tool for health monitoring."""
    return {
        "status": "healthy",
        "chromadb_connected": check_chromadb_connection(),
        "sqlite_connected": check_sqlite_connection(),
        "model_loaded": check_model_loaded(),
        "uptime_seconds": get_uptime(),
        "metrics": {
            "cache_hit_rate": metrics.get_cache_hit_rate(),
            "p95_latency_search_rules": metrics.get_percentile("search_visa_rules", 95),
            "total_errors": sum(metrics.error_counts.values())
        }
    }
```

## Risk Mitigation

| Risk | Mitigation Strategy | Implementation |
|------|-------------------|----------------|
| **PDF parsing fails** | Validate extraction on sample sections manually before full ingestion | Phase 1: Manual spot-check of 10 sections; `scripts/validate_citations.py` |
| **Embedding model too slow** | Batch embeddings (32 chunks per batch), profile on real VISA PDF | Phase 0: Benchmark embedding speed; Phase 1: Implement batching |
| **ChromaDB indexing errors** | Wrap in try-except, log failures, skip corrupted chunks | Phase 1: Error handling in `indexer.py` |
| **SQLite database locked** | Use `timeout` parameter, read-only mode eliminates write contention | Phase 3: `sqlite3.connect(..., timeout=5.0)` |
| **Low confidence matches** | Implement confidence thresholding, escalate to manual review | Phase 4: Verdict logic enforces < 95% → escalate |
| **Performance degradation** | Caching, load testing, continuous monitoring | Phase 5: Performance benchmarking; Monitoring setup |
| **MCP protocol incompatibility** | Test with Claude Code early (Phase 2), validate JSON-RPC 2.0 | Phase 2: Integration test with real MCP client |

## Dependencies & Prerequisites

### Required Before Starting

1. **VISA PDF Documentation**:
   - Official VISA dispute rules PDF (provided by compliance team)
   - Version identifier (e.g., v2023.4)
   - Effective date known
   - **Action**: Request PDF from stakeholder, save to `data/pdfs/`

2. **Warehouse Database Schema**:
   - SQLite database with `disputes` table
   - Schema matches specification (see Data Models section)
   - Sample data for testing (100+ disputes across multiple merchants)
   - **Action**: Run `scripts/seed_warehouse.py` to create test database

3. **Development Environment**:
   - Python 3.11+ installed
   - 4GB+ RAM (for embedding model)
   - 2GB+ disk space (for ChromaDB, models, dependencies)
   - **Action**: Run `scripts/setup_environment.py`

### External Dependencies (pip install)

```toml
# pyproject.toml
[project]
name = "visa-dispute-mcp"
version = "1.0.0"
requires-python = ">=3.11"

dependencies = [
    "mcp[fastmcp]>=1.0.0",           # FastMCP server framework
    "chromadb>=0.4.0",               # Vector database
    "sentence-transformers>=2.2.0",  # Local embeddings
    "pypdf>=3.0.0",                  # PDF text extraction
    # OR "pdfplumber>=0.9.0",        # Alternative PDF library
    "pydantic>=2.0.0",               # Data validation
    "pytest>=7.4.0",                 # Testing
    "pytest-cov>=4.1.0",             # Coverage reporting
]

[project.optional-dependencies]
dev = [
    "black>=23.0.0",    # Code formatting
    "ruff>=0.1.0",      # Linting
    "mypy>=1.5.0",      # Type checking
]
```

### Model Downloads (automatic)

- `sentence-transformers/all-MiniLM-L6-v2` (~120MB)
  - Downloaded automatically on first import
  - Cached in `~/.cache/torch/sentence_transformers/`

## Deployment Checklist

Before launching to production:

- [ ] Constitution compliance checklist: All gates passed
- [ ] Unit test coverage: ≥ 90%
- [ ] Integration tests: All passing
- [ ] Golden dataset tests: 100% pass rate
- [ ] Citation validation: All rules validated against PDF
- [ ] Performance benchmarks: All tools meet latency SLAs
- [ ] Security audit: Read-only enforcement verified, PII masking tested
- [ ] MCP protocol conformance: Tested with Claude Code client
- [ ] Documentation complete: README, contracts, runbook
- [ ] Deployment guide: Step-by-step instructions
- [ ] Monitoring setup: Structured logging, metrics collection
- [ ] Rollback plan: How to revert to previous PDF version

## Next Steps

1. **Approve this plan**: Review with stakeholders, confirm tech stack acceptable
2. **Obtain VISA PDF**: Request official documentation from compliance team
3. **Begin Phase 0**: Set up environment, validate dependencies (1 day)
4. **Execute phases sequentially**: Follow implementation plan (2 weeks total)
5. **Continuous validation**: Run constitution compliance checks after each phase
6. **User acceptance testing**: Engage dispute analysts for feedback (Phase 6)

## Appendix: FastMCP Server Example

```python
# src/server.py (minimal example)
from mcp.server.fastmcp import FastMCP
from src.models import SearchVisaRulesInput, SearchVisaRulesOutput
from src.rules_engine.search import search_rules

mcp = FastMCP("VISA Dispute Resolution")

@mcp.tool()
def search_visa_rules(query: str, reason_code: str = None, max_results: int = 10) -> dict:
    """
    Search VISA dispute rules by semantic query or exact reason code.

    Args:
        query: Natural language query (e.g., "fraudulent CNP transactions")
        reason_code: Optional exact VISA code (e.g., "10.4")
        max_results: Maximum results to return (1-50)

    Returns:
        Dictionary with rules array and metadata
    """
    # Validate input
    input_data = SearchVisaRulesInput(
        query=query,
        reason_code=reason_code,
        max_results=max_results
    )

    # Call rules engine
    results = search_rules(
        query=input_data.query,
        reason_code=input_data.reason_code,
        limit=input_data.max_results
    )

    # Format output
    return SearchVisaRulesOutput(
        rules=results,
        query_time_ms=...,
        total_results=len(results)
    ).dict()

if __name__ == "__main__":
    mcp.run()  # Start MCP server
```

**To run**:
```bash
python -m src.server
# Server listens on stdio (MCP protocol)
# Claude Code connects via MCP client
```

---

**Plan Version**: 1.0.0
**Last Updated**: 2026-02-23
**Status**: Ready for Implementation
**Estimated Duration**: 2 weeks (12 development days)
