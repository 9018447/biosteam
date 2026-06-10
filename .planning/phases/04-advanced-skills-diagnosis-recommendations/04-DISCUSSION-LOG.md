# Phase 4: Advanced Skills — Diagnosis & Recommendations - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-06-10
**Phase:** 4-advanced-skills-diagnosis-recommendations
**Areas discussed:** Diagnosis skill design, Recommendation skill design, Knowledge sources, Phase 1-2 integration, Scope fences

---

## 1. Diagnosis Skill Design

| Option | Description | Selected |
|--------|-------------|----------|
| Decision tree | Structured mapping from error type → cause → fixes | ✓ |
| LLM free-form | No structure; pure LLM diagnosis from error message | |
| Rule engine | External rule definition file | |

**Rationale:** Decision tree provides consistency and reliability. LLM-only risks hallucinating fixes.

---

## 2. Recommendation Skill Design

| Option | Description | Selected |
|--------|-------------|----------|
| Static rules table | Embedded decision matrix in skill prompt | ✓ |
| Dynamic lookup | Query external database or API for model parameters | |
| Case-based | Match against known successful simulations | |

**Rationale:** Static table is fast, offline, and sufficient for MVP. External API calls rejected per D-19.

---

## 3. Knowledge Sources

| Option | Description | Selected |
|--------|-------------|----------|
| Exception hierarchy + safeguards | Use Phase 1-2's ClapeyronError and safeguard checks | ✓ |
| External thermo handbook | Reference published model selection guidelines | |
| Community knowledge | Crowd-sourced fixes from user reports | |

**Rationale:** Phase 1-2 already built rich error classification and safeguard infrastructure. Extending it is natural.

---

## 4. Response Format

| Option | Description | Selected |
|--------|-------------|----------|
| Cause + fixes + code | Structured response with engineering explanation | ✓ |
| Simple suggestion list | Just bullet points | |
| Interactive troubleshooting | Ask user follow-up questions | |

**Rationale:** Cause + fixes + code provides maximum value per interaction. Interactive is too complex for MVP.

---

## Deferred Ideas

- Automatic parameter fitting guidance (too complex)
- Multi-objective model selection (out of scope)
- Uncertainty quantification (out of scope)
- External database integration (deferred to v2)
