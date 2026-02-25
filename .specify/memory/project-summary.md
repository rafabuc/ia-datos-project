# VISA Dispute Resolution MCP Knowledge Base - Project Summary

**Project Status**: Specification Phase Complete
**Created**: 2026-02-23
**Constitution Version**: 1.0.0
**Specification Version**: 1.0.0

---

## 🎯 Project Vision

Build an MCP-based knowledge system that empowers dispute analysts to resolve VISA chargeback cases with accuracy, transparency, and efficiency by combining authoritative VISA rules with historical merchant data.

---

## 🏗️ System Architecture Overview

```
┌─────────────────┐
│  Claude Code    │
│  (MCP Client)   │
└────────┬────────┘
         │ JSON-RPC 2.0
         ▼
┌─────────────────────────────────┐
│   MCP Server (3 Tools)          │
├─────────────────────────────────┤
│ 1. query_visa_rules             │◄──┐
│ 2. query_merchant_history       │   │
│ 3. resolve_dispute              │   │
└─────────┬───────────────┬───────┘   │
          │               │           │
          ▼               ▼           │
  ┌───────────────┐  ┌──────────┐    │
  │  PDF KB       │  │ Warehouse│    │ Data Separation
  │  (VISA Rules) │  │ (History)│    │ (Principle III)
  │  Read-only    │  │ Read-only│    │
  └───────────────┘  └──────────┘    │
          │               │           │
          └───────┬───────┘           │
                  │                   │
           (Never joined) ◄───────────┘
```

---

## 📋 Three MCP Tools

### 1. `query_visa_rules`
**Purpose**: Retrieve VISA dispute rules from PDF knowledge base

**Input**:
- `reason_code` (optional): Exact VISA code (e.g., "10.4")
- `query` (optional): Natural language search (e.g., "fraudulent CNP transactions")
- `filters` (optional): category, liability, max_results

**Output**:
- Array of rules, each with:
  - `rule_code`, `section`, `page`, `rule_text` (verbatim)
  - `effective_date`, `pdf_version`
  - `confidence_score` (for semantic search)

**Performance SLA**: < 1s exact lookup, < 2s semantic search

---

### 2. `query_merchant_history`
**Purpose**: Look up historical dispute data for a merchant

**Input**:
- `merchant_id` (required)
- `filters` (optional): reason_code, date_range, verdict, amount range, limit

**Output**:
- **Aggregates**: total_disputes, breakdown_by_reason_code, verdict_distribution, average_amount, win_rate_issuer
- **Cases**: Array of individual disputes (case_id, reason_code, amount, verdict, resolution_date, applied_rules)
- **PII masking**: All sensitive fields automatically masked

**Performance SLA**: < 3s

---

### 3. `resolve_dispute`
**Purpose**: Generate structured resolution recommendation for a dispute case

**Input**:
- `case_markdown`: Case description in Markdown (transaction details, reason code, evidence, claims)

**Output**:
- `verdict`: "favor_del_emisor" | "favor_del_adquirente" | "escalate_manual_review"
- `confidence_level`: "high" | "medium" | "low" (+ numeric score 0-100)
- `applicable_rules`: Array of VISA rules with full citations and relevance explanations
- `reasoning`: Step-by-step logic as ordered list
- `limitations`: What couldn't be determined
- `next_steps`: Actionable recommendations for analyst (3-5 items)

**Performance SLA**: < 5s

**Logic**: Internally calls `query_visa_rules` and optionally `query_merchant_history`

---

## 🎯 User Journeys (Prioritized)

### P1 - Critical MVP Features
1. **Query VISA rule by reason code** → Get exact rule with full source citation
2. **Resolve dispute case** → Submit markdown case, receive structured recommendation with verdict + reasoning

### P2 - High Value
3. **Look up merchant dispute history** → Check merchant's track record and patterns

### P3 - Nice to Have
4. **Explore rules by category** → Browse all fraud/authorization/processing rules

---

## ✅ Constitution Compliance (95% - Excellent)

| Principle | Status | Key Requirements |
|-----------|--------|------------------|
| **I. Accuracy** (NON-NEGOTIABLE) | ✅ 100% | Zero hallucinations, explicit failures, 100% golden dataset accuracy |
| **II. Traceability** (NON-NEGOTIABLE) | ✅ 100% | Every rule includes section, page, code, verbatim text, effective date |
| **III. Data Separation** | ✅ 100% | Separate MCP tools, no cross-source joins, independent schemas |
| **IV. MCP Compliance** | ✅ 100% | JSON-RPC 2.0, schemas, introspection, Claude Code testable |
| **V. Security** | ✅ 100% | Read-only, auth, PII masking, audit logs, input validation |
| **VI. Performance** | ✅ 100% | < 2s typical, < 5s complex, caching, 30s timeout, monitoring |
| **VII. Transparency** (NON-NEGOTIABLE) | ✅ 100% | Verdict + rules + reasoning + confidence + limitations + next steps |

**Minor Gaps** (can be addressed in implementation):
- Add trace IDs to logging (NFR-006 enhancement)
- Make architecture diagram requirement explicit
- Define exception handling procedure

---

## 🎯 Success Metrics (Top 5)

1. **SC-001**: VISA rule retrieval accuracy = 100% on golden dataset (100+ queries)
2. **SC-004**: 100% of rules include complete source citation (section, page, code, PDF version)
3. **SC-006**: 95th percentile query latency < 2s (rules/history tools)
4. **SC-009**: 100% of warehouse queries are read-only (verified by audit logs)
5. **SC-012**: 100% of dispute resolutions include all required transparency fields

---

## 📦 Technology Stack (Suggested)

**Language**: Python or TypeScript
**Vector DB**: ChromaDB / Pinecone / Weaviate
**Embeddings**: OpenAI text-embedding-3-large or sentence-transformers
**PDF Processing**: PyPDF2/pdfplumber (Python) or pdf-parse (TypeScript)
**Database**: SQLAlchemy (Python) or Prisma (TypeScript)
**MCP Framework**: Official MCP SDK

---

## 🚧 Key Dependencies

### Required Inputs
1. **VISA PDF Documentation**: Official dispute rules document (provided by compliance team)
2. **Warehouse Access**: Read-only credentials + schema documentation
3. **Claude Code**: MCP-enabled version for testing

### To Be Built
1. PDF processing pipeline (extract + index + embed)
2. MCP server framework (JSON-RPC 2.0 handler)
3. Rule query engine (semantic + exact search)
4. Warehouse query adapter (SQL + PII masking)
5. Resolution logic engine (rules + facts → recommendation)
6. Monitoring & logging infrastructure

---

## ⚠️ Key Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| **PDF parsing errors** | High | Validation step, integrity checks, fallback to manual PDF review |
| **Rule ambiguity** | High | Confidence thresholding, escalation to manual review, multiple interpretations shown |
| **Warehouse schema mismatch** | Medium | Early schema discovery, flexible query layer, graceful degradation |
| **Performance under load** | Medium | Aggressive caching, load testing, continuous monitoring |
| **Security breach** | Critical | Defense-in-depth: auth, audit, read-only, PII masking, penetration testing |

---

## 📋 Next Steps

1. **Incorporate minor enhancements** (trace IDs, architecture diagrams, exception handling) into specification
2. **Generate task breakdown**: Use `/speckit.tasks` to create detailed task list
3. **Create implementation plan**: Use `/speckit.plan` to define architecture, tech stack, and phased approach
4. **Begin TDD**: Write tests first per constitution, then implement

---

## 📄 Key Documents

- **Constitution**: `.specify/memory/constitution.md` (v1.0.0)
- **Specification**: `.specify/memory/specification.md` (v1.0.0)
- **Compliance Checklist**: `.specify/memory/constitution-compliance-checklist.md`
- **This Summary**: `.specify/memory/project-summary.md`

---

## 🎓 Design Philosophy

This system embodies three core values:

1. **Accuracy over Speed**: Better to fail explicitly than return incorrect rules
2. **Transparency over Convenience**: Every decision must be explainable and verifiable
3. **Separation over Integration**: Independent data sources maintain integrity and enable independent auditing

**Guiding Principle**: Financial decisions require zero tolerance for errors and complete auditability.

---

**Last Updated**: 2026-02-23
**Project Phase**: Specification Complete → Ready for Task Breakdown
