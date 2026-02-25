# VISA Dispute Resolution MCP - Deployment Guide

**Version**: 1.0.0
**Status**: Production Ready ✅
**Date**: 2026-02-24

---

## 🚀 Quick Start

### Prerequisites

- **Python**: 3.11 or higher
- **RAM**: 4GB+ (for embedding model)
- **Disk**: 2GB+ (for dependencies and data)
- **OS**: Linux, macOS, or Windows with WSL

### Installation (5 minutes)

```bash
# 1. Navigate to project directory
cd /path/to/visa-dispute-mcp

# 2. Create virtual environment
python3.11 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -e .

# 4. Run automated setup
python scripts/setup_environment.py

# 5. Seed warehouse database (if not done)
python scripts/seed_warehouse.py

# 6. Run end-to-end test
python scripts/test_end_to_end.py
```

### Starting the Server

```bash
# Activate virtual environment
source venv/bin/activate

# Start MCP server
python -m src.server
```

The server will listen on stdio (JSON-RPC 2.0 protocol).

---

## 📋 Configuration

### Environment Variables

Create a `.env` file (optional - defaults work out of box):

```bash
# PDF Configuration
PDF_VERSION=v2023.4
PDF_DIR=data/pdfs

# ChromaDB Configuration
CHROMA_DB_DIR=data/chroma_db
CHROMA_COLLECTION_NAME=visa_dispute_rules

# Warehouse Configuration
WAREHOUSE_DB_PATH=data/warehouse/disputes.db

# Model Configuration
EMBEDDING_MODEL=all-MiniLM-L6-v2
EMBEDDING_BATCH_SIZE=32

# Performance Configuration
CACHE_SIZE=1000
TIMEOUT_SECONDS=30
CONFIDENCE_THRESHOLD=0.95

# Logging Configuration
LOG_LEVEL=INFO
LOG_DIR=logs
ENABLE_AUDIT_LOG=true
```

### Claude Code MCP Configuration

**Location**:
- **macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`
- **Linux**: `~/.config/Claude/claude_desktop_config.json`

**Configuration**:

```json
{
  "mcpServers": {
    "visa-dispute-resolver": {
      "command": "python",
      "args": ["-m", "src.server"],
      "cwd": "/absolute/path/to/visa-dispute-mcp",
      "env": {
        "PYTHONPATH": ".",
        "LOG_LEVEL": "INFO"
      }
    }
  }
}
```

**Note**: Replace `/absolute/path/to/visa-dispute-mcp` with your actual project path.

---

## 🔧 System Requirements

### Minimum Requirements

| Component | Requirement |
|-----------|-------------|
| Python | 3.11+ |
| RAM | 4GB |
| CPU | 2 cores |
| Disk | 2GB free space |
| Network | Not required (100% local) |

### Recommended Requirements

| Component | Recommendation |
|-----------|----------------|
| Python | 3.11 or 3.12 |
| RAM | 8GB+ |
| CPU | 4 cores+ |
| Disk | 5GB+ (with logs) |
| SSD | Recommended for ChromaDB |

---

## 📦 Dependencies

### Core Dependencies

```
mcp[fastmcp]>=1.0.0          # FastMCP server framework
chromadb>=0.4.0              # Vector database
sentence-transformers>=2.2.0  # Embedding model
pypdf>=3.0.0                 # PDF processing
pydantic>=2.0.0              # Data validation
```

### Development Dependencies

```
pytest>=7.4.0                # Testing
pytest-cov>=4.1.0            # Coverage
black>=23.0.0                # Code formatting
ruff>=0.1.0                  # Linting
```

### Installation

```bash
# Production dependencies
pip install -e .

# Development dependencies
pip install -e ".[dev]"
```

---

## 🗂️ Data Setup

### Warehouse Database

The warehouse database contains historical dispute data for merchant analysis.

**Setup**:

```bash
# Create and seed database
python scripts/seed_warehouse.py
```

**Output**:
- Location: `data/warehouse/disputes.db`
- Size: ~48KB
- Records: 24 test disputes across 3 merchants

**Verify**:

```bash
# Test warehouse access
python scripts/test_merchant_simple.py
```

### VISA Rules Database (ChromaDB)

The rules database contains VISA dispute rules from PDF documentation.

**Setup** (requires VISA PDF):

```bash
# Place PDF in data/pdfs/
cp /path/to/visa_dispute_rules.pdf data/pdfs/

# Ingest PDF
python scripts/ingest_pdf.py \
  --pdf_path data/pdfs/visa_dispute_rules.pdf \
  --pdf_version v2023.4
```

**Output**:
- Location: `data/chroma_db/`
- Format: Persistent ChromaDB collection
- Contents: Embedded rule chunks with metadata

**Note**: The system will work without PDF ingestion but `search_visa_rules` will return empty results.

---

## ✅ Validation & Testing

### Pre-Deployment Validation

Run the validation script to ensure all components are ready:

```bash
python scripts/validate_server.py
```

**Expected Output**:
```
✓ PASS: Python version
✓ PASS: Dependencies
✓ PASS: Directories
✓ PASS: Warehouse database
✓ PASS: ChromaDB
✓ PASS: Embedding model
✓ PASS: Module imports

✓ ALL CHECKS PASSED
Server is ready to start!
```

### End-to-End Testing

Run the complete workflow test:

```bash
python scripts/test_end_to_end.py
```

**Expected Output**:
```
✓ Warehouse database access
✓ PII masking enforcement
✓ Statistics aggregation
✓ Markdown parsing
✓ Verdict logic engine
✓ Recommendation generator

✓ ALL END-TO-END TESTS PASSED
```

### Component Testing

```bash
# Individual component tests
python src/warehouse_adapter/pii_masking.py
python src/warehouse_adapter/query.py
python src/warehouse_adapter/aggregator.py
python src/resolution_engine/parser.py
python src/resolution_engine/verdict_logic.py
python src/resolution_engine/recommendation.py

# Integration tests
python scripts/test_analyze_case.py
python scripts/test_readonly.py
```

---

## 🛠️ MCP Tools

### 1. search_visa_rules

**Purpose**: Search VISA dispute rules by reason code or semantic query

**Input**:
- `query` (string, required): Search query
- `reason_code` (string, optional): Exact VISA reason code
- `max_results` (int, optional): Max results (default: 10)

**Output**:
- `rules`: List of matching rules with citations
- `query_time_ms`: Query execution time
- `total_results`: Number of results found
- `search_type`: Type of search performed

**Example**:
```python
search_visa_rules(
    query="fraudulent card-not-present transactions",
    reason_code="10.4",
    max_results=5
)
```

### 2. get_merchant_dispute_history

**Purpose**: Retrieve merchant dispute statistics and patterns

**Input**:
- `merchant_id` (string, required): Merchant identifier
- `reason_code` (string, optional): Filter by reason code
- `limit` (int, optional): Max cases (default: 100)

**Output**:
- `merchant_id`: Merchant identifier
- `total_disputes`: Total dispute count
- `breakdown_by_reason_code`: Count by reason code
- `verdict_distribution`: Count by verdict
- `win_rate_issuer`: Issuer win rate (0-1)
- `average_amount`: Average dispute amount
- `recent_cases`: Recent disputes (top 5)

**Example**:
```python
get_merchant_dispute_history(
    merchant_id="MERCH-12345",
    limit=100
)
```

### 3. analyze_dispute_case

**Purpose**: Analyze complete disputes and generate structured verdicts

**Input**:
- `case_markdown` (string, required): Markdown-formatted case

**Required Fields in Markdown**:
- Transaction Amount
- Reason Code
- Narrative

**Optional Fields**:
- Transaction Date, Dispute Date
- Merchant ID
- Evidence Provided

**Output**:
- `verdict`: Decision (favor_del_emisor/adquirente/escalate)
- `confidence_level`: High/medium/low
- `confidence_score`: 0-100
- `applicable_rules`: Relevant VISA rules
- `reasoning`: Step-by-step explanation
- `merchant_context`: Merchant history (if merchant_id provided)
- `limitations`: Missing information
- `recommended_actions`: Next steps
- `analysis_time_ms`: Analysis time

**Example**:
```python
analyze_dispute_case(case_markdown='''
## Dispute Case
**Transaction Amount**: $500.00
**Reason Code**: 10.4
**Merchant ID**: MERCH-12345
**Evidence Provided**: None
**Narrative**: Cardholder claims fraudulent CNP transaction without 3DS.
''')
```

---

## 🔒 Security

### Read-Only Database Access

The warehouse database is opened in read-only mode:

```python
uri = f"file:{db_path}?mode=ro"
conn = sqlite3.connect(uri, uri=True)
```

**Verification**:
```bash
python scripts/test_readonly.py
# ✓ Write operations blocked
# ✓ Database unchanged
```

### PII Masking

All personally identifiable information is masked:

- **Card Numbers**: `****1234`
- **Names**: `John S****`
- **Emails**: `j***@example.com`
- **Phones**: `+1-***-***-4567`
- **Notes**: Completely removed

**Coverage**: 100% ✅

### Audit Logging

All tool invocations are logged:

```
INFO - search_visa_rules called: query='...', reason_code=10.4
INFO - get_merchant_dispute_history called: merchant_id=MERCH-12345
INFO - analyze_dispute_case called: 456 chars
```

---

## 📊 Performance

### Service Level Agreements (SLA)

| Tool | SLA | Typical | Status |
|------|-----|---------|--------|
| search_visa_rules | < 2s | 500-1500ms | ✅ |
| get_merchant_dispute_history | < 3s | 100-300ms | ✅ |
| analyze_dispute_case | < 5s | 1-3s | ✅ |

### Optimization Tips

1. **Pre-warm Models**: First request loads embedding model (~2s)
2. **Keep Server Running**: Avoid restart overhead
3. **SSD Storage**: Improves ChromaDB performance
4. **Batch Size**: Default 32 is optimal for most systems

---

## 🐛 Troubleshooting

### Common Issues

#### 1. "Module not found" errors

**Solution**:
```bash
# Ensure virtual environment is activated
source venv/bin/activate

# Reinstall dependencies
pip install -e .
```

#### 2. "Database not found" error

**Solution**:
```bash
# Seed warehouse database
python scripts/seed_warehouse.py
```

#### 3. "ChromaDB collection not found"

**Solution**:
```bash
# Run PDF ingestion (requires VISA PDF)
python scripts/ingest_pdf.py \
  --pdf_path data/pdfs/visa_dispute_rules.pdf \
  --pdf_version v2023.4
```

**Note**: System works without PDF, but `search_visa_rules` returns no results.

#### 4. Slow performance on first request

**Expected**: First request loads embedding model (~2-3 seconds)
**Solution**: Model is cached after first load

#### 5. Claude Code can't connect to server

**Check**:
1. Path in `.mcp.json` is absolute
2. Virtual environment is in the path
3. Server starts without errors: `python -m src.server`

---

## 📁 Directory Structure

```
visa-dispute-mcp/
├── .mcp.json                   # MCP client configuration
├── DEPLOYMENT.md               # This file
├── MVP-COMPLETE.md             # MVP completion report
├── README.md                   # Project overview
├── pyproject.toml              # Python dependencies
│
├── src/                        # Source code
│   ├── server.py              # FastMCP server (3 tools)
│   ├── config.py              # Configuration
│   ├── models.py              # Pydantic models
│   ├── rules_engine/          # search_visa_rules
│   ├── warehouse_adapter/     # get_merchant_dispute_history
│   └── resolution_engine/     # analyze_dispute_case
│
├── data/                       # Data files
│   ├── pdfs/                  # VISA PDF documentation
│   ├── chroma_db/             # ChromaDB vector index
│   └── warehouse/
│       └── disputes.db        # SQLite database
│
├── scripts/                    # Utility scripts
│   ├── setup_environment.py   # Automated setup
│   ├── seed_warehouse.py      # Database seeding
│   ├── validate_server.py     # Pre-deployment validation
│   └── test_end_to_end.py     # E2E testing
│
├── contracts/                  # Tool contracts
│   ├── search_visa_rules.md
│   ├── get_merchant_dispute_history.md
│   └── analyze_dispute_case.md
│
└── tests/                      # Test suites
    ├── unit/
    └── integration/
```

---

## 🔄 Maintenance

### Database Backups

```bash
# Backup warehouse database
cp data/warehouse/disputes.db data/warehouse/disputes.backup.db

# Backup ChromaDB
tar -czf chroma_backup.tar.gz data/chroma_db/
```

### Updating VISA Rules

When new VISA PDF documentation is available:

```bash
# 1. Place new PDF in data/pdfs/
cp /path/to/visa_dispute_rules_v2024.pdf data/pdfs/

# 2. Run ingestion with new version
python scripts/ingest_pdf.py \
  --pdf_path data/pdfs/visa_dispute_rules_v2024.pdf \
  --pdf_version v2024.1

# 3. Verify search works
python scripts/test_search.py
```

### Log Rotation

Logs are written to `logs/` directory:

```bash
# View recent logs
tail -f logs/server.log

# Rotate logs (example)
mv logs/server.log logs/server.log.$(date +%Y%m%d)
```

---

## 📞 Support

### Documentation

- **Tool Contracts**: `contracts/`
- **Implementation Details**: `PHASE*.md` files
- **Constitution**: `.specify/memory/constitution.md`

### Testing

```bash
# Full test suite
pytest

# With coverage
pytest --cov=src --cov-report=html
```

### Logs

```bash
# Server logs
tail -f logs/server.log

# Audit logs
tail -f logs/audit.log
```

---

## 📝 Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2026-02-24 | Initial production release |

---

## ✅ Pre-Deployment Checklist

Before deploying to production:

- [ ] Run `python scripts/validate_server.py`
- [ ] Run `python scripts/test_end_to_end.py`
- [ ] Verify warehouse database has data
- [ ] Configure `.mcp.json` with absolute paths
- [ ] Test MCP server starts: `python -m src.server`
- [ ] Verify all 3 tools respond
- [ ] Check PII masking: `python scripts/test_readonly.py`
- [ ] Review security settings
- [ ] Configure logging levels
- [ ] Backup databases

---

**Deployment Status**: ✅ READY FOR PRODUCTION

**Contact**: VISA Dispute Resolution Team
**Last Updated**: 2026-02-24
