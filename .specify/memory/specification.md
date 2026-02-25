# Feature Specification: VISA Dispute Resolution MCP Knowledge Base

**Feature Branch**: `001-visa-dispute-resolution-mcp`
**Created**: 2026-02-23
**Status**: Draft
**Constitution Version**: 1.0.0
**Input**: User description: "Build a Knowledge Base accessible via MCP protocol that helps dispute analysts resolve VISA chargeback cases. The system has two knowledge sources: 1) A PDF document containing official VISA dispute documentation 2) A merchant dispute warehouse (existing database). The system must allow an MCP client (Claude Code) to query applicable VISA rules, look up merchant dispute history, and receive dispute cases in Markdown format returning structured resolutions with verdict, reasoning, confidence level, and recommended next steps."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Query VISA Rule by Reason Code (Priority: P1)

A dispute analyst receives a chargeback case with VISA reason code "10.4" and needs to understand what rules apply, what evidence is required, and who has liability.

**Why this priority**: This is the foundational capability—without accurate rule retrieval, the entire system fails. Every dispute resolution depends on correct rule interpretation. This represents the minimum viable product.

**Independent Test**: Can be fully tested by invoking the MCP tool with a known reason code (e.g., "10.4") and verifying the returned rule includes: rule text, source citation (section, page), required evidence, timeframes, and liability determination. Delivers standalone value even without warehouse or resolution features.

**Acceptance Scenarios**:

1. **Given** analyst has a dispute with reason code "10.4", **When** they query via MCP tool `query_visa_rules(reason_code="10.4")`, **Then** system returns exact VISA rule with section number (e.g., "Section 4.2.3"), page number (e.g., "Page 47"), verbatim rule text, required evidence list, response timeframe, and liability determination
2. **Given** analyst searches for "fraudulent transaction rules", **When** they use semantic search `query_visa_rules(query="fraudulent transaction")`, **Then** system returns ranked list of relevant rules (max 10) with confidence scores, each including full source traceability
3. **Given** analyst queries a non-existent reason code "99.9", **When** they invoke `query_visa_rules(reason_code="99.9")`, **Then** system returns explicit error "Reason code 99.9 not found in VISA documentation" with no hallucinated content
4. **Given** analyst needs rules for "card-not-present fraud", **When** query has confidence < 95%, **Then** system returns partial results with confidence score and warning: "Low confidence match. Manual verification recommended."

---

### User Story 2 - Look Up Merchant Dispute History (Priority: P2)

A dispute analyst needs to check if merchant "MERCH-12345" has a pattern of disputes under specific reason codes to inform their resolution strategy.

**Why this priority**: Historical context improves decision quality and helps identify problematic merchants. This is high value but the system can function without it for individual case resolution.

**Independent Test**: Can be tested independently by querying warehouse MCP tool with known merchant ID and verifying returned statistics: total dispute count, breakdown by reason code, win/loss ratio, average dispute amount, and recent case summaries. Delivers value for merchant risk assessment even without rule querying.

**Acceptance Scenarios**:

1. **Given** merchant "MERCH-12345" has 15 historical disputes, **When** analyst queries `query_merchant_history(merchant_id="MERCH-12345")`, **Then** system returns: total case count (15), breakdown by reason code (e.g., 10 fraud, 5 authorization), win/loss ratio (60% issuer favor), average amount ($250), and list of 5 most recent cases with verdict and date
2. **Given** merchant has no dispute history, **When** analyst queries `query_merchant_history(merchant_id="NEW-MERCH")`, **Then** system returns: "No dispute history found for NEW-MERCH" with no errors
3. **Given** analyst filters by reason code "10.4" and date range "2024-01-01 to 2024-12-31", **When** they query `query_merchant_history(merchant_id="MERCH-12345", reason_code="10.4", date_range="2024")`, **Then** system returns only matching cases (e.g., 3 cases) with full details
4. **Given** warehouse contains PII (cardholder name, card numbers), **When** any query is executed, **Then** all PII fields are masked (e.g., "****1234" for cards, "John D***" for names) in responses

---

### User Story 3 - Receive Structured Dispute Resolution Recommendation (Priority: P1)

A dispute analyst pastes a complete dispute case description in Markdown format into Claude Code and receives a structured resolution recommendation with verdict, reasoning, confidence, and next steps.

**Why this priority**: This is the primary value proposition—transforming case details into actionable recommendations. Combined with P1 Story 1 (rule querying), this completes the MVP for end-to-end dispute resolution assistance.

**Independent Test**: Can be tested by submitting a markdown case description with transaction details, reason code, merchant info, and evidence. System returns structured JSON with verdict ("favor del emisor" or "favor del adquirente"), specific VISA rules applied with citations, step-by-step reasoning, confidence level, and actionable next steps. Delivers immediate value for analyst decision support.

**Acceptance Scenarios**:

1. **Given** analyst submits case: "Transaction: $500, Reason Code 10.4, Card-not-present, No 3DS authentication, Merchant did not provide tracking number", **When** they invoke `resolve_dispute(case_markdown=<case_details>)`, **Then** system returns:
   - Verdict: "Favor del emisor (issuer)"
   - Applicable rules: ["VISA Rule 10.4, Section 4.2.3, Page 47: 'Merchant liable for CNP transactions without authentication'"]
   - Reasoning: "1) Transaction was card-not-present (CNP). 2) No 3D Secure authentication provided. 3) VISA Rule 10.4 assigns liability to merchant for CNP without authentication. 4) Merchant failed to provide tracking evidence. Conclusion: Issuer wins."
   - Confidence: "High (95%)"
   - Next steps: ["Request merchant response within 10 days", "Document lack of authentication in case file", "Close case in favor of cardholder"]

2. **Given** case has conflicting evidence (e.g., merchant claims shipment but no tracking, cardholder claims non-receipt), **When** resolved, **Then** system returns:
   - Verdict: "Escalate to manual review"
   - Confidence: "Low (45%)"
   - Limitations: "Unable to verify shipment claim without tracking number. Requires manual investigation."
   - Next steps: ["Request tracking documentation from merchant", "Contact cardholder for delivery confirmation", "Review shipping carrier records"]

3. **Given** case involves multiple reason codes (e.g., "10.4 and 13.1"), **When** resolved, **Then** system identifies all applicable rules with separate reasoning paths and determines primary verdict based on strongest rule match

4. **Given** case references merchant with poor dispute history (from Story 2), **When** resolution includes merchant context, **Then** system adds: "Note: Merchant MERCH-12345 has 70% loss rate in similar disputes (10 of 14 cases). Recommend heightened scrutiny."

---

### User Story 4 - Explore VISA Rules by Category (Priority: P3)

An analyst wants to browse all rules related to a specific category (e.g., "fraud", "authorization", "processing errors") to understand the regulatory landscape.

**Why this priority**: Useful for training and exploratory analysis but not required for case-by-case resolution. Lower priority since targeted queries (Story 1) cover operational needs.

**Independent Test**: Can be tested by requesting category-based listing (e.g., `query_visa_rules(category="fraud")`) and verifying system returns organized list of all fraud-related rules with section hierarchy and summaries.

**Acceptance Scenarios**:

1. **Given** analyst wants to review all fraud rules, **When** they query `query_visa_rules(category="fraud")`, **Then** system returns hierarchical list: section titles, subsections, rule codes, and brief summaries for all fraud-related entries
2. **Given** category filter combined with keyword search (e.g., category="authorization", keyword="3DS"), **When** queried, **Then** system returns intersection of results (only authorization rules mentioning 3D Secure)

---

### Edge Cases

- **What happens when PDF has OCR errors or unparseable sections?**
  - System logs parsing failures, marks affected sections as "unavailable", and returns warning when queries target those sections: "Section X could not be parsed. Manual PDF review required."

- **How does system handle ambiguous case descriptions?**
  - If required fields are missing (e.g., no reason code, no transaction amount), system returns error: "Insufficient case information. Required fields: [list]. Please provide complete case details."

- **What if warehouse query times out or database is unavailable?**
  - System returns partial results from PDF knowledge base only, with warning: "Historical data unavailable. Resolution based solely on VISA rules without merchant context."

- **What if VISA PDF is updated mid-operation?**
  - System uses version-locked PDF (immutable file hash). New versions require explicit reindexing and version bump. All responses include PDF version identifier (e.g., "VISA Dispute Rules v2023.4").

- **What if multiple rules conflict?**
  - System presents all conflicting rules with citations, notes the conflict explicitly, and recommends escalation: "Rules X and Y provide conflicting guidance. Escalate to senior analyst."

- **What happens with concurrent queries?**
  - System supports concurrent read operations (both PDF and warehouse are read-only). No locking required. Performance degradation monitored per Constitution Principle VI.

## Requirements *(mandatory)*

### Functional Requirements

#### Core MCP Tool Requirements

- **FR-001**: System MUST expose exactly three MCP tools with standardized JSON-RPC 2.0 interfaces:
  1. `query_visa_rules` - Query VISA PDF knowledge base
  2. `query_merchant_history` - Query warehouse dispute history
  3. `resolve_dispute` - Generate structured resolution recommendation

- **FR-002**: Each MCP tool MUST provide complete JSON schema definitions for inputs and outputs, including required/optional fields, data types, and constraints

- **FR-003**: All MCP tools MUST be independently testable via Claude Code's MCP client interface without requiring integration with other tools

- **FR-004**: System MUST implement MCP server introspection, allowing clients to discover available tools, their parameters, and schemas programmatically

#### VISA Rules Query Tool (`query_visa_rules`)

- **FR-005**: Tool MUST accept queries in two modes:
  1. Exact lookup by reason code (e.g., `reason_code="10.4"`)
  2. Semantic search by natural language query (e.g., `query="fraudulent card-not-present transactions"`)

- **FR-006**: Every rule result MUST include mandatory fields (per Constitution Principle II):
  - `rule_code`: VISA reason code (e.g., "10.4")
  - `section`: PDF section identifier (e.g., "Section 4.2.3")
  - `page`: Page number in source PDF
  - `rule_text`: Verbatim rule text from PDF
  - `effective_date`: Rule version effective date
  - `pdf_version`: Source PDF version identifier

- **FR-007**: Tool MUST return confidence score (0-100) for semantic search results, calculated based on embedding similarity and metadata match strength

- **FR-008**: Tool MUST fail explicitly (return error, not empty result) when:
  - Reason code does not exist in PDF
  - Semantic search confidence < 50%
  - PDF section is unparseable/corrupted

- **FR-009**: Tool MUST support optional filters:
  - `category`: Filter by dispute category (fraud, authorization, processing_error, etc.)
  - `liability`: Filter by liability party (issuer, acquirer, merchant, shared)
  - `max_results`: Limit semantic search results (default: 10, max: 50)

- **FR-010**: Tool response time MUST be < 1 second for exact reason code lookup, < 2 seconds for semantic search (per Constitution Principle VI)

#### Merchant History Query Tool (`query_merchant_history`)

- **FR-011**: Tool MUST accept `merchant_id` (required) plus optional filters:
  - `reason_code`: Filter by specific VISA reason code
  - `date_range`: ISO 8601 date range (e.g., "2024-01-01/2024-12-31")
  - `verdict`: Filter by outcome ("issuer", "acquirer", "split")
  - `min_amount`, `max_amount`: Filter by dispute amount range
  - `limit`: Max results to return (default: 100, max: 1000)

- **FR-012**: Tool MUST return aggregate statistics:
  - `total_disputes`: Total case count matching filters
  - `breakdown_by_reason_code`: Map of reason_code → count
  - `verdict_distribution`: Counts for issuer/acquirer/split outcomes
  - `average_amount`: Mean dispute amount
  - `win_rate_issuer`: Percentage of cases favoring issuer

- **FR-013**: Tool MUST return list of individual cases (up to `limit`) with fields:
  - `case_id`: Unique dispute identifier
  - `reason_code`: VISA reason code
  - `amount`: Dispute amount (currency implied or specified)
  - `verdict`: Final outcome
  - `resolution_date`: Date case was resolved
  - `applied_rules`: List of VISA rule codes referenced in resolution

- **FR-014**: Tool MUST mask all PII fields (per Constitution Principle V):
  - Card numbers: Show only last 4 digits (e.g., "****1234")
  - Cardholder names: Mask middle characters (e.g., "John D****")
  - Email addresses: Mask local part (e.g., "j***@example.com")
  - Phone numbers: Mask middle digits (e.g., "+1-***-***-1234")

- **FR-015**: Tool MUST enforce READ-ONLY access to warehouse database. No write operations (INSERT, UPDATE, DELETE, DDL) permitted

- **FR-016**: Tool response time MUST be < 3 seconds for typical queries (per Constitution Principle VI)

#### Dispute Resolution Tool (`resolve_dispute`)

- **FR-017**: Tool MUST accept case description in Markdown format as input, including:
  - Transaction details (amount, date, merchant info)
  - Reason code(s)
  - Evidence provided (or lack thereof)
  - Any additional context (cardholder claims, merchant responses)

- **FR-018**: Tool MUST parse Markdown input and extract structured case fields:
  - `transaction_amount`: Numeric amount
  - `transaction_date`: ISO 8601 date
  - `merchant_id`: Merchant identifier (if present)
  - `reason_codes`: List of VISA reason codes
  - `evidence`: List of evidence items with types (tracking, authentication, signatures, etc.)
  - `cardholder_claim`: Free text description
  - `merchant_response`: Free text description (if available)

- **FR-019**: Tool MUST return structured resolution with mandatory fields (per Constitution Principle VII):
  - `verdict`: One of ["favor_del_emisor", "favor_del_adquirente", "escalate_manual_review"]
  - `confidence`: One of ["high", "medium", "low"] with numeric score (0-100)
  - `applicable_rules`: List of rule objects, each containing:
    - `rule_code`, `section`, `page`, `rule_text` (per FR-006)
    - `relevance_explanation`: Why this rule applies to the case
  - `reasoning`: Step-by-step logic as ordered list of statements
  - `limitations`: Explicit list of what could not be determined or verified
  - `next_steps`: Actionable recommendations for analyst (3-5 items)

- **FR-020**: Tool MUST internally invoke `query_visa_rules` to retrieve applicable rules (no direct PDF access)

- **FR-021**: Tool SHOULD optionally invoke `query_merchant_history` to enrich context (if `merchant_id` present in case)

- **FR-022**: Tool MUST implement confidence thresholding (per Constitution Principle I):
  - If confidence < 95%: Set verdict to "escalate_manual_review"
  - If critical fields missing (reason_code, amount): Return error, not low-confidence verdict
  - If rule match confidence < 80%: Include warning in limitations

- **FR-023**: Tool response time MUST be < 5 seconds for typical cases (per Constitution Principle VI)

### Non-Functional Requirements

#### Data Architecture (per Constitution)

- **NFR-001**: PDF knowledge base and warehouse MUST be architecturally separate:
  - Separate MCP tools (no tool accesses both sources)
  - Independent data models and schemas
  - No cross-source joins or data merging at storage layer

- **NFR-002**: PDF knowledge base MUST be version-controlled:
  - Immutable file storage with SHA-256 hash tracking
  - Version identifier embedded in all responses
  - Change log maintained for each PDF version update

- **NFR-003**: PDF processing pipeline MUST:
  - Extract text with positional metadata (page, coordinates, section hierarchy)
  - Generate vector embeddings for semantic search (using embedding model specified in implementation plan)
  - Build structured metadata index for exact lookups (reason codes, sections, categories)
  - Validate extraction accuracy (OCR confidence scores, section parsing correctness)

- **NFR-004**: Warehouse queries MUST use parameterized queries or ORM to prevent SQL injection

#### Security (per Constitution Principle V)

- **NFR-005**: All MCP tools MUST implement authentication:
  - Accept API key or token in request headers
  - Validate credentials before processing any query
  - Return HTTP 401 for invalid/missing credentials

- **NFR-006**: All data access MUST be logged with:
  - User identity (API key owner or session ID)
  - Timestamp (ISO 8601 with timezone)
  - Tool invoked and parameters (excluding PII)
  - Response status (success/error)
  - Query execution time

- **NFR-007**: Audit logs MUST be write-only and tamper-evident (append-only storage or signed logs)

- **NFR-008**: System MUST implement rate limiting:
  - Default: 100 requests per minute per API key
  - Configurable per user/role
  - Return HTTP 429 when exceeded

#### Performance (per Constitution Principle VI)

- **NFR-009**: System MUST implement caching for frequently accessed data:
  - VISA rules: Cache for 24 hours (invalidate on PDF version update)
  - Warehouse aggregates: Cache for 1 hour (invalidate on new dispute entries)
  - Cache hit rate MUST be monitored and reported

- **NFR-010**: All operations MUST implement 30-second hard timeout:
  - Return error with partial results if timeout exceeded
  - Log timeout events for performance analysis

- **NFR-011**: System MUST emit performance metrics to monitoring system:
  - Query latency (p50, p95, p99) per tool
  - Cache hit/miss rates
  - Error rates by error type
  - Throughput (requests per second)

#### Testing (per Constitution Quality Standards)

- **NFR-012**: System MUST include unit test coverage ≥ 90% for:
  - PDF parsing and indexing logic
  - Query processing and filtering
  - PII masking functions
  - MCP protocol handling

- **NFR-013**: System MUST include integration tests for each MCP tool:
  - End-to-end request/response validation
  - Error handling scenarios
  - Authentication and authorization flows
  - Performance benchmarks

- **NFR-014**: System MUST maintain golden dataset for accuracy testing:
  - 100+ known VISA rule queries with expected results
  - 100% pass rate required before deployment
  - Dataset versioned alongside PDF knowledge base

### Key Entities

#### VISA Rule (PDF Knowledge Base)

- **Description**: A single dispute rule or guidance from official VISA documentation
- **Key Attributes**:
  - `rule_code`: VISA reason code identifier (e.g., "10.4")
  - `section`: Hierarchical section identifier (e.g., "4.2.3")
  - `page`: Page number in source PDF
  - `title`: Rule heading or title
  - `rule_text`: Full verbatim rule content
  - `category`: Dispute category (fraud, authorization, processing_error, consumer_dispute)
  - `liability`: Default liability party (issuer, acquirer, merchant, shared, conditional)
  - `required_evidence`: List of evidence types merchant must provide
  - `timeframes`: Response deadlines (days)
  - `effective_date`: Date this rule version became active
  - `embedding_vector`: Semantic embedding for similarity search (internal, not exposed)
- **Relationships**: May reference other rules (cross-references), part of section hierarchy

#### Dispute Case (Warehouse)

- **Description**: A historical chargeback dispute case with resolution
- **Key Attributes**:
  - `case_id`: Unique identifier (UUID or similar)
  - `merchant_id`: Merchant/acquirer identifier
  - `cardholder_id`: Masked cardholder identifier (PII protected)
  - `transaction_amount`: Numeric amount with currency
  - `transaction_date`: Date of original transaction
  - `dispute_date`: Date dispute was filed
  - `reason_code`: VISA reason code(s) cited
  - `status`: Current case status (open, resolved, appealed, etc.)
  - `verdict`: Final outcome (issuer, acquirer, split, pending)
  - `applied_rules`: List of VISA rule codes used in resolution
  - `resolution_date`: Date case was closed
  - `resolver_identity`: Analyst or system that resolved case
  - `evidence_provided`: Types of evidence submitted by merchant
  - `notes`: Free-text case notes (internal, may contain PII)
- **Relationships**: Belongs to merchant, references VISA rules (via codes)

#### Resolution Recommendation (Output Entity)

- **Description**: Structured decision support output for dispute analyst
- **Key Attributes**:
  - `verdict`: Enumerated outcome (favor_del_emisor | favor_del_adquirente | escalate_manual_review)
  - `confidence_level`: Categorical (high | medium | low)
  - `confidence_score`: Numeric (0-100)
  - `applicable_rules`: Array of VISA Rule references with relevance explanations
  - `reasoning`: Ordered array of logical steps (strings)
  - `merchant_context`: Optional summary of merchant's dispute history (if available)
  - `limitations`: Array of caveats or unresolved questions
  - `next_steps`: Array of actionable recommendations for analyst
  - `metadata`: Timestamp, PDF version used, query execution time

## Success Criteria *(mandatory)*

### Measurable Outcomes

#### Accuracy & Reliability (Constitution Principle I)

- **SC-001**: VISA rule retrieval accuracy MUST achieve 100% precision on golden dataset (100+ test queries) with zero hallucinated rules
- **SC-002**: False positive rate (incorrect rules returned) MUST be 0% in production monitoring over 30-day period
- **SC-003**: False negative rate (correct rules missed) MUST be < 5% for semantic search queries in production monitoring

#### Traceability (Constitution Principle II)

- **SC-004**: 100% of VISA rules returned MUST include complete source citation (section, page, rule code, PDF version) validated by automated tests
- **SC-005**: Source citations MUST be programmatically verifiable: automated script can locate cited text in source PDF for 100% of returned rules

#### Performance (Constitution Principle VI)

- **SC-006**: 95th percentile query latency MUST be < 2 seconds for `query_visa_rules` and `query_merchant_history` over 7-day measurement period
- **SC-007**: 95th percentile query latency MUST be < 5 seconds for `resolve_dispute` over 7-day measurement period
- **SC-008**: Cache hit rate for frequently accessed rules MUST be > 70% (indicating effective caching strategy)

#### Security (Constitution Principle V)

- **SC-009**: 100% of warehouse queries MUST be read-only, verified by database audit logs showing zero write operations from service account
- **SC-010**: 100% of PII fields MUST be masked in `query_merchant_history` responses, validated by automated PII detection tests
- **SC-011**: 100% of data access operations MUST be logged with required fields (user, timestamp, query, status) per NFR-006

#### Decision Transparency (Constitution Principle VII)

- **SC-012**: 100% of `resolve_dispute` outputs MUST include all required fields (verdict, applicable_rules with citations, reasoning, confidence, limitations, next_steps)
- **SC-013**: Analyst satisfaction MUST be ≥ 80% in user testing: analysts can understand and verify reasoning for dispute recommendations
- **SC-014**: Escalation rate (low-confidence cases sent to manual review) MUST be 10-25% (too low suggests false confidence, too high suggests insufficient rule matching)

#### MCP Compliance (Constitution Principle IV)

- **SC-015**: All three MCP tools MUST pass Claude Code's MCP protocol conformance tests (JSON-RPC 2.0 compliance, schema validation, error handling)
- **SC-016**: System MUST support introspection: Claude Code can discover all available tools and their schemas without external documentation

#### Operational Readiness

- **SC-017**: System MUST achieve 90% unit test coverage across all components, verified by coverage report
- **SC-018**: All integration tests (end-to-end MCP tool invocations) MUST pass in CI/CD pipeline before deployment
- **SC-019**: System documentation MUST include: API reference for all MCP tools, deployment runbook, incident response procedures, and PDF update workflow

#### User Value

- **SC-020**: Dispute analysts MUST be able to complete end-to-end workflow (query rules → check merchant history → resolve case) in < 5 minutes for typical dispute
- **SC-021**: System MUST reduce analyst research time by ≥ 50% compared to manual PDF search and warehouse query methods (measured in user study)

## Out of Scope

The following are explicitly excluded from this specification and may be addressed in future iterations:

- **Real-time VISA rule updates**: System uses manually updated PDFs. Automated scraping or API integration with VISA is not included.
- **Multi-language support**: Only English language VISA documentation and interfaces supported initially.
- **Dispute case creation/modification**: System is read-only for warehouse. No capability to create, update, or close disputes.
- **Email/notification integration**: No automated alerts or email dispatch. Analysts copy recommendations manually.
- **Advanced analytics**: No trend analysis, predictive modeling, or merchant risk scoring beyond basic statistics.
- **Collaborative features**: No multi-user workflows, case assignment, or shared annotations.
- **Mobile interface**: MCP tools designed for Claude Code integration only, not native mobile apps.
- **Payment processing integration**: No interaction with payment gateways or transaction processing systems.

## Technical Constraints & Assumptions

### Constraints

1. **MCP Protocol Requirement**: All interfaces MUST use Model Context Protocol (JSON-RPC 2.0). No REST APIs, GraphQL, or other protocols permitted.
2. **PDF Format**: VISA documentation MUST be provided as PDF. No HTML, Word, or other formats supported.
3. **Warehouse Read-Only**: Existing dispute database MUST remain read-only. No schema modifications permitted.
4. **Language Models**: System may use embedding models and LLMs internally but MUST NOT rely on external LLM APIs for critical rule retrieval (embeddings for search only, not generation).

### Assumptions

1. **PDF Quality**: VISA PDFs are assumed to be text-based (not scanned images requiring OCR) or have high-quality OCR already applied.
2. **Warehouse Schema**: Warehouse database schema includes required fields (case_id, merchant_id, reason_code, verdict, resolution_date). If schema differs, mapping layer is needed.
3. **Authentication Infrastructure**: Existing API key management system is available for MCP tool authentication. OAuth/SSO integration is out of scope.
4. **Network Access**: System has network access to warehouse database. No air-gapped deployment required.
5. **Compute Resources**: Sufficient compute for vector embeddings and similarity search (GPU-accelerated or optimized CPU implementation available).
6. **PDF Update Cadence**: VISA documentation updates infrequently (quarterly or less), making manual reindexing viable.

## Risks & Mitigations

| Risk | Impact | Likelihood | Mitigation |
|------|--------|-----------|------------|
| **PDF parsing errors** (OCR failures, table extraction) | High - Incorrect rules could lead to wrong dispute resolutions | Medium - Depends on PDF quality | Implement validation step: manual review of parsed content for first deployment. Build automated integrity checks (section count, keyword presence). Maintain fallback: link to PDF page for manual verification. |
| **Rule ambiguity** (multiple interpretations of same rule) | High - System may recommend wrong verdict | Medium - VISA rules can be complex | Implement confidence thresholding: flag ambiguous cases for escalation. Include multiple rule interpretations in output if detected. User testing with real analysts to validate reasoning. |
| **Warehouse schema mismatch** | Medium - May not retrieve needed merchant history | Medium - Schema unknown until integration | Conduct schema discovery early in implementation. Design flexible query layer with field mapping. Degrade gracefully: skip merchant history if schema incompatible. |
| **Performance degradation under load** | Medium - Slow responses impact analyst productivity | Low - Initially low user count | Implement caching aggressively. Load test before production. Monitor performance continuously with alerting. |
| **Security breach** (unauthorized data access) | Critical - Exposure of sensitive financial data | Low - Strong controls planned | Implement defense-in-depth: authentication, audit logging, read-only access, PII masking. Regular security audits. Penetration testing before launch. |
| **MCP protocol changes** | Low - Tools become incompatible with Claude Code | Low - MCP is stable | Monitor MCP specification updates. Abstract MCP protocol layer for easy updates. Version MCP interface explicitly. |

## Dependencies

### External Systems

1. **VISA PDF Documentation**: Authoritative source document(s) provided by VISA or compliance team. Required before implementation can begin.
2. **Merchant Dispute Warehouse**: Existing database with read access credentials. Schema documentation required during planning.
3. **Claude Code MCP Client**: System must be testable via Claude Code's MCP integration. Assumes Claude Code version with MCP support.

### Internal Components (to be built)

1. **PDF Processing Pipeline**: Extracts text, generates embeddings, builds indexes
2. **MCP Server Framework**: Handles JSON-RPC 2.0 protocol, authentication, error handling
3. **Rule Query Engine**: Semantic search + exact lookup over indexed VISA rules
4. **Warehouse Query Adapter**: Parameterized SQL query builder with PII masking
5. **Resolution Logic Engine**: Combines rules + case facts to generate recommendations
6. **Monitoring & Logging Infrastructure**: Metrics collection, audit logs, alerting

### Technology Stack (Implementation Decision)

The following are suggested but subject to change during planning:

- **Programming Language**: Python (for LLM/embedding libraries, rapid prototyping) or TypeScript (for MCP ecosystem compatibility)
- **Vector Database**: ChromaDB, Pinecone, or Weaviate for semantic search
- **Embedding Model**: OpenAI text-embedding-3-large, or open-source alternative (e.g., sentence-transformers)
- **PDF Processing**: PyPDF2/pdfplumber (Python) or pdf-parse (TypeScript)
- **Database Adapter**: SQLAlchemy (Python) or Prisma (TypeScript) for warehouse access
- **MCP Framework**: Official MCP SDK for chosen language

## Acceptance Gates

Before this feature can be considered "done", the following gates MUST be passed:

1. ✅ **Constitution Compliance Review**: All requirements validated against Constitution v1.0.0 principles (automated checklist)
2. ✅ **Golden Dataset Test**: 100% accuracy on 100+ test queries (zero hallucinations, complete citations)
3. ✅ **MCP Protocol Conformance**: All tools pass Claude Code's MCP validation suite
4. ✅ **Security Audit**: Penetration testing completed with zero critical/high findings
5. ✅ **Performance Benchmarks**: All latency and throughput SLAs met under simulated load
6. ✅ **User Acceptance Testing**: 5+ dispute analysts complete end-to-end workflows with ≥80% satisfaction
7. ✅ **Documentation Review**: All required docs (API reference, runbooks, deployment guide) peer-reviewed and approved
8. ✅ **Code Review**: 100% of code reviewed by at least one other engineer, constitution compliance verified
9. ✅ **CI/CD Pipeline**: Automated tests (unit, integration, golden dataset) pass in continuous integration
10. ✅ **Deployment Readiness**: Rollback plan documented, monitoring dashboards configured, on-call runbook ready

## Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0.0 | 2026-02-23 | AI Specification Agent | Initial specification based on user requirements and Constitution v1.0.0 |

---

**Next Steps**: This specification is ready for review and approval. Once approved, proceed to:
1. Generate task breakdown using `/speckit.tasks`
2. Create implementation plan using `/speckit.plan`
3. Begin development with Test-Driven Development approach per Constitution
