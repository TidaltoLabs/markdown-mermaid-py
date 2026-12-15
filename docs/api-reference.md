# markdown-mermaid-py 完整 API 与安全规则参考

本文档列出 `tidaltolabs-markdown-mermaid==0.1.0` 的全部常量、工具类、清洗函数、Tool Schema 导出与多语言 API。

---

## 1. 常量与支持的图型 (`sanitizer.py`)

| 常量名 | 精确值 | 说明 |
|---|---|---|
| `SUPPORTED_MERMAID_DIAGRAM_TYPES` | `('flowchart', 'mindmap', 'sequenceDiagram', 'stateDiagram-v2', 'erDiagram', 'classDiagram', 'gantt', 'timeline')` | 支持校验的 8 类 Mermaid 图表（`graph` 自动视为 `flowchart`） |
| `ELK_SUPPORTED_DIAGRAM_TYPES` | `frozenset({'flowchart', 'stateDiagram-v2', 'classDiagram'})` | 自动推荐 `'elk'` 正交分层布局的图型集合 |
| `MAX_MERMAID_SOURCE_BYTES` | `32 * 1024`（32 KiB） | 单图源码最大 UTF-8 字节限制 |

---

## 2. 核心门面类 `MermaidToolkit` (`toolkit.py`)

`MermaidToolkit(*, locale: str = 'zh', max_source_bytes: int = MAX_MERMAID_SOURCE_BYTES)`

| 方法 / 函数 | 精确签名 | 说明 |
|---|---|---|
| `normalize` | `(raw_code: str, *, diagram_type: str \| None = None) -> tuple[str, str]` | 剥离围栏、安全拦截并幂等自动加引号，返回 `(resolved_diagram_type, clean_code)` |
| `build_diagram` | `(args: Mapping[str, Any]) -> dict[str, Any]` | 解析大模型 Tool 参数并产出标准结构化载荷与布局建议 |
| `get_fix_hint` | `(diagram_type: str \| None = None) -> str` | 获取按图型特化的语法修复示例提示 |
| `get_parameters_schema` | `(*, description_overrides: Mapping[str, str] \| None = None) -> dict[str, Any]` | 获取纯参数 JSON Schema |
| `get_tool_schema` | `(*, format: Literal['json_schema','openai','anthropic','mcp'] = 'json_schema', tool_name: str = 'build_mermaid_diagram', description_overrides=None)` | 一键导出主流平台 Tool Definition |

---

## 3. 独立函数、i18n 与异常 (`sanitizer.py`, `schemas.py`, `i18n.py`, `errors.py`)

- **清洗与构建**：`normalize_mermaid_code(raw_code, diagram_type=None, *, max_source_bytes=MAX_MERMAID_SOURCE_BYTES, locale=None) -> tuple[str, str]`、`build_mermaid_diagram_from_tool_args(args, *, max_source_bytes=MAX_MERMAID_SOURCE_BYTES, locale=None) -> dict[str, Any]`、`get_mermaid_fix_hint(diagram_type=None, *, locale=None) -> str`。
- **Schema**：`get_mermaid_diagram_parameters_schema(...)`、`get_mermaid_tool_definition(...)`。
- **i18n**：`normalize_locale`、`set_default_locale`、`get_default_locale`、`get_supported_locales`、`register_locale`、`t`。
- **异常**：`MermaidDiagramError(error_code: str, message: str, *, fix_hint: str | None = None)`（继承自 `ValueError`）。
