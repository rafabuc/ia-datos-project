# VISA Dispute Resolution MCP - System Architecture

**Version**: 1.0.0
**Date**: 2026-02-24
**Status**: Production Ready

---

## 📐 System Overview

The VISA Dispute Resolution MCP is a local-first knowledge system that helps dispute analysts resolve chargeback cases by combining vector search over VISA documentation with merchant history analysis.

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Claude Code (MCP Client)                  │
│                                                               │
│  User submits dispute case via natural language              │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            │ JSON-RPC 2.0 over stdio
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                   FastMCP Server (Python)                    │
│                                                               │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  MCP Tools (3)                                        │  │
│  ├───────────────────────────────────────────────────────┤  │
│  │  1. search_visa_rules                                 │  │
│  │     Query VISA rules by reason code or semantic query │  │
│  │                                                        │  │
│  │  2. get_merchant_dispute_history                      │  │
│  │     Retrieve merchant statistics and case history     │  │
│  │                                                        │  │
│  │  3. analyze_dispute_case                              │  │
│  │     Analyze case and generate structured verdict      │  │
│  └───────────────────────────────────────────────────────┘  │
└───────────┬──────────────────────────────┬──────────────────┘
            │                              │
            ↓                              ↓
┌───────────────────────┐    ┌──────────────────────────────┐
│   ChromaDB (Vector)   │    │  SQLite (Warehouse)          │
│                       │    │                              │
│  - VISA PDF chunks    │    │  - Merchant disputes         │
│  - Embeddings         │    │  - Historical verdicts       │
│  - Metadata           │    │  - Transaction data (masked) │
│  - Semantic search    │    │  - Read-only access          │
└───────────────────────┘    └──────────────────────────────┘
```

---

## 🏗️ Component Architecture

### 1. FastMCP Server (`src/server.py`)

**Role**: MCP protocol handler and tool orchestrator

**Responsibilities**:
- Expose 3 MCP tools via JSON-RPC 2.0
- Handle tool invocation requests from MCP clients
- Validate inputs using Pydantic schemas
- Coordinate between data sources (ChromaDB, SQLite)
- Format responses according to tool contracts
- Log all tool invocations (audit trail)

**Technology**: FastMCP framework (Python)

**Entry Point**: `python -m src.server`

---

### 2. Rules Engine (`src/rules_engine/`)

**Role**: VISA rule search and retrieval

**Components**:

#### `search.py` - Core Search Logic
- **Exact Search**: Filter by exact reason code match
- **Semantic Search**: Vector similarity using sentence-transformers
- **Hybrid Search**: Exact match with semantic fallback
- Returns rules with citations (section, page, text)

#### `validator.py` - Result Validation
- Verify rule metadata completeness
- Check reason code format (regex: `\d{2}\.\d{1,2}`)
- Flag low-confidence results (<50%)
- Ensure data integrity

#### `formatter.py` - Output Formatting
- Transform ChromaDB results to Pydantic models
- Add query timing and search type metadata
- Handle error responses
- Format for MCP client consumption

**Data Source**: ChromaDB (vector database)

**Performance**: ~16ms (exact), ~300ms (semantic) with warm cache

---

### 3. Warehouse Adapter (`src/warehouse_adapter/`)

**Role**: Merchant dispute history retrieval with PII protection

**Components**:

#### `query.py` - Database Queries
- Open read-only SQLite connection (`file:path?mode=ro`)
- Parameterized SQL queries (prevent injection)
- Filter by merchant ID, reason code, date range
- Connection pooling and timeout handling

#### `pii_masking.py` - Privacy Protection
- **Card Numbers**: Mask to `************1234` (length-preserving)
- **Names**: Mask to `FirstName L****`
- **Emails**: Mask to `f***@domain.com`
- **Phones**: Mask to `+X-***-***-1234`
- **Notes**: Completely excluded from output

#### `aggregator.py` - Statistics Calculation
- Total dispute count
- Reason code breakdown (frequency distribution)
- Verdict distribution (issuer/acquirer/pending)
- Win rate calculations
- Average transaction amounts
- Recent case summaries (top 5)

**Data Source**: SQLite warehouse database (read-only)

**Performance**: ~16ms (p95)

**Security**: 100% PII masking coverage, write operations blocked

---

### 4. Resolution Engine (`src/resolution_engine/`)

**Role**: Case analysis and verdict generation

**Components**:

#### `parser.py` - Markdown Case Parser
- Extract structured fields from markdown input:
  - Transaction amount, dates, merchant ID
  - Reason code, evidence provided
  - Case narrative
- Flexible pattern matching (multiple formats supported)
- Required field validation
- Error handling for missing/invalid data

#### `verdict_logic.py` - Decision Engine
- Apply VISA rules to case facts
- Reason code-specific logic (10.x fraud, 11.x auth, 12.x processing, 13.x fulfillment)
- Evidence evaluation (3DS, tracking, signatures)
- Confidence scoring:
  - **High (≥95%)**: Clear rule application, sufficient evidence
  - **Medium (70-94%)**: Multiple applicable rules, some evidence missing
  - **Low (<70%)**: Conflicting rules, insufficient information
- Auto-escalate to manual review if confidence < 95%

#### `recommendation.py` - Action Generator
- Verdict-specific next steps:
  - **favor_del_emisor**: Close case, notify parties, document decision
  - **favor_del_adquirente**: Reject chargeback, cardholder contact merchant
  - **escalate_manual_review**: Request evidence, senior review, verification
- Context-aware recommendations (merchant history integration)
- Prioritized action lists (max 6 items)

#### `analyzer.py` - Orchestration Layer
- Parse markdown case → `CaseFields`
- Call `search_visa_rules` → get applicable rules
- Call `get_merchant_dispute_history` → get merchant context (if merchant_id provided)
- Apply verdict logic → generate verdict + reasoning
- Generate recommendations → context-aware next steps
- Track analysis time
- Format complete response

**Data Sources**: ChromaDB (rules) + SQLite (merchant history)

**Performance**: ~41ms (p95) for complete analysis

---

## 📊 Data Flow

### Tool 1: search_visa_rules

```
User Query: "fraudulent CNP transaction"
     │
     ↓
[Input Validation]
  - Check query not empty
  - Validate reason_code format (if provided)
  - Limit range check (1-1000)
     │
     ↓
[Search Strategy Selection]
  - If reason_code provided → Exact search
  - Else → Semantic search
  - If exact fails → Hybrid (fallback to semantic)
     │
     ↓
[ChromaDB Query]
  - Exact: Filter metadata.reason_code == code
  - Semantic: Embed query → cosine similarity search
  - Return top-k chunks with metadata
     │
     ↓
[Result Formatting]
  - Transform to VisaRule models
  - Add confidence scores (ChromaDB similarity → 0-100)
  - Include query timing, search type
     │
     ↓
[Response]
{
  "rules": [...],
  "query_time_ms": 245,
  "total_results": 3,
  "search_type": "semantic"
}
```

### Tool 2: get_merchant_dispute_history

```
User Request: merchant_id="MERCH-12345"
     │
     ↓
[Input Validation]
  - Check merchant_id not empty
  - Validate reason_code filter (if provided)
  - Limit range check (1-1000)
     │
     ↓
[Database Query (Read-Only)]
  - Open SQLite with ?mode=ro
  - Execute parameterized SELECT
  - Apply filters: merchant_id, reason_code, limit
     │
     ↓
[PII Masking]
  - Mask card_number → ****1234
  - Mask cardholder_name → John D****
  - Exclude internal notes field
     │
     ↓
[Statistics Aggregation]
  - Total disputes count
  - Breakdown by reason code (Counter)
  - Verdict distribution (Counter)
  - Win rate calculation (issuer wins / total resolved)
  - Average transaction amount
  - Recent cases (sorted by resolution_date, top 5)
     │
     ↓
[Response]
{
  "merchant_id": "MERCH-12345",
  "total_disputes": 15,
  "breakdown_by_reason_code": {...},
  "verdict_distribution": {...},
  "win_rate_issuer": 0.6667,
  "average_amount": 422.60,
  "recent_cases": [...]
}
```

### Tool 3: analyze_dispute_case

```
User Input: Markdown case description
     │
     ↓
[Markdown Parsing]
  - Extract required fields: amount, reason_code
  - Extract optional fields: merchant_id, dates, evidence
  - Extract narrative text
  - Validate required fields present
     │
     ↓
[Rule Lookup] ──────────┐
  - Query: "Reason code {code}"
  - reason_code: {code}
  - Get applicable VISA rules
     │                   │
     ↓                   │
[Merchant Context]       │  (Parallel execution)
  - If merchant_id provided
  - Get dispute history
  - Calculate statistics
     │                   │
     └───────┬───────────┘
             ↓
[Verdict Determination]
  - Apply reason code-specific logic
  - Evaluate evidence (3DS, tracking, etc.)
  - Check merchant history patterns
  - Calculate confidence score
  - Generate step-by-step reasoning
     │
     ↓
[Limitation Detection]
  - Missing transaction dates?
  - Missing evidence details?
  - Unclear narrative?
  - No merchant history?
     │
     ↓
[Recommendation Generation]
  - Verdict-specific next steps
  - Evidence-specific actions
  - Merchant context integration
  - Prioritize 3-6 actionable items
     │
     ↓
[Response Assembly]
{
  "verdict": "favor_del_emisor",
  "confidence_level": "high",
  "confidence_score": 95,
  "applicable_rules": [...],
  "reasoning": [...],
  "merchant_context": "...",
  "limitations": [...],
  "recommended_actions": [...],
  "analysis_time_ms": 1234
}
```

---

## 🗄️ Data Storage

### ChromaDB (Vector Database)

**Purpose**: Semantic search over VISA PDF documentation

**Schema**:
```python
{
  "documents": ["rule text chunk..."],
  "metadatas": [{
    "section": "4.2.3",
    "page": 47,
    "reason_code": "10.4",
    "rule_title": "Card-Absent Environment Fraud",
    "pdf_version": "v2023.4",
    "chunk_index": 0,
    "effective_date": "2023-04-15"
  }],
  "embeddings": [[0.123, -0.456, ...]]  # 384-dim vectors
}
```

**Collection**: `visa_dispute_rules_v2023_4`

**Size**: ~74 chunks (67 PDF pages)

**Indexing**: HNSW algorithm for fast similarity search

**Location**: `data/chroma_db/` (persistent)

---

### SQLite Warehouse Database

**Purpose**: Historical dispute data for merchant analysis

**Schema**:
```sql
CREATE TABLE disputes (
    case_id TEXT PRIMARY KEY,
    merchant_id TEXT NOT NULL,
    cardholder_id TEXT,           -- Masked
    card_number TEXT,              -- Masked (****1234)
    cardholder_name TEXT,          -- Masked (John D****)
    transaction_amount REAL NOT NULL,
    transaction_date TEXT NOT NULL,
    dispute_date TEXT NOT NULL,
    reason_code TEXT NOT NULL,
    status TEXT NOT NULL,          -- open, resolved, appealed
    verdict TEXT,                  -- issuer, acquirer, split, pending
    applied_rules TEXT,            -- JSON array: ["10.4", "13.1"]
    resolution_date TEXT,
    resolver_identity TEXT,
    evidence_provided TEXT,        -- JSON array: ["tracking", "signature"]
    notes TEXT,                    -- NOT returned in queries
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX idx_merchant_id ON disputes(merchant_id);
CREATE INDEX idx_reason_code ON disputes(reason_code);
CREATE INDEX idx_verdict ON disputes(verdict);
CREATE INDEX idx_resolution_date ON disputes(resolution_date);
```

**Data**: 24 test disputes across 3 merchants

**Access Mode**: Read-only (`file:path?mode=ro`)

**Location**: `data/warehouse/disputes.db`

**Size**: ~48KB

---

## 🔐 Security Architecture

### Security Boundaries

```
┌──────────────────────────────────────────────────────┐
│  MCP Client Layer                                     │
│  - Input validation (Pydantic schemas)                │
│  - Query parameter sanitization                       │
│  - Max limits enforced (prevent DoS)                  │
└───────────────────┬──────────────────────────────────┘
                    │
                    ↓
┌──────────────────────────────────────────────────────┐
│  Application Layer                                    │
│  - Read-only database connections                     │
│  - Parameterized SQL queries (no injection)           │
│  - PII masking before output                          │
│  - Audit logging (all tool calls)                     │
└───────────────────┬──────────────────────────────────┘
                    │
                    ↓
┌──────────────────────────────────────────────────────┐
│  Data Layer                                           │
│  - ChromaDB: In-process, no network exposure          │
│  - SQLite: File-level read-only mode                  │
│  - No external APIs or network calls                  │
└──────────────────────────────────────────────────────┘
```

### PII Protection

**Masking Functions** (`pii_masking.py`):

1. **Card Numbers**: Length-preserving mask
   - Input: `4111111111111111`
   - Output: `************1111`
   - Algorithm: `"*" * (len - 4) + last_4_digits`

2. **Names**: First name + last initial
   - Input: `John Smith`
   - Output: `John S****`
   - Algorithm: `first_name + " " + last_initial + "****"`

3. **Emails**: First letter + masked + domain
   - Input: `john.smith@example.com`
   - Output: `j***@example.com`
   - Algorithm: `first_char + "***@" + domain`

4. **Phones**: Country code + masked + last 4
   - Input: `+1-555-123-4567`
   - Output: `+1-***-***-4567`
   - Algorithm: `country + "-***-***-" + last_4`

**Coverage**: 100% (verified in Phase 7 security audit)

### Read-Only Enforcement

**SQLite Connection**:
```python
uri = f"file:{db_path}?mode=ro"
conn = sqlite3.connect(uri, uri=True)
```

**Verification**:
- All write operations (INSERT, UPDATE, DELETE) raise `sqlite3.OperationalError`
- Database file modification timestamp unchanged after queries
- Tested in Phase 7 security audit (5/5 tests passed)

### Audit Logging

**Logged Events**:
- Tool invocation (tool_name, timestamp)
- Input parameters (PII excluded)
- Execution status (success/failure)
- Query timing

**Log Location**: `logs/audit.log` (if enabled)

**Format**: Structured logs (timestamp, level, message)

---

## ⚡ Performance Optimizations

### 1. Embedding Model Caching

**Strategy**: Load once, reuse across requests

**Implementation**:
```python
# Lazy loading on first search
_model_cache = None

def get_model():
    global _model_cache
    if _model_cache is None:
        _model_cache = SentenceTransformer('all-MiniLM-L6-v2')
    return _model_cache
```

**Impact**:
- First search: ~2s (model loading)
- Subsequent searches: ~16-300ms (cached model)
- Production: Keep server running → model always warm

### 2. ChromaDB Persistent Mode

**Strategy**: Disk-based storage with in-memory caching

**Configuration**:
```python
client = chromadb.Client(Settings(
    is_persistent=True,
    persist_directory="data/chroma_db/",
    anonymized_telemetry=False
))
```

**Impact**:
- No database rebuild on server restart
- Fast lookups (indexed HNSW algorithm)
- Low memory footprint (~200MB)

### 3. SQLite Connection Reuse

**Strategy**: Single connection per tool invocation (short-lived)

**Implementation**:
```python
def get_readonly_connection():
    uri = f"file:{WAREHOUSE_DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True, timeout=5.0)
```

**Impact**:
- Fast connection establishment (~1ms)
- No connection pooling needed (read-only)
- Automatic cleanup (context managers)

### 4. Batch Embedding Generation

**Strategy**: Process multiple texts in single model call

**Implementation**:
```python
embeddings = model.encode(texts, batch_size=32)
```

**Impact**:
- 3-5x faster than sequential encoding
- Optimal batch size: 32 (empirically determined)

---

## 📈 Scalability Considerations

### Current Capacity

| Resource | Current | Capacity | Bottleneck |
|----------|---------|----------|------------|
| ChromaDB chunks | 74 | ~1M chunks | Memory (~4GB per 100K chunks) |
| Warehouse disputes | 24 | ~10M records | Disk I/O |
| Concurrent requests | 1 (stdio) | 1 (MCP protocol) | Protocol limitation |
| Memory usage | ~750MB | 4GB available | Embedding model |

### Scaling Strategies

#### Vertical Scaling (Single Instance)
- **More RAM**: Support larger ChromaDB collections
- **SSD Storage**: Faster ChromaDB and SQLite queries
- **More CPU cores**: Parallel embedding generation

#### Horizontal Scaling (Future)
- **Distributed ChromaDB**: Shard by reason code categories
- **Read replicas**: Multiple SQLite databases (load balancing)
- **Caching layer**: Redis for frequent queries
- **Load balancer**: Multiple MCP server instances

**Current Recommendation**: Vertical scaling sufficient for expected load (100-1000 disputes/day).

---

## 🔄 Deployment Architecture

### Development Environment

```
Developer Machine
  ├── Python 3.11 venv
  ├── Local ChromaDB (data/chroma_db/)
  ├── Local SQLite (data/warehouse/disputes.db)
  ├── FastMCP Server (stdio)
  └── Claude Code (MCP Client)
```

### Production Environment

```
Production Server
  ├── Python 3.11 (system or venv)
  ├── ChromaDB (persistent, SSD storage)
  ├── SQLite (read-only, SSD storage)
  ├── FastMCP Server (systemd service)
  ├── Monitoring (logs, metrics)
  └── Backups (nightly snapshots)
```

**Recommended Stack**:
- **OS**: Linux (Ubuntu 22.04 LTS)
- **Python**: 3.11 or 3.12
- **Storage**: SSD (NVMe preferred)
- **RAM**: 8GB minimum, 16GB recommended
- **CPU**: 4 cores minimum

---

## 🛠️ Technology Stack

### Core Dependencies

| Component | Technology | Version | Purpose |
|-----------|-----------|---------|---------|
| MCP Protocol | FastMCP | ≥1.0.0 | Server framework |
| Vector DB | ChromaDB | ≥0.4.0 | Semantic search |
| Embeddings | sentence-transformers | ≥2.2.0 | Text → vectors |
| Model | all-MiniLM-L6-v2 | - | 384-dim embeddings |
| Database | SQLite | 3.x | Warehouse storage |
| PDF Processing | pypdf | ≥3.0.0 | Text extraction |
| Validation | Pydantic | ≥2.0.0 | Schema validation |
| Language | Python | 3.11+ | Implementation |

### Development Dependencies

| Tool | Purpose |
|------|---------|
| pytest | Testing framework |
| pytest-cov | Coverage reporting |
| black | Code formatting |
| ruff | Linting |
| mypy | Type checking |

---

## 📊 Monitoring & Observability

### Metrics to Track

**Performance Metrics**:
- Tool invocation latency (p50, p95, p99)
- Model loading frequency (should be once per server start)
- ChromaDB query time
- SQLite query time
- Memory usage (resident set size)

**Business Metrics**:
- Tool usage distribution (which tools called most)
- Reason code frequency (which disputes most common)
- Verdict distribution (issuer vs acquirer win rates)
- Average confidence scores

**Health Metrics**:
- Error rate (errors per 1000 requests)
- Uptime (percentage availability)
- Database connection failures
- Model loading failures

### Logging Strategy

**Log Levels**:
- **DEBUG**: Detailed execution flow (development only)
- **INFO**: Tool invocations, query results
- **WARNING**: Low confidence verdicts, missing data
- **ERROR**: Exceptions, validation failures
- **CRITICAL**: System failures (database unavailable)

**Log Format**:
```
2026-02-24 14:23:45 INFO search_visa_rules called: query='fraud', reason_code=10.4, results=2
2026-02-24 14:23:46 INFO get_merchant_dispute_history called: merchant_id=MERCH-12345, disputes=15
2026-02-24 14:23:47 INFO analyze_dispute_case called: verdict=favor_del_emisor, confidence=95
```

---

## 🔮 Future Enhancements

### Short-Term (v1.1)
- [ ] Caching layer for frequent queries (Redis)
- [ ] Webhook support for real-time updates
- [ ] Batch dispute processing endpoint
- [ ] Enhanced logging (structured JSON logs)

### Medium-Term (v2.0)
- [ ] Multi-language support (Spanish, Portuguese)
- [ ] Custom rule engine (user-defined rules)
- [ ] Advanced analytics dashboard
- [ ] Integration with external dispute systems

### Long-Term (v3.0)
- [ ] Machine learning verdict prediction
- [ ] Automated evidence verification
- [ ] Real-time collaboration features
- [ ] Mobile application support

---

## 📚 References

- **FastMCP Documentation**: https://github.com/jlowin/fastmcp
- **ChromaDB Documentation**: https://docs.trychroma.com/
- **Sentence Transformers**: https://www.sbert.net/
- **MCP Protocol Specification**: https://modelcontextprotocol.io/

---

**Document Version**: 1.0.0
**Last Updated**: 2026-02-24
**Status**: Production Ready
