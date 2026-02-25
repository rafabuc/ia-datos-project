#!/usr/bin/env python3
"""
Performance Benchmarking Script for VISA Dispute Resolution MCP.

Tests all 3 MCP tools under various conditions and measures performance.
"""

import sys
import time
import statistics
from pathlib import Path
from typing import List, Dict, Any
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.rules_engine.search import search_rules
from src.warehouse_adapter.query import query_merchant_disputes, get_readonly_connection
from src.warehouse_adapter.pii_masking import mask_records
from src.warehouse_adapter.aggregator import calculate_statistics
from src.resolution_engine.analyzer import analyze_case


def benchmark_tool(tool_name: str, tool_func, iterations: int = 10) -> Dict[str, Any]:
    """
    Benchmark a tool function multiple times.

    Args:
        tool_name: Name of the tool being benchmarked
        tool_func: Function to benchmark (no arguments)
        iterations: Number of iterations

    Returns:
        Dict with performance metrics
    """
    latencies = []
    errors = 0

    print(f"\n  Running {iterations} iterations...")

    for i in range(iterations):
        start_time = time.time()
        try:
            tool_func()
            latency_ms = (time.time() - start_time) * 1000
            latencies.append(latency_ms)

            if (i + 1) % 10 == 0:
                print(f"    Completed {i + 1}/{iterations} iterations")
        except Exception as e:
            errors += 1
            print(f"    Error on iteration {i + 1}: {e}")

    if not latencies:
        return {
            "tool": tool_name,
            "iterations": iterations,
            "errors": errors,
            "success_rate": 0.0
        }

    # Calculate percentiles
    latencies_sorted = sorted(latencies)

    return {
        "tool": tool_name,
        "iterations": iterations,
        "successful": len(latencies),
        "errors": errors,
        "success_rate": len(latencies) / iterations,
        "mean_ms": statistics.mean(latencies),
        "median_ms": statistics.median(latencies),
        "stdev_ms": statistics.stdev(latencies) if len(latencies) > 1 else 0,
        "min_ms": min(latencies),
        "max_ms": max(latencies),
        "p50_ms": latencies_sorted[int(len(latencies_sorted) * 0.50)],
        "p95_ms": latencies_sorted[int(len(latencies_sorted) * 0.95)],
        "p99_ms": latencies_sorted[int(len(latencies_sorted) * 0.99)] if len(latencies_sorted) > 10 else latencies_sorted[-1],
    }


def print_metrics(metrics: Dict[str, Any], sla_ms: int = None):
    """Print performance metrics in a readable format."""
    print(f"\n  Results:")
    print(f"    Successful: {metrics['successful']}/{metrics['iterations']}")
    print(f"    Success rate: {metrics['success_rate']:.1%}")

    if metrics['successful'] > 0:
        print(f"    Mean latency: {metrics['mean_ms']:.1f}ms")
        print(f"    Median (p50): {metrics['p50_ms']:.1f}ms")
        print(f"    p95 latency: {metrics['p95_ms']:.1f}ms")
        print(f"    p99 latency: {metrics['p99_ms']:.1f}ms")
        print(f"    Min/Max: {metrics['min_ms']:.1f}ms / {metrics['max_ms']:.1f}ms")
        print(f"    Std dev: {metrics['stdev_ms']:.1f}ms")

        if sla_ms:
            sla_met = metrics['p95_ms'] < sla_ms
            status = "✓ PASS" if sla_met else "✗ FAIL"
            print(f"    SLA ({sla_ms}ms): {status} (p95={metrics['p95_ms']:.1f}ms)")
            return sla_met

    return False


def main():
    """Run performance benchmarks for all tools."""
    print("=" * 70)
    print("VISA Dispute Resolution MCP - Performance Benchmarking")
    print("=" * 70)

    all_slas_met = True

    # Benchmark 1: search_visa_rules
    print("\n[1/3] Benchmarking: search_visa_rules")
    print("  Test: Exact lookup by reason code")

    def test_search_exact():
        search_rules(query="fraud", reason_code="10.4", limit=5)

    metrics_search_exact = benchmark_tool("search_visa_rules (exact)", test_search_exact, iterations=20)
    sla_met = print_metrics(metrics_search_exact, sla_ms=2000)
    all_slas_met = all_slas_met and sla_met

    print("\n  Test: Semantic search")

    def test_search_semantic():
        search_rules(query="fraudulent card not present transaction", reason_code=None, limit=10)

    metrics_search_semantic = benchmark_tool("search_visa_rules (semantic)", test_search_semantic, iterations=20)
    sla_met = print_metrics(metrics_search_semantic, sla_ms=2000)
    all_slas_met = all_slas_met and sla_met

    # Benchmark 2: get_merchant_dispute_history
    print("\n[2/3] Benchmarking: get_merchant_dispute_history")
    print("  Test: Merchant with history")

    def test_merchant_history():
        conn = get_readonly_connection()
        try:
            disputes = query_merchant_disputes("MERCH-12345", limit=100, conn=conn)
            masked = mask_records(disputes)
            stats = calculate_statistics(masked)
        finally:
            conn.close()

    metrics_merchant = benchmark_tool("get_merchant_dispute_history", test_merchant_history, iterations=20)
    sla_met = print_metrics(metrics_merchant, sla_ms=3000)
    all_slas_met = all_slas_met and sla_met

    # Benchmark 3: analyze_dispute_case
    print("\n[3/3] Benchmarking: analyze_dispute_case")
    print("  Test: Complete case analysis")

    test_case = """
    **Transaction Amount**: $500.00
    **Reason Code**: 10.4
    **Merchant ID**: MERCH-12345
    **Evidence Provided**: None
    **Narrative**: Cardholder claims fraudulent CNP transaction without 3DS.
    """

    def test_analyze_case():
        analyze_case(test_case)

    metrics_analyze = benchmark_tool("analyze_dispute_case", test_analyze_case, iterations=10)
    sla_met = print_metrics(metrics_analyze, sla_ms=5000)
    all_slas_met = all_slas_met and sla_met

    # Summary
    print("\n" + "=" * 70)
    print("Performance Summary")
    print("=" * 70)

    tools_summary = [
        ("search_visa_rules (exact)", metrics_search_exact, 2000),
        ("search_visa_rules (semantic)", metrics_search_semantic, 2000),
        ("get_merchant_dispute_history", metrics_merchant, 3000),
        ("analyze_dispute_case", metrics_analyze, 5000),
    ]

    print("\n{:<35} {:<10} {:<10} {:<10}".format("Tool", "p50 (ms)", "p95 (ms)", "SLA"))
    print("-" * 70)

    for tool_name, metrics, sla in tools_summary:
        if metrics['successful'] > 0:
            sla_met = "✓ PASS" if metrics['p95_ms'] < sla else "✗ FAIL"
            print("{:<35} {:<10.1f} {:<10.1f} {:<10}".format(
                tool_name,
                metrics['p50_ms'],
                metrics['p95_ms'],
                f"{sla_met} (<{sla}ms)"
            ))

    print("\n" + "=" * 70)

    if all_slas_met:
        print("✓ ALL PERFORMANCE SLAs MET")
        print("=" * 70)
        print("\nSystem performance is within acceptable limits.")
        return 0
    else:
        print("✗ SOME PERFORMANCE SLAs FAILED")
        print("=" * 70)
        print("\nRecommendations:")
        print("  - Check system resources (CPU, memory)")
        print("  - Ensure ChromaDB is on SSD storage")
        print("  - Verify embedding model is cached")
        print("  - Consider increasing batch size or cache size")
        return 1


if __name__ == "__main__":
    try:
        exit(main())
    except KeyboardInterrupt:
        print("\n\nBenchmarking interrupted by user.")
        exit(1)
    except Exception as e:
        print(f"\n\nUnexpected error during benchmarking: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
