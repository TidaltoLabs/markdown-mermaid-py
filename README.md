# tidaltolabs-markdown-mermaid (`markdown-mermaid-py`)

[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

简体中文 | [English](README.en.md)

面向 Python AI Agent 与 Markdown 文档生态的**零第三方运行依赖** Mermaid 结构图安全校验、自动引号保护与多语言（`zh` / `en`）工具包（PEP 420 原生命名空间包 `tidaltolabs.markdown_mermaid`，当前锁步版本 `0.8.1`）。

## 核心能力

- **大模型语法防崩自动引号保护（幂等）**：
  - 自动剥离外层 ` ```mermaid ` 围栏、控制字符与 `<br>` 标签；
  - 自动识别 `flowchart` 节点标签（含 12 种形状定界符）、`|边标签|` 与 `subgraph` 标题中的中文、括号、冒号、斜杠并包裹英文双引号；
  - 自动校验 `mindmap` 单顶层根节点与缩进层级，清理空 `::icon()` 占位行并保护带括号/冒号节点。
- **深度安全策略拦截**：严格拦截 `%%{init}%%` 提权、`<script>` / `<iframe>` / `on*=`、`javascript:` / `vbscript:` / `data:text/html`、`click` 回调与 `http(s)://` 外部链接。
- **8 种主流图型 + 布局自动推断**：支持 `flowchart`、`mindmap`、`sequenceDiagram`、`stateDiagram-v2`、`erDiagram`、`classDiagram`、`gantt`、`timeline`，自动为 `flowchart`/`stateDiagram-v2`/`classDiagram` 推荐 `elk`、其余图型推荐 `dagre`。
- **AI Tool Schema 与多语言 i18n**：内置简体中文（`zh`）与英文（`en`），支持 `json_schema` / `openai` / `anthropic` / `mcp` 工具定义导出及按图型修复提示。

## 安装

```bash
pip install tidaltolabs-markdown-mermaid
# 或使用 uv
uv add tidaltolabs-markdown-mermaid
```

零第三方运行时依赖，要求 Python `>=3.10`。

## 快速上手

```python
from tidaltolabs.markdown_mermaid import MermaidDiagramError, MermaidToolkit

kit = MermaidToolkit(locale="zh")

# 1. 导出给 OpenAI / Anthropic / MCP 使用的 Tool Schema
tool = kit.get_tool_schema(format="openai")

# 2. 自动保护未加引号的中文/括号节点并生成结构化载荷
try:
    spec = kit.build_diagram(
        {
            "diagram_type": "flowchart",
            "title": "数据流转示意",
            "code": "flowchart LR\n  A[端侧采集(IoT)] -->|实时清洗| B(数据湖仓)",
        }
    )
    print(spec["option"]["layout"])  # "elk"
    print(spec["option"]["code"])    # A["端侧采集(IoT)"] -->|"实时清洗"| B("数据湖仓")
except MermaidDiagramError as exc:
    print(exc.error_code, exc.message, exc.fix_hint)
```

## 文档导航

| 文档 | 内容摘要 | 适用读者 |
|---|---|---|
| [完整 API 与安全规则参考](docs/api-reference.md) | `MermaidToolkit`、8 种图型常量、自动引号与安全清洗函数及 i18n API | Agent 工具与排版开发者 |
| [跨仓对接契约](docs/integration.md) | 与前端 `@tidaltolabs/markdown-mermaid` 及 `agent-plugins[report]` 的 ELK/Dagre 对齐说明 | 全栈研发 |
| [发布说明](docs/RELEASE.md) | 发版流程与 PyPI OIDC 规范 | 仓库维护者 |

## 本地开发与校验

```bash
uv run --extra dev ruff check .
uv run --extra dev mypy src tests
uv run --extra dev pytest -q
```

## 开源协议

[Apache-2.0](LICENSE)
