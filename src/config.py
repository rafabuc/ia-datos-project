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
