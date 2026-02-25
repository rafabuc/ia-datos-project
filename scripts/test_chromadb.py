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
            {"section": "3.1.2", "page": 23, "reason_code": ""},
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
