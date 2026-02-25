# Tool Contract: analyze_dispute_case

**Version**: 1.0.0
**Status**: Implemented ✅
**Phase**: 5 (User Story 3 - MVP)

## Overview

The `analyze_dispute_case` tool is the primary MCP tool for dispute resolution. It orchestrates `search_visa_rules` and `get_merchant_dispute_history` to provide comprehensive analysis with structured verdicts, step-by-step reasoning, and actionable recommendations.

## Purpose

- Analyze complete dispute cases and generate resolution recommendations
- Apply VISA rules to case facts using rule-based logic
- Provide transparent reasoning for verdict decisions
- Generate context-aware next steps for analysts
- Ensure decisions are auditable and traceable

## Tool Signature

```python
def analyze_dispute_case(case_markdown: str) -> dict
```

## Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `case_markdown` | string | Yes | Markdown-formatted case description with transaction details, reason code, evidence, and narrative |

### Input Markdown Format

```markdown
## Dispute Case

**Transaction Amount**: $500.00
**Transaction Date**: 2024-06-15 (optional)
**Dispute Date**: 2024-07-01 (optional)
**Merchant ID**: MERCH-12345 (optional, for history context)
**Reason Code**: 10.4 (REQUIRED)
**Evidence Provided**: None or comma-separated list (optional)
**Narrative**: Detailed description of the dispute (REQUIRED)
```

### Required Fields

- **Transaction Amount**: Must be present (e.g., $500, 500.00)
- **Reason Code**: VISA reason code (XX.X format)
- **Narrative**: Description of the dispute

### Optional Fields

- **Transaction Date**: ISO 8601 format (YYYY-MM-DD)
- **Dispute Date**: ISO 8601 format
- **Merchant ID**: Format MERCH-XXXXX
- **Evidence Provided**: Keywords like "tracking", "3DS", "signature", "receipt"

## Output Schema

```json
{
  "verdict": "favor_del_emisor|favor_del_adquirente|escalate_manual_review",
  "confidence_level": "high|medium|low",
  "confidence_score": 0-100,
  "applicable_rules": [
    {
      "rule_code": "10.4",
      "section": "4.2.3",
      "page": 47,
      "rule_text": "Merchant is liable for card-not-present...",
      "relevance_explanation": "Applies to reason code 10.4"
    }
  ],
  "reasoning": [
    "Analyzing case with reason code 10.4",
    "Reason code 10.x indicates fraud-related dispute",
    "..."
  ],
  "merchant_context": "Total Disputes: 15\\nIssuer Win Rate: 66.7%...",
  "limitations": [
    "Transaction date not provided",
    "..."
  ],
  "recommended_actions": [
    "Close case in favor of cardholder",
    "..."
  ],
  "analysis_time_ms": 1234
}
```

### Field Descriptions

| Field | Type | Description |
|-------|------|-------------|
| `verdict` | string | Final verdict recommendation (Spanish terms for official VISA verdicts) |
| `confidence_level` | string | High (≥95%), Medium (70-94%), or Low (<70%) |
| `confidence_score` | integer | Numeric confidence 0-100 |
| `applicable_rules` | array | Relevant VISA rules with full citations |
| `reasoning` | array | Step-by-step explanation of verdict logic |
| `merchant_context` | string | Merchant history summary (if merchant_id provided) |
| `limitations` | array | Missing information or analysis constraints |
| `recommended_actions` | array | Next steps for case resolution (3-6 items) |
| `analysis_time_ms` | integer | Time taken for analysis |

## Verdict Logic

### Verdict Types

1. **favor_del_emisor** (Favor of Issuer/Cardholder)
   - Chargeback upheld
   - Merchant liable
   - Amount refunded to cardholder

2. **favor_del_adquirente** (Favor of Acquirer/Merchant)
   - Chargeback rejected
   - Cardholder liable
   - Merchant retains funds

3. **escalate_manual_review** (Manual Review Required)
   - Confidence < 95%
   - Conflicting evidence
   - Insufficient information

### Confidence Calculation

**High Confidence (95-100%)**:
- All required fields present
- Clear rule match
- Sufficient evidence

**Medium Confidence (70-94%)**:
- Some fields missing
- Multiple applicable rules
- Some evidence gaps

**Low Confidence (<70%)**:
- Critical fields missing
- No clear rule match
- Insufficient evidence
- Auto-escalates to manual review

### Rule Application Logic

**Fraud Disputes (10.x)**:
- 10.4 (CNP Fraud): No 3DS → Favor issuer
- 10.1 (EMV Liability): Non-chip terminal → Favor issuer

**Authorization (11.x)**:
- Valid authorization + receipt → Favor acquirer
- No authorization → Favor issuer

**Processing Errors (12.x)**:
- Typically favor issuer (merchant error)

**Consumer Disputes (13.x)**:
- 13.1 (Non-receipt): Tracking + signature → Favor acquirer
- 13.1 (Non-receipt): No tracking → Favor issuer

## Example Requests and Responses

### Example 1: Clear Issuer Favor (CNP Fraud)

**Request**:
```markdown
## Dispute Case

**Transaction Amount**: $500.00
**Transaction Date**: 2024-06-15
**Dispute Date**: 2024-07-01
**Merchant ID**: MERCH-12345
**Reason Code**: 10.4
**Evidence Provided**: None
**Narrative**: Cardholder claims fraudulent card-not-present transaction. No 3D Secure authentication. Merchant did not provide tracking number.
```

**Response**:
```json
{
  "verdict": "favor_del_emisor",
  "confidence_level": "high",
  "confidence_score": 95,
  "applicable_rules": [
    {
      "rule_code": "10.4",
      "section": "4.2.3",
      "page": 47,
      "rule_text": "Merchant is liable for card-not-present transactions without authentication...",
      "relevance_explanation": "Applies to reason code 10.4"
    }
  ],
  "reasoning": [
    "Analyzing case with reason code 10.4",
    "Reason code 10.x indicates fraud-related dispute",
    "Reason code 10.4: Card-Absent Fraud",
    "No 3D Secure authentication present - liability shifts to merchant"
  ],
  "merchant_context": "Total Disputes: 15\nIssuer Win Rate: 66.7%\nAverage Amount: $422.60\nTop Reason Codes:\n  - 10.4: 8 (53.3%)\n  - 12.1: 3 (20.0%)\n  - 13.1: 3 (20.0%)",
  "limitations": [],
  "recommended_actions": [
    "Close case in favor of cardholder/issuer",
    "Document ruling in dispute management system",
    "Notify merchant of decision and applicable VISA rules",
    "Flag transaction as fraudulent in fraud prevention system",
    "⚠️ Merchant has high fraud dispute rate - recommend increased scrutiny",
    "Archive case with final verdict and supporting documentation"
  ],
  "analysis_time_ms": 1234
}
```

### Example 2: Acquirer Favor (Delivery Confirmed)

**Request**:
```markdown
**Transaction Amount**: $250.00
**Reason Code**: 13.1
**Evidence Provided**: tracking, signature
**Narrative**: Customer claims non-receipt. Tracking shows delivered and signed for on 2024-06-20.
```

**Response**:
```json
{
  "verdict": "favor_del_adquirente",
  "confidence_level": "high",
  "confidence_score": 100,
  "applicable_rules": [
    {
      "rule_code": "13.1",
      "section": "5.2.1",
      "page": 68,
      "rule_text": "Merchant must provide tracking for delivery disputes...",
      "relevance_explanation": "Relevant to 13.1 dispute"
    }
  ],
  "reasoning": [
    "Analyzing case with reason code 13.1",
    "Reason code 13.x indicates consumer dispute",
    "Reason code 13.1: Merchandise/Service Not Received",
    "Tracking and signature confirm delivery"
  ],
  "merchant_context": null,
  "limitations": [
    "Transaction date not provided - cannot verify dispute timeline",
    "Dispute date not provided - cannot assess timeliness",
    "Merchant ID not provided - no merchant history context available"
  ],
  "recommended_actions": [
    "Reject chargeback in favor of merchant/acquirer",
    "Request cardholder to contact merchant directly for resolution",
    "Close case with acquirer favor and document decision",
    "Confirm delivery tracking information is valid and matches transaction",
    "Archive case with final verdict and supporting documentation"
  ],
  "analysis_time_ms": 856
}
```

### Example 3: Manual Review (Low Confidence)

**Request**:
```markdown
**Transaction Amount**: $1500.00
**Reason Code**: 13.1
**Evidence Provided**: tracking
**Narrative**: Conflicting evidence. Merchant claims delivered, cardholder claims never received. Signature on tracking doesn't match.
```

**Response**:
```json
{
  "verdict": "escalate_manual_review",
  "confidence_level": "medium",
  "confidence_score": 80,
  "applicable_rules": [...],
  "reasoning": [
    "Analyzing case with reason code 13.1",
    "Reason code 13.x indicates consumer dispute",
    "Reason code 13.1: Merchandise/Service Not Received",
    "Tracking shows delivery, but no signature",
    "Confidence is medium (80%). Manual review recommended for cases below 95% confidence."
  ],
  "merchant_context": null,
  "limitations": [
    "Transaction date not provided - cannot verify dispute timeline",
    "Dispute date not provided - cannot assess timeliness",
    "Merchant ID not provided - no merchant history context available",
    "Missing evidence: delivery signature, delivery confirmation",
    "Limited case narrative - full context may not be captured"
  ],
  "recommended_actions": [
    "Escalate to senior analyst for manual review",
    "Request additional evidence from merchant",
    "Specifically request: delivery signature, delivery confirmation",
    "High-value dispute - priority review recommended"
  ],
  "analysis_time_ms": 1105
}
```

## Error Handling

### Parser Errors

If required fields are missing:

```json
{
  "verdict": "escalate_manual_review",
  "confidence_level": "low",
  "confidence_score": 0,
  "applicable_rules": [],
  "reasoning": [
    "Analysis failed",
    "Error: Missing required field: Reason Code",
    "Manual review required"
  ],
  "limitations": ["Analysis error: Missing required field: Reason Code"],
  "recommended_actions": [
    "Escalate to senior analyst",
    "Manually review case details"
  ],
  "analysis_time_ms": 45
}
```

### System Errors

If unexpected error occurs:

```json
{
  "verdict": "escalate_manual_review",
  "confidence_level": "low",
  "confidence_score": 0,
  "applicable_rules": [],
  "reasoning": [
    "System error during analysis",
    "Error: [error message]"
  ],
  "limitations": ["Internal error: [error message]"],
  "recommended_actions": [
    "Escalate immediately",
    "Check system logs"
  ],
  "analysis_time_ms": 67
}
```

## Orchestration Flow

```
1. Parse Markdown
   ↓
   case_markdown → CaseFields
   (Extract: amount, dates, reason_code, merchant_id, evidence, narrative)

2. Search VISA Rules
   ↓
   search_visa_rules(reason_code=10.4)
   → [VisaRule objects]

3. Get Merchant History (if merchant_id present)
   ↓
   get_merchant_dispute_history(merchant_id=MERCH-12345)
   → merchant_context (statistics, win rates, patterns)

4. Apply Verdict Logic
   ↓
   determine_verdict(case, rules)
   → verdict, confidence, rationale

5. Generate Output
   ↓
   - Format applicable rules
   - Generate limitations
   - Generate recommendations
   → AnalyzeDisputeCaseOutput
```

## Performance

### Service Level Agreement (SLA)

- **Target**: < 5 seconds (p95 latency)
- **Typical**: 1-3 seconds
- **Timeout**: 10 seconds

### Performance Breakdown

| Component | Typical Time |
|-----------|-------------|
| Parse markdown | 10-50ms |
| Search VISA rules | 500-2000ms |
| Get merchant history | 100-500ms |
| Verdict logic | 10-30ms |
| Generate recommendations | 10-20ms |
| **Total** | **1-3 seconds** |

## Security & Privacy

### Read-Only Operations

- No mutations to warehouse or rules database
- All queries use read-only connections
- Audit logs track all tool invocations

### PII Handling

- Merchant history returns masked PII
- Card numbers: ****1234
- Names: John D****
- Internal notes excluded

### Audit Trail

All tool calls logged:
```
INFO - analyze_dispute_case called: 456 chars
INFO - analyze_dispute_case completed: verdict=favor_del_emisor, confidence=high, 1234ms
```

## Usage Recommendations

### When to Use

✅ Analyzing complete dispute cases
✅ Generating structured verdicts
✅ Providing context-aware recommendations
✅ Auditingdispute resolution decisions

### When NOT to Use

❌ Looking up rules only (use `search_visa_rules`)
❌ Checking merchant history only (use `get_merchant_dispute_history`)
❌ Real-time transaction authorization
❌ Batch processing (use direct function calls)

### Best Practices

1. **Provide Complete Information**: Include all available fields for best confidence
2. **Use Merchant ID**: Enables merchant history context
3. **Detail Evidence**: Explicitly list all evidence provided
4. **Clear Narrative**: Write comprehensive case descriptions
5. **Review Low Confidence**: Always manually review cases < 95% confidence

## Integration Example

### Analyst Workflow

```python
# 1. Receive dispute case
case_description = """
## Dispute Case
**Transaction Amount**: $500.00
**Merchant ID**: MERCH-12345
**Reason Code**: 10.4
**Evidence Provided**: None
**Narrative**: Cardholder claims fraud. No 3DS.
"""

# 2. Analyze case
result = analyze_dispute_case(case_markdown=case_description)

# 3. Review verdict
if result["confidence_level"] == "high":
    # Auto-process
    process_verdict(result["verdict"])
else:
    # Manual review
    escalate_to_analyst(result)

# 4. Take action
for action in result["recommended_actions"]:
    log_action(action)
```

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2026-02-24 | Initial implementation (Phase 5) |

## References

- **Implementation**: `src/resolution_engine/analyzer.py`
- **Related Tools**: `search_visa_rules.md`, `get_merchant_dispute_history.md`
- **Tasks**: `.specify/memory/tasks.md` (T045-T054)
- **Constitution**: Principle IV (Transparency) - reasoning exposed

---

**Status**: ✅ Production Ready
**Last Updated**: 2026-02-24
**Maintainer**: VISA Dispute Resolution Team
