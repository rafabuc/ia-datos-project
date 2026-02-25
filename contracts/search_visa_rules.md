# Tool Contract: search_visa_rules

## Overview

**Tool Name**: `search_visa_rules`
**Version**: 1.0
**Status**: Implemented
**User Story**: US1 - Search VISA Dispute Rules

## Description

Searches the VISA dispute rules knowledge base using exact reason code matching, semantic similarity search, or hybrid mode. Returns relevant rule excerpts with metadata and confidence scores.

## Interface

### Input Schema

```json
{
  "query": {
    "type": "string",
    "required": true,
    "min_length": 1,
    "description": "Search query or semantic description of the rule",
    "examples": [
      "Reason code 10.4",
      "fraudulent card not present transaction",
      "authorization declined by issuer"
    ]
  },
  "reason_code": {
    "type": "string",
    "required": false,
    "pattern": "^\\d{2}\\.\\d{1,2}$",
    "description": "Exact VISA reason code for filtering",
    "examples": ["10.4", "11.1", "13.11"]
  },
  "max_results": {
    "type": "integer",
    "required": false,
    "default": 10,
    "min": 1,
    "max": 50,
    "description": "Maximum number of results to return"
  }
}
```

### Input Model (Pydantic)

```python
class SearchVisaRulesInput(BaseModel):
    query: str = Field(..., min_length=1, description="Search query or semantic description")
    reason_code: Optional[str] = Field(None, description="Exact VISA reason code (e.g., '10.4')")
    max_results: int = Field(10, ge=1, le=50, description="Maximum number of results")

    @field_validator('reason_code')
    @classmethod
    def validate_reason_code(cls, v: Optional[str]) -> Optional[str]:
        if v is None or v == "":
            return v
        if not re.match(r'^\d{2}\.\d{1,2}$', v):
            raise ValueError(f"Invalid reason code format: {v}")
        return v
```

### Output Schema

```json
{
  "rules": [
    {
      "rule_code": "string",           // VISA reason code (e.g., "10.4")
      "section": "string",             // Document section (e.g., "4.2.3" or "")
      "page": "integer",               // Page number (1-indexed)
      "rule_text": "string",           // Verbatim rule text excerpt
      "effective_date": "string",      // ISO 8601 date or "" if unknown
      "pdf_version": "string",         // Source PDF version (e.g., "v2023.4")
      "confidence_score": "integer"    // Confidence 0-100
    }
  ],
  "query_time_ms": "integer",          // Query execution time
  "total_results": "integer",          // Total results found
  "search_type": "string",             // "exact" | "semantic" | "hybrid"
  "error": "string | null"             // Error message or null
}
```

### Output Model (Pydantic)

```python
class VisaRule(BaseModel):
    rule_code: str = Field(..., description="VISA reason code")
    section: str = Field(..., description="Document section number")
    page: int = Field(..., ge=1, description="Page number in PDF")
    rule_text: str = Field(..., description="Verbatim rule text")
    effective_date: str = Field(..., description="Rule effective date")
    pdf_version: str = Field(..., description="Source PDF version")
    confidence_score: int = Field(..., ge=0, le=100, description="Confidence score (0-100)")


class SearchVisaRulesOutput(BaseModel):
    rules: List[VisaRule] = Field(..., description="List of matching rules")
    query_time_ms: int = Field(..., ge=0, description="Query execution time in milliseconds")
    total_results: int = Field(..., ge=0, description="Total number of results found")
    search_type: str = Field(..., description="Type of search: 'exact', 'semantic', or 'hybrid'")
    error: Optional[str] = Field(default=None, description="Error message if search failed")
```

## Search Modes

### 1. Exact Search

**Trigger**: When `reason_code` parameter is provided and matches existing chunks
**Mechanism**: Metadata filtering on `reason_code` field
**Confidence**: Always 100% for exact matches
**Performance**: O(1) with metadata index (~10ms)

**Example**:
```json
{
  "query": "Reason code 10.4",
  "reason_code": "10.4",
  "max_results": 5
}
```

**Expected Output**:
```json
{
  "rules": [
    {
      "rule_code": "10.4",
      "section": "",
      "page": 26,
      "rule_text": "3 Dispute Conditions\nCondition 10.4\nOther Fraud – Card-Absent Environment...",
      "effective_date": "2023-04-15",
      "pdf_version": "v2023.4",
      "confidence_score": 100
    }
  ],
  "query_time_ms": 12,
  "total_results": 1,
  "search_type": "exact",
  "error": null
}
```

### 2. Semantic Search

**Trigger**: When `reason_code` is `null` or empty
**Mechanism**: Vector similarity using sentence-transformers embeddings
**Confidence**: Computed from cosine distance (0-100)
**Performance**: O(n) with HNSW approximation (~100ms for 74 chunks)

**Example**:
```json
{
  "query": "fraudulent card not present transaction",
  "reason_code": null,
  "max_results": 10
}
```

**Expected Output**:
```json
{
  "rules": [
    {
      "rule_code": "10.4",
      "section": "",
      "page": 26,
      "rule_text": "...",
      "effective_date": "2023-04-15",
      "pdf_version": "v2023.4",
      "confidence_score": 87
    },
    {
      "rule_code": "10.3",
      "section": "",
      "page": 24,
      "rule_text": "...",
      "effective_date": "2023-04-15",
      "pdf_version": "v2023.4",
      "confidence_score": 82
    }
  ],
  "query_time_ms": 105,
  "total_results": 10,
  "search_type": "semantic",
  "error": null
}
```

### 3. Hybrid Search

**Trigger**: When `reason_code` is provided but no exact matches found
**Mechanism**: Attempts exact search first, falls back to semantic search
**Confidence**: Computed from cosine distance (0-100)
**Performance**: Sequential execution (~110ms worst case)

**Example**:
```json
{
  "query": "fraud transaction",
  "reason_code": "99.9",
  "max_results": 10
}
```

**Expected Output**:
```json
{
  "rules": [
    {
      "rule_code": "10.4",
      "section": "",
      "page": 26,
      "rule_text": "...",
      "effective_date": "2023-04-15",
      "pdf_version": "v2023.4",
      "confidence_score": 78
    }
  ],
  "query_time_ms": 108,
  "total_results": 10,
  "search_type": "hybrid",
  "error": null
}
```

## Error Handling

### Error Cases

| Error Type | Condition | HTTP Status | Error Message |
|------------|-----------|-------------|---------------|
| `ValidationError` | Invalid input schema | 400 | "Invalid reason code format: XX.X or XX.XX expected" |
| `CollectionNotFoundError` | ChromaDB collection missing | 500 | "Collection not found: {name}" |
| `SearchError` | Embedding model failure | 500 | "Failed to generate embeddings: {reason}" |
| `SearchError` | ChromaDB query failure | 500 | "Search query failed: {reason}" |

### Error Response Format

```json
{
  "rules": [],
  "query_time_ms": 0,
  "total_results": 0,
  "search_type": "none",
  "error": "Collection not found: visa_dispute_rules_v2023_4"
}
```

## Performance Guarantees

| Metric | Target | Current |
|--------|--------|---------|
| Exact search latency | < 50ms | ~12ms |
| Semantic search latency | < 200ms | ~105ms |
| Hybrid search latency | < 250ms | ~108ms |
| Throughput | > 10 req/sec | ~50 req/sec |
| Collection size | 74 chunks | 74 chunks |
| Embedding dimensions | 384 | 384 |

## Dependencies

### Required Services
- **ChromaDB**: Vector database (v0.4.x+)
- **Sentence Transformers**: Embedding model `all-MiniLM-L6-v2`

### Python Dependencies
```
chromadb>=0.4.0
sentence-transformers>=2.2.0
pydantic>=2.0.0
```

### Environment Variables
```bash
CHROMA_DB_DIR=data/chroma_db
CHROMA_COLLECTION_NAME=visa_dispute_rules_v2023_4
PDF_VERSION=v2023.4
```

## Usage Examples

### Example 1: Find specific reason code

```python
from src.mcp.tools import search_visa_rules

result = search_visa_rules(
    query="What is reason code 10.4?",
    reason_code="10.4",
    max_results=5
)

print(f"Found {result.total_results} results in {result.query_time_ms}ms")
print(f"Search type: {result.search_type}")

for rule in result.rules:
    print(f"  - {rule.rule_code}: {rule.rule_text[:100]}...")
    print(f"    Confidence: {rule.confidence_score}%")
```

**Output**:
```
Found 1 results in 12ms
Search type: exact
  - 10.4: 3 Dispute Conditions
Condition 10.4
Other Fraud – Card-Absent Environment
Your card processor has...
    Confidence: 100%
```

### Example 2: Semantic search for dispute scenario

```python
result = search_visa_rules(
    query="cardholder claims they did not authorize a card-not-present transaction",
    reason_code=None,
    max_results=10
)

print(f"Top 3 results:")
for rule in result.rules[:3]:
    print(f"  - {rule.rule_code} (page {rule.page}): {rule.confidence_score}% confidence")
    print(f"    {rule.rule_text[:80]}...")
```

**Output**:
```
Top 3 results:
  - 10.4 (page 26): 87% confidence
    3 Dispute Conditions
Condition 10.4
Other Fraud – Card-Absent Environment...
  - 10.3 (page 24): 82% confidence
    3 Dispute Conditions
Condition 10.3
Other Fraud – Card-Present Environment...
  - 13.1 (page 45): 68% confidence
    3 Dispute Conditions
Condition 13.1
Merchandise/Services Not Received...
```

### Example 3: MCP Tool Call (FastMCP)

```python
# MCP client request
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "search_visa_rules",
    "arguments": {
      "query": "authorization was declined",
      "reason_code": null,
      "max_results": 5
    }
  }
}

# MCP server response
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "Found 5 VISA dispute rules (semantic search, 98ms):\n\n1. Rule 11.1 (page 32) - 85% confidence\n   Authorization-Related Chargeback: Authorization Approval Declined...\n\n2. Rule 11.2 (page 34) - 78% confidence\n   Authorization Approval Expired...\n\n..."
      }
    ]
  }
}
```

## Testing

### Test Coverage

| Test Type | Coverage | Location |
|-----------|----------|----------|
| Unit tests | 100% | `tests/unit/test_search.py` |
| Integration tests | 100% | `scripts/test_search.py` |
| Golden dataset tests | 25 queries | `tests/golden_dataset/test_golden_rules.py` |

### Golden Dataset Test

```bash
# Run golden dataset tests (requires 100% pass rate)
python tests/golden_dataset/test_golden_rules.py

# Verbose output
python tests/golden_dataset/test_golden_rules.py --verbose
```

**Expected Output**:
```
================================================================================
GOLDEN DATASET TEST SUITE
================================================================================
Loaded dataset: Golden dataset for VISA dispute rules search - 20+ known queries
Total queries: 25
Collection: visa_dispute_rules_v2023_4

Running 25 test queries...

[1/25] exact_001: [PASS]
[2/25] exact_002: [PASS]
...
[25/25] coverage_005: [PASS]

================================================================================
TEST SUMMARY
================================================================================
Total queries: 25
Passed: 25
Failed: 0
Success rate: 100.0%

✓ All golden dataset tests passed successfully!
```

## Validation

### Citation Validation

```bash
# Validate chunk citations against source PDF
python scripts/validate_citations.py \
    --collection visa_dispute_rules_v2023_4 \
    --pdf_path data/pdfs/visa_dispute_rules.pdf
```

### Schema Validation

All inputs and outputs are validated using Pydantic models. Invalid inputs will raise `ValidationError` with detailed error messages.

## Versioning

### Version History

- **v1.0** (2026-02-24): Initial implementation
  - Exact, semantic, and hybrid search modes
  - 74 chunks from VISA v2023.4 PDF
  - 25-query golden dataset
  - Citation validation

### Breaking Changes

None (initial version)

### Backward Compatibility

N/A (initial version)

## Related Documentation

- [ChromaDB Data Model](../data-model.md) - Complete schema documentation
- [User Story US1](../.specify/memory/tasks.md) - Requirements and implementation details
- [Search Engine Implementation](../src/rules_engine/search.py) - Source code
- [Pydantic Models](../src/models.py) - Data validation models

## Support

For issues or questions:
- Check golden dataset tests for usage examples
- Review data-model.md for schema details
- See scripts/test_search.py for integration test examples
- Validate citations with scripts/validate_citations.py

## Changelog

### 2026-02-24
- Initial tool contract created
- Documented exact, semantic, and hybrid search modes
- Added performance benchmarks
- Included comprehensive usage examples
- Defined error handling contract
