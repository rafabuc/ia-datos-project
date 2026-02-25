"""
Output formatting for VISA rules search results.

Transforms ChromaDB results to Pydantic models and structured output.
"""

import logging
from typing import List, Dict

from src.models import VisaRule, SearchVisaRulesOutput

logger = logging.getLogger(__name__)


def format_rule_output(
    rules: List[Dict],
    query_time_ms: int,
    search_type: str,
    error: str = None
) -> SearchVisaRulesOutput:
    """
    Format search results into SearchVisaRulesOutput model.

    Args:
        rules: List of rule dictionaries from search
        query_time_ms: Query execution time in milliseconds
        search_type: Type of search performed ('exact', 'semantic', 'hybrid')
        error: Error message if search failed

    Returns:
        SearchVisaRulesOutput with formatted results
    """
    if error:
        logger.error(f"Formatting error response: {error}")
        return SearchVisaRulesOutput(
            rules=[],
            query_time_ms=query_time_ms,
            total_results=0,
            search_type=search_type,
            error=error
        )

    # Transform rules to Pydantic models
    visa_rules = []
    for rule_dict in rules:
        try:
            visa_rule = _transform_to_visa_rule(rule_dict)
            visa_rules.append(visa_rule)
        except Exception as e:
            logger.warning(f"Failed to transform rule: {e}")
            continue

    logger.info(f"Formatted {len(visa_rules)} rules for output")

    return SearchVisaRulesOutput(
        rules=visa_rules,
        query_time_ms=query_time_ms,
        total_results=len(visa_rules),
        search_type=search_type,
        error=None
    )


def _transform_to_visa_rule(rule_dict: Dict) -> VisaRule:
    """
    Transform rule dictionary to VisaRule Pydantic model.

    Args:
        rule_dict: Rule dictionary from search results

    Returns:
        VisaRule model

    Raises:
        ValueError: If required fields are missing
    """
    metadata = rule_dict.get('metadata', {})

    # Extract fields with defaults
    rule_code = metadata.get('reason_code', '') or metadata.get('section', 'N/A')
    section = metadata.get('section', '')
    page = metadata.get('page')
    rule_text = rule_dict.get('text', '')
    effective_date = metadata.get('effective_date', '')
    pdf_version = metadata.get('pdf_version', '')
    confidence_score = rule_dict.get('confidence_score', 0)

    # Validate required fields
    if not rule_text:
        raise ValueError("Missing rule_text")
    if not page or page < 1:
        raise ValueError(f"Invalid page number: {page}")

    return VisaRule(
        rule_code=rule_code,
        section=section,
        page=page,
        rule_text=rule_text,
        effective_date=effective_date,
        pdf_version=pdf_version,
        confidence_score=confidence_score
    )


def format_error_output(
    error_message: str,
    query_time_ms: int,
    search_type: str = "unknown"
) -> SearchVisaRulesOutput:
    """
    Format error response.

    Args:
        error_message: Error message
        query_time_ms: Query execution time
        search_type: Type of search attempted

    Returns:
        SearchVisaRulesOutput with error
    """
    logger.error(f"Formatting error output: {error_message}")

    return SearchVisaRulesOutput(
        rules=[],
        query_time_ms=query_time_ms,
        total_results=0,
        search_type=search_type,
        error=error_message
    )


def format_dict_output(output: SearchVisaRulesOutput) -> Dict:
    """
    Convert SearchVisaRulesOutput to dictionary for MCP response.

    Args:
        output: SearchVisaRulesOutput model

    Returns:
        Dictionary representation
    """
    return output.model_dump()
