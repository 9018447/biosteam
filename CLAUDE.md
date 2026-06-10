<!-- code-search-tools -->

## 代码搜索与探索工具

**搜索优先级：codegraph / semble → Grep/Glob/Read**

本项目已索引 knowledge graph（~300 文件，~8000 节点）并启用了 semble 语义搜索。
**优先使用 codegraph 和 semble 探索代码，仅在它们无法覆盖时再回退到 Grep/Glob/Read。**
这些工具更快、更省 token，并提供文件扫描无法获得的结构性上下文（调用关系、依赖、测试覆盖）。

### 1. Semble — 语义代码搜索

用自然语言或代码片段搜索任何代码库（本地或远程）。语义匹配，不限于精确文本。

| 场景 | 工具 | 说明 |
|------|------|------|
| 找功能实现 | `search` | "bubble point calculation" / "VLE flash" |
| 基于结果深挖 | `find_related` | 在已有结果上发现相似/关联代码 |
| 理解第三方库 | `search` (repo=URL) | 搜索远程仓库，如 GitHub 依赖 |

**优先使用 semble 的场景：**

- 不知道确切的函数/类名，只知道功能描述
- 探索陌生代码库（包括远程依赖）
- 发现类似实现模式或用法示例

### 2. CodeGraph — 结构化知识图谱

基于 SQLite 的符号级索引，提供调用链、影响分析、架构视图。

| 场景 | 工具 | 说明 |
|------|------|------|
| **几乎所有问题** | `codegraph_explore` | 输入符号名或自然语言问题，返回相关源码。**首选且通常唯一需要。** |
| 精确符号定位 | `codegraph_search` | 按名称快速找函数/类/方法 |
| 查看完整定义 | `codegraph_node` | 单个符号的完整源码、签名、调用链路 |
| "谁调用了这个" | `codegraph_callers` | 向上追溯调用链 |
| "它调用了什么" | `codegraph_callees` | 向下查看依赖 |
| 重构前评估 | `codegraph_impact` | 修改某个符号会影响哪些代码 |
| 项目结构概览 | `codegraph_files` | 按目录/语言的文件树与符号统计 |

**优先使用 codegraph 的场景：**

- 已有符号名，需要理解其调用关系和影响范围
- 架构分析（模块划分、依赖关系）
- 代码审查前的影响评估
- 重构规划（重命名、删除死代码）

### 3. 何时回退到 Grep/Glob/Read

仅在以下情况使用传统工具：

- 搜索文本内容而非代码语义（配置值、字符串常量、注释）
- 读取特定文件的完整内容（代码片段不足以理解上下文）
- codegraph/semble 未覆盖的最新修改（索引起码有几秒延迟）
- 正则表达式匹配特定模式

### Workflow

1. **探索代码**：`semble search` 或 `codegraph_explore`（自然语言问题）
2. **定位符号**：`codegraph_search`（已知名称）或 `codegraph_node`（查看完整定义）
3. **理解影响**：`codegraph_callers` / `codegraph_impact`
4. **代码审查**：`codegraph_impact` 评估变更范围
5. **检查测试覆盖**：`codegraph_explore` 查询 "tests_for <symbol>"

### 项目知识库

📄 **[代码库扫描报告](docs/codebase-scan-report.md)** — 使用 semble + codegraph 生成的完整项目架构概览、核心发现、代码质量观察和推荐探索路径。新会话开始时优先阅读此报告以快速了解项目。

<!-- rtk-instructions v2 -->

# RTK (Rust Token Killer) - Token-Optimized Commands

## Golden Rule

**Always prefix commands with `rtk`**. If RTK has a dedicated filter, it uses it. If not, it passes through unchanged. This means RTK is always safe to use.

**Important**: Even in command chains with `&&`, use `rtk`:

```bash

# ❌ Wrong

git add . && git commit -m "msg" && git push

# ✅ Correct

rtk git add . && rtk git commit -m "msg" && rtk git push
```

## RTK Commands by Workflow

### Build & Compile (80-90% savings)

```bash
rtk cargo build         # Cargo build output
rtk cargo check         # Cargo check output
rtk cargo clippy        # Clippy warnings grouped by file (80%)
rtk tsc                 # TypeScript errors grouped by file/code (83%)
rtk lint                # ESLint/Biome violations grouped (84%)
rtk prettier --check    # Files needing format only (70%)
rtk next build          # Next.js build with route metrics (87%)
```

### Test (60-99% savings)

```bash
rtk cargo test          # Cargo test failures only (90%)
rtk go test             # Go test failures only (90%)
rtk jest                # Jest failures only (99.5%)
rtk vitest              # Vitest failures only (99.5%)
rtk playwright test     # Playwright failures only (94%)
rtk pytest              # Python test failures only (90%)
rtk rake test           # Ruby test failures only (90%)
rtk rspec               # RSpec test failures only (60%)
rtk test <cmd>          # Generic test wrapper - failures only
```

### Git (59-80% savings)

```bash
rtk git status          # Compact status
rtk git log             # Compact log (works with all git flags)
rtk git diff            # Compact diff (80%)
rtk git show            # Compact show (80%)
rtk git add             # Ultra-compact confirmations (59%)
rtk git commit          # Ultra-compact confirmations (59%)
rtk git push            # Ultra-compact confirmations
rtk git pull            # Ultra-compact confirmations
rtk git branch          # Compact branch list
rtk git fetch           # Compact fetch
rtk git stash           # Compact stash
rtk git worktree        # Compact worktree
```

Note: Git passthrough works for ALL subcommands, even those not explicitly listed.

### GitHub (26-87% savings)

```bash
rtk gh pr view <num>    # Compact PR view (87%)
rtk gh pr checks        # Compact PR checks (79%)
rtk gh run list         # Compact workflow runs (82%)
rtk gh issue list       # Compact issue list (80%)
rtk gh api              # Compact API responses (26%)
```

### JavaScript/TypeScript Tooling (70-90% savings)

```bash
rtk pnpm list           # Compact dependency tree (70%)
rtk pnpm outdated       # Compact outdated packages (80%)
rtk pnpm install        # Compact install output (90%)
rtk npm run <script>    # Compact npm script output
rtk npx <cmd>           # Compact npx command output
rtk prisma              # Prisma without ASCII art (88%)
```

### Files & Search (60-75% savings)

```bash
rtk ls <path>           # Tree format, compact (65%)
rtk read <file>         # Code reading with filtering (60%)
rtk grep <pattern>      # Search grouped by file (75%). Format flags (-c, -l, -L, -o, -Z) run raw.
rtk find <pattern>      # Find grouped by directory (70%)
```

### Analysis & Debug (70-90% savings)

```bash
rtk err <cmd>           # Filter errors only from any command
rtk log <file>          # Deduplicated logs with counts
rtk json <file>         # JSON structure without values
rtk deps                # Dependency overview
rtk env                 # Environment variables compact
rtk summary <cmd>       # Smart summary of command output
rtk diff                # Ultra-compact diffs
```

### Infrastructure (85% savings)

```bash
rtk docker ps           # Compact container list
rtk docker images       # Compact image list
rtk docker logs <c>     # Deduplicated logs
rtk kubectl get         # Compact resource list
rtk kubectl logs        # Deduplicated pod logs
```

### Network (65-70% savings)

```bash
rtk curl <url>          # Compact HTTP responses (70%)
rtk wget <url>          # Compact download output (65%)
```

### Meta Commands

```bash
rtk gain                # View token savings statistics
rtk gain --history      # View command history with savings
rtk discover            # Analyze Claude Code sessions for missed RTK usage
rtk proxy <cmd>         # Run command without filtering (for debugging)
rtk init                # Add RTK instructions to CLAUDE.md
rtk init --global       # Add RTK to ~/.claude/CLAUDE.md
```

## Token Savings Overview

| Category | Commands | Typical Savings |
|----------|----------|-----------------|
| Tests | vitest, playwright, cargo test | 90-99% |
| Build | next, tsc, lint, prettier | 70-87% |
| Git | status, log, diff, add, commit | 59-80% |
| GitHub | gh pr, gh run, gh issue | 26-87% |
| Package Managers | pnpm, npm, npx | 70-90% |
| Files | ls, read, grep, find | 60-75% |
| Infrastructure | docker, kubectl | 85% |
| Network | curl, wget | 65-70% |

Overall average: **60-90% token reduction** on common development operations.
<!-- /rtk-instructions -->

<!-- GSD:project-start source:PROJECT.md -->

## Project

**BioSTEAM: Clapeyron.jl Integration & AI Skills Ecosystem**

Enhance the BioSTEAM biorefinery simulation platform by elegantly integrating the Clapeyron.jl thermodynamic backend, then create a suite of Claude Code skills that enable LLM-assisted chemical process simulation development and debugging for both beginners and automated workflows.

**Core Value:** A robust, well-integrated Clapeyron.jl thermodynamic backend that seamlessly powers BioSTEAM's simulation capabilities, paired with intelligent skills that make chemical process simulation accessible and debuggable through natural language interaction.

### Constraints

- **Tech stack**: Python (BioSTEAM) + Julia (Clapeyron.jl via PythonCall.jl/PyJulia), must not break existing Python-only installations
- **Compatibility**: All 42 existing tests must continue passing; no regression in thermosteam fallback path
- **Skills runtime**: Claude Code skill system (.claude/skills/ directory, SKILL.md format)
- **Skills dependency**: Skills work must follow Clapeyron.jl integration completion to ensure accuracy
- **Open source**: All work contributes to public BioSTEAM repository under UIUC license

<!-- GSD:project-end -->

<!-- GSD:stack-start source:STACK.md -->

## Technology Stack

Technology stack not yet documented. Will populate after codebase mapping or first phase.
<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->

## Skills Maintenance

### Regenerating the API Index

When BioSTEAM APIs change, regenerate the API index used by `biosteam-api-lookup`:

```bash
python scripts/build_api_index.py
```

This produces `.agents/skills/biosteam-api-lookup/api_index_v{version}.json` plus an unversioned `api_index.json` copy.

### Skills Directory Structure

```
.agents/skills/
├── biosteam-api-lookup/
│   ├── SKILL.md              # API lookup skill prompt
│   └── api_index.json        # Static API index (regenerated via script)
├── biosteam-flow-construct/
│   ├── SKILL.md              # Flow construction skill prompt
│   └── templates/            # Process flow templates (JSON)
│       ├── fermentation_distillation.json
│       ├── pretreatment_eh_fermentation.json
│       ├── oil_extraction_transesterification.json
│       ├── mix_flash_separate.json
│       ├── distillation_train.json
│       └── heat_exchange_network.json
├── thermo-failure-diagnosis/
│   └── SKILL.md              # Thermodynamic failure diagnosis skill
├── thermo-model-recommend/
│   └── SKILL.md              # Thermodynamic model recommendation skill
└── mcp2cli/
    └── SKILL.md
```

### Adding New Flow Templates

To add a new process template:
1. Create a JSON file in `.agents/skills/biosteam-flow-construct/templates/`
2. Include: `name`, `display_name`, `tags`, `description`, `chemicals`, `units`, `system_id`, `template_code`
3. Use `{{placeholder}}` syntax for customizable values
4. Update the Template Catalog in `biosteam-flow-construct/SKILL.md`

### Thermodynamic Model Selection Guide

The `thermo-model-recommend` skill uses a decision matrix to rank models:

| Priority | Factor | Impact |
|----------|--------|--------|
| 1 | Data availability | Overrides all other factors |
| 2 | Polarity | Determines model family (cubic vs activity coeff vs SAFT) |
| 3 | Molecular size | Rules out models for polymers/large molecules |
| 4 | T/P range | Flags near-critical and high-P conditions |
| 5 | Number of components | Affects parameter complexity |

For automatic model recommendations, ask: "What model should I use for [components] at [T/P]?"

### Troubleshooting Thermodynamic Calculations

If a calculation fails:
1. Check `tmo.settings.thermo_safeguards` — enabled by default, catches near-critical and NaN/Inf
2. Use the `thermo-failure-diagnosis` skill by describing the error
3. Common fixes: adjust T/P away from critical, switch models, verify component data
4. For installation issues: `pip install pyclapeyron` or switch to `tmo.settings.thermo_backend = 'thermosteam'`

## Skills Packaging & Distribution

### Zero-Install Discovery

Skills live in `.agents/skills/` and are **auto-discovered** by Claude Code when the BioSTEAM repository is opened. No separate install step is required — skills are part of the repo and travel with every clone.

The suite includes 4 skills:

| Skill | Purpose |
|-------|---------|
| `biosteam-api-lookup` | Look up BioSTEAM/thermosteam APIs, classes, and usage patterns |
| `biosteam-flow-construct` | Generate process simulation code from natural language descriptions |
| `thermo-failure-diagnosis` | Diagnose thermodynamic calculation failures and suggest fixes |
| `thermo-model-recommend` | Recommend EOS and activity coefficient models for a given system |

### Refreshing the API Index

The `biosteam-api-lookup` skill uses a static API index (`api_index.json`) generated from the codebase. When BioSTEAM APIs change, regenerate it:

```bash
python scripts/build_api_index.py
```

This produces `.agents/skills/biosteam-api-lookup/api_index_v{version}.json` plus an unversioned `api_index.json` copy.

A GitHub Actions workflow (`.github/workflows/refresh-api-index.yml`) automatically opens a PR with a regenerated index when a release is published or when `biosteam/__init__.py` is modified. The workflow never commits directly to `master` — all changes go through PR review.

### Running Skill Self-Tests

Run all skill self-tests with a single command:

```bash
python scripts/test_skills.py
```

Options:
- `--quick` / `-x` — stop on first failure
- `--quiet` / `-q` — less verbose output
- `--pattern` / `-k` — filter tests by expression (e.g., `-k structure`)

Tests validate:
- Skill structure (frontmatter, required sections, no TODOs)
- Template integrity (valid JSON, required fields)
- Bridge reachability (ClapeyronBackend can be instantiated)
- API index freshness (warns if versions drift)

Julia/Clapeyron.jl tests are **skipped** (not failed) if Julia is unavailable.

## Conventions

Conventions not yet established. Will populate as patterns emerge during development.
<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->

## Architecture

Architecture not yet mapped. Follow existing patterns found in the codebase.
<!-- GSD:architecture-end -->

<!-- GSD:skills-start source:skills/ -->

## Project Skills

| Skill | Description | Path |
|-------|-------------|------|
| biosteam-api-lookup | Look up BioSTEAM and thermosteam APIs — classes, methods, parameters, and usage patterns. Use this skill when the user asks about BioSTEAM classes (Stream, Chemical, Distillation, Flash, Mixer, Pump, System, TEA), thermosteam settings, or how to use any BioSTEAM API. Triggers: "how do I", "what is", "BioSTEAM API", "distillation column", "flash unit", "stream properties", "thermosteam", "unit operation", "TEA", "System". | `.agents/skills/biosteam-api-lookup/SKILL.md` |
| biosteam-flow-construct | Generate runnable BioSTEAM process simulation code from a natural language description. Use this skill when the user describes a chemical process, biorefinery flowsheet, or asks to "build a simulation", "create a flowsheet", "model a process", or describes unit operations they want connected. Triggers: "fermentation", "distillation", "pretreatment", "biodiesel", "mix and flash", "process simulation", "flowsheet", "biorefinery", "separation train", "heat exchanger". | `.agents/skills/biosteam-flow-construct/SKILL.md` |
| thermo-failure-diagnosis | Diagnose thermodynamic calculation failures and suggest actionable fixes. Use this skill when a calculation fails (bubble point, dew point, flash, VLE), an error from Clapeyron.jl appears, or numerical instability occurs. Triggers: "convergence", "failed to converge", "bubble point", "flash failed", "Clapeyron", "numerical error", "NaN", "model error", "Julia not available". | `.agents/skills/thermo-failure-diagnosis/SKILL.md` |
| thermo-model-recommend | Recommend thermodynamic models (EOS and activity coefficient) for a given chemical system. Use this skill when the user asks "what model should I use?", "which EOS is best for...", or describes their system and wants guidance. Triggers: "thermodynamic model", "EOS", "activity coefficient", "model selection", "recommend model", "best model for". | `.agents/skills/thermo-model-recommend/SKILL.md` |
| mcp2cli | Turn any MCP server, OpenAPI spec, or GraphQL endpoint into a CLI. Use this skill when the user wants to interact with an MCP server, OpenAPI/REST API, or GraphQL API via command line, discover available tools/endpoints, call API operations, or generate a new skill from an API. Triggers include"mcp2cli", "call this MCP server", "use this API", "list tools from", "create a skill for this API", "graphql", or any task involving MCP tool invocation, OpenAPI endpoint calls, or GraphQL queries without writing code. | `.agents/skills/mcp2cli/SKILL.md` |
| xlsx | "Use this skill any time a spreadsheet file is the primary input or output. This means any task where the user wants to: open, read, edit, or fix an existing .xlsx, .xlsm, .csv, or .tsv file (e.g., adding columns, computing formulas, formatting, charting, cleaning messy data); create a new spreadsheet from scratch or from other data sources; or convert between tabular file formats. Trigger especially when the user references a spreadsheet file by name or path — even casually (like \\"the xlsx in my downloads\\") — and wants something done to it or produced from it. Also trigger for cleaning or restructuring messy tabular data files (malformed rows, misplaced headers, junk data) into proper spreadsheets. The deliverable must be a spreadsheet file. Do NOT trigger when the primary deliverable is a Word document, HTML report, standalone Python script, database pipeline, or Google Sheets API integration, even if tabular data is involved." | `.agents/skills/xlsx/SKILL.md` |
<!-- GSD:skills-end -->

<!-- GSD:workflow-start source:GSD defaults -->

## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:

- `/gsd-quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd-debug` for investigation and bug fixing
- `/gsd-execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->

<!-- GSD:profile-start -->

## Developer Profile

> Profile not yet configured. Run `/gsd-profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
