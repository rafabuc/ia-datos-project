#!/usr/bin/env python3
"""
Server Startup Validation Script.

Validates that all system components are ready before starting the MCP server.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import (
    CHROMA_DB_DIR,
    WAREHOUSE_DB_PATH,
    PDF_DIR,
    LOG_DIR,
    EMBEDDING_MODEL
)


def validate_python_version():
    """Validate Python version >= 3.11."""
    print("\n1. Checking Python version...")
    version = sys.version_info

    if version.major < 3 or (version.major == 3 and version.minor < 11):
        print(f"  ✗ Python 3.11+ required, found {version.major}.{version.minor}")
        return False

    print(f"  ✓ Python {version.major}.{version.minor}.{version.micro}")
    return True


def validate_dependencies():
    """Validate required packages are installed."""
    print("\n2. Checking dependencies...")

    required = {
        "mcp": "mcp",
        "chromadb": "chromadb",
        "sentence_transformers": "sentence_transformers",
        "pypdf": "pypdf",
        "pydantic": "pydantic",
    }

    missing = []
    for package, import_name in required.items():
        try:
            __import__(import_name.replace("-", "_"))
            print(f"  ✓ {package}")
        except ImportError:
            print(f"  ✗ {package} (missing)")
            missing.append(package)

    if missing:
        print(f"\n  ✗ Missing packages: {', '.join(missing)}")
        print("  Run: pip install -e .")
        return False

    return True


def validate_directories():
    """Validate required directories exist."""
    print("\n3. Checking directories...")

    required_dirs = {
        "ChromaDB": CHROMA_DB_DIR,
        "Warehouse": WAREHOUSE_DB_PATH.parent,
        "Logs": LOG_DIR,
    }

    all_exist = True
    for name, path in required_dirs.items():
        if path.exists():
            print(f"  ✓ {name}: {path}")
        else:
            print(f"  ✗ {name}: {path} (missing)")
            all_exist = False

    return all_exist


def validate_warehouse_database():
    """Validate warehouse database exists and has data."""
    print("\n4. Checking warehouse database...")

    if not WAREHOUSE_DB_PATH.exists():
        print(f"  ✗ Warehouse database not found: {WAREHOUSE_DB_PATH}")
        print("  Run: python scripts/seed_warehouse.py")
        return False

    print(f"  ✓ Database exists: {WAREHOUSE_DB_PATH}")

    # Check if database has data
    import sqlite3
    try:
        conn = sqlite3.connect(f"file:{WAREHOUSE_DB_PATH}?mode=ro", uri=True)
        cursor = conn.execute("SELECT COUNT(*) FROM disputes")
        count = cursor.fetchone()[0]
        conn.close()

        if count == 0:
            print(f"  ✗ Database is empty (0 disputes)")
            return False

        print(f"  ✓ Database has {count} disputes")
        return True

    except Exception as e:
        print(f"  ✗ Database error: {e}")
        return False


def validate_chromadb():
    """Validate ChromaDB is accessible."""
    print("\n5. Checking ChromaDB...")

    if not CHROMA_DB_DIR.exists():
        print(f"  ⚠️  ChromaDB directory not found: {CHROMA_DB_DIR}")
        print("  Note: ChromaDB will be created on first use")
        print("  To pre-populate, run: python scripts/ingest_pdf.py")
        return True  # Not critical - can be empty

    print(f"  ✓ ChromaDB directory exists: {CHROMA_DB_DIR}")

    # Check if collection exists
    try:
        import chromadb
        from chromadb.config import Settings

        client = chromadb.Client(Settings(
            is_persistent=True,
            persist_directory=str(CHROMA_DB_DIR),
            anonymized_telemetry=False
        ))

        collections = client.list_collections()

        if len(collections) == 0:
            print(f"  ⚠️  No collections found in ChromaDB")
            print("  Note: Run PDF ingestion to populate rules")
            return True  # Not critical for validation

        print(f"  ✓ Found {len(collections)} collection(s)")
        for coll in collections:
            count = coll.count()
            print(f"    - {coll.name}: {count} documents")

        return True

    except Exception as e:
        print(f"  ⚠️  ChromaDB warning: {e}")
        return True  # Non-critical


def validate_embedding_model():
    """Validate sentence-transformers model can be loaded."""
    print("\n6. Checking embedding model...")

    try:
        from sentence_transformers import SentenceTransformer
        print(f"  Loading model: {EMBEDDING_MODEL}...")

        model = SentenceTransformer(EMBEDDING_MODEL)

        # Test embedding
        test_text = "Test sentence"
        embedding = model.encode(test_text)

        print(f"  ✓ Model loaded successfully")
        print(f"  ✓ Embedding dimension: {len(embedding)}")

        return True

    except Exception as e:
        print(f"  ✗ Model loading failed: {e}")
        return False


def validate_imports():
    """Validate all main modules can be imported."""
    print("\n7. Checking module imports...")

    modules = [
        "src.config",
        "src.models",
        "src.server",
        "src.rules_engine.search",
        "src.warehouse_adapter.query",
        "src.resolution_engine.analyzer",
    ]

    all_ok = True
    for module in modules:
        try:
            __import__(module)
            print(f"  ✓ {module}")
        except ImportError as e:
            print(f"  ✗ {module}: {e}")
            all_ok = False

    return all_ok


def print_summary(results):
    """Print validation summary."""
    print("\n" + "=" * 60)
    print("Validation Summary")
    print("=" * 60)

    checks = [
        ("Python version", results[0]),
        ("Dependencies", results[1]),
        ("Directories", results[2]),
        ("Warehouse database", results[3]),
        ("ChromaDB", results[4]),
        ("Embedding model", results[5]),
        ("Module imports", results[6]),
    ]

    for name, passed in checks:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"  {status}: {name}")

    all_passed = all(results)

    print("\n" + "=" * 60)
    if all_passed:
        print("✓ ALL CHECKS PASSED")
        print("=" * 60)
        print("\nServer is ready to start!")
        print("\nTo start the MCP server:")
        print("  python -m src.server")
        print("\nOr via Claude Code MCP:")
        print("  Configure .mcp.json in Claude Code settings")
        return 0
    else:
        print("✗ SOME CHECKS FAILED")
        print("=" * 60)
        print("\nPlease fix the errors above before starting the server.")
        return 1


def main():
    """Run all validation checks."""
    print("=" * 60)
    print("VISA Dispute Resolution MCP - Server Validation")
    print("=" * 60)

    results = []

    try:
        results.append(validate_python_version())
        results.append(validate_dependencies())
        results.append(validate_directories())
        results.append(validate_warehouse_database())
        results.append(validate_chromadb())
        results.append(validate_embedding_model())
        results.append(validate_imports())

        return print_summary(results)

    except KeyboardInterrupt:
        print("\n\nValidation interrupted by user.")
        return 1
    except Exception as e:
        print(f"\n\n✗ Unexpected error during validation: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())
