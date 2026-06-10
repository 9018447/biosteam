# Phase 3: Core Skills — API Navigation & Flow Construction - Context

**Gathered:** 2026-06-10
**Status:** Ready for planning

<domain>
## Phase Boundary

Build two Claude Code skills that enable users to discover BioSTEAM APIs and scaffold process simulations through natural language: (1) an API navigation skill for quick lookup of classes, methods, and parameters; (2) a flow construction skill that generates runnable BioSTEAM process simulation code from plain English descriptions.

**Requirements:** SKILL-01 (API navigation), SKILL-02 (Flow construction)

**Success criteria:**
1. A user typing "how do I set up a distillation column in BioSTEAM?" receives the correct class name, key parameters, and a minimal working code snippet
2. A user describing a process in plain English receives a runnable BioSTEAM flowsheet skeleton with the right unit operations connected in the right order
3. Each skill response includes version-aware API references that match the currently installed BioSTEAM version

</domain>

<decisions>
## Implementation Decisions

### 1. Skill Format & Structure (SKILL-01 + SKILL-02)

- **D-01:** Skill format: **Structured SKILL.md** — YAML frontmatter (`name`, `description`, `argument-hint`, `allowed-tools`) + `<objective>`, `<execution_context>`, `<context>`, `<process>` sections. Follows the same pattern as existing GSD skills and the project's `mcp2cli` skill.
- **D-02:** Skill location: **`.agents/skills/biosteam/`** — project-level skills directory (consistent with existing `mcp2cli` skill at `.agents/skills/mcp2cli/`).
- **D-03:** Skill count: **Two separate skills** — `api-lookup` (SKILL-01) and `flow-construct` (SKILL-02). Separate skills allow independent triggering and clearer scope boundaries.
- **D-04:** File naming: `SKILL.md` per skill, placed in subdirectories: `.agents/skills/biosteam-api-lookup/SKILL.md` and `.agents/skills/biosteam-flow-construct/SKILL.md`.

### 2. API Navigation Skill — Data Strategy (SKILL-01)

- **D-05:** API coverage: **Core simulation API** — `thermosteam` (Stream, Chemical, Chemicals, Thermo, settings, equilibrium) + `biosteam` (common units: Mixer, Flash, Distillation, Pump, HeatExchanger, System, TEA). Excludes plotting, report generation, and niche utility modules.
- **D-06:** Data source: **Hybrid** — Static JSON index (`api_index.json`) generated from codebase + runtime validation via `inspect`. Static index for speed; runtime validation for accuracy.
- **D-07:** Index generation: **One-time extraction** — Python script (`scripts/build_api_index.py`) scans codebase via `inspect` + `ast`, produces `api_index.json` with class names, method signatures, docstrings, and parameter types.
- **D-08:** Lookup strategy: **Fuzzy matching** — skill uses keyword matching against the index. No semantic search (too heavy for a skill); rely on user keywords matching indexed names.
- **D-09:** Response format: **Code snippet + parameters table** — for each API lookup, return a minimal working example + a table of key parameters with types and defaults.

### 3. Flow Construction Skill — Template Strategy (SKILL-02)

- **D-10:** Flow templates: **Hardcoded Python dicts** — 5-7 common biorefinery flow patterns stored as JSON/YAML in the skill directory. Templates include: (a) fermentation + distillation, (b) pretreatment + enzymatic hydrolysis + fermentation, (c) oil extraction + transesterification, (d) simple mixing + flash + separation, (e) distillation train.
- **D-11:** Template selection: **Keyword matching** — user's natural language description is matched against template tags (e.g., "ferment" → fermentation template, "distill" → distillation template).
- **D-12:** Code generation: **Jinja2-style string templates** — each flow template has a Python code skeleton with `{{placeholder}}` variables for chemicals, conditions, and unit parameters. Skill fills placeholders from user description or uses sensible defaults.
- **D-13:** Generated code quality: **Runnable with minimal edits** — output is a standalone `.py` script that imports biosteam/thermosteam, defines chemicals, creates units, connects them in a System, and runs simulation. User may need to adjust T/P and flow rates.

### 4. Version Awareness (SKILL-01 + SKILL-02)

- **D-14:** Version detection: **Runtime check** — skill reads `biosteam.__version__` and `thermosteam.__version__` at invocation time and includes version in the response header.
- **D-15:** Version mismatch handling: **Warn, don't block** — if the static API index was built against a different version, skill warns the user but still provides the answer. Index is regenerated manually, not automatically.
- **D-16:** Index versioning: **Embed version in index filename** — `api_index_v2.3.json` style, with the skill preferring the closest matching index.

### 5. Scope Fences

- **D-17:** Out of scope for Phase 3: GUI/visual process designer, real-time simulation execution, parametric sweep generation, cost estimation details beyond TEA skeleton.
- **D-18:** No semantic search: Skills do not use embeddings or vector search. Keyword/fuzzy matching only.
- **D-19:** No external API calls: Skills work entirely offline using the local codebase and static index.

### Claude's Discretion

- Exact number of flow templates (5-7 starting set).
- Exact fuzzy matching algorithm (simple substring vs. Levenshtein).
- Whether to include `__init__.py` exports in the API index.
- Exact wording and formatting of skill responses.
- Whether to add a `biosteam-quickstart` convenience skill that combines both.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project Documents
- `.planning/ROADMAP.md` § "Phase 3: Core Skills — API Navigation & Flow Construction"
- `.planning/REQUIREMENTS.md` § "Skills Ecosystem" — SKILL-01, SKILL-02 definitions
- `.agents/skills/mcp2cli/SKILL.md` — Existing skill format reference

### Code Files
- `thermosteam/thermosteam/__init__.py` — thermosteam public API exports
- `biosteam/biosteam/__init__.py` — biosteam public API exports
- `thermosteam/thermosteam/_stream.py` — Stream class (core API)
- `thermosteam/thermosteam/_thermo.py` — Thermo class
- `biosteam/biosteam/units/` — Unit operations directory
- `biosteam/biosteam/_unit.py` — Base Unit class
- `biosteam/biosteam/_system.py` — System class for flowsheet construction

### Skill System Reference
- `.agents/skills/mcp2cli/SKILL.md` — Structured skill format example
- `.claude/skills/gsd-help/SKILL.md` — Simpler skill format example

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **`.agents/skills/` directory**: Already contains one skill (`mcp2cli`). Phase 3 skills follow the same pattern.
- **`thermosteam/thermosteam/__init__.py`**: Already exports the public API surface. Natural starting point for API index extraction.
- **`biosteam/biosteam/units/`**: Contains 20+ unit operation implementations. Key classes for flow construction templates.

### Established Patterns
- **SKILL.md format**: Two variants observed — structured (with XML-like sections) and simple (YAML frontmatter + markdown). Phase 3 uses structured for complexity, simple for lightweight skills.
- **Skill triggering**: Via `description` field matching user intent. Descriptions must be keyword-rich.

### Integration Points
- **API index → skill**: Skill reads `api_index.json` at runtime (or has it embedded in the prompt context).
- **Flow templates → skill**: Templates are embedded in the skill's `<context>` or read from adjacent JSON files.
- **Version detection → skill**: Runtime Python import check at skill invocation.

</code_context>

<specifics>
## Specific Ideas

- The `api_index.json` should be structured hierarchically: `{"thermosteam": {"Stream": {"methods": [...], "docstring": "..."}}, "biosteam": {"units": {"Distillation": {...}}}}`
- Flow templates should be stored as `.json` files next to the SKILL.md for easy editing without touching the skill prompt itself.
- Both skills should reference the finalized Clapeyron.jl bridge API from Phase 1-2 (e.g., `tmo.settings.thermo_backend`, `ClapeyronBackend`) rather than legacy thermosteam internals.

</specifics>

<deferred>
## Deferred Ideas

- **Interactive API browser** — a skill that walks users through the API interactively ("What do you want to do next?"). Too complex for Phase 3; defer to Phase 4 or 5.
- **Auto-generated flow diagrams** — using biosteam's built-in `digraph` to produce visual flowsheet from the generated code. Defer to Phase 5 (packaging) where visualization could be a value-add.
- **Multi-language support** — skill responses in languages other than English. Out of scope for MVP.
- **Semantic search for API lookup** — using embeddings to match user intent to API. Rejected as too heavy; keyword matching is sufficient for MVP.

</deferred>

---

*Phase: 3-Core Skills — API Navigation & Flow Construction*
*Context gathered: 2026-06-10*