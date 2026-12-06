"""面向对象且支持初始化配置语言与长度限制的 Mermaid 工具套件。"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .i18n import normalize_locale
from .sanitizer import (
    MAX_MERMAID_SOURCE_BYTES,
    build_mermaid_diagram_from_tool_args,
    get_mermaid_fix_hint,
    normalize_mermaid_code,
)
from .schemas import (
    ToolSchemaFormat,
    get_mermaid_diagram_parameters_schema,
    get_mermaid_tool_definition,
)


class MermaidToolkit:
    """面向宿主应用与 AI Agent 的 Mermaid 校验、引号保护与多语言 Tool 套件。

    初始化时可固定 ``locale``（如 ``"zh"`` / ``"en"``）与 ``max_source_bytes``，
    确保多线程或异步多租户场景下语言行为隔离。
    """

    def __init__(
        self,
        *,
        locale: str = "zh",
        max_source_bytes: int = MAX_MERMAID_SOURCE_BYTES,
    ) -> None:
        self.locale = normalize_locale(locale)
        self.max_source_bytes = max_source_bytes

    def normalize(
        self,
        raw_code: str,
        *,
        diagram_type: str | None = None,
    ) -> tuple[str, str]:
        """清洗、安全校验并自动保护 Mermaid 源码，返回 ``(规范图型, 规范化源码)``。"""
        return normalize_mermaid_code(
            raw_code,
            diagram_type=diagram_type,
            max_source_bytes=self.max_source_bytes,
            locale=self.locale,
        )

    def build_diagram(self, args: Mapping[str, Any]) -> dict[str, Any]:
        """根据工具入参校验并构造包含自动布局推断的 Mermaid 结构化载荷。"""
        return build_mermaid_diagram_from_tool_args(
            args,
            max_source_bytes=self.max_source_bytes,
            locale=self.locale,
        )

    def get_fix_hint(self, diagram_type: str | None = None) -> str:
        """按图型获取本地化自愈修复提示。"""
        return get_mermaid_fix_hint(diagram_type, locale=self.locale)

    def get_parameters_schema(
        self,
        *,
        description_overrides: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        """导出 Mermaid 工具参数 JSON Schema。"""
        return get_mermaid_diagram_parameters_schema(
            locale=self.locale,
            description_overrides=description_overrides,
        )

    def get_tool_schema(
        self,
        *,
        format: ToolSchemaFormat = "json_schema",
        tool_name: str = "build_mermaid_diagram",
        description_overrides: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        """导出适配 OpenAI / Anthropic / MCP / 标准 JSON Schema 的工具定义。"""
        return get_mermaid_tool_definition(
            locale=self.locale,
            format=format,
            tool_name=tool_name,
            description_overrides=description_overrides,
        )
