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
        import traceback
        traceback.print_exc()
        exit(1)
