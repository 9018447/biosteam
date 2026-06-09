# Phase 1: Bridge Interface & Error Handling - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in 01-CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-06-10
**Phase:** 1-Bridge Interface & Error Handling
**Areas discussed:** Bridge API Unification, Error Message Design, Automatic Fallback Strategy, Configuration Control Interface

---

## Bridge API Unification

| Option | Description | Selected |
|--------|-------------|----------|
| 工厂函数模式 | 每个模块提供 `create_xxx(chemicals, backend='auto')` 工厂函数 | |
| 全局设置模式 | `tmo.settings.thermo_backend = 'clapeyron'` 控制所有模块 | ✓ |
| 注册表/插件模式 | 可扩展的后端注册表，支持未来添加新后端 | |

**User's choice:** 全局设置模式
**Notes:** 与 BioSTEAM 现有 `tmo.settings` 体系一致。现有代码无需修改即可切换后端。

| Option | Description | Selected |
|--------|-------------|----------|
| 全部统一 | 一个 `thermo_backend` 设置控制所有 9 个模块 | ✓ |
| 按类别分组 | 按模块类别分组控制（vle、eos、activity 等） | |
| 全部统一 + 实例覆盖 | 全局默认值 + 每个实例可单独覆盖 | |

**User's choice:** 全部统一
**Notes:** 一个设置控制所有模块，保持简单。

| Option | Description | Selected |
|--------|-------------|----------|
| 'auto' | 自动检测 Julia 可用性 | |
| 'thermosteam' | 保守默认，纯 Python 安全 | |
| 'clapeyron' | 积极默认，优先增强后端 | ✓ |

**User's choice:** 'clapeyron'
**Notes:** 与项目决策 "Clapeyron.jl 为主后端" 一致。

| Option | Description | Selected |
|--------|-------------|----------|
| 保留显式类名 | 全局设置只影响自动创建路径 | ✓ |
| 弃用显式类名 | 标记为 deprecated，统一导向工厂函数 | |
| 让显式类名遵循全局设置 | 重命名为通用名，工厂模式成为唯一入口 | |

**User's choice:** 保留显式类名
**Notes:** 向后兼容，两套 API 并存。

---

## Error Message Design

| Option | Description | Selected |
|--------|-------------|----------|
| 轻量级包装 | try/except + 简单错误分类 | |
| 自定义异常层次 | `ClapeyronError` 基类 + 子类，统一并入异常体系 | ✓ |
| 混合分层 | 简短消息 + 详细调试信息属性 | |

**User's choice:** 自定义异常层次
**Notes:** 最结构化，统一并入 thermosteam 异常体系。

| Option | Description | Selected |
|--------|-------------|----------|
| 通用建议 | 预定义模板，如 "Try a different EOS" | ✓ |
| 条件化建议 | 根据失败类型 + 系统特征给出建议 | |
| 模型推荐 | 直接推荐具体的替代模型 | |

**User's choice:** 通用建议
**Notes:** 预定义模板，维护成本低。

| Option | Description | Selected |
|--------|-------------|----------|
| 完全隐藏 | 只显示清理后的错误消息 | |
| 通过属性访问 | `error.original_traceback` 包含原始信息 | |
| 通过日志输出 | 原始 traceback 写入 logging.debug() | |
| 环境变量控制 | `BIOSTEAM_VERBOSE_ERRORS=1` 显示完整 traceback | ✓ |

**User's choice:** 环境变量控制
**Notes:** 默认干净，需要时开启详细输出。

| Option | Description | Selected |
|--------|-------------|----------|
| 最小集合 | 3-4 个最常见的子类 | |
| 完整覆盖 | 所有已知失败模式 | |
| 最小 + 动态 | 核心子类 + `UnknownClapeyronError` 兜底 | ✓ |

**User's choice:** 最小 + 动态
**Notes:** 核心子类覆盖常见场景，动态属性处理边缘情况。

---

## Automatic Fallback Strategy

| Option | Description | Selected |
|--------|-------------|----------|
| 静默 fallback | 自动切换，不通知用户 | |
| 警告 fallback | 切换 + RuntimeWarning | |
| 显式失败 | 抛出错误并给出安装指引 | ✓ |

**User's choice:** 显式失败
**Notes:** 与 'clapeyron' 积极默认值一致 — 用户明确选择了增强后端，不可用就明确告知。

| Option | Description | Selected |
|--------|-------------|----------|
| 导入时检测 | 模块导入时检查 | ✓ |
| 首次计算时检测 | 惰性检测，第一次调用时才检查 | |
| 两者结合 | 导入时轻量检测 + 计算时验证 | |

**User's choice:** 导入时检测
**Notes:** 尽早暴露问题，简单直接。

| Option | Description | Selected |
|--------|-------------|----------|
| 简单引用 | 提示 pip install pyclapeyron | ✓ |
| 分步指南 | 完整步骤：Julia → PythonCall.jl → pyclapeyron | |
| 简单引用 + 文档链接 | 简短提示 + 详细文档 URL | |

**User's choice:** 简单引用
**Notes:** 简洁提示，指向基本安装命令。

| Option | Description | Selected |
|--------|-------------|----------|
| 显式失败 | auto 等同于 clapeyron，同样失败 | ✓ |
| 自动回退 | auto 优先 Clapeyron，不可用时回退 thermosteam | |
| auto 回退 + 警告 | auto 回退并发警告，显式 clapeyron 则失败 | |

**User's choice:** 显式失败
**Notes:** 一致行为，auto 就是 clapeyron。

---

## Configuration Control Interface

| Option | Description | Selected |
|--------|-------------|----------|
| 仅代码设置 | `tmo.settings.thermo_backend = '...'` | ✓ |
| 代码 + 环境变量 | 加 `BIOSTEAM_THERMO_BACKEND` | |
| 代码 + 环境变量 + 配置文件 | 加 pyproject.toml / ~/.biosteam/config | |

**User's choice:** 仅代码设置
**Notes:** 简单，与现有 BioSTEAM 设置模式一致。

| Option | Description | Selected |
|--------|-------------|----------|
| 静默回退 | 无效值时回退到默认值 | ✓ |
| 警告 + 回退 | 发 ValueWarning 然后回退 | |
| 显式错误 | 抛出 ValueError | |

**User's choice:** 静默回退
**Notes:** 不中断执行。

| Option | Description | Selected |
|--------|-------------|----------|
| 即时全局 | 影响所有现有和未来对象 | ✓ |
| 仅新建 | 只影响后续新创建的对象 | |
| 即时 + 可选刷新 | 即时影响 + 已有对象可 refresh | |

**User's choice:** 即时全局
**Notes:** 简单直接，设置立即生效。

| Option | Description | Selected |
|--------|-------------|----------|
| 'clapeyron', 'thermosteam' | 两个明确值 | ✓ |
| 加 'auto' | 三个值，auto 作为显式选项 | |
| 加 'auto', 'legacy' | 四个值 | |

**User's choice:** 'clapeyron', 'thermosteam'
**Notes:** 两个明确值，简洁清晰。

---

## Claude's Discretion

- Exception subclass naming and exact hierarchy depth (within "minimal + dynamic" constraint)
- Exact wording of generic suggestion templates
- Where to inject `thermo_backend` check in existing `tmo.settings` property chain

## Deferred Ideas

None — discussion stayed within phase scope.
