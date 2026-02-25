# Tool Contract: get_merchant_dispute_history

**Version**: 1.0.0
**Status**: Implemented ✅
**Phase**: 4 (User Story 2)

## Overview

The `get_merchant_dispute_history` tool retrieves historical dispute data and statistics for a specific merchant from the warehouse database. It provides aggregate statistics and recent case information to help analyze merchant dispute patterns.

## Purpose

- Analyze merchant dispute history and patterns
- Identify high-risk merchants based on dispute metrics
- Provide context for dispute resolution decisions
- Track merchant performance over time

## Tool Signature

```python
def get_merchant_dispute_history(
    merchant_id: str,
    reason_code: Optional[str] = None,
    limit: int = 100
) -> dict
```

## Input Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `merchant_id` | string | Yes | - | Merchant identifier (e.g., "MERCH-12345") |
| `reason_code` | string | No | None | Optional filter by VISA reason code (e.g., "10.4") |
| `limit` | integer | No | 100 | Maximum number of dispute cases to retrieve (1-1000) |

### Parameter Validation

- **merchant_id**: Must be non-empty string
- **reason_code**: Must match regex `^\d{2}\.\d{1,2}$` if provided
- **limit**: Must be between 1 and 1000

## Output Schema

```json
{
  "merchant_id": "string",
  "total_disputes": "integer",
  "breakdown_by_reason_code": {
    "10.4": "integer",
    "13.1": "integer"
  },
  "verdict_distribution": {
    "issuer": "integer",
    "acquirer": "integer",
    "split": "integer"
  },
  "win_rate_issuer": "float",
  "average_amount": "float",
  "recent_cases": [
    {
      "case_id": "string",
      "reason_code": "string",
      "amount": "float",
      "verdict": "string",
      "resolution_date": "string"
    }
  ]
}
```

### Field Descriptions

| Field | Type | Description |
|-------|------|-------------|
| `merchant_id` | string | Merchant identifier (echoed from input) |
| `total_disputes` | integer | Total number of disputes for this merchant |
| `breakdown_by_reason_code` | object | Count of disputes by VISA reason code |
| `verdict_distribution` | object | Count of disputes by verdict type |
| `win_rate_issuer` | float | Fraction of disputes won by issuer (0.0-1.0) |
| `average_amount` | float | Average transaction amount across all disputes |
| `recent_cases` | array | Up to 5 most recent dispute cases |

### Recent Case Fields

| Field | Type | Description |
|-------|------|-------------|
| `case_id` | string | Unique case identifier |
| `reason_code` | string | VISA reason code for this dispute |
| `amount` | float | Transaction amount |
| `verdict` | string | Resolution verdict: "issuer", "acquirer", "split", or "pending" |
| `resolution_date` | string | Resolution date (ISO 8601 format) |

## Example Requests

### Example 1: Basic Query

**Request**:
```python
get_merchant_dispute_history(
    merchant_id="MERCH-12345"
)
```

**Response**:
```json
{
  "merchant_id": "MERCH-12345",
  "total_disputes": 15,
  "breakdown_by_reason_code": {
    "10.4": 10,
    "13.1": 5
  },
  "verdict_distribution": {
    "issuer": 9,
    "acquirer": 6
  },
  "win_rate_issuer": 0.6,
  "average_amount": 250.50,
  "recent_cases": [
    {
      "case_id": "CASE-2024-MERCH-12345-0015",
      "reason_code": "10.4",
      "amount": 500.00,
      "verdict": "issuer",
      "resolution_date": "2024-02-15"
    }
  ]
}
```

### Example 2: Filtered by Reason Code

**Request**:
```python
get_merchant_dispute_history(
    merchant_id="MERCH-12345",
    reason_code="10.4",
    limit=50
)
```

**Response**:
```json
{
  "merchant_id": "MERCH-12345",
  "total_disputes": 10,
  "breakdown_by_reason_code": {
    "10.4": 10
  },
  "verdict_distribution": {
    "issuer": 7,
    "acquirer": 3
  },
  "win_rate_issuer": 0.7,
  "average_amount": 275.00,
  "recent_cases": [...]
}
```

### Example 3: Merchant with No History

**Request**:
```python
get_merchant_dispute_history(
    merchant_id="MERCH-NEWBIE"
)
```

**Response**:
```json
{
  "merchant_id": "MERCH-NEWBIE",
  "total_disputes": 0,
  "breakdown_by_reason_code": {},
  "verdict_distribution": {},
  "win_rate_issuer": 0.0,
  "average_amount": 0.0,
  "recent_cases": []
}
```

## Error Handling

### Error Response Format

```json
{
  "merchant_id": "MERCH-12345",
  "total_disputes": 0,
  "breakdown_by_reason_code": {},
  "verdict_distribution": {},
  "win_rate_issuer": 0.0,
  "average_amount": 0.0,
  "recent_cases": [],
  "error": "Error message here",
  "query_time_ms": 150
}
```

### Common Errors

| Error | Cause | Solution |
|-------|-------|----------|
| `Invalid reason code format` | Reason code doesn't match pattern | Use format XX.X or XX.XX |
| `Database not found` | Warehouse database missing | Run `python scripts/seed_warehouse.py` |
| `Query timeout` | Database locked or slow | Retry request |

## Security & Privacy

### PII Masking

All personally identifiable information is masked before returning:

- **Card Numbers**: Masked to `****1234` format
- **Cardholder Names**: Masked to `John S****` format
- **Internal Notes**: Completely removed from output

**✅ Constitution Compliance**: Principle V (Security Constraints) - PII masking enforced

### Read-Only Access

Database is opened in read-only mode:
```python
uri = f"file:{db_path}?mode=ro"
conn = sqlite3.connect(uri, uri=True)
```

**✅ Constitution Compliance**: Principle V (Security Constraints) - No write operations possible

### Audit Logging

All tool invocations are logged:
```
INFO - get_merchant_dispute_history called: merchant_id=MERCH-12345, reason_code=None, limit=100
INFO - get_merchant_dispute_history completed: 15 disputes, 125ms
```

## Performance

### Service Level Agreement (SLA)

- **Target**: < 3 seconds (p95 latency)
- **Typical**: 100-500ms for queries
- **Timeout**: 5 seconds

### Performance Characteristics

| Operation | Typical Time |
|-----------|-------------|
| Query execution | 50-200ms |
| PII masking | 10-50ms |
| Statistics calculation | 10-30ms |
| Total | 100-300ms |

### Optimization

- Database indexes on `merchant_id`, `reason_code`, `verdict`
- Parameterized SQL queries (prevent injection)
- Connection pooling (future enhancement)

## Data Source

**Source**: SQLite warehouse database
**Location**: `data/warehouse/disputes.db`
**Schema**: See `scripts/create_warehouse_schema.sql`

### Database Table

```sql
CREATE TABLE disputes (
    case_id TEXT PRIMARY KEY,
    merchant_id TEXT NOT NULL,
    reason_code TEXT NOT NULL,
    verdict TEXT,
    transaction_amount REAL NOT NULL,
    resolution_date TEXT,
    -- ... other fields
);
```

## Testing

### Test Coverage

✅ **Unit Tests**:
- `src/warehouse_adapter/query.py` - Query functions
- `src/warehouse_adapter/pii_masking.py` - PII masking
- `src/warehouse_adapter/aggregator.py` - Statistics calculation

✅ **Integration Tests**:
- `scripts/test_merchant_simple.py` - End-to-end workflow
- `scripts/test_readonly.py` - Read-only enforcement

### Test Scenarios

1. **Merchant with History**: Query MERCH-12345 (15 disputes)
2. **Merchant without History**: Query FAKE-MERCHANT (0 disputes)
3. **Reason Code Filter**: Filter by "10.4"
4. **PII Masking**: Verify all sensitive fields masked
5. **Limit Parameter**: Verify result limit respected

## Usage Recommendations

### When to Use

- ✅ Analyzing merchant dispute patterns
- ✅ Identifying high-risk merchants
- ✅ Providing context for current disputes
- ✅ Tracking merchant performance trends

### When NOT to Use

- ❌ Real-time transaction authorization (use separate system)
- ❌ Modifying dispute records (read-only tool)
- ❌ Accessing individual cardholder details (PII masked)

### Best Practices

1. **Filter by Reason Code**: When analyzing specific dispute types
2. **Check Win Rate**: Win rate > 70% indicates merchant issues
3. **Review Recent Cases**: Look for patterns in recent disputes
4. **Combine with Rules**: Use with `search_visa_rules` for context

## Integration with Other Tools

### Workflow: Dispute Analysis

```
1. receive_dispute_case()
   ↓
2. search_visa_rules(reason_code="10.4")  # Get applicable rules
   ↓
3. get_merchant_dispute_history(merchant_id="MERCH-12345")  # Get context
   ↓
4. analyze_dispute_case()  # Make decision with full context
```

### Data Flow

```
SQLite (disputes.db)
    ↓ query_merchant_disputes()
Dispute Records
    ↓ mask_records()
Masked Records
    ↓ calculate_statistics()
Statistics Output
    ↓ MerchantHistoryOutput
Tool Response
```

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2026-02-24 | Initial implementation (Phase 4) |

## References

- **Implementation Plan**: `.specify/memory/implementation-plan.md` (Phase 4)
- **Tasks**: `.specify/memory/tasks.md` (T036-T044)
- **Data Model**: `data-model.md` (Warehouse Schema)
- **Related Tools**: `search_visa_rules.md`

---

**Status**: ✅ Production Ready
**Last Updated**: 2026-02-24
**Maintainer**: VISA Dispute Resolution Team
