"""
Pydantic models for VISA Dispute Resolution MCP tools.

Defines data structures for:
- PDF processing (PageText, Chunk, Metadata)
- MCP tool inputs and outputs
- Internal data models
"""

from typing import Optional, List, Dict, Literal
from pydantic import BaseModel, Field, field_validator
import re


# ============================================================================
# PDF Processing Models
# ============================================================================

class PageText(BaseModel):
    """Text extracted from a single PDF page."""
    page_num: int = Field(..., ge=1, description="Page number (1-indexed)")
    text: str = Field(..., min_length=1, description="Extracted text content")


class Metadata(BaseModel):
    """Metadata extracted from PDF text."""
    section: str = Field(default="", description="Section number (e.g., '4.2.3')")
    page: int = Field(..., ge=1, description="Page number")
    reason_code: str = Field(default="", description="VISA reason code (e.g., '10.4')")
    title: str = Field(default="", description="Section title or heading")
    effective_date: str = Field(default="", description="Rule effective date")
    pdf_version: str = Field(..., description="PDF version identifier")


class Chunk(BaseModel):
    """Text chunk with metadata for embedding."""
    text: str = Field(..., min_length=1, description="Chunk text content")
    metadata: Metadata = Field(..., description="Associated metadata")
    chunk_index: int = Field(..., ge=0, description="Chunk index within document")


# ============================================================================
# User Story 1: search_visa_rules Models
# ============================================================================

class SearchVisaRulesInput(BaseModel):
    """Input for search_visa_rules tool."""
    query: str = Field(..., min_length=1, description="Search query or semantic description")
    reason_code: Optional[str] = Field(None, description="Exact VISA reason code (e.g., '10.4')")
    max_results: int = Field(10, ge=1, le=50, description="Maximum number of results")

    @field_validator('reason_code')
    @classmethod
    def validate_reason_code(cls, v: Optional[str]) -> Optional[str]:
        """Validate reason code format."""
        if v is None or v == "":
            return v
        # Match pattern: XX.X or XX.XX
        if not re.match(r'^\d{2}\.\d{1,2}$', v):
            raise ValueError(f"Invalid reason code format: {v}. Expected format: XX.X or XX.XX")
        return v


class VisaRule(BaseModel):
    """A single VISA dispute rule result."""
    rule_code: str = Field(..., description="VISA reason code")
    section: str = Field(..., description="Document section number")
    page: int = Field(..., ge=1, description="Page number in PDF")
    rule_text: str = Field(..., description="Verbatim rule text")
    effective_date: str = Field(..., description="Rule effective date")
    pdf_version: str = Field(..., description="Source PDF version")
    confidence_score: int = Field(..., ge=0, le=100, description="Confidence score (0-100)")


class SearchVisaRulesOutput(BaseModel):
    """Output for search_visa_rules tool."""
    rules: List[VisaRule] = Field(..., description="List of matching rules")
    query_time_ms: int = Field(..., ge=0, description="Query execution time in milliseconds")
    total_results: int = Field(..., ge=0, description="Total number of results found")
    search_type: str = Field(..., description="Type of search performed: 'exact', 'semantic', or 'hybrid'")
    error: Optional[str] = Field(default=None, description="Error message if search failed")


# ============================================================================
# User Story 2: get_merchant_dispute_history Models
# ============================================================================

class GetMerchantHistoryInput(BaseModel):
    """Input for get_merchant_dispute_history tool."""
    merchant_id: str = Field(..., min_length=1, description="Merchant identifier")
    reason_code: Optional[str] = Field(None, description="Filter by reason code")
    limit: int = Field(100, ge=1, le=1000, description="Maximum number of cases to return")

    @field_validator('reason_code')
    @classmethod
    def validate_reason_code(cls, v: Optional[str]) -> Optional[str]:
        """Validate reason code format."""
        if v is None or v == "":
            return v
        if not re.match(r'^\d{2}\.\d{1,2}$', v):
            raise ValueError(f"Invalid reason code format: {v}")
        return v


class DisputeCase(BaseModel):
    """A single dispute case summary."""
    case_id: str = Field(..., description="Unique case identifier")
    reason_code: str = Field(..., description="VISA reason code")
    amount: float = Field(..., ge=0, description="Transaction amount")
    verdict: str = Field(..., description="Case verdict (issuer/acquirer/split/pending)")
    resolution_date: str = Field(..., description="Resolution date (ISO 8601)")


class MerchantHistoryOutput(BaseModel):
    """Output for get_merchant_dispute_history tool."""
    merchant_id: str = Field(..., description="Merchant identifier")
    total_disputes: int = Field(..., ge=0, description="Total number of disputes")
    breakdown_by_reason_code: Dict[str, int] = Field(..., description="Dispute count by reason code")
    verdict_distribution: Dict[str, int] = Field(..., description="Verdict count distribution")
    win_rate_issuer: float = Field(..., ge=0, le=1, description="Issuer win rate (0-1)")
    average_amount: float = Field(..., ge=0, description="Average dispute amount")
    recent_cases: List[DisputeCase] = Field(..., description="Recent dispute cases")


# ============================================================================
# User Story 3: analyze_dispute_case Models
# ============================================================================

class AnalyzeDisputeCaseInput(BaseModel):
    """Input for analyze_dispute_case tool."""
    case_markdown: str = Field(..., min_length=1, description="Case description in markdown format")


class ApplicableRule(BaseModel):
    """A VISA rule applicable to the dispute case."""
    rule_code: str = Field(..., description="VISA reason code")
    section: str = Field(..., description="Document section")
    page: int = Field(..., ge=1, description="Page number")
    rule_text: str = Field(..., description="Rule text excerpt")
    relevance_explanation: str = Field(..., description="Why this rule applies")


class AnalyzeDisputeCaseOutput(BaseModel):
    """Output for analyze_dispute_case tool."""
    verdict: Literal["favor_del_emisor", "favor_del_adquirente", "escalate_manual_review"] = Field(
        ..., description="Final verdict recommendation"
    )
    confidence_level: Literal["high", "medium", "low"] = Field(
        ..., description="Confidence level of verdict"
    )
    confidence_score: int = Field(..., ge=0, le=100, description="Numeric confidence score")
    applicable_rules: List[ApplicableRule] = Field(..., description="Relevant VISA rules")
    reasoning: List[str] = Field(..., description="Step-by-step reasoning for verdict")
    merchant_context: Optional[str] = Field(None, description="Merchant history context if available")
    limitations: List[str] = Field(default_factory=list, description="Limitations or missing information")
    recommended_actions: List[str] = Field(..., description="Recommended next steps")
    analysis_time_ms: int = Field(..., ge=0, description="Analysis time in milliseconds")


# ============================================================================
# Internal Models (for processing)
# ============================================================================

class CaseFields(BaseModel):
    """Parsed fields from dispute case markdown."""
    transaction_amount: Optional[float] = None
    transaction_date: Optional[str] = None
    dispute_date: Optional[str] = None
    merchant_id: Optional[str] = None
    reason_code: Optional[str] = None
    evidence_provided: List[str] = Field(default_factory=list)
    narrative: str = ""
