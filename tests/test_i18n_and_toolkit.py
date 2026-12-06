"""MermaidToolkit 初始化、多语言 i18n 与 AI Tool Schema 适配单元测试。"""

from __future__ import annotations

import pytest

from tidaltolabs.markdown_mermaid import (
    MermaidDiagramError,
    MermaidToolkit,
    get_supported_locales,
    normalize_locale,
    register_locale,
)


def test_toolkit_supports_zh_and_en_errors_and_fix_hints() -> None:
    zh_kit = MermaidToolkit(locale="zh-CN")
    en_kit = MermaidToolkit(locale="en-US")

    assert zh_kit.locale == "zh"
    assert en_kit.locale == "en"

    with pytest.raises(MermaidDiagramError) as zh_err:
        zh_kit.build_diagram({"diagram_type": "flowchart", "title": "演示", "code": "unsupported\n  A --> B"})
    assert "缺少与 diagram_type=flowchart 对应的标准声明头" in str(zh_err.value)
    assert zh_err.value.fix_hint == zh_kit.get_fix_hint("flowchart")

    with pytest.raises(MermaidDiagramError) as en_err:
        en_kit.build_diagram({"diagram_type": "flowchart", "title": "Demo", "code": "unsupported\n  A --> B"})
    assert "missing the standard header for diagram_type=flowchart" in str(en_err.value)
    assert en_err.value.fix_hint == en_kit.get_fix_hint("flowchart")


def test_tool_schema_supports_multiple_formats_and_overrides() -> None:
    en_kit = MermaidToolkit(locale="en")

    openai_tool = en_kit.get_tool_schema(format="openai")
    assert openai_tool["type"] == "function"
    assert openai_tool["function"]["name"] == "build_mermaid_diagram"
    assert "Mermaid diagram" in openai_tool["function"]["description"]

    anthropic_tool = en_kit.get_tool_schema(format="anthropic")
    assert "input_schema" in anthropic_tool
    assert anthropic_tool["input_schema"]["required"] == ["diagram_type", "title", "code"]

    mcp_tool = en_kit.get_tool_schema(
        format="mcp",
        tool_name="custom_mermaid_tool",
        description_overrides={"title": "Custom business diagram title"},
    )
    assert mcp_tool["name"] == "custom_mermaid_tool"
    assert mcp_tool["inputSchema"]["properties"]["title"]["description"] == "Custom business diagram title"


def test_custom_locale_registration_and_fallback() -> None:
    register_locale("ja", {"err.code_empty": "Mermaid ソースコードは空にできません"})
    assert "ja" in get_supported_locales()
    assert normalize_locale("ja-JP") == "ja"

    ja_kit = MermaidToolkit(locale="ja-JP")
    with pytest.raises(MermaidDiagramError) as ja_err:
        ja_kit.normalize("")
    assert "Mermaid ソースコード" in str(ja_err.value)

    # 未翻译的词条自动回退至英文
    assert "flowchart must start with" in ja_kit.get_fix_hint("flowchart")
    assert ja_kit.get_parameters_schema()["required"] == ["diagram_type", "title", "code"]
    assert ja_kit.get_tool_schema()["name"] == "build_mermaid_diagram"
