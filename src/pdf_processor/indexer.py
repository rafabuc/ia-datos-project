"""
ChromaDB indexing module for embedding and storing text chunks.

Handles:
- Embedding generation using sentence-transformers
- Batch processing for performance
- ChromaDB collection creation and management
- Metadata indexing for fast filtering
"""

import logging
from typing import List, Optional
from pathlib import Path

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

from src.models import Chunk
from src.config import (
    CHROMA_DB_DIR,
    EMBEDDING_MODEL,
    EMBEDDING_BATCH_SIZE,
    EMBEDDING_DIMENSION
)

logger = logging.getLogger(__name__)


class IndexingError(Exception):
    """Raised when indexing fails."""
    pass


def index_chunks(
    chunks: List[Chunk],
    collection_name: str,
    chroma_db_path: Optional[str] = None,
    model_name: Optional[str] = None,
    batch_size: int = EMBEDDING_BATCH_SIZE
) -> chromadb.Collection:
    """
    Index chunks in ChromaDB with embeddings.

    Process:
    1. Load sentence-transformers model
    2. Generate embeddings in batches
    3. Create or get ChromaDB collection
    4. Store chunks with metadata

    Args:
        chunks: List of Chunk objects to index
        collection_name: Name for ChromaDB collection
        chroma_db_path: Path to ChromaDB storage (default: from config)
        model_name: Embedding model name (default: from config)
        batch_size: Batch size for embedding generation

    Returns:
        ChromaDB Collection object

    Raises:
        IndexingError: If indexing fails
    """
    if not chunks:
        raise ValueError("Cannot index empty chunks list")

    db_path = Path(chroma_db_path or CHROMA_DB_DIR)
    model_name = model_name or EMBEDDING_MODEL

    logger.info(f"Indexing {len(chunks)} chunks to collection '{collection_name}'")
    logger.info(f"ChromaDB path: {db_path}")
    logger.info(f"Model: {model_name}")

    # Load embedding model
    logger.info("Loading embedding model...")
    try:
        model = SentenceTransformer(model_name)
        logger.info(f"Model loaded: {model_name} (dimension={EMBEDDING_DIMENSION})")
    except Exception as e:
        raise IndexingError(f"Failed to load model {model_name}: {e}")

    # Create ChromaDB client
    try:
        db_path.mkdir(parents=True, exist_ok=True)
        client = chromadb.PersistentClient(
            path=str(db_path),
            settings=Settings(anonymized_telemetry=False)
        )
        logger.info("ChromaDB client created")
    except Exception as e:
        raise IndexingError(f"Failed to create ChromaDB client: {e}")

    # Get or create collection
    try:
        collection = client.get_or_create_collection(
            name=collection_name,
            metadata={"description": "VISA dispute rules vector index"}
        )
        logger.info(f"Collection '{collection_name}' ready (existing count: {collection.count()})")
    except Exception as e:
        raise IndexingError(f"Failed to create collection: {e}")

    # Generate embeddings in batches
    logger.info(f"Generating embeddings (batch_size={batch_size})...")
    try:
        texts = [chunk.text for chunk in chunks]
        embeddings = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            batch_embeddings = model.encode(batch, show_progress_bar=False)
            embeddings.extend(batch_embeddings.tolist())

            if (i + batch_size) % (batch_size * 10) == 0:
                logger.info(f"Embedded {i + len(batch)}/{len(texts)} chunks...")

        logger.info(f"Generated {len(embeddings)} embeddings")
    except Exception as e:
        raise IndexingError(f"Failed to generate embeddings: {e}")

    # Prepare data for ChromaDB
    ids = [f"chunk_{chunk.chunk_index}" for chunk in chunks]
    documents = [chunk.text for chunk in chunks]
    metadatas = [
        {
            "section": chunk.metadata.section or "",
            "page": chunk.metadata.page,
            "reason_code": chunk.metadata.reason_code or "",
            "title": chunk.metadata.title or "",
            "effective_date": chunk.metadata.effective_date or "",
            "pdf_version": chunk.metadata.pdf_version,
            "chunk_index": chunk.chunk_index
        }
        for chunk in chunks
    ]

    # Add to collection
    logger.info(f"Adding {len(chunks)} chunks to ChromaDB...")
    try:
        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas
        )
        logger.info(f"✓ Successfully indexed {len(chunks)} chunks")
    except Exception as e:
        raise IndexingError(f"Failed to add chunks to ChromaDB: {e}")

    # Log statistics
    _log_index_statistics(collection, chunks)

    return collection


def get_collection(
    collection_name: str,
    chroma_db_path: Optional[str] = None
) -> chromadb.Collection:
    """
    Get existing ChromaDB collection.

    Args:
        collection_name: Collection name
        chroma_db_path: Path to ChromaDB storage

    Returns:
        ChromaDB Collection object

    Raises:
        IndexingError: If collection does not exist
    """
    db_path = Path(chroma_db_path or CHROMA_DB_DIR)

    try:
        client = chromadb.PersistentClient(
            path=str(db_path),
            settings=Settings(anonymized_telemetry=False)
        )
        collection = client.get_collection(name=collection_name)
        logger.info(f"Retrieved collection '{collection_name}' ({collection.count()} items)")
        return collection
    except ValueError:
        raise IndexingError(f"Collection '{collection_name}' not found at {db_path}")
    except Exception as e:
        raise IndexingError(f"Failed to get collection: {e}")


def delete_collection(
    collection_name: str,
    chroma_db_path: Optional[str] = None
) -> None:
    """
    Delete a ChromaDB collection.

    Args:
        collection_name: Collection name to delete
        chroma_db_path: Path to ChromaDB storage
    """
    db_path = Path(chroma_db_path or CHROMA_DB_DIR)

    try:
        client = chromadb.PersistentClient(
            path=str(db_path),
            settings=Settings(anonymized_telemetry=False)
        )
        client.delete_collection(name=collection_name)
        logger.info(f"Deleted collection '{collection_name}'")
    except ValueError:
        logger.warning(f"Collection '{collection_name}' does not exist")
    except Exception as e:
        logger.error(f"Failed to delete collection: {e}")


def list_collections(chroma_db_path: Optional[str] = None) -> List[str]:
    """
    List all ChromaDB collections.

    Args:
        chroma_db_path: Path to ChromaDB storage

    Returns:
        List of collection names
    """
    db_path = Path(chroma_db_path or CHROMA_DB_DIR)

    try:
        client = chromadb.PersistentClient(
            path=str(db_path),
            settings=Settings(anonymized_telemetry=False)
        )
        collections = client.list_collections()
        collection_names = [c.name for c in collections]
        logger.info(f"Found {len(collection_names)} collections: {collection_names}")
        return collection_names
    except Exception as e:
        logger.error(f"Failed to list collections: {e}")
        return []


def _log_index_statistics(collection: chromadb.Collection, chunks: List[Chunk]) -> None:
    """Log statistics about indexed data."""
    total_count = collection.count()

    # Count unique values
    unique_sections = len(set(c.metadata.section for c in chunks if c.metadata.section))
    unique_reason_codes = len(set(c.metadata.reason_code for c in chunks if c.metadata.reason_code))
    unique_pages = len(set(c.metadata.page for c in chunks))

    logger.info("=" * 60)
    logger.info("Index Statistics:")
    logger.info(f"  Total chunks in collection: {total_count}")
    logger.info(f"  Unique sections: {unique_sections}")
    logger.info(f"  Unique reason codes: {unique_reason_codes}")
    logger.info(f"  Unique pages: {unique_pages}")
    logger.info("=" * 60)


def create_embedding_model(model_name: Optional[str] = None) -> SentenceTransformer:
    """
    Create and return embedding model.

    Useful for reusing model across multiple indexing operations.

    Args:
        model_name: Model name (default: from config)

    Returns:
        SentenceTransformer model
    """
    model_name = model_name or EMBEDDING_MODEL
    logger.info(f"Loading embedding model: {model_name}")
    model = SentenceTransformer(model_name)
    logger.info(f"✓ Model loaded (dimension={EMBEDDING_DIMENSION})")
    return model
