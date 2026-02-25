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

    try:
        from src.config import ensure_directories
        ensure_directories()
    except Exception as e:
        print(f"  ✗ Failed to create directories: {e}")
        return False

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
