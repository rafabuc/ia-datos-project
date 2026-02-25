#!/usr/bin/env python3
"""
Golden dataset test suite for VISA rules search.

Tests search functionality against known queries with expected results.
Requires 100% pass rate for all assertions.

Usage:
    python tests/golden_dataset/test_golden_rules.py
    python tests/golden_dataset/test_golden_rules.py --verbose
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Any

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.rules_engine.search import search_rules, SearchError


def load_golden_dataset(dataset_path: str = None) -> Dict[str, Any]:
    """Load golden dataset from JSON file."""
    if dataset_path is None:
        dataset_path = Path(__file__).parent / "golden_queries.json"

    with open(dataset_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def validate_result(
    result: Dict[str, Any],
    expected: Dict[str, Any],
    query_id: str,
    verbose: bool = False
) -> List[str]:
    """
    Validate a single search result against expected criteria.

    Returns:
        List of validation errors (empty if all checks pass)
    """
    errors = []

    # Check minimum results
    if 'min_results' in expected:
        if len(result['results']) < expected['min_results']:
            errors.append(
                f"Expected at least {expected['min_results']} results, got {len(result['results'])}"
            )

    # Check maximum results
    if 'max_results' in expected:
        if len(result['results']) > expected['max_results']:
            errors.append(
                f"Expected at most {expected['max_results']} results, got {len(result['results'])}"
            )

    # Check search type
    if 'search_type' in expected:
        if result['search_type'] != expected['search_type']:
            errors.append(
                f"Expected search_type '{expected['search_type']}', got '{result['search_type']}'"
            )

    # Check results contain expected reason code (exact match)
    if 'must_contain_reason_code' in expected:
        found_codes = [r['metadata'].get('reason_code') for r in result['results']]
        if expected['must_contain_reason_code'] not in found_codes:
            errors.append(
                f"Expected reason code '{expected['must_contain_reason_code']}' not found in results"
            )

    # Check results contain at least one of expected reason codes
    if 'expected_reason_codes' in expected and result['results']:
        found_codes = [r['metadata'].get('reason_code') for r in result['results']]
        found_any = any(code in found_codes for code in expected['expected_reason_codes'])
        if not found_any:
            errors.append(
                f"Expected one of {expected['expected_reason_codes']}, got {found_codes[:5]}"
            )

    # Check minimum confidence score
    if 'min_confidence' in expected and result['results']:
        first_confidence = result['results'][0]['confidence_score']
        if first_confidence < expected['min_confidence']:
            errors.append(
                f"Expected min confidence {expected['min_confidence']}, got {first_confidence}"
            )

    # Check title keywords (case-insensitive)
    if 'expected_title_keywords' in expected and result['results']:
        first_title = result['results'][0]['metadata'].get('title', '').lower()
        found_keyword = any(
            keyword.lower() in first_title
            for keyword in expected['expected_title_keywords']
        )
        if not found_keyword:
            errors.append(
                f"Expected title to contain one of {expected['expected_title_keywords']}, got '{first_title}'"
            )

    if verbose and not errors:
        print(f"    ✓ All validations passed for {query_id}")

    return errors


def run_golden_tests(dataset_path: str = None, verbose: bool = False) -> bool:
    """
    Run all golden dataset tests.

    Returns:
        True if all tests pass, False otherwise
    """
    print("=" * 80)
    print("GOLDEN DATASET TEST SUITE")
    print("=" * 80)

    # Load dataset
    try:
        dataset = load_golden_dataset(dataset_path)
        print(f"Loaded dataset: {dataset['description']}")
        print(f"Total queries: {dataset['metadata']['total_queries']}")
        print(f"Collection: {dataset['collection']}")
    except Exception as e:
        print(f"[ERROR] Failed to load golden dataset: {e}")
        return False

    queries = dataset['queries']
    total_queries = len(queries)
    passed_queries = 0
    failed_queries = 0
    all_errors = []

    print(f"\nRunning {total_queries} test queries...\n")

    # Run each query
    for i, query_spec in enumerate(queries, 1):
        query_id = query_spec['id']
        query_name = query_spec['name']

        if verbose:
            print(f"\n[{i}/{total_queries}] {query_id}: {query_name}")
            print(f"  Query: '{query_spec['query']}'")
            if query_spec.get('reason_code'):
                print(f"  Reason code: {query_spec['reason_code']}")
        else:
            print(f"[{i}/{total_queries}] {query_id}: ", end='', flush=True)

        try:
            # Execute search
            results, search_type = search_rules(
                query=query_spec['query'],
                reason_code=query_spec.get('reason_code'),
                limit=query_spec['max_results']
            )

            # Prepare result dict for validation
            result_dict = {
                'results': results,
                'search_type': search_type
            }

            # Validate results
            errors = validate_result(
                result_dict,
                query_spec['expected'],
                query_id,
                verbose=verbose
            )

            if errors:
                failed_queries += 1
                if not verbose:
                    print("[FAIL]")
                print(f"  Validation errors:")
                for error in errors:
                    print(f"    - {error}")
                all_errors.append({
                    'query_id': query_id,
                    'query_name': query_name,
                    'errors': errors
                })
            else:
                passed_queries += 1
                if not verbose:
                    print("[PASS]")

        except SearchError as e:
            failed_queries += 1
            error_msg = f"Search failed: {e}"
            if not verbose:
                print("[FAIL]")
            print(f"  {error_msg}")
            all_errors.append({
                'query_id': query_id,
                'query_name': query_name,
                'errors': [error_msg]
            })

        except Exception as e:
            failed_queries += 1
            error_msg = f"Unexpected error: {e}"
            if not verbose:
                print("[FAIL]")
            print(f"  {error_msg}")
            all_errors.append({
                'query_id': query_id,
                'query_name': query_name,
                'errors': [error_msg]
            })

    # Print summary
    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    print(f"Total queries: {total_queries}")
    print(f"Passed: {passed_queries}")
    print(f"Failed: {failed_queries}")

    success_rate = (passed_queries / total_queries * 100) if total_queries > 0 else 0
    print(f"Success rate: {success_rate:.1f}%")

    if failed_queries > 0:
        print(f"\n{failed_queries} FAILED QUERIES:")
        for failure in all_errors:
            print(f"\n  {failure['query_id']}: {failure['query_name']}")
            for error in failure['errors']:
                print(f"    - {error}")
    else:
        print("\n✓ All golden dataset tests passed successfully!")

    # Print breakdown by category
    if verbose:
        print("\nBreakdown by category:")
        exact_count = dataset['metadata']['exact_queries']
        semantic_count = dataset['metadata']['semantic_queries']
        hybrid_count = dataset['metadata']['hybrid_queries']
        edge_count = dataset['metadata']['edge_cases']

        print(f"  Exact queries: {exact_count}")
        print(f"  Semantic queries: {semantic_count}")
        print(f"  Hybrid queries: {hybrid_count}")
        print(f"  Edge cases: {edge_count}")

    return failed_queries == 0


def parse_args():
    parser = argparse.ArgumentParser(description="Run golden dataset tests")

    parser.add_argument(
        '--dataset',
        type=str,
        help="Path to golden dataset JSON file"
    )

    parser.add_argument(
        '--verbose',
        '-v',
        action='store_true',
        help="Verbose output with detailed results"
    )

    return parser.parse_args()


def main():
    args = parse_args()

    success = run_golden_tests(
        dataset_path=args.dataset,
        verbose=args.verbose
    )

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
