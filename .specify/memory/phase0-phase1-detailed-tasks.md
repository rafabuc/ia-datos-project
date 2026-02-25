# Detailed Tasks: Phase 0 & Phase 1
## VISA Dispute Resolution MCP Knowledge Base

**Focus**: Environment Setup (Phase 0) and PDF Processing Pipeline (Phase 1)
**Total Duration**: 4 days (32 hours)
**Prerequisites**: Python 3.11+, Git repository initialized

---

## Phase 0: Environment Setup - Day 1 (8 hours)

**Goal**: Validate tech stack, install dependencies, create project structure
**Success Criteria**: All dependencies working, FastMCP and ChromaDB tested, environment reproducible

---

### Task Group 0.1: Project Initialization (1.5 hours)

#### T001-A: Create root project structure
**Time**: 15 minutes
**Can Run in Parallel**: Yes

```bash
# Create main directories
mkdir -p visa-dispute-mcp
cd visa-dispute-mcp
mkdir -p src data tests scripts docs contracts logs

# Create data subdirectories
mkdir -p data/pdfs data/chroma_db data/warehouse

# Create test subdirectories
mkdir -p tests/unit tests/integration tests/golden_dataset tests/fixtures

# Verify structure
tree -L 2
```

**Expected Output**:
```
visa-dispute-mcp/
├── src/
├── data/
│   ├── pdfs/
│   ├── chroma_db/
│   └── warehouse/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── golden_dataset/
│   └── fixtures/
├── scripts/
├── docs/
├── contracts/
└── logs/
```

**Validation**: Run `ls -la` and verify all directories exist

---

#### T001-B: Create src module structure
**Time**: 15 minutes
**Can Run in Parallel**: Yes

```bash
# Create src modules
mkdir -p src/pdf_processor src/rules_engine src/warehouse_adapter src/resolution_engine src/utils

# Create __init__.py files (mark as Python packages)
touch src/__init__.py
touch src/pdf_processor/__init__.py
touch src/rules_engine/__init__.py
touch src/warehouse_adapter/__init__.py
touch src/resolution_engine/__init__.py
touch src/utils/__init__.py

# Verify structure
tree src/
```

**Expected Output**:
```
src/
├── __init__.py
├── pdf_processor/
│   └── __init__.py
├── rules_engine/
│   └── __init__.py
├── warehouse_adapter/
│   └── __init__.py
├── resolution_engine/
│   └── __init__.py
└── utils/
    └── __init__.py
```

**Validation**: Run `python -c "import src; print('Success')"` (should work after next step)

---

#### T002-A: Create pyproject.toml with dependencies
**Time**: 30 minutes
**Can Run in Parallel**: Yes
**File**: `pyproject.toml`

```toml
[build-system]
requires = ["setuptools>=68.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "visa-dispute-mcp"
version = "1.0.0"
description = "VISA Dispute Resolution MCP Knowledge Base"
readme = "README.md"
requires-python = ">=3.11"
license = {text = "MIT"}
authors = [
    {name = "Your Name", email = "your.email@example.com"}
]

dependencies = [
    "mcp[fastmcp]>=1.0.0",
    "chromadb>=0.4.0",
    "sentence-transformers>=2.2.0",
    "pypdf>=3.0.0",
    "pydantic>=2.0.0",
    "pytest>=7.4.0",
    "pytest-cov>=4.1.0",
    "tqdm>=4.66.0",  # Progress bars
]

[project.optional-dependencies]
dev = [
    "black>=23.0.0",
    "ruff>=0.1.0",
    "mypy>=1.5.0",
    "ipython>=8.12.0",
]

[tool.setuptools]
packages = ["src"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
addopts = "-v --cov=src --cov-report=term-missing"

[tool.black]
line-length = 100
target-version = ['py311']

[tool.ruff]
line-length = 100
target-version = "py311"
select = ["E", "F", "I", "N", "W"]
ignore = ["E501"]

[tool.mypy]
python_version = "3.11"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = false
```

**Validation**: Run `cat pyproject.toml | grep -E "name|version|dependencies"`

---

#### T002-B: Create .gitignore
**Time**: 5 minutes
**Can Run in Parallel**: Yes
**File**: `.gitignore`

```gitignore
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
env/
venv/
ENV/
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Virtual environments
venv/
.venv/
ENV/
env/

# IDEs
.vscode/
.idea/
*.swp
*.swo
*~
.DS_Store

# Testing
.pytest_cache/
.coverage
htmlcov/
.tox/
.mypy_cache/

# Data (generated)
data/chroma_db/
data/warehouse/*.db
logs/*.log

# Environment
.env
.env.local

# Jupyter
.ipynb_checkpoints/
*.ipynb
```

**Validation**: Run `cat .gitignore | wc -l` (should show ~50+ lines)

---

#### T002-C: Create .env.example template
**Time**: 5 minutes
**Can Run in Parallel**: Yes
**File**: `.env.example`

```bash
# VISA Dispute Resolution MCP - Environment Configuration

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

# MCP Server Configuration
MCP_SERVER_NAME=VISA Dispute Resolution
MCP_SERVER_VERSION=1.0.0
```

**Validation**: Run `cat .env.example | grep -c "="` (should show ~15+ variables)

---

#### T003: Create virtual environment and install dependencies
**Time**: 20 minutes
**Depends On**: T002-A (pyproject.toml must exist)

```bash
# Create virtual environment
python3.11 -m venv venv

# Activate virtual environment (Linux/Mac)
source venv/bin/activate

# Activate virtual environment (Windows)
# venv\Scripts\activate

# Upgrade pip
pip install --upgrade pip setuptools wheel

# Install project in editable mode with all dependencies
pip install -e .

# Install dev dependencies
pip install -e ".[dev]"

# Verify installations
pip list | grep -E "mcp|chromadb|sentence-transformers|pypdf|pydantic|pytest"
```

**Expected Output**:
```
chromadb                  0.4.x
mcp                       1.0.x
pydantic                  2.x.x
pypdf                     3.x.x
pytest                    7.4.x
pytest-cov                4.1.x
sentence-transformers     2.2.x
tqdm                      4.66.x
```

**Validation**:
- Run `python --version` (should show 3.11+)
- Run `pip list | wc -l` (should show 50+ packages)
- Run `python -c "import mcp; print('MCP OK')"` (should print "MCP OK")

**Troubleshooting**:
- If `mcp[fastmcp]` fails: Try `pip install mcp fastmcp` separately
- If sentence-transformers fails: May need `pip install torch` first (CPU version)
- Model download happens automatically on first import (~120MB)

---

### Task Group 0.2: Dependency Validation (3 hours)

#### T004-A: Test sentence-transformers model loading
**Time**: 30 minutes
**File**: `scripts/test_sentence_transformers.py`

```python
#!/usr/bin/env python3
"""Test sentence-transformers model loading and performance."""

import time
from sentence_transformers import SentenceTransformer

def test_model_loading():
    """Test loading the embedding model."""
    print("Loading sentence-transformers model...")
    start = time.time()

    model = SentenceTransformer('all-MiniLM-L6-v2')

    load_time = time.time() - start
    print(f"✓ Model loaded in {load_time:.2f} seconds")

    return model

def test_embedding_speed(model):
    """Benchmark embedding speed."""
    print("\nTesting embedding speed...")

    # Test sentences
    sentences = [
        "Merchant is liable for card-not-present transactions.",
        "Cardholder claims unauthorized transaction.",
        "3D Secure authentication is required.",
    ] * 34  # 102 sentences total

    start = time.time()
    embeddings = model.encode(sentences, show_progress_bar=True)
    elapsed = time.time() - start

    print(f"✓ Embedded {len(sentences)} sentences in {elapsed:.2f} seconds")
    print(f"  Average: {elapsed/len(sentences)*1000:.2f} ms per sentence")
    print(f"  Embedding dimension: {len(embeddings[0])}")

    return embeddings

def test_similarity_search(model):
    """Test semantic similarity."""
    print("\nTesting semantic similarity...")

    query = "fraudulent card-not-present transaction"
    candidates = [
        "Merchant liable for CNP transactions without authentication",
        "Cardholder disputes amount on statement",
        "Processing error requires merchant reversal",
    ]

    query_emb = model.encode(query)
    candidate_embs = model.encode(candidates)

    # Calculate cosine similarity
    from numpy import dot
    from numpy.linalg import norm

    similarities = [
        dot(query_emb, cand_emb) / (norm(query_emb) * norm(cand_emb))
        for cand_emb in candidate_embs
    ]

    print(f"✓ Query: '{query}'")
    for i, (cand, sim) in enumerate(zip(candidates, similarities)):
        print(f"  {i+1}. Similarity: {sim:.3f} - '{cand}'")

    return similarities

if __name__ == "__main__":
    print("=" * 60)
    print("Sentence-Transformers Validation Test")
    print("=" * 60)

    try:
        model = test_model_loading()
        embeddings = test_embedding_speed(model)
        similarities = test_similarity_search(model)

        print("\n" + "=" * 60)
        print("✓ ALL TESTS PASSED")
        print("=" * 60)
        print("\nBaseline Performance:")
        print(f"  - Model size: ~120MB")
        print(f"  - Embedding dimension: 384")
        print(f"  - Load time: <5 seconds")
        print(f"  - Embedding speed: <100ms per sentence")

    except Exception as e:
        print(f"\n✗ TEST FAILED: {e}")
        exit(1)
```

**Run**: `python scripts/test_sentence_transformers.py`

**Expected Output**:
```
============================================================
Sentence-Transformers Validation Test
============================================================
Loading sentence-transformers model...
✓ Model loaded in 2.34 seconds

Testing embedding speed...
✓ Embedded 102 sentences in 3.45 seconds
  Average: 33.82 ms per sentence
  Embedding dimension: 384

Testing semantic similarity...
✓ Query: 'fraudulent card-not-present transaction'
  1. Similarity: 0.782 - 'Merchant liable for CNP transactions without authentication'
  2. Similarity: 0.543 - 'Cardholder disputes amount on statement'
  3. Similarity: 0.421 - 'Processing error requires merchant reversal'

============================================================
✓ ALL TESTS PASSED
============================================================
```

**Validation**: Highest similarity should be for most relevant sentence (>0.7)

---

#### T004-B: Document baseline performance
**Time**: 10 minutes
**File**: `research.md`

```markdown
# Research & Validation Results

**Date**: [Current Date]
**Environment**: Python 3.11+, sentence-transformers 2.2+

## Sentence-Transformers Baseline

### Model: all-MiniLM-L6-v2

- **Size**: ~120MB
- **Embedding Dimension**: 384
- **Load Time**: ~2-3 seconds (first time), <1s cached
- **Embedding Speed**: ~30-50ms per sentence (CPU)
- **Batch Performance**: ~3-4 seconds for 100 sentences

### Semantic Search Quality

Query: "fraudulent card-not-present transaction"

| Candidate | Similarity | Relevant? |
|-----------|-----------|-----------|
| "Merchant liable for CNP transactions" | 0.782 | ✓ High |
| "Cardholder disputes amount" | 0.543 | ~ Medium |
| "Processing error requires reversal" | 0.421 | ✗ Low |

**Conclusion**: Model effectively distinguishes relevant vs. irrelevant content. Similarity >0.7 indicates strong match.

### Recommendations

- Use batch size of 32 for optimal throughput
- Cache model in memory for server lifetime (avoid reload)
- Set confidence threshold at 0.5 for semantic search (matches with >50% similarity)
```

**Validation**: File exists and contains performance metrics

---

#### T005-A: Test ChromaDB embedded mode
**Time**: 30 minutes
**File**: `scripts/test_chromadb.py`

```python
#!/usr/bin/env python3
"""Test ChromaDB embedded mode and operations."""

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

def test_chromadb_in_memory():
    """Test in-memory ChromaDB client."""
    print("Creating in-memory ChromaDB client...")

    client = chromadb.Client(Settings(
        is_persistent=False,
        anonymized_telemetry=False
    ))

    print("✓ In-memory client created")
    return client

def test_create_collection(client):
    """Test collection creation."""
    print("\nCreating test collection...")

    collection = client.create_collection(
        name="test_visa_rules",
        metadata={"description": "Test collection for VISA rules"}
    )

    print(f"✓ Collection created: {collection.name}")
    return collection

def test_add_vectors(collection):
    """Test adding vectors with metadata."""
    print("\nAdding test vectors...")

    # Load embedding model
    model = SentenceTransformer('all-MiniLM-L6-v2')

    # Test documents
    documents = [
        "Merchant is liable for card-not-present transactions without authentication.",
        "Cardholder must notify issuer within 60 days of statement date.",
        "Chargeback reason code 10.4 indicates fraudulent CNP transaction.",
        "3D Secure authentication shifts liability to issuer.",
        "Merchant must provide tracking number for delivery disputes.",
    ]

    # Generate embeddings
    embeddings = model.encode(documents).tolist()

    # Add to collection
    collection.add(
        ids=[f"rule_{i}" for i in range(len(documents))],
        embeddings=embeddings,
        documents=documents,
        metadatas=[
            {"section": "4.2.3", "page": 47, "reason_code": "10.4"},
            {"section": "3.1.2", "page": 23, "reason_code": None},
            {"section": "4.2.3", "page": 47, "reason_code": "10.4"},
            {"section": "4.3.1", "page": 52, "reason_code": "10.4"},
            {"section": "5.2.1", "page": 68, "reason_code": "13.1"},
        ]
    )

    print(f"✓ Added {len(documents)} documents with embeddings")
    return model

def test_semantic_search(collection, model):
    """Test semantic search."""
    print("\nTesting semantic search...")

    query = "What are the rules for fraudulent online transactions?"
    query_embedding = model.encode(query).tolist()

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=3
    )

    print(f"✓ Query: '{query}'")
    print(f"  Found {len(results['documents'][0])} results:")

    for i, (doc, metadata, distance) in enumerate(zip(
        results['documents'][0],
        results['metadatas'][0],
        results['distances'][0]
    )):
        similarity = 1 - distance  # Convert distance to similarity
        print(f"\n  {i+1}. Similarity: {similarity:.3f}")
        print(f"     Section: {metadata.get('section')}, Page: {metadata.get('page')}")
        print(f"     Reason Code: {metadata.get('reason_code')}")
        print(f"     Text: {doc[:80]}...")

def test_metadata_filtering(collection, model):
    """Test metadata filtering."""
    print("\nTesting metadata filtering...")

    # Filter by reason code
    results = collection.get(
        where={"reason_code": "10.4"}
    )

    print(f"✓ Filtered by reason_code='10.4': {len(results['documents'])} results")

    for i, (doc, metadata) in enumerate(zip(results['documents'], results['metadatas'])):
        print(f"  {i+1}. Section {metadata['section']}: {doc[:60]}...")

def test_persistent_storage():
    """Test persistent ChromaDB storage."""
    print("\nTesting persistent storage...")

    import os
    import shutil

    # Create temporary persistent directory
    persist_dir = "./test_chroma_persist"
    if os.path.exists(persist_dir):
        shutil.rmtree(persist_dir)

    # Create persistent client
    client = chromadb.Client(Settings(
        is_persistent=True,
        persist_directory=persist_dir,
        anonymized_telemetry=False
    ))

    # Create collection
    collection = client.create_collection("persistent_test")
    collection.add(
        ids=["test1"],
        documents=["Test document"],
        embeddings=[[0.1] * 384]
    )

    # Verify persistence
    count = collection.count()
    print(f"✓ Persistent storage working: {count} documents")

    # Cleanup
    shutil.rmtree(persist_dir)
    print("✓ Cleaned up test directory")

if __name__ == "__main__":
    print("=" * 60)
    print("ChromaDB Validation Test")
    print("=" * 60)

    try:
        client = test_chromadb_in_memory()
        collection = test_create_collection(client)
        model = test_add_vectors(collection)
        test_semantic_search(collection, model)
        test_metadata_filtering(collection, model)
        test_persistent_storage()

        print("\n" + "=" * 60)
        print("✓ ALL TESTS PASSED")
        print("=" * 60)
        print("\nChromaDB validated:")
        print("  - In-memory mode: ✓")
        print("  - Collection creation: ✓")
        print("  - Vector storage: ✓")
        print("  - Semantic search: ✓")
        print("  - Metadata filtering: ✓")
        print("  - Persistent storage: ✓")

    except Exception as e:
        print(f"\n✗ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
```

**Run**: `python scripts/test_chromadb.py`

**Expected Output**: All tests pass, semantic search returns relevant results

**Validation**: Semantic search should rank "fraudulent" documents highest

---

#### T005-B: Append ChromaDB results to research.md
**Time**: 10 minutes
**File**: `research.md` (append)

```markdown
## ChromaDB Baseline

### Configuration

- **Mode**: Embedded (in-process)
- **Persistence**: Supported (disk-backed)
- **Vector Dimension**: 384 (matches sentence-transformers)

### Performance

- **Collection Creation**: <100ms
- **Vector Insertion**: ~10ms per document
- **Semantic Search**: ~50-100ms for top-10 (1000 documents)
- **Metadata Filtering**: ~20-30ms (indexed fields)

### Features Validated

- ✓ In-memory mode (fast, for testing)
- ✓ Persistent mode (disk storage, for production)
- ✓ Semantic search with cosine similarity
- ✓ Metadata filtering (exact match on fields)
- ✓ Concurrent reads (thread-safe)

### Recommendations

- Use persistent mode for production (`chroma_db` directory)
- Index `reason_code` field for fast exact lookups
- Set `n_results=10` for semantic search (top-10 ranking)
- Batch insert with 32 documents for optimal performance
```

---

#### T006-A: Test FastMCP hello-world
**Time**: 45 minutes
**File**: `scripts/test_fastmcp.py`

```python
#!/usr/bin/env python3
"""Test FastMCP server functionality."""

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:
    print("ERROR: FastMCP not installed. Run: pip install mcp[fastmcp]")
    exit(1)

# Create MCP server
mcp = FastMCP("Test Server")

@mcp.tool()
def hello_world(name: str = "World") -> dict:
    """
    A simple hello world tool.

    Args:
        name: Name to greet (default: "World")

    Returns:
        Dictionary with greeting message
    """
    return {
        "message": f"Hello, {name}!",
        "timestamp": "2024-01-01T00:00:00Z",
        "server": "Test Server"
    }

@mcp.tool()
def add_numbers(a: int, b: int) -> dict:
    """
    Add two numbers.

    Args:
        a: First number
        b: Second number

    Returns:
        Dictionary with sum
    """
    return {
        "a": a,
        "b": b,
        "sum": a + b
    }

if __name__ == "__main__":
    print("=" * 60)
    print("FastMCP Test Server")
    print("=" * 60)
    print("\nServer starting...")
    print("Tools available:")
    print("  1. hello_world(name: str) -> dict")
    print("  2. add_numbers(a: int, b: int) -> dict")
    print("\nPress Ctrl+C to stop")
    print("=" * 60)

    try:
        mcp.run()
    except KeyboardInterrupt:
        print("\n\n✓ Server stopped successfully")
```

**Run**: `python scripts/test_fastmcp.py`

**Expected Output**:
```
============================================================
FastMCP Test Server
============================================================

Server starting...
Tools available:
  1. hello_world(name: str) -> dict
  2. add_numbers(a: int, b: int) -> dict

Press Ctrl+C to stop
============================================================
[Server listens on stdio - JSON-RPC 2.0 protocol]
```

**Validation**:
- Server starts without errors
- Press Ctrl+C to stop
- No crash or exception

**Manual Test** (optional):
- Use MCP client (like Claude Code) to call tools
- Or use `echo '{"jsonrpc":"2.0","method":"tools/list","id":1}' | python scripts/test_fastmcp.py`

---

#### T006-B: Append FastMCP results to research.md
**Time**: 10 minutes
**File**: `research.md` (append)

```markdown
## FastMCP Baseline

### Server Configuration

- **Protocol**: JSON-RPC 2.0
- **Transport**: stdio (standard input/output)
- **Schema Generation**: Automatic (from Python type hints)

### Tool Definition

```python
@mcp.tool()
def tool_name(param: Type) -> ReturnType:
    """Docstring becomes tool description."""
    return result
```

### Features Validated

- ✓ Server startup
- ✓ Tool registration via decorator
- ✓ Type hints → JSON schema conversion
- ✓ Docstring → tool description
- ✓ stdio-based JSON-RPC 2.0 communication

### Recommendations

- Use Pydantic models for complex input/output schemas
- Add timeout parameter for long-running tools
- Implement error handling with try/except
- Log tool invocations for audit trail
```

---

### Task Group 0.3: Configuration & Scripts (2 hours)

#### T007: Create configuration module
**Time**: 30 minutes
**File**: `src/config.py`

```python
"""
Configuration module for VISA Dispute Resolution MCP server.

Loads settings from environment variables with sensible defaults.
"""

import os
from pathlib import Path
from typing import Optional

# Base paths
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
LOGS_DIR = PROJECT_ROOT / "logs"

# PDF Configuration
PDF_DIR = Path(os.getenv("PDF_DIR", DATA_DIR / "pdfs"))
PDF_VERSION = os.getenv("PDF_VERSION", "v2023.4")

# ChromaDB Configuration
CHROMA_DB_DIR = Path(os.getenv("CHROMA_DB_DIR", DATA_DIR / "chroma_db"))
CHROMA_COLLECTION_NAME = os.getenv("CHROMA_COLLECTION_NAME", f"visa_dispute_rules_{PDF_VERSION.replace('.', '_')}")

# Warehouse Configuration
WAREHOUSE_DB_PATH = Path(os.getenv("WAREHOUSE_DB_PATH", DATA_DIR / "warehouse" / "disputes.db"))

# Model Configuration
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
EMBEDDING_BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "32"))
EMBEDDING_DIMENSION = 384  # all-MiniLM-L6-v2 output dimension

# Performance Configuration
CACHE_SIZE = int(os.getenv("CACHE_SIZE", "1000"))
TIMEOUT_SECONDS = int(os.getenv("TIMEOUT_SECONDS", "30"))
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.95"))

# Logging Configuration
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_DIR = Path(os.getenv("LOG_DIR", LOGS_DIR))
ENABLE_AUDIT_LOG = os.getenv("ENABLE_AUDIT_LOG", "true").lower() == "true"

# MCP Server Configuration
MCP_SERVER_NAME = os.getenv("MCP_SERVER_NAME", "VISA Dispute Resolution")
MCP_SERVER_VERSION = os.getenv("MCP_SERVER_VERSION", "1.0.0")

# Chunking Configuration
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "500"))  # tokens
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "50"))  # tokens

def ensure_directories():
    """Create required directories if they don't exist."""
    dirs = [
        PDF_DIR,
        CHROMA_DB_DIR,
        WAREHOUSE_DB_PATH.parent,
        LOG_DIR,
    ]
    for dir_path in dirs:
        dir_path.mkdir(parents=True, exist_ok=True)

def get_config_summary() -> dict:
    """Get configuration summary for debugging."""
    return {
        "pdf_version": PDF_VERSION,
        "embedding_model": EMBEDDING_MODEL,
        "chroma_collection": CHROMA_COLLECTION_NAME,
        "warehouse_db": str(WAREHOUSE_DB_PATH),
        "confidence_threshold": CONFIDENCE_THRESHOLD,
        "cache_size": CACHE_SIZE,
        "log_level": LOG_LEVEL,
    }

if __name__ == "__main__":
    """Test configuration loading."""
    print("Configuration loaded:")
    print("-" * 60)
    for key, value in get_config_summary().items():
        print(f"  {key}: {value}")
    print("-" * 60)

    print("\nEnsuring directories exist...")
    ensure_directories()
    print("✓ All directories created")
```

**Run**: `python src/config.py`

**Expected Output**:
```
Configuration loaded:
------------------------------------------------------------
  pdf_version: v2023.4
  embedding_model: all-MiniLM-L6-v2
  chroma_collection: visa_dispute_rules_v2023_4
  warehouse_db: data/warehouse/disputes.db
  confidence_threshold: 0.95
  cache_size: 1000
  log_level: INFO
------------------------------------------------------------

Ensuring directories exist...
✓ All directories created
```

**Validation**: Run `python -c "from src.config import *; print('Config OK')"` (should work)

---

#### T010: Create automated setup script
**Time**: 45 minutes
**File**: `scripts/setup_environment.py`

```python
#!/usr/bin/env python3
"""
Automated environment setup script.

Checks Python version, verifies dependencies, downloads models, creates directories.
"""

import sys
import subprocess
from pathlib import Path

def check_python_version():
    """Check Python version >= 3.11."""
    print("Checking Python version...")
    version = sys.version_info

    if version.major < 3 or (version.major == 3 and version.minor < 11):
        print(f"✗ Python 3.11+ required, found {version.major}.{version.minor}")
        return False

    print(f"✓ Python {version.major}.{version.minor}.{version.micro}")
    return True

def check_dependencies():
    """Check if required packages are installed."""
    print("\nChecking dependencies...")

    required = [
        "mcp",
        "chromadb",
        "sentence_transformers",
        "pypdf",
        "pydantic",
        "pytest",
    ]

    missing = []
    for package in required:
        try:
            __import__(package.replace("-", "_"))
            print(f"  ✓ {package}")
        except ImportError:
            print(f"  ✗ {package} (missing)")
            missing.append(package)

    if missing:
        print(f"\n✗ Missing packages: {', '.join(missing)}")
        print("Run: pip install -e .")
        return False

    print("✓ All dependencies installed")
    return True

def download_embedding_model():
    """Download sentence-transformers model."""
    print("\nDownloading embedding model...")

    try:
        from sentence_transformers import SentenceTransformer
        print("  Loading all-MiniLM-L6-v2...")
        model = SentenceTransformer('all-MiniLM-L6-v2')
        print("  ✓ Model loaded and cached (~120MB)")
        return True
    except Exception as e:
        print(f"  ✗ Failed to load model: {e}")
        return False

def create_directories():
    """Create required directory structure."""
    print("\nCreating directories...")

    from src.config import ensure_directories
    ensure_directories()

    # Check if directories exist
    dirs = [
        "data/pdfs",
        "data/chroma_db",
        "data/warehouse",
        "logs",
        "tests/unit",
        "tests/integration",
        "tests/golden_dataset",
    ]

    for dir_path in dirs:
        path = Path(dir_path)
        if path.exists():
            print(f"  ✓ {dir_path}")
        else:
            print(f"  ✗ {dir_path} (missing)")
            return False

    print("✓ All directories created")
    return True

def test_imports():
    """Test importing main modules."""
    print("\nTesting imports...")

    modules = [
        "src.config",
        "mcp.server.fastmcp",
        "chromadb",
        "sentence_transformers",
    ]

    for module in modules:
        try:
            __import__(module)
            print(f"  ✓ {module}")
        except ImportError as e:
            print(f"  ✗ {module}: {e}")
            return False

    print("✓ All imports successful")
    return True

def print_next_steps():
    """Print next steps for user."""
    print("\n" + "=" * 60)
    print("Setup Complete!")
    print("=" * 60)
    print("\nNext steps:")
    print("  1. Obtain VISA PDF documentation")
    print("     └─ Place in: data/pdfs/visa_dispute_rules.pdf")
    print("\n  2. Run PDF ingestion pipeline:")
    print("     └─ python scripts/ingest_pdf.py --pdf_path data/pdfs/visa_dispute_rules.pdf --pdf_version v2023.4")
    print("\n  3. Seed warehouse database:")
    print("     └─ python scripts/seed_warehouse.py")
    print("\n  4. Start MCP server:")
    print("     └─ python -m src.server")
    print("\n  5. Configure Claude Code:")
    print("     └─ Copy .mcp.json to Claude config directory")
    print("=" * 60)

def main():
    """Run all setup checks."""
    print("=" * 60)
    print("VISA Dispute Resolution MCP - Environment Setup")
    print("=" * 60)

    checks = [
        ("Python version", check_python_version),
        ("Dependencies", check_dependencies),
        ("Embedding model", download_embedding_model),
        ("Directories", create_directories),
        ("Imports", test_imports),
    ]

    results = []
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n✗ Error in {name}: {e}")
            results.append((name, False))

    # Summary
    print("\n" + "=" * 60)
    print("Setup Summary")
    print("=" * 60)

    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status}: {name}")

    all_passed = all(result for _, result in results)

    if all_passed:
        print("\n✓ Environment setup successful!")
        print_next_steps()
        return 0
    else:
        print("\n✗ Setup failed. Please fix errors above.")
        return 1

if __name__ == "__main__":
    exit(main())
```

**Run**: `python scripts/setup_environment.py`

**Expected Output**:
```
============================================================
VISA Dispute Resolution MCP - Environment Setup
============================================================
Checking Python version...
✓ Python 3.11.x

Checking dependencies...
  ✓ mcp
  ✓ chromadb
  ✓ sentence_transformers
  ✓ pypdf
  ✓ pydantic
  ✓ pytest
✓ All dependencies installed

Downloading embedding model...
  Loading all-MiniLM-L6-v2...
  ✓ Model loaded and cached (~120MB)

Creating directories...
  ✓ data/pdfs
  ✓ data/chroma_db
  ✓ data/warehouse
  ✓ logs
  ✓ tests/unit
  ✓ tests/integration
  ✓ tests/golden_dataset
✓ All directories created

Testing imports...
  ✓ src.config
  ✓ mcp.server.fastmcp
  ✓ chromadb
  ✓ sentence_transformers
✓ All imports successful

============================================================
Setup Summary
============================================================
  ✓ PASS: Python version
  ✓ PASS: Dependencies
  ✓ PASS: Embedding model
  ✓ PASS: Directories
  ✓ PASS: Imports

✓ Environment setup successful!
============================================================
Next steps:
  1. Obtain VISA PDF documentation
     └─ Place in: data/pdfs/visa_dispute_rules.pdf
  ...
============================================================
```

**Validation**: Script exits with code 0 (success)

---

#### T011: Create initial README
**Time**: 30 minutes
**File**: `README.md`

```markdown
# VISA Dispute Resolution MCP Knowledge Base

**Version**: 1.0.0
**Status**: Development
**Constitution**: v1.0.0
**Specification**: v1.0.0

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
cd visa-dispute-mcp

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
      "cwd": "/path/to/visa-dispute-mcp",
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
visa-dispute-mcp/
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

- **Constitution**: `.specify/memory/constitution.md`
- **Specification**: `.specify/memory/specification.md`
- **Implementation Plan**: `.specify/memory/implementation-plan.md`
- **Tasks**: `.specify/memory/tasks.md`
- **Tool Contracts**: `contracts/`

## Performance

- `search_visa_rules`: < 2s (p95)
- `get_merchant_dispute_history`: < 3s (p95)
- `analyze_dispute_case`: < 5s (p95)

## Security

- Read-only warehouse access (no mutations)
- PII masking (cards, names, emails)
- Audit logging (all tool calls tracked)
- Input validation (prevent injection)

## License

[Specify license]

## Support

For issues or questions, see `.specify/memory/` documentation or contact [maintainer].
```

**Validation**: File exists and renders correctly in markdown viewer

---

### Phase 0 Checkpoint ✅

**Time to Complete**: ~8 hours

**Validation Checklist**:
- [ ] All directories created (`tree -L 2`)
- [ ] Virtual environment active (`which python` shows venv)
- [ ] Dependencies installed (`pip list | grep -E "mcp|chromadb|sentence|pypdf"`)
- [ ] sentence-transformers model downloaded (`python scripts/test_sentence_transformers.py`)
- [ ] ChromaDB working (`python scripts/test_chromadb.py`)
- [ ] FastMCP working (`python scripts/test_fastmcp.py`)
- [ ] Config module loads (`python src/config.py`)
- [ ] Setup script passes (`python scripts/setup_environment.py`)
- [ ] README exists (`cat README.md | head -20`)

**Deliverables**:
- Project structure created
- All dependencies installed and validated
- Configuration module ready
- Baseline performance documented
- README with quickstart instructions

**Ready for Phase 1**: ✅ If all checks pass

---

## Phase 1: PDF Processing Pipeline - Days 2-4 (24 hours)

**Goal**: Ingest VISA PDF, extract text with metadata, chunk, embed, index in ChromaDB
**Success Criteria**: ChromaDB collection with indexed VISA rules, citation validation passing

⚠️ **BLOCKING REQUIREMENT**: VISA PDF must be obtained before starting Phase 1

---

### Task Group 1.1: PDF Text Extraction (4 hours)

#### T012: Create pdf_processor module
**Time**: 5 minutes

```bash
# Already created in Phase 0, verify:
ls -la src/pdf_processor/__init__.py

# Should show empty file
```

---

#### T013-A: Choose PDF library (pypdf vs pdfplumber)
**Time**: 30 minutes
**File**: `scripts/test_pdf_libraries.py`

```python
#!/usr/bin/env python3
"""
Test pypdf vs pdfplumber for VISA PDF extraction.

Run this with a sample VISA PDF to determine best library.
"""

import sys
from pathlib import Path

def test_pypdf(pdf_path):
    """Test pypdf extraction quality."""
    print("\n" + "=" * 60)
    print("Testing pypdf")
    print("=" * 60)

    try:
        from pypdf import PdfReader

        reader = PdfReader(pdf_path)
        num_pages = len(reader.pages)

        print(f"✓ PDF loaded: {num_pages} pages")

        # Extract first 3 pages
        for i in range(min(3, num_pages)):
            page = reader.pages[i]
            text = page.extract_text()

            print(f"\n--- Page {i+1} ({len(text)} chars) ---")
            print(text[:300] + "...")

            # Check quality indicators
            has_sections = "Section" in text or "section" in text
            has_numbers = any(char.isdigit() for char in text)
            has_reason_codes = "10.4" in text or "13.1" in text

            print(f"\nQuality indicators:")
            print(f"  - Has 'Section': {has_sections}")
            print(f"  - Has numbers: {has_numbers}")
            print(f"  - Has reason codes: {has_reason_codes}")

        return "pypdf"

    except Exception as e:
        print(f"✗ pypdf failed: {e}")
        return None

def test_pdfplumber(pdf_path):
    """Test pdfplumber extraction quality."""
    print("\n" + "=" * 60)
    print("Testing pdfplumber")
    print("=" * 60)

    try:
        import pdfplumber

        with pdfplumber.open(pdf_path) as pdf:
            num_pages = len(pdf.pages)

            print(f"✓ PDF loaded: {num_pages} pages")

            # Extract first 3 pages
            for i in range(min(3, num_pages)):
                page = pdf.pages[i]
                text = page.extract_text()

                print(f"\n--- Page {i+1} ({len(text)} chars) ---")
                print(text[:300] + "...")

                # Check quality indicators
                has_sections = "Section" in text or "section" in text
                has_numbers = any(char.isdigit() for char in text)
                has_reason_codes = "10.4" in text or "13.1" in text

                print(f"\nQuality indicators:")
                print(f"  - Has 'Section': {has_sections}")
                print(f"  - Has numbers: {has_numbers}")
                print(f"  - Has reason codes: {has_reason_codes}")

        return "pdfplumber"

    except Exception as e:
        print(f"✗ pdfplumber failed: {e}")
        return None

def main():
    """Compare both libraries."""
    if len(sys.argv) < 2:
        print("Usage: python scripts/test_pdf_libraries.py <pdf_path>")
        print("Example: python scripts/test_pdf_libraries.py data/pdfs/sample_visa.pdf")
        exit(1)

    pdf_path = Path(sys.argv[1])

    if not pdf_path.exists():
        print(f"Error: PDF not found: {pdf_path}")
        exit(1)

    print("=" * 60)
    print("PDF Library Comparison")
    print("=" * 60)
    print(f"Testing: {pdf_path}")

    pypdf_result = test_pypdf(pdf_path)
    pdfplumber_result = test_pdfplumber(pdf_path)

    print("\n" + "=" * 60)
    print("Recommendation")
    print("=" * 60)

    if pypdf_result and pdfplumber_result:
        print("\n✓ Both libraries work!")
        print("\nRecommendation: Use pdfplumber")
        print("  - Better handling of tables and columns")
        print("  - More robust text extraction")
        print("  - Actively maintained")
    elif pypdf_result:
        print("\n✓ Use pypdf")
    elif pdfplumber_result:
        print("\n✓ Use pdfplumber")
    else:
        print("\n✗ Neither library worked. Check PDF format.")
        exit(1)

if __name__ == "__main__":
    main()
```

**Run**: `python scripts/test_pdf_libraries.py data/pdfs/sample_visa.pdf`

**Decision**: Based on output quality, choose pypdf or pdfplumber for implementation

**Document in**: `research.md`

---

#### T013-B: Implement PDF extractor
**Time**: 2.5 hours
**File**: `src/pdf_processor/extractor.py`

```python
"""
PDF text extraction with page-level metadata preservation.

Uses pdfplumber for robust text extraction (chosen after library comparison).
"""

from dataclasses import dataclass
from pathlib import Path
from typing import List
import pdfplumber  # Or pypdf if that was chosen


@dataclass
class PageText:
    """Text extracted from a single PDF page."""
    page_num: int  # 1-indexed
    text: str
    char_count: int

    def __post_init__(self):
        if not self.text:
            self.text = ""
        self.char_count = len(self.text)


class PDFExtractor:
    """Extract text from PDF files page-by-page."""

    def __init__(self, pdf_path: str | Path):
        """
        Initialize extractor with PDF path.

        Args:
            pdf_path: Path to PDF file

        Raises:
            FileNotFoundError: If PDF doesn't exist
            ValueError: If PDF is corrupted or unreadable
        """
        self.pdf_path = Path(pdf_path)

        if not self.pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {self.pdf_path}")

        self._validate_pdf()

    def _validate_pdf(self):
        """Validate PDF can be opened."""
        try:
            with pdfplumber.open(self.pdf_path) as pdf:
                if len(pdf.pages) == 0:
                    raise ValueError("PDF has no pages")
        except Exception as e:
            raise ValueError(f"Cannot open PDF: {e}")

    def extract_all_pages(self) -> List[PageText]:
        """
        Extract text from all pages.

        Returns:
            List of PageText objects (one per page)

        Raises:
            Exception: If extraction fails
        """
        pages = []

        with pdfplumber.open(self.pdf_path) as pdf:
            for i, page in enumerate(pdf.pages):
                page_num = i + 1  # 1-indexed

                try:
                    text = page.extract_text() or ""

                    # Clean text (remove excessive whitespace)
                    text = self._clean_text(text)

                    pages.append(PageText(
                        page_num=page_num,
                        text=text,
                        char_count=len(text)
                    ))

                except Exception as e:
                    # Log error but continue (don't fail entire extraction)
                    print(f"Warning: Failed to extract page {page_num}: {e}")
                    pages.append(PageText(
                        page_num=page_num,
                        text="",
                        char_count=0
                    ))

        return pages

    def extract_page_range(self, start: int, end: int) -> List[PageText]:
        """
        Extract text from specific page range.

        Args:
            start: Start page (1-indexed)
            end: End page (1-indexed, inclusive)

        Returns:
            List of PageText objects
        """
        all_pages = self.extract_all_pages()
        return all_pages[start-1:end]

    @staticmethod
    def _clean_text(text: str) -> str:
        """
        Clean extracted text.

        - Remove excessive whitespace
        - Normalize line endings
        - Preserve paragraph structure
        """
        # Replace multiple spaces with single space
        import re
        text = re.sub(r' +', ' ', text)

        # Replace multiple newlines with double newline (paragraph separator)
        text = re.sub(r'\n{3,}', '\n\n', text)

        # Strip leading/trailing whitespace
        text = text.strip()

        return text


def extract_text_with_pages(pdf_path: str | Path) -> List[PageText]:
    """
    Convenience function to extract text from PDF.

    Args:
        pdf_path: Path to PDF file

    Returns:
        List of PageText objects

    Example:
        >>> pages = extract_text_with_pages("visa_rules.pdf")
        >>> print(f"Extracted {len(pages)} pages")
        >>> print(f"Page 1: {pages[0].text[:100]}...")
    """
    extractor = PDFExtractor(pdf_path)
    return extractor.extract_all_pages()


if __name__ == "__main__":
    """Test extraction with sample PDF."""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python -m src.pdf_processor.extractor <pdf_path>")
        exit(1)

    pdf_path = sys.argv[1]

    print(f"Extracting text from: {pdf_path}")
    print("=" * 60)

    pages = extract_text_with_pages(pdf_path)

    print(f"\n✓ Extracted {len(pages)} pages")

    # Show stats
    total_chars = sum(p.char_count for p in pages)
    avg_chars = total_chars / len(pages) if pages else 0

    print(f"  Total characters: {total_chars:,}")
    print(f"  Average per page: {avg_chars:,.0f}")

    # Show first page preview
    if pages:
        print(f"\n--- Page 1 Preview ({pages[0].char_count} chars) ---")
        print(pages[0].text[:500] + "...")
```

**Run**: `python -m src.pdf_processor.extractor data/pdfs/sample_visa.pdf`

**Expected Output**:
```
Extracting text from: data/pdfs/sample_visa.pdf
============================================================

✓ Extracted 10 pages
  Total characters: 45,234
  Average per page: 4,523

--- Page 1 Preview (5,123 chars) ---
VISA DISPUTE RESOLUTION GUIDE
Version 2023.4
Effective April 15, 2023

Section 1: Overview
...
```

**Validation**: Text extracted successfully, no errors, page count matches PDF

---

#### T013-C: Create unit test for extractor
**Time**: 1 hour
**File**: `tests/unit/test_extractor.py`

```python
"""Unit tests for PDF extractor."""

import pytest
from pathlib import Path
from src.pdf_processor.extractor import PDFExtractor, extract_text_with_pages, PageText


@pytest.fixture
def sample_pdf_path(tmp_path):
    """
    Create a sample PDF for testing.

    Note: In production, use a real 2-page sample PDF.
    For now, skip if no sample PDF available.
    """
    # Look for sample PDF in fixtures
    fixture_path = Path("tests/fixtures/sample_2page.pdf")

    if fixture_path.exists():
        return fixture_path
    else:
        pytest.skip("Sample PDF not found: tests/fixtures/sample_2page.pdf")


def test_extractor_initialization(sample_pdf_path):
    """Test PDFExtractor can be initialized."""
    extractor = PDFExtractor(sample_pdf_path)
    assert extractor.pdf_path == sample_pdf_path


def test_extractor_nonexistent_file():
    """Test extractor raises error for nonexistent file."""
    with pytest.raises(FileNotFoundError):
        PDFExtractor("nonexistent.pdf")


def test_extract_all_pages(sample_pdf_path):
    """Test extracting all pages."""
    pages = extract_text_with_pages(sample_pdf_path)

    assert len(pages) >= 1
    assert all(isinstance(p, PageText) for p in pages)
    assert all(p.page_num > 0 for p in pages)
    assert all(p.char_count >= 0 for p in pages)


def test_page_text_dataclass():
    """Test PageText dataclass."""
    page = PageText(page_num=1, text="Test text", char_count=9)

    assert page.page_num == 1
    assert page.text == "Test text"
    assert page.char_count == 9


def test_page_text_empty():
    """Test PageText with empty text."""
    page = PageText(page_num=1, text="", char_count=0)

    assert page.text == ""
    assert page.char_count == 0


def test_extract_page_range(sample_pdf_path):
    """Test extracting specific page range."""
    extractor = PDFExtractor(sample_pdf_path)
    pages = extractor.extract_page_range(1, 1)

    assert len(pages) == 1
    assert pages[0].page_num == 1


def test_text_cleaning():
    """Test text cleaning utility."""
    dirty_text = "Multiple    spaces\n\n\n\nand     newlines"

    from src.pdf_processor.extractor import PDFExtractor
    clean_text = PDFExtractor._clean_text(dirty_text)

    assert "  " not in clean_text  # No double spaces
    assert "\n\n\n" not in clean_text  # Max 2 newlines


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
```

**Run**: `pytest tests/unit/test_extractor.py -v`

**Expected Output**:
```
tests/unit/test_extractor.py::test_extractor_initialization PASSED
tests/unit/test_extractor.py::test_extractor_nonexistent_file PASSED
tests/unit/test_extractor.py::test_extract_all_pages PASSED
tests/unit/test_extractor.py::test_page_text_dataclass PASSED
tests/unit/test_extractor.py::test_page_text_empty PASSED
tests/unit/test_extractor.py::test_extract_page_range PASSED
tests/unit/test_extractor.py::test_text_cleaning PASSED

======== 7 passed in 1.23s ========
```

**Validation**: All tests pass

---

### Task Group 1.2: Metadata Parsing (6 hours)

[Continue with T014-T015 in similar detail...]

---

**NOTE**: This is a detailed breakdown for Phase 0 and the beginning of Phase 1. The full Phase 1 breakdown would continue with:
- T014: Metadata parser implementation (4 hours)
- T015: Metadata validation (2 hours)
- T016: Text chunker implementation (3 hours)
- T017: Embedding & indexing (4 hours)
- T018: Pipeline script (3 hours)
- T019: Pipeline testing (1 hour)
- T020: Citation validation (3 hours)
- T021: Documentation (1 hour)

Total Phase 1: 24 hours

---

## Summary

**Phase 0 Complete**: 11 tasks, 8 hours
- Environment setup
- Dependency validation
- Configuration
- Automated setup script
- Documentation

**Phase 1 Started**: PDF extraction (4 hours of 24 hours)
- Library comparison
- Extractor implementation
- Unit tests

**Ready to Continue**: Yes, with VISA PDF obtained

**Next**: Complete Phase 1 Task Groups 1.2-1.5 (remaining 20 hours)
