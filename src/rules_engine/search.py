"""
VISA rules search engine.

Provides three search modes:
1. Exact lookup: Filter by exact reason_code match
2. Semantic search: Embed query and find similar chunks
3. Hybrid: Try exact first, fall back to semantic
"""

import logging
from typing import List, Dict, Optional, Tuple
from pathlib import Path

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

from src.config import CHROMA_DB_DIR, EMBEDDING_MODEL, CHROMA_COLLECTION_NAME

logger = logging.getLogger(__name__)


class SearchError(Exception):
    """Raised when search operation fails."""
    pass


def search_rules(
    query: str,
    reason_code: Optional[str] = None,
    limit: int = 10,
    collection_name: Optional[str] = None,
    chroma_db_path: Optional[str] = None,
    model_name: Optional[str] = None
) -> Tuple[List[Dict], str]:
    """
    Search VISA rules using exact, semantic, or hybrid mode.

    Args:
        query: Search query text
        reason_code: Optional exact reason code to filter by
        limit: Maximum number of results to return
        collection_name: ChromaDB collection name (default: from config)
        chroma_db_path: Path to ChromaDB storage (default: from config)
        model_name: Embedding model name (default: from config)

    Returns:
        Tuple of (results list, search_type string)
        - results: List of dicts with rule data
        - search_type: 'exact', 'semantic', or 'hybrid'

    Raises:
        SearchError: If search fails
    """
    db_path = Path(chroma_db_path or CHROMA_DB_DIR)
    collection_name = collection_name or CHROMA_COLLECTION_NAME
    model_name = model_name or EMBEDDING_MODEL

    logger.info(f"Search request: query='{query[:50]}...', reason_code={reason_code}, limit={limit}")

    # Get ChromaDB collection
    try:
        client = chromadb.PersistentClient(
            path=str(db_path),
            settings=Settings(anonymized_telemetry=False)
        )
        collection = client.get_collection(name=collection_name)
        logger.info(f"Retrieved collection '{collection_name}' ({collection.count()} chunks)")
    except ValueError:
        raise SearchError(f"Collection '{collection_name}' not found at {db_path}")
    except Exception as e:
        raise SearchError(f"Failed to connect to ChromaDB: {e}")

    # Determine search mode
    if reason_code:
        # Exact or hybrid mode
        logger.info(f"Exact/hybrid search for reason_code={reason_code}")
        exact_results = _exact_search(collection, reason_code, limit)

        if exact_results:
            logger.info(f"Exact search found {len(exact_results)} results")
            return exact_results, "exact"
        else:
            logger.warning(f"Exact search found no results for reason_code={reason_code}, falling back to semantic")
            semantic_results = _semantic_search(collection, query, limit, model_name)
            return semantic_results, "hybrid"
    else:
        # Semantic search only
        logger.info("Semantic search mode")
        semantic_results = _semantic_search(collection, query, limit, model_name)
        return semantic_results, "semantic"


def _exact_search(
    collection: chromadb.Collection,
    reason_code: str,
    limit: int
) -> List[Dict]:
    """
    Exact search by reason code using metadata filtering.

    Args:
        collection: ChromaDB collection
        reason_code: Exact reason code to match
        limit: Maximum results

    Returns:
        List of matching chunks with metadata
    """
    try:
        # Query with metadata filter
        results = collection.get(
            where={"reason_code": reason_code},
            limit=limit,
            include=["documents", "metadatas"]
        )

        # Transform to list of dicts
        chunks = []
        if results and results['ids']:
            for i in range(len(results['ids'])):
                chunk = {
                    "id": results['ids'][i],
                    "text": results['documents'][i],
                    "metadata": results['metadatas'][i],
                    "confidence_score": 100  # Exact match = 100% confidence
                }
                chunks.append(chunk)

        logger.info(f"Exact search returned {len(chunks)} results")
        return chunks

    except Exception as e:
        logger.error(f"Exact search failed: {e}")
        return []


def _semantic_search(
    collection: chromadb.Collection,
    query: str,
    limit: int,
    model_name: str
) -> List[Dict]:
    """
    Semantic search using embeddings and similarity.

    Args:
        collection: ChromaDB collection
        query: Search query text
        limit: Maximum results
        model_name: Embedding model name

    Returns:
        List of similar chunks with metadata and similarity scores
    """
    try:
        # Load embedding model
        logger.debug(f"Loading embedding model: {model_name}")
        model = SentenceTransformer(model_name)

        # Embed query
        query_embedding = model.encode([query])[0].tolist()
        logger.debug(f"Query embedded (dimension={len(query_embedding)})")

        # Query ChromaDB
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=limit,
            include=["documents", "metadatas", "distances"]
        )

        # Transform to list of dicts
        chunks = []
        if results and results['ids'][0]:
            for i in range(len(results['ids'][0])):
                # Convert distance to similarity score (0-100)
                # ChromaDB returns cosine distance (0=identical, 2=opposite)
                # Convert to similarity: (2 - distance) / 2 * 100
                distance = results['distances'][0][i]
                similarity = (2 - distance) / 2  # Convert to 0-1 range
                confidence_score = int(similarity * 100)  # Convert to 0-100

                chunk = {
                    "id": results['ids'][0][i],
                    "text": results['documents'][0][i],
                    "metadata": results['metadatas'][0][i],
                    "confidence_score": max(0, min(100, confidence_score))  # Clamp to 0-100
                }
                chunks.append(chunk)

        logger.info(f"Semantic search returned {len(chunks)} results")
        return chunks

    except Exception as e:
        logger.error(f"Semantic search failed: {e}", exc_info=True)
        raise SearchError(f"Semantic search failed: {e}")


def get_collection_stats(
    collection_name: Optional[str] = None,
    chroma_db_path: Optional[str] = None
) -> Dict:
    """
    Get statistics about the ChromaDB collection.

    Args:
        collection_name: Collection name (default: from config)
        chroma_db_path: Path to ChromaDB storage (default: from config)

    Returns:
        Dict with collection statistics

    Raises:
        SearchError: If collection not found
    """
    db_path = Path(chroma_db_path or CHROMA_DB_DIR)
    collection_name = collection_name or CHROMA_COLLECTION_NAME

    try:
        client = chromadb.PersistentClient(
            path=str(db_path),
            settings=Settings(anonymized_telemetry=False)
        )
        collection = client.get_collection(name=collection_name)

        # Get all metadata to count unique values
        all_data = collection.get(include=["metadatas"])
        metadatas = all_data['metadatas']

        unique_reason_codes = set(m.get('reason_code', '') for m in metadatas if m.get('reason_code'))
        unique_sections = set(m.get('section', '') for m in metadatas if m.get('section'))
        unique_pages = set(m.get('page') for m in metadatas if m.get('page'))

        stats = {
            "collection_name": collection_name,
            "total_chunks": collection.count(),
            "unique_reason_codes": len(unique_reason_codes),
            "unique_sections": len(unique_sections),
            "unique_pages": len(unique_pages),
            "reason_codes": sorted(list(unique_reason_codes))
        }

        logger.info(f"Collection stats: {stats['total_chunks']} chunks, {stats['unique_reason_codes']} reason codes")
        return stats

    except ValueError:
        raise SearchError(f"Collection '{collection_name}' not found at {db_path}")
    except Exception as e:
        raise SearchError(f"Failed to get collection stats: {e}")
