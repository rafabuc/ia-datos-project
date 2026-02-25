"""
FastMCP Server for VISA Dispute Resolution.

Exposes MCP tools:
1. search_visa_rules - Search VISA dispute rules by reason code or query ✅ Phase 2
2. get_merchant_dispute_history - Retrieve merchant dispute history ✅ Phase 4
3. analyze_dispute_case - Analyze dispute case and generate verdict ✅ Phase 5
"""

import logging
import time
from typing import Optional

from mcp.server.fastmcp import FastMCP

from src.config import MCP_SERVER_NAME, MCP_SERVER_VERSION, LOG_LEVEL
from src.rules_engine.search import search_rules, SearchError
from src.rules_engine.formatter import format_rule_output, format_error_output, format_dict_output
from src.rules_engine.validator import validate_rules
from src.models import SearchVisaRulesInput, GetMerchantHistoryInput, MerchantHistoryOutput, AnalyzeDisputeCaseInput
from src.warehouse_adapter.query import query_merchant_disputes, WarehouseQueryError
from src.warehouse_adapter.pii_masking import mask_records
from src.warehouse_adapter.aggregator import calculate_statistics
from src.resolution_engine.analyzer import analyze_case, AnalyzerError

# Configure logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastMCP server
mcp = FastMCP(MCP_SERVER_NAME, version=MCP_SERVER_VERSION)

logger.info(f"Initializing {MCP_SERVER_NAME} v{MCP_SERVER_VERSION}")


# ============================================================================
# User Story 1: search_visa_rules Tool
# ============================================================================

@mcp.tool()
def search_visa_rules(
    query: str,
    reason_code: Optional[str] = None,
    max_results: int = 10
) -> dict:
    """
    Search VISA dispute rules by semantic query or exact reason code.

    Use this tool to find relevant VISA dispute resolution rules based on:
    - Exact reason code lookup (e.g., "10.4")
    - Semantic search for concepts (e.g., "fraudulent card-not-present transactions")
    - Hybrid search (tries exact match first, falls back to semantic)

    Args:
        query: Search query or description of the dispute scenario
        reason_code: Optional exact VISA reason code (e.g., "10.4", "13.1")
        max_results: Maximum number of results to return (default: 10, max: 50)

    Returns:
        Dictionary with:
        - rules: List of matching VISA rules with full text, section, page, confidence
        - query_time_ms: Query execution time
        - total_results: Number of results found
        - search_type: Type of search performed ('exact', 'semantic', 'hybrid')
        - error: Error message if search failed (None if successful)

    Examples:
        # Exact lookup
        search_visa_rules(query="Reason code 10.4", reason_code="10.4")

        # Semantic search
        search_visa_rules(query="fraudulent CNP transaction without 3DS")

        # Hybrid (exact first, semantic fallback)
        search_visa_rules(query="authorization issues", reason_code="13.1")
    """
    start_time = time.time()

    try:
        # Validate input
        logger.info(f"search_visa_rules called: query='{query[:50]}...', reason_code={reason_code}, max_results={max_results}")

        input_model = SearchVisaRulesInput(
            query=query,
            reason_code=reason_code,
            max_results=max_results
        )

        # Perform search
        rules, search_type = search_rules(
            query=input_model.query,
            reason_code=input_model.reason_code,
            limit=input_model.max_results
        )

        # Validate results
        validation = validate_rules(rules)
        if not validation['valid']:
            logger.error(f"Validation failed: {validation['errors']}")
            query_time_ms = int((time.time() - start_time) * 1000)
            return format_dict_output(format_error_output(
                error_message=f"Validation failed: {', '.join(validation['errors'])}",
                query_time_ms=query_time_ms,
                search_type=search_type
            ))

        # Log warnings for low-confidence results
        if validation['warnings']:
            for warning in validation['warnings']:
                logger.warning(warning)

        # Format output
        query_time_ms = int((time.time() - start_time) * 1000)
        output = format_rule_output(
            rules=rules,
            query_time_ms=query_time_ms,
            search_type=search_type
        )

        logger.info(
            f"search_visa_rules completed: {output.total_results} results, "
            f"{query_time_ms}ms, search_type={search_type}"
        )

        return format_dict_output(output)

    except SearchError as e:
        logger.error(f"Search error: {e}")
        query_time_ms = int((time.time() - start_time) * 1000)
        return format_dict_output(format_error_output(
            error_message=str(e),
            query_time_ms=query_time_ms,
            search_type="error"
        ))
    except Exception as e:
        logger.error(f"Unexpected error in search_visa_rules: {e}", exc_info=True)
        query_time_ms = int((time.time() - start_time) * 1000)
        return format_dict_output(format_error_output(
            error_message=f"Internal server error: {str(e)}",
            query_time_ms=query_time_ms,
            search_type="error"
        ))


# ============================================================================
# User Story 2: get_merchant_dispute_history Tool
# ============================================================================

@mcp.tool()
def get_merchant_dispute_history(
    merchant_id: str,
    reason_code: Optional[str] = None,
    limit: int = 100
) -> dict:
    """
    Retrieve historical dispute data and statistics for a merchant.

    Use this tool to analyze a merchant's dispute history, including:
    - Total dispute count
    - Win rate (issuer vs acquirer verdicts)
    - Breakdown by reason code
    - Average dispute amount
    - Recent dispute cases

    Args:
        merchant_id: Merchant identifier (e.g., "MERCH-12345")
        reason_code: Optional filter by specific VISA reason code
        limit: Maximum number of cases to retrieve (default: 100, max: 1000)

    Returns:
        Dictionary with:
        - merchant_id: Merchant identifier
        - total_disputes: Total dispute count
        - breakdown_by_reason_code: Dict of reason_code -> count
        - verdict_distribution: Dict of verdict -> count
        - win_rate_issuer: Issuer win rate (0-1 range)
        - average_amount: Average dispute amount
        - recent_cases: List of recent dispute cases (masked PII)

    Examples:
        # Get all disputes for merchant
        get_merchant_dispute_history(merchant_id="MERCH-12345")

        # Filter by specific reason code
        get_merchant_dispute_history(merchant_id="MERCH-12345", reason_code="10.4")
    """
    start_time = time.time()

    try:
        # Validate input
        logger.info(f"get_merchant_dispute_history called: merchant_id={merchant_id}, reason_code={reason_code}, limit={limit}")

        input_model = GetMerchantHistoryInput(
            merchant_id=merchant_id,
            reason_code=reason_code,
            limit=limit
        )

        # Query warehouse
        disputes = query_merchant_disputes(
            merchant_id=input_model.merchant_id,
            reason_code=input_model.reason_code,
            limit=input_model.limit
        )

        # Mask PII in all records
        masked_disputes = mask_records(disputes)

        # Calculate statistics
        stats = calculate_statistics(masked_disputes)

        # Create output model
        output = MerchantHistoryOutput(
            merchant_id=input_model.merchant_id,
            total_disputes=stats['total_disputes'],
            breakdown_by_reason_code=stats['breakdown_by_reason_code'],
            verdict_distribution=stats['verdict_distribution'],
            win_rate_issuer=stats['win_rate_issuer'],
            average_amount=stats['average_amount'],
            recent_cases=stats['recent_cases']
        )

        query_time_ms = int((time.time() - start_time) * 1000)

        logger.info(
            f"get_merchant_dispute_history completed: {output.total_disputes} disputes, "
            f"{query_time_ms}ms"
        )

        # Return as dict
        return output.model_dump()

    except WarehouseQueryError as e:
        logger.error(f"Warehouse query error: {e}")
        query_time_ms = int((time.time() - start_time) * 1000)
        return {
            "merchant_id": merchant_id,
            "total_disputes": 0,
            "breakdown_by_reason_code": {},
            "verdict_distribution": {},
            "win_rate_issuer": 0.0,
            "average_amount": 0.0,
            "recent_cases": [],
            "error": str(e),
            "query_time_ms": query_time_ms
        }
    except Exception as e:
        logger.error(f"Unexpected error in get_merchant_dispute_history: {e}", exc_info=True)
        query_time_ms = int((time.time() - start_time) * 1000)
        return {
            "merchant_id": merchant_id,
            "total_disputes": 0,
            "breakdown_by_reason_code": {},
            "verdict_distribution": {},
            "win_rate_issuer": 0.0,
            "average_amount": 0.0,
            "recent_cases": [],
            "error": f"Internal server error: {str(e)}",
            "query_time_ms": query_time_ms
        }


# ============================================================================
# User Story 3: analyze_dispute_case Tool
# ============================================================================

@mcp.tool()
def analyze_dispute_case(case_markdown: str) -> dict:
    """
    Analyze a dispute case and generate structured resolution recommendation.

    This tool orchestrates search_visa_rules and get_merchant_dispute_history
    to provide comprehensive dispute analysis with verdict, reasoning, and
    recommended next steps.

    Args:
        case_markdown: Markdown-formatted case description containing:
            - Transaction Amount
            - Transaction Date (optional)
            - Dispute Date (optional)
            - Merchant ID (optional, for history context)
            - Reason Code (required)
            - Evidence Provided (optional)
            - Narrative (required)

    Returns:
        Dictionary with:
        - verdict: "favor_del_emisor", "favor_del_adquirente", or "escalate_manual_review"
        - confidence_level: "high", "medium", or "low"
        - confidence_score: 0-100 numeric score
        - applicable_rules: List of relevant VISA rules with citations
        - reasoning: Step-by-step explanation of verdict
        - merchant_context: Merchant history summary (if merchant_id provided)
        - limitations: Missing information or constraints
        - recommended_actions: Next steps for case resolution
        - analysis_time_ms: Time taken for analysis

    Examples:
        # Basic dispute analysis
        analyze_dispute_case(case_markdown='''
        ## Dispute Case
        **Transaction Amount**: $500.00
        **Reason Code**: 10.4
        **Narrative**: Cardholder claims fraudulent CNP transaction.
        ''')

        # With merchant context
        analyze_dispute_case(case_markdown='''
        ## Dispute Case
        **Transaction Amount**: $500.00
        **Merchant ID**: MERCH-12345
        **Reason Code**: 10.4
        **Evidence Provided**: None
        **Narrative**: Fraudulent card-not-present transaction without 3DS.
        ''')
    """
    start_time = time.time()

    try:
        # Validate input
        logger.info(f"analyze_dispute_case called: {len(case_markdown)} chars")

        input_model = AnalyzeDisputeCaseInput(
            case_markdown=case_markdown
        )

        # Perform analysis
        output = analyze_case(input_model.case_markdown)

        analysis_time_ms = int((time.time() - start_time) * 1000)

        logger.info(
            f"analyze_dispute_case completed: verdict={output.verdict}, "
            f"confidence={output.confidence_level}, {analysis_time_ms}ms"
        )

        # Return as dict
        return output.model_dump()

    except AnalyzerError as e:
        logger.error(f"Analyzer error: {e}")
        analysis_time_ms = int((time.time() - start_time) * 1000)
        return {
            "verdict": "escalate_manual_review",
            "confidence_level": "low",
            "confidence_score": 0,
            "applicable_rules": [],
            "reasoning": [
                "Analysis failed",
                f"Error: {str(e)}",
                "Manual review required"
            ],
            "merchant_context": None,
            "limitations": [f"Analysis error: {str(e)}"],
            "recommended_actions": [
                "Escalate to senior analyst",
                "Manually review case details"
            ],
            "analysis_time_ms": analysis_time_ms
        }
    except Exception as e:
        logger.error(f"Unexpected error in analyze_dispute_case: {e}", exc_info=True)
        analysis_time_ms = int((time.time() - start_time) * 1000)
        return {
            "verdict": "escalate_manual_review",
            "confidence_level": "low",
            "confidence_score": 0,
            "applicable_rules": [],
            "reasoning": [
                "System error during analysis",
                f"Error: {str(e)}"
            ],
            "merchant_context": None,
            "limitations": [f"Internal error: {str(e)}"],
            "recommended_actions": [
                "Escalate immediately",
                "Check system logs"
            ],
            "analysis_time_ms": analysis_time_ms
        }


# ============================================================================
# Server Entrypoint
# ============================================================================

def main():
    """Start the MCP server."""
    logger.info("=" * 80)
    logger.info(f"{MCP_SERVER_NAME} v{MCP_SERVER_VERSION}")
    logger.info("=" * 80)
    logger.info("Registered tools:")
    logger.info("  1. search_visa_rules - Search VISA dispute rules")
    logger.info("  2. get_merchant_dispute_history - Retrieve merchant history")
    logger.info("  3. analyze_dispute_case - Analyze case and generate verdict")
    logger.info("=" * 80)
    logger.info("Starting MCP server...")

    # Start server (blocks)
    mcp.run()


if __name__ == "__main__":
    main()
