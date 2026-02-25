"""
Dispute Case Analyzer - Orchestrates all resolution components.

Main entry point for analyze_dispute_case tool.
"""

import time
from typing import Optional
from src.models import AnalyzeDisputeCaseOutput, ApplicableRule
from src.resolution_engine.parser import parse_case_markdown, ParserError
from src.resolution_engine.verdict_logic import determine_verdict
from src.resolution_engine.recommendation import generate_next_steps, generate_limitations

# Import tool functions (will be called directly)
from src.rules_engine.search import search_rules, SearchError
from src.warehouse_adapter.query import query_merchant_disputes, WarehouseQueryError
from src.warehouse_adapter.aggregator import get_merchant_summary


class AnalyzerError(Exception):
    """Exception raised for analyzer errors."""
    pass


def analyze_case(case_markdown: str) -> AnalyzeDisputeCaseOutput:
    """
    Analyze a dispute case and generate resolution recommendation.

    Args:
        case_markdown: Markdown-formatted case description

    Returns:
        AnalyzeDisputeCaseOutput with verdict, reasoning, and recommendations

    Raises:
        AnalyzerError: If analysis fails

    Workflow:
        1. Parse markdown -> CaseFields
        2. Search VISA rules by reason code
        3. Get merchant history (if merchant_id present)
        4. Determine verdict using rule logic
        5. Generate reasoning and recommendations
        6. Format output
    """
    start_time = time.time()

    try:
        # Step 1: Parse case markdown
        try:
            case = parse_case_markdown(case_markdown)
        except ParserError as e:
            raise AnalyzerError(f"Failed to parse case: {e}")

        # Step 2: Search VISA rules
        applicable_rules = []
        search_type = "none"

        if case.reason_code:
            try:
                rules, search_type = search_rules(
                    query=f"Reason code {case.reason_code}",
                    reason_code=case.reason_code,
                    limit=5
                )
                applicable_rules = rules
            except SearchError as e:
                # Continue without rules, will escalate
                print(f"Warning: Rule search failed: {e}")

        # Step 3: Get merchant history context
        merchant_context = None

        if case.merchant_id:
            try:
                disputes = query_merchant_disputes(
                    merchant_id=case.merchant_id,
                    limit=100
                )
                if disputes:
                    merchant_context = get_merchant_summary(disputes)
            except WarehouseQueryError as e:
                # Continue without merchant context
                print(f"Warning: Merchant history unavailable: {e}")

        # Step 4: Determine verdict
        verdict_result = determine_verdict(case, applicable_rules)

        # Step 5: Generate limitations
        limitations = generate_limitations(case, merchant_context)

        # Step 6: Generate recommendations
        recommended_actions = generate_next_steps(
            verdict=verdict_result.verdict,
            confidence_level=verdict_result.confidence_level,
            case=case,
            merchant_context=merchant_context
        )

        # Step 7: Format applicable rules for output
        formatted_rules = []
        for idx in verdict_result.applicable_rule_indices:
            if idx < len(applicable_rules):
                rule = applicable_rules[idx]
                formatted_rules.append(ApplicableRule(
                    rule_code=rule.rule_code,
                    section=rule.section,
                    page=rule.page,
                    rule_text=rule.rule_text[:200] + "..." if len(rule.rule_text) > 200 else rule.rule_text,
                    relevance_explanation=f"Applies to reason code {case.reason_code}"
                ))

        # If no rules were matched via indices, include top rules
        if not formatted_rules and applicable_rules:
            for rule in applicable_rules[:2]:  # Top 2 rules
                formatted_rules.append(ApplicableRule(
                    rule_code=rule.rule_code,
                    section=rule.section,
                    page=rule.page,
                    rule_text=rule.rule_text[:200] + "..." if len(rule.rule_text) > 200 else rule.rule_text,
                    relevance_explanation=f"Relevant to {case.reason_code} dispute"
                ))

        # Calculate analysis time
        analysis_time_ms = int((time.time() - start_time) * 1000)

        # Step 8: Create output
        output = AnalyzeDisputeCaseOutput(
            verdict=verdict_result.verdict,
            confidence_level=verdict_result.confidence_level,
            confidence_score=verdict_result.confidence_score,
            applicable_rules=formatted_rules,
            reasoning=verdict_result.rationale,
            merchant_context=merchant_context,
            limitations=limitations,
            recommended_actions=recommended_actions,
            analysis_time_ms=analysis_time_ms
        )

        return output

    except Exception as e:
        # If anything fails, return error analysis
        analysis_time_ms = int((time.time() - start_time) * 1000)

        return AnalyzeDisputeCaseOutput(
            verdict="escalate_manual_review",
            confidence_level="low",
            confidence_score=0,
            applicable_rules=[],
            reasoning=[
                "Analysis failed due to error",
                f"Error: {str(e)}",
                "Manual review required"
            ],
            merchant_context=None,
            limitations=[f"System error prevented full analysis: {str(e)}"],
            recommended_actions=[
                "Escalate to senior analyst immediately",
                "Manually review case details",
                "Check system logs for error details"
            ],
            analysis_time_ms=analysis_time_ms
        )


if __name__ == "__main__":
    """Test analyzer with sample case."""
    print("Testing Dispute Case Analyzer")
    print("=" * 60)

    # Test case: CNP fraud without 3DS
    test_case = """
## Dispute Case

**Transaction Amount**: $500.00
**Transaction Date**: 2024-06-15
**Dispute Date**: 2024-07-01
**Merchant ID**: MERCH-12345
**Reason Code**: 10.4
**Evidence Provided**: None
**Narrative**: Cardholder claims fraudulent card-not-present transaction. No 3D Secure authentication. Merchant did not provide tracking number.
"""

    print("\nAnalyzing test case...")
    print("-" * 60)

    try:
        result = analyze_case(test_case)

        print(f"\n✓ Analysis Complete")
        print(f"\nVerdict: {result.verdict}")
        print(f"Confidence: {result.confidence_level} ({result.confidence_score}%)")
        print(f"\nApplicable Rules ({len(result.applicable_rules)}):")
        for rule in result.applicable_rules:
            print(f"  - {rule.rule_code} (Section {rule.section}, Page {rule.page})")

        print(f"\nReasoning ({len(result.reasoning)} steps):")
        for i, step in enumerate(result.reasoning, 1):
            print(f"  {i}. {step}")

        if result.merchant_context:
            print(f"\nMerchant Context:")
            print(f"  {result.merchant_context}")

        if result.limitations:
            print(f"\nLimitations ({len(result.limitations)}):")
            for lim in result.limitations:
                print(f"  - {lim}")

        print(f"\nRecommended Actions ({len(result.recommended_actions)}):")
        for i, action in enumerate(result.recommended_actions, 1):
            print(f"  {i}. {action}")

        print(f"\nAnalysis Time: {result.analysis_time_ms}ms")

        print("\n" + "=" * 60)
        print("✓ Analyzer test complete")

    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
