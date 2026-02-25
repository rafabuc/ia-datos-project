"""
Result validation for VISA rules search.

Validates search results and provides warnings for low-confidence matches.
"""

import logging
import re
from typing import Dict, Optional, List

logger = logging.getLogger(__name__)

# Minimum confidence threshold for warnings
LOW_CONFIDENCE_THRESHOLD = 50


def validate_rule(rule: Dict) -> Optional[str]:
    """
    Validate a single rule result.

    Args:
        rule: Rule dictionary from search results

    Returns:
        Error message if invalid, None if valid
    """
    # Check required fields
    required_fields = ['text', 'metadata', 'confidence_score']
    missing = [f for f in required_fields if f not in rule]
    if missing:
        error = f"Missing required fields: {', '.join(missing)}"
        logger.warning(f"Validation failed: {error}")
        return error

    # Check metadata fields
    metadata = rule.get('metadata', {})
    required_metadata = ['section', 'page', 'pdf_version']
    missing_metadata = [f for f in required_metadata if f not in metadata]
    if missing_metadata:
        error = f"Missing metadata fields: {', '.join(missing_metadata)}"
        logger.warning(f"Validation failed: {error}")
        return error

    # Validate reason code format if present
    reason_code = metadata.get('reason_code', '')
    if reason_code and not _is_valid_reason_code(reason_code):
        error = f"Invalid reason code format: {reason_code}"
        logger.warning(f"Validation failed: {error}")
        return error

    # Check confidence score range
    confidence = rule.get('confidence_score', 0)
    if not isinstance(confidence, (int, float)) or confidence < 0 or confidence > 100:
        error = f"Invalid confidence score: {confidence} (must be 0-100)"
        logger.warning(f"Validation failed: {error}")
        return error

    # Check page number
    page = metadata.get('page')
    if not isinstance(page, int) or page < 1:
        error = f"Invalid page number: {page}"
        logger.warning(f"Validation failed: {error}")
        return error

    # All checks passed
    return None


def validate_rules(rules: List[Dict]) -> Dict[str, any]:
    """
    Validate a list of rule results.

    Args:
        rules: List of rule dictionaries

    Returns:
        Dict with validation results:
        - valid: bool - Whether all rules are valid
        - errors: List[str] - List of error messages
        - warnings: List[str] - List of warning messages
        - low_confidence_count: int - Number of low-confidence results
    """
    errors = []
    warnings = []
    low_confidence_count = 0

    for i, rule in enumerate(rules):
        # Validate structure
        error = validate_rule(rule)
        if error:
            errors.append(f"Rule {i}: {error}")
            continue

        # Check for low confidence
        confidence = rule.get('confidence_score', 0)
        if confidence < LOW_CONFIDENCE_THRESHOLD:
            low_confidence_count += 1
            warnings.append(
                f"Rule {i} has low confidence: {confidence}% "
                f"(reason_code: {rule.get('metadata', {}).get('reason_code', 'N/A')})"
            )

    result = {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "low_confidence_count": low_confidence_count,
        "total_rules": len(rules)
    }

    if errors:
        logger.error(f"Validation failed: {len(errors)} errors found")
    elif warnings:
        logger.warning(f"Validation passed with {len(warnings)} warnings")
    else:
        logger.info(f"Validation passed: {len(rules)} rules validated")

    return result


def _is_valid_reason_code(code: str) -> bool:
    """
    Check if reason code matches expected format.

    Args:
        code: Reason code string

    Returns:
        True if valid format (XX.X or XX.XX), False otherwise
    """
    if not code:
        return True  # Empty is allowed (some chunks may not have reason codes)

    # Match pattern: XX.X or XX.XX (e.g., "10.4" or "10.14")
    pattern = r'^\d{2}\.\d{1,2}$'
    return bool(re.match(pattern, code))


def get_confidence_warning(confidence: int) -> Optional[str]:
    """
    Get warning message for confidence score.

    Args:
        confidence: Confidence score (0-100)

    Returns:
        Warning message if confidence is low, None otherwise
    """
    if confidence < 30:
        return f"Very low confidence ({confidence}%). Result may not be relevant."
    elif confidence < 50:
        return f"Low confidence ({confidence}%). Consider refining your query."
    elif confidence < 70:
        return f"Moderate confidence ({confidence}%). Verify rule applicability."
    else:
        return None
