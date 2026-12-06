"""框架无关的 Mermaid AI Tool JSON Schema 与多平台工具定义适配器。"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Literal

from .i18n import t
from .sanitizer import SUPPORTED_MERMAID_DIAGRAM_TYPES

ToolSchemaFormat = Literal["json_schema", "openai", "anthropic", "mcp"]


def _desc(
    key: str,
    override_key: str,
    *,
    locale: str | None,
    overrides: Mapping[str, str] | None,
) -> str:
    if overrides and override_key in overrides:
        return str(overrides[override_key])
    return t(key, locale=locale)


def get_mermaid_diagram_parameters_schema(
    *,
    locale: str | None = None,
    description_overrides: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """生成 Mermaid 结构图工具的参数 JSON Schema（支持多语言与宿主文案覆写）。"""
    return {
        "type": "object",
        "properties": {
            "diagram_type": {
                "type": "string",
                "enum": list(SUPPORTED_MERMAID_DIAGRAM_TYPES),
                "description": _desc(
                    "schema.diagram_type",
                    "diagram_type",
                    locale=locale,
                    overrides=description_overrides,
                ),
            },
            "title": {
                "type": "string",
                "description": _desc(
                    "schema.title",
                    "title",
                    locale=locale,
                    overrides=description_overrides,
                ),
            },
            "code": {
                "type": "string",
                "description": _desc(
                    "schema.code",
                    "code",
                    locale=locale,
                    overrides=description_overrides,
                ),
            },
            "layout": {
                "type": "string",
                "enum": ["elk", "dagre"],
                "description": _desc(
                    "schema.layout",
                    "layout",
                    locale=locale,
                    overrides=description_overrides,
                ),
            },
        },
        "required": ["diagram_type", "title", "code"],
    }


def get_mermaid_tool_definition(
    *,
    locale: str | None = None,
    format: ToolSchemaFormat = "json_schema",
    tool_name: str = "build_mermaid_diagram",
    description_overrides: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """按目标协议格式导出 Mermaid 结构图 AI Tool 定义。"""
    description = _desc(
        "schema.tool_desc",
        "tool_desc",
        locale=locale,
        overrides=description_overrides,
    )
    parameters = get_mermaid_diagram_parameters_schema(
        locale=locale,
        description_overrides=description_overrides,
    )
    if format == "json_schema":
        return {"name": tool_name, "description": description, "parameters": parameters}
    if format == "openai":
        return {
            "type": "function",
            "function": {
                "name": tool_name,
                "description": description,
                "parameters": parameters,
            },
        }
    if format == "anthropic":
        return {"name": tool_name, "description": description, "input_schema": parameters}
    if format == "mcp":
        return {"name": tool_name, "description": description, "inputSchema": parameters}
    raise ValueError(f"Unsupported tool schema format: {format}")
