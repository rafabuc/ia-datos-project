# VISA Dispute Resolution System Constitution

<!--
Sync Impact Report:
Version change: none → 1.0.0 (Initial constitution)
Modified principles: N/A (Initial creation)
Added sections: All core principles (7), Data Architecture, Quality Standards, Governance
Removed sections: N/A
Templates requiring updates:
  ✅ constitution.md created
  ⚠ plan-template.md - pending alignment review
  ⚠ spec-template.md - pending scope requirements update
  ⚠ tasks-template.md - pending task categorization update
Follow-up TODOs: Review and update dependent templates to align with constitution principles
-->

## Core Principles

### I. Accuracy and Reliability (NON-NEGOTIABLE)

VISA dispute rules MUST be retrieved with 100% precision from the source PDF knowledge base. The system MUST:

- Return exact rule matches only—no partial matches, no approximate interpretations, no hallucinated rules
- Implement strict validation that every returned rule exists verbatim in the source documentation
- Fail explicitly when a rule cannot be found rather than inferring or approximating
- Maintain a confidence threshold: if confidence < 95%, escalate to human review rather than return uncertain results
- Track retrieval accuracy metrics: false positives and false negatives MUST be monitored and reported

**Rationale**: Financial dispute resolution requires zero-tolerance for errors. A single incorrect rule citation can result in wrongful chargebacks, regulatory violations, or financial losses.

### II. Source Traceability (NON-NEGOTIABLE)

Every VISA rule returned MUST include explicit source citation. Required metadata for each rule:

- PDF section number (e.g., "Section 4.2.3")
- Page number in source document
- Rule identifier or code (e.g., "Reason Code 10.4")
- Original rule text (verbatim quote)
- Effective date of the rule version

No rule may be presented without complete traceability to its source. Citations MUST be programmatically verifiable against the source PDF.

**Rationale**: Auditability and compliance require transparent evidence chains. Users must be able to verify every rule against official VISA documentation.

### III. Data Source Separation

The system MUST maintain strict architectural separation between two independent data sources:

1. **PDF Knowledge Base**: Static, authoritative VISA dispute rules (read-only, version-controlled)
2. **Warehouse Dispute History**: Transactional dispute records (historical cases, outcomes, metadata)

These sources MUST:
- Operate through separate, isolated interfaces/tools
- Never be joined or merged in a single query operation
- Maintain independent schemas and data models
- Be queryable separately without cross-contamination

**Rationale**: Separating authoritative rules from historical data prevents contamination, maintains rule integrity, and enables independent updates/audits of each system.

### IV. MCP Protocol Compliance

All tools interfacing with external systems MUST adhere to Model Context Protocol (MCP) standards:

- Tools MUST be implemented as standard MCP servers with proper JSON-RPC interfaces
- Every tool MUST provide JSON schema definitions for inputs/outputs
- Tools MUST be independently testable via Claude Code's MCP client
- Error responses MUST use standardized MCP error codes and structures
- Tools MUST support introspection (listing available methods, parameters, schemas)

**Rationale**: MCP compliance ensures tools are portable, testable, maintainable, and compatible with AI agent ecosystems including Claude Code.

### V. Security Constraints

The system MUST enforce strict security boundaries:

- **Warehouse queries**: READ-ONLY access only. No INSERT, UPDATE, DELETE, or DDL operations permitted
- **Authentication**: All data access MUST be authenticated with role-based access control
- **PII Protection**: Personally identifiable information in dispute records MUST be masked or redacted in responses
- **Audit logging**: All queries to sensitive data sources MUST be logged with user identity, timestamp, and query content
- **Input validation**: All tool inputs MUST be sanitized to prevent SQL injection, path traversal, and other injection attacks

**Rationale**: Financial data systems require defense-in-depth security. Read-only access prevents accidental or malicious data corruption.

### VI. Performance Standards

The system MUST meet these performance requirements:

- **Typical queries**: Response time < 2 seconds (95th percentile)
- **Complex queries**: Response time < 5 seconds (95th percentile)
- **PDF rule retrieval**: < 1 second for single rule lookup
- **Warehouse queries**: < 3 seconds for typical historical dispute search
- **Timeout handling**: All operations MUST implement 30-second hard timeout with graceful failure
- **Caching**: Frequently accessed VISA rules MUST be cached with cache invalidation on PDF updates

Performance MUST be monitored continuously with alerting on SLA violations.

**Rationale**: Real-time dispute resolution requires responsive systems. Delays impact customer service quality and operational efficiency.

### VII. Decision Transparency (NON-NEGOTIABLE)

Every case resolution output MUST include explicit, auditable reasoning:

**Required elements in every decision:**
1. **Verdict**: Clear accept/deny/escalate decision
2. **Applicable VISA rules**: Specific rules cited with full source traceability (see Principle II)
3. **Rule application logic**: Step-by-step explanation of how rules were applied to case facts
4. **Relevant precedents**: Similar historical cases from warehouse (if applicable)
5. **Confidence score**: Quantitative confidence level (0-100%)
6. **Limitations**: Explicit statement of what the system could not determine or verify

**Never provide**: Verdicts without reasoning, "black box" decisions, or conclusions without explicit rule citations.

**Rationale**: Explainability is critical for compliance, appeals, and trust. Stakeholders must understand why decisions were made and be able to challenge or verify them.

## Data Architecture

### PDF Knowledge Base Architecture

- **Format**: Single-source-of-truth VISA PDF(s), version-controlled in repository
- **Processing**: PDF text extraction with positional metadata preservation (page, section, coordinates)
- **Indexing**: Vector embeddings for semantic search + structured metadata index for exact lookups
- **Updates**: Manual update process with version bump, change log, and reindexing pipeline
- **Validation**: Automated integrity checks on PDF processing (OCR accuracy, section parsing correctness)

### Warehouse Schema Requirements

- **Core entities**: Disputes (case_id, merchant_id, amount, status, reason_code, timestamps)
- **Outcomes**: Resolution (verdict, applied_rules, resolution_date, resolver_identity)
- **Metadata**: Case attributes (transaction_date, category, channel, customer_segment)
- **Query patterns**: Support for filtering by reason code, merchant, date range, outcome, amount range

### Integration Contracts

- **PDF Tool Interface**: `query_visa_rules(query: str, filters: dict) -> RuleResults`
- **Warehouse Tool Interface**: `query_dispute_history(filters: dict, limit: int) -> DisputeRecords`
- **Resolution Tool Interface**: `resolve_dispute(case_id: str, facts: dict) -> ResolutionDecision`

## Quality Standards

### Testing Requirements

- **Unit tests**: 90% code coverage minimum for all tool implementations
- **Integration tests**: End-to-end tests for each tool's MCP interface
- **Accuracy tests**: Golden dataset of 100+ VISA rules with known correct retrievals (100% pass rate required)
- **Performance tests**: Load testing to verify < 2s response time under typical load
- **Security tests**: Penetration testing for SQL injection, authentication bypass, privilege escalation

### Monitoring & Observability

- **Metrics**: Query latency (p50, p95, p99), error rates, accuracy scores, cache hit rates
- **Logging**: Structured JSON logs with trace IDs for request correlation
- **Alerting**: Automated alerts for SLA violations, error rate spikes, security events
- **Dashboards**: Real-time visibility into system health, performance, accuracy

### Documentation Standards

- **Tool documentation**: Each MCP tool MUST have complete API documentation with examples
- **Runbooks**: Operational procedures for common failures, degradation, and recovery
- **Architecture diagrams**: Up-to-date diagrams of data flows, component interactions, security boundaries
- **Change logs**: Version history for PDF knowledge base, tool interfaces, and constitution amendments

## Governance

### Amendment Process

This constitution may be amended through the following process:

1. **Proposal**: Document proposed changes with rationale in a pull request
2. **Impact analysis**: Assess impact on existing tools, data pipelines, and dependent systems
3. **Approval**: Requires sign-off from technical lead and compliance/legal review for principle changes
4. **Migration plan**: For breaking changes, provide detailed migration plan with rollback strategy
5. **Version bump**: Follow semantic versioning (MAJOR for breaking principle changes, MINOR for additions, PATCH for clarifications)

### Compliance Verification

- **Pre-deployment review**: All code changes MUST be reviewed against constitution principles
- **Automated checks**: CI/CD pipeline MUST include constitution compliance checks where automatable (e.g., MCP schema validation, read-only DB access verification)
- **Audit trail**: All production deployments MUST reference constitution version they comply with
- **Exception handling**: Any deviation from constitution principles MUST be explicitly documented, justified, and time-bound with remediation plan

### Principle Precedence

In case of conflict between principles or between principles and implementation requirements:

1. **NON-NEGOTIABLE principles** (I, II, VII) take absolute precedence
2. Security constraints (Principle V) override performance targets (Principle VI) when in conflict
3. MCP compliance (Principle IV) and Data Separation (Principle III) MUST be maintained; workarounds require constitutional amendment
4. When principles cannot be satisfied simultaneously, escalate decision to governance review

### Living Document

- This constitution is a living document; clarity improvements and non-semantic refinements require only PATCH version bump
- Principles should be testable and measurable; vague guidance should be refined into concrete requirements
- Annual review cycle to ensure principles remain aligned with business needs, regulatory requirements, and technical capabilities

**Version**: 1.0.0 | **Ratified**: 2026-02-23 | **Last Amended**: 2026-02-23
