# tidaltolabs-markdown-mermaid

[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

[简体中文](README.md) | English

A **zero-runtime-dependency** Mermaid diagram sanitizer, idempotent auto-quoter, and multilingual (`zh` / `en`) AI tool kit for Python and Markdown workflows.

## Key Features

- **Idempotent Auto-Quoting for LLM Outputs**:
  - Strips outer ` ```mermaid ` fences, control characters, and `<br>` tags cleanly;
  - Automatically wraps unquoted labels containing CJK characters, parentheses, colons, slashes, or punctuation across 12 `flowchart` node delimiters, `|edge labels|`, and `subgraph` titles;
  - Validates `mindmap` single-root hierarchy, removes empty `::icon()` lines, and protects labels with parentheses or colons.
- **Security Policy Enforcement**: Blocks `%%{init}%%` directives, `<script>` / `<iframe>` / `on*=`, `javascript:` / `vbscript:` / `data:text/html`, `click` callbacks, and `http(s)://` URLs.
- **8 Diagram Types & Automatic Layout Inference**: Supports `flowchart`, `mindmap`, `sequenceDiagram`, `stateDiagram-v2`, `erDiagram`, `classDiagram`, `gantt`, and `timeline`, recommending `elk` for flowchart/state/class diagrams and `dagre` otherwise.
- **Multilingual AI Tool Schemas**: Built-in `zh` and `en` locales, extensible via `register_locale()`, with `json_schema`, `openai`, `anthropic`, and `mcp` tool schema export.

## Installation

```bash
pip install tidaltolabs-markdown-mermaid
# or with uv
uv add tidaltolabs-markdown-mermaid
```

## Quick Start

```python
from tidaltolabs.markdown_mermaid import MermaidDiagramError, MermaidToolkit

kit = MermaidToolkit(locale="en")

# 1. Export Tool Schema for OpenAI / Anthropic / MCP
tool = kit.get_tool_schema(format="openai")

# 2. Protect unquoted labels & build a validated diagram payload
try:
    spec = kit.build_diagram(
        {
            "diagram_type": "flowchart",
            "title": "Data Pipeline",
            "code": "flowchart LR\n  A[Edge Collector (IoT)] -->|Clean & Route| B(Lakehouse)",
        }
    )
    print(spec["option"]["layout"])  # "elk"
    print(spec["option"]["code"])
except MermaidDiagramError as exc:
    # Feed error_code and fix_hint back to the LLM for self-healing retry
    print(exc.error_code, exc.message, exc.fix_hint)
```

## Local Development

```bash
uv run --extra dev ruff check .
uv run --extra dev mypy src tests
uv run --extra dev pytest --cov=tidaltolabs.markdown_mermaid --cov-report=term-missing --cov-fail-under=85
```

## License

[Apache-2.0](LICENSE)
