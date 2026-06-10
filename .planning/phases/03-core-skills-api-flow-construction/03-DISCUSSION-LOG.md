# Phase 3: Core Skills — API Navigation & Flow Construction - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-06-10
**Phase:** 3-core-skills-api-flow-construction
**Areas discussed:** Skill format & structure, API navigation data strategy, Flow construction template strategy, Version awareness, Scope fences

---

## 1. Skill Format & Structure

| Option | Description | Selected |
|--------|-------------|----------|
| Structured SKILL.md | YAML frontmatter + XML-like sections (`<objective>`, `<process>`) | ✓ |
| Simple SKILL.md | YAML frontmatter + markdown only | |

**Rationale:** Structured format provides better control over allowed tools and execution context, matching existing GSD skill patterns.

---

## 2. Skill Location & Count

| Option | Description | Selected |
|--------|-------------|----------|
| `.agents/skills/biosteam/` | Project-level skills directory | ✓ |
| `.claude/skills/` | User-level skills directory | |
| Two separate skills | `api-lookup` + `flow-construct` | ✓ |
| Single combined skill | One skill for both functions | |

**Rationale:** Project-level skills are version-controlled with the repo. Separate skills allow independent triggering and clearer scope.

---

## 3. API Navigation — Data Strategy

| Option | Description | Selected |
|--------|-------------|----------|
| Hybrid (static + runtime) | Static JSON index + runtime `inspect` validation | ✓ |
| Pure runtime | Generate index on every skill invocation | |
| Pure static | Only static index, no runtime validation | |
| Semantic search | Embeddings-based API matching | |

**Rationale:** Static index for speed; runtime validation catches API drift. Semantic search rejected as too heavy for a skill.

---

## 4. Flow Construction — Template Strategy

| Option | Description | Selected |
|--------|-------------|----------|
| Hardcoded JSON templates | 5-7 common biorefinery patterns as JSON | ✓ |
| LLM-generated from scratch | No templates; pure LLM generation | |
| Database-driven | External template database | |

**Rationale:** Hardcoded templates ensure correctness and consistency. LLM-only generation risks incorrect unit connections.

---

## 5. Version Awareness

| Option | Description | Selected |
|--------|-------------|----------|
| Runtime version check | Read `biosteam.__version__` at invocation | ✓ |
| Index embedding | Version baked into skill prompt | |
| Auto-regeneration | Automatically rebuild index on version change | |

**Rationale:** Runtime check is simple and accurate. Auto-regeneration deferred to Phase 5.

---

## Deferred Ideas

- Interactive API browser (too complex for MVP)
- Auto-generated flow diagrams (defer to Phase 5)
- Multi-language support (out of scope)
- Semantic search (rejected as too heavy)
