#!/usr/bin/env python3
"""
Test script for VISA rules search functionality.

Tests exact search, semantic search, and hybrid search modes.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.rules_engine.search import search_rules, get_collection_stats, SearchError


def test_exact_search():
    print("\n" + "=" * 80)
    print("TEST 1: Exact Search (reason_code=10.4)")
    print("=" * 80)

    try:
        results, search_type = search_rules(
            query="Reason code 10.4",
            reason_code="10.4",
            limit=3
        )

        print(f"Search type: {search_type}")
        print(f"Results found: {len(results)}")

        if results:
            first = results[0]
            print(f"\nFirst result:")
            print(f"  Reason code: {first['metadata'].get('reason_code')}")
            print(f"  Section: {first['metadata'].get('section')}")
            print(f"  Page: {first['metadata'].get('page')}")
            print(f"  Confidence: {first['confidence_score']}%")
            print(f"  Text: {first['text'][:150]}...")
            return True
        else:
            print("  No results found")
            return False

    except SearchError as e:
        print(f"  Search failed: {e}")
        return False


def test_semantic_search():
    print("\n" + "=" * 80)
    print("TEST 2: Semantic Search")
    print("=" * 80)

    try:
        results, search_type = search_rules(
            query="fraudulent card not present transaction",
            reason_code=None,
            limit=3
        )

        print(f"Search type: {search_type}")
        print(f"Results found: {len(results)}")

        if results:
            print(f"\nTop 2 results:")
            for i, result in enumerate(results[:2], 1):
                print(f"\n{i}. Confidence: {result['confidence_score']}%")
                print(f"   Reason code: {result['metadata'].get('reason_code', 'N/A')}")
                print(f"   Section: {result['metadata'].get('section', 'N/A')}")
                print(f"   Text: {result['text'][:100]}...")
            return True
        else:
            print("  No results found")
            return False

    except SearchError as e:
        print(f"  Search failed: {e}")
        return False


def test_collection_stats():
    print("\n" + "=" * 80)
    print("TEST 3: Collection Statistics")
    print("=" * 80)

    try:
        stats = get_collection_stats()

        print(f"Collection: {stats['collection_name']}")
        print(f"Total chunks: {stats['total_chunks']}")
        print(f"Unique reason codes: {stats['unique_reason_codes']}")
        print(f"Unique pages: {stats['unique_pages']}")
        print(f"Reason codes: {', '.join(stats['reason_codes'][:8])}...")

        return stats['total_chunks'] > 0

    except SearchError as e:
        print(f"  Stats failed: {e}")
        return False


def main():
    print("\n" + "#" * 80)
    print("# VISA Rules Search Test Suite")
    print("#" * 80)

    tests = [
        ("Exact Search", test_exact_search),
        ("Semantic Search", test_semantic_search),
        ("Collection Stats", test_collection_stats),
    ]

    results = []
    for name, test_func in tests:
        try:
            passed = test_func()
            results.append((name, passed))
        except Exception as e:
            print(f"\n[ERROR] {name} crashed: {e}")
            results.append((name, False))

    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)

    passed_count = sum(1 for _, passed in results if passed)
    total_count = len(results)

    for name, passed in results:
        status = "[PASS]" if passed else "[FAIL]"
        print(f"  {status}: {name}")

    print(f"\nTotal: {passed_count}/{total_count} tests passed")

    return 0 if passed_count == total_count else 1


if __name__ == "__main__":
    sys.exit(main())
