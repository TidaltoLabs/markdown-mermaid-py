"""Mermaid 语法清洗、中文节点自动加引号、安全拦截与布局推断单元测试。"""

from __future__ import annotations

import pytest

from tidaltolabs.markdown_mermaid import (
    ELK_SUPPORTED_DIAGRAM_TYPES,
    SUPPORTED_MERMAID_DIAGRAM_TYPES,
    MermaidDiagramError,
    build_mermaid_diagram_from_tool_args,
    get_mermaid_fix_hint,
    normalize_mermaid_code,
)


def test_auto_quotes_unquoted_chinese_and_special_flowchart_labels() -> None:
    raw = """```mermaid
flowchart LR
    subgraph 端侧与消息采集
        A[IoT 穿戴设备/体检终端] -->|Kafka 主题(ods_dh)| B(Flink CDC 清洗: 实时入湖)
        B --> C{是否异常(心率>120)?}
    end
```"""
    diagram_type, normalized = normalize_mermaid_code(raw)
    assert diagram_type == "flowchart"
    assert "```" not in normalized
    assert 'subgraph sg_1["端侧与消息采集"]' in normalized
    assert 'A["IoT 穿戴设备/体检终端"]' in normalized
    assert '|"Kafka 主题(ods_dh)"|' in normalized
    assert 'B("Flink CDC 清洗: 实时入湖")' in normalized
    assert 'C{"是否异常(心率>120)?"}' in normalized

    # 幂等保护
    _, normalized_again = normalize_mermaid_code(normalized)
    assert normalized_again == normalized


def test_already_quoted_labels_and_nested_parens_stay_clean() -> None:
    raw = """flowchart TD
    S(["开始接入<br>第一步"]) --> P[["核心处理(阶段 A/B)"]]
    P --> D[("Lakehouse 湖仓<br/>Iceberg 表")]
    P --> Q["已经加引号的节点(保留)"]
"""
    diagram_type, normalized = normalize_mermaid_code(raw)
    assert diagram_type == "flowchart"
    assert r'S(["开始接入\n第一步"])' in normalized
    assert 'P[["核心处理(阶段 A/B)"]]' in normalized
    assert r'D[("Lakehouse 湖仓\nIceberg 表")]' in normalized
    assert 'Q["已经加引号的节点(保留)"]' in normalized


def test_mindmap_hierarchy_and_punctuation_protection() -> None:
    raw = """mindmap
  root((数据中台指标体系(2026)))
    ::icon()
    指标监测(重点关注)
      核心指标: 达标率>=95%
      基础指标
"""
    diagram_type, normalized = normalize_mermaid_code(raw)
    assert diagram_type == "mindmap"
    assert 'root(("数据中台指标体系(2026)"))' in normalized
    assert "::icon()" not in normalized
    assert '    "指标监测(重点关注)"' in normalized
    assert '      "核心指标: 达标率>=95%"' in normalized
    assert "      基础指标" in normalized

    # 多根节点应拒绝
    with pytest.raises(MermaidDiagramError) as multi_root:
        normalize_mermaid_code("mindmap\n  root((A))\n  root2((B))")
    assert multi_root.value.error_code == "DIAGRAM_SYNTAX_INVALID"


def test_rejects_unpaired_subgraph_unsafe_directives_and_size_limit() -> None:
    with pytest.raises(MermaidDiagramError) as ctx_unpaired:
        normalize_mermaid_code("flowchart LR\n  subgraph 数据层\n    A[ODS] --> B[DWD]\n")
    assert "subgraph" in str(ctx_unpaired.value)
    assert ctx_unpaired.value.fix_hint == get_mermaid_fix_hint("flowchart")

    for dangerous in (
        '%%{init: {"theme": "dark"}}%%\nflowchart LR\n  A --> B',
        'flowchart LR\n  A --> B\n  click A "javascript:alert(1)"',
        "flowchart LR\n  A[<script>alert(1)</script>] --> B",
        "flowchart LR\n  A[<   script>alert(1)</script>] --> B",
        "flowchart LR\n  A[https://evil.example.com] --> B",
    ):
        with pytest.raises(MermaidDiagramError) as err:
            normalize_mermaid_code(dangerous)
        assert err.value.error_code == "UNSAFE_DIAGRAM"

    with pytest.raises(MermaidDiagramError) as too_large:
        normalize_mermaid_code("flowchart LR\n  A --> B", max_source_bytes=8)
    assert too_large.value.error_code == "LIMIT_EXCEEDED"


def test_build_mermaid_diagram_selects_layout_engine() -> None:
    assert "flowchart" in ELK_SUPPORTED_DIAGRAM_TYPES
    assert "mindmap" in SUPPORTED_MERMAID_DIAGRAM_TYPES

    flow_spec = build_mermaid_diagram_from_tool_args(
        {
            "diagram_type": "flowchart",
            "title": "端到端数据流向",
            "code": "flowchart LR\n  A[采集端] --> B[数据湖仓]",
        }
    )
    assert flow_spec["chart_type"] == "mermaid"
    assert flow_spec["option"]["diagramType"] == "flowchart"
    assert flow_spec["option"]["layout"] == "elk"
    assert 'A["采集端"]' in flow_spec["option"]["code"]

    mindmap_spec = build_mermaid_diagram_from_tool_args(
        {
            "diagram_type": "mindmap",
            "title": "主题脑图",
            "code": "mindmap\n  root((主题))\n    指标\n    模型",
            "layout": "elk",
        }
    )
    assert mindmap_spec["option"]["diagramType"] == "mindmap"
    assert mindmap_spec["option"]["layout"] == "dagre"


def test_supports_all_remaining_diagram_types_and_schema_rejections() -> None:
    samples = [
        ("sequenceDiagram", "sequenceDiagram\n  A->>B: 请求"),
        ("stateDiagram-v2", "stateDiagram-v2\n  [*] --> Running"),
        ("erDiagram", "erDiagram\n  USER ||--o{ ORDER : places"),
        ("classDiagram", "classDiagram\n  class Animal"),
        ("gantt", "gantt\n  title 计划\n  dateFormat YYYY-MM-DD\n  任务 :a1, 2026-01-01, 5d"),
        ("timeline", "timeline\n  title 演进\n  2026 : 上线"),
    ]
    for expected_type, code in samples:
        dtype, _ = normalize_mermaid_code(code, diagram_type=expected_type)
        assert dtype == expected_type

    with pytest.raises(MermaidDiagramError) as mismatch:
        normalize_mermaid_code("sequenceDiagram\n  A->>B: hi", diagram_type="flowchart")
    assert mismatch.value.error_code == "DIAGRAM_SCHEMA_INVALID"

    with pytest.raises(MermaidDiagramError):
        normalize_mermaid_code("flowchart LR")

    for bad_args in (
        {"diagram_type": "unknown", "title": "t", "code": "flowchart LR\n  A --> B"},
        {"diagram_type": "flowchart", "title": "", "code": "flowchart LR\n  A --> B"},
        {"diagram_type": "flowchart", "title": "<script>x</script>", "code": "flowchart LR\n  A --> B"},
    ):
        with pytest.raises(MermaidDiagramError):
            build_mermaid_diagram_from_tool_args(bad_args)


def test_preserves_valid_yaml_frontmatter_and_rejects_unclosed_or_unsafe() -> None:
    elk_flow = "---\nconfig:\n  layout: elk\n---\nflowchart LR\n  A[输入] --> B[输出]"
    dtype, normalized = normalize_mermaid_code(elk_flow)
    assert dtype == "flowchart"
    assert "---\nconfig:\n  layout: elk\n---\nflowchart LR" in normalized
    assert 'A["输入"] --> B["输出"]' in normalized

    seq_neutral = "---\nconfig:\n  theme: neutral\n---\nsequenceDiagram\n  U->>S: 请求\n  S-->>U: 返回"
    dtype_seq, normalized_seq = normalize_mermaid_code(seq_neutral)
    assert dtype_seq == "sequenceDiagram"
    assert "theme: neutral" in normalized_seq

    with pytest.raises(MermaidDiagramError) as unclosed:
        normalize_mermaid_code("---\nconfig:\n  layout: elk\nflowchart LR\n  A --> B")
    assert unclosed.value.error_code == "DIAGRAM_SYNTAX_INVALID"

    with pytest.raises(MermaidDiagramError) as fm_only:
        normalize_mermaid_code("---\nconfig:\n  theme: neutral\n---")
    assert fm_only.value.error_code == "DIAGRAM_SYNTAX_INVALID"

    with pytest.raises(MermaidDiagramError) as double_fm:
        normalize_mermaid_code(
            "---\nconfig:\n  theme: neutral\n---\n---\nconfig:\n  securityLevel: loose\n---\nflowchart LR\n  A --> B"
        )
    assert double_fm.value.error_code == "DIAGRAM_SYNTAX_INVALID"

    for unsafe_fm in (
        "---\nconfig:\n  securityLevel: loose\n---\nflowchart LR\n  A --> B",
        '---\nconfig: { "SECURITYLEVEL": "loose" }\n---\nflowchart LR\n  A --> B',
        "---\nconfig: { theme: neutral, 'securityLevel' : loose }\n---\nflowchart LR\n  A --> B",
        "---\ntitle: <script>alert(1)</script>\n---\nflowchart LR\n  A --> B",
    ):
        with pytest.raises(MermaidDiagramError) as bad_sec:
            normalize_mermaid_code(unsafe_fm)
        assert bad_sec.value.error_code == "UNSAFE_DIAGRAM"

    dtype_mm, norm_mm = normalize_mermaid_code(
        "%% 导图说明\n---\nconfig:\n  theme: base\n---\nmindmap\n  root((总览))\n    子节点: A/B"
    )
    assert dtype_mm == "mindmap"
    assert "%% 导图说明\n---\nconfig:" in norm_mm
    assert '"子节点: A/B"' in norm_mm
