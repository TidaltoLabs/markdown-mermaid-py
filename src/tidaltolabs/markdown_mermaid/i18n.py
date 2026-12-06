"""Mermaid 结构图工具包多语言（i18n）词条与语言注册表。

默认内置简体中文（``zh``）与英文（``en``）两套完整文案，支持初始化指定语言、
全局默认语言切换，以及通过 ``register_locale`` 扩展新语种或覆写词条。
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

_DEFAULT_LOCALE = "zh"
_FALLBACK_LOCALE = "en"

_ZH_MESSAGES: dict[str, str] = {
    # 校验与安全拦截错误
    "err.code_empty": "Mermaid 源码 `code` 不能为空",
    "err.source_too_large": "Mermaid 源码大小不能超过 {max_bytes} 字节",
    "err.unsafe_diagram": "Mermaid 源码包含被禁止的脚本、init 指令、点击回调或外部链接",
    "err.missing_header_for_type": "Mermaid 源码首行缺少与 diagram_type={diagram_type} 对应的标准声明头",
    "err.unknown_diagram_header": "无法识别 Mermaid 图表类型，首行须声明为 {types} 之一",
    "err.diagram_type_mismatch": "传入的 diagram_type={diagram_type} 与源码声明图型 {detected} 不一致",
    "err.too_few_lines": "Mermaid 结构图内容过少，至少需要包含声明行和有效节点",
    "err.unpaired_subgraph": "flowchart 中 subgraph（{sg_open} 个）与 end（{sg_close} 个）数量必须成对匹配",
    "err.mindmap_multiple_roots": "mindmap 思维导图只能包含 1 个顶层根节点，请将分支缩进到根节点之下",
    "err.mindmap_missing_root": "mindmap 缺少顶层根节点",
    "err.diagram_type_unsupported": "diagram_type 仅支持 {types}",
    "err.title_required": "title 必填且长度不能超过 200 字符",
    "err.title_unsafe": "结构图标题包含被禁止的危险脚本或外部链接",
    # 自愈 fix_hint 文案
    "hint.flowchart": (
        'flowchart 首行须声明方向（如 "flowchart LR" 或 "flowchart TD"），'
        '含中文、括号或符号的节点文本建议写为 A["节点文本(含说明)"]；subgraph 须有对应的 end 闭合'
    ),
    "hint.mindmap": (
        "mindmap 首行须为 mindmap，下一行使用单一根节点（如 root((核心主题))），"
        "各级子节点通过 2 空格或 4 空格严格逐级缩进"
    ),
    "hint.sequenceDiagram": "sequenceDiagram 首行须为 sequenceDiagram，使用 A->>B: 消息 描述调用时序",
    "hint.stateDiagram-v2": "stateDiagram-v2 首行须为 stateDiagram-v2，使用 [*] --> 状态 转换",
    "hint.erDiagram": "erDiagram 首行须为 erDiagram，使用 ENT1 ||--o{ ENT2 : 关系 描述实体关系",
    "hint.classDiagram": "classDiagram 首行须为 classDiagram",
    "hint.gantt": "gantt 首行须为 gantt，并包含 title 与 dateFormat 声明",
    "hint.timeline": "timeline 首行须为 timeline，包含按缩进排列的时间节点",
    "hint.default": (
        "请传入合法 diagram_type、简短标题 `title` 与带标准声明头的纯文本 Mermaid `code`"
        "（含中文与括号的节点请用英文双引号包裹）"
    ),
    # AI Tool Schema 描述文案
    "schema.tool_desc": (
        "绘制流程图、思维导图（脑图）、时序图、状态机、ER 实体关系图、类图、甘特图或时间线，"
        "由服务端自动完成安全策略拦截与中文/特殊符号引号保护，输出规范化 Mermaid 结构图载荷。"
    ),
    "schema.diagram_type": (
        "结构图类型：flowchart(流程图/架构图)、mindmap(思维导图)、sequenceDiagram(时序图)、"
        "stateDiagram-v2(状态机)、erDiagram(实体关系图)、classDiagram(类图)、gantt(甘特图)、timeline(时间线)"
    ),
    "schema.title": "简短清晰的结构图标题（严禁含危险脚本或外部链接）",
    "schema.code": (
        "纯文本 Mermaid 结构图源码（须含首行类型声明如 `flowchart LR` 或 `mindmap`；"
        '含中文、括号或符号的节点文字建议用英文双引号包裹如 `A["节点文本(说明)"]`；'
        "禁止 %%{init}%%、click 脚本及外链）"
    ),
    "schema.layout": "可选：布局引擎（flowchart/stateDiagram-v2/classDiagram 默认自动使用 elk，其余自动使用 dagre）",
}

_EN_MESSAGES: dict[str, str] = {
    # 校验与安全拦截错误
    "err.code_empty": "Mermaid source `code` cannot be empty",
    "err.source_too_large": "Mermaid source exceeds maximum size of {max_bytes} bytes",
    "err.unsafe_diagram": "Mermaid source contains forbidden scripts, init directives, click callbacks, or URLs",
    "err.missing_header_for_type": "Mermaid source is missing the standard header for diagram_type={diagram_type}",
    "err.unknown_diagram_header": "Unrecognized Mermaid diagram type; first line must declare one of: {types}",
    "err.diagram_type_mismatch": "Declared diagram_type={diagram_type} does not match header diagram type {detected}",
    "err.too_few_lines": "Mermaid diagram has too few lines; at least a header and valid nodes are required",
    "err.unpaired_subgraph": "Unpaired flowchart subgraph ({sg_open}) and end ({sg_close}) directives",
    "err.mindmap_multiple_roots": "mindmap can only have 1 top-level root node; indent branches under the root",
    "err.mindmap_missing_root": "mindmap is missing a top-level root node",
    "err.diagram_type_unsupported": "diagram_type must be one of: {types}",
    "err.title_required": "title is required and must be at most 200 characters",
    "err.title_unsafe": "Diagram title contains forbidden script or external URL",
    # 自愈 fix_hint 文案
    "hint.flowchart": (
        'flowchart must start with a direction header (e.g. "flowchart LR" or "flowchart TD"); '
        'quote labels containing CJK characters, parentheses, or punctuation like A["Label (Note)"]; '
        "every subgraph must be closed by an end."
    ),
    "hint.mindmap": (
        "mindmap must start with `mindmap`, followed by a single root node (e.g. root((Core Topic))), "
        "with child levels indented consistently using 2 or 4 spaces."
    ),
    "hint.sequenceDiagram": "sequenceDiagram must start with `sequenceDiagram` and use `A->>B: Message` syntax.",
    "hint.stateDiagram-v2": "stateDiagram-v2 must start with `stateDiagram-v2` and use `[*] --> State` transitions.",
    "hint.erDiagram": "erDiagram must start with `erDiagram` and use `ENT1 ||--o{ ENT2 : relation` syntax.",
    "hint.classDiagram": "classDiagram must start with `classDiagram`.",
    "hint.gantt": "gantt must start with `gantt` and include `title` and `dateFormat` declarations.",
    "hint.timeline": "timeline must start with `timeline` with indented chronological entries.",
    "hint.default": (
        "Provide a valid diagram_type, concise title, and plain Mermaid `code` starting with a standard header "
        "(quote labels containing parentheses or special punctuation with double quotes)."
    ),
    # AI Tool Schema 描述文案
    "schema.tool_desc": (
        "Build a security-validated Mermaid diagram (flowchart, mindmap, sequenceDiagram, stateDiagram-v2, "
        "erDiagram, classDiagram, gantt, or timeline) with automatic label quoting and syntax protection."
    ),
    "schema.diagram_type": (
        "Mermaid diagram type: flowchart, mindmap, sequenceDiagram, stateDiagram-v2, "
        "erDiagram, classDiagram, gantt, or timeline"
    ),
    "schema.title": "Concise diagram title (must not contain dangerous scripts or external URLs)",
    "schema.code": (
        "Plain Mermaid source code starting with a standard header such as `flowchart LR` or `mindmap`; "
        'wrap labels containing CJK or parentheses in double quotes like `A["Node (Detail)"]`; '
        "%%{init}%%, click callbacks, and external URLs are forbidden."
    ),
    "schema.layout": (
        "Optional layout engine: elk or dagre "
        "(flowchart/stateDiagram-v2/classDiagram default to elk; others automatically use dagre)"
    ),
}

_LOCALE_REGISTRY: dict[str, dict[str, str]] = {
    "zh": dict(_ZH_MESSAGES),
    "en": dict(_EN_MESSAGES),
}


def normalize_locale(locale: str | None) -> str:
    """将输入语言标签归一化为标准短码（如 ``zh-CN`` -> ``zh``，``en-US`` -> ``en``）。"""
    if locale is None:
        return _DEFAULT_LOCALE
    raw = locale.strip().lower().replace("_", "-")
    if not raw:
        return _DEFAULT_LOCALE
    if raw in _LOCALE_REGISTRY:
        return raw
    prefix = raw.split("-", 1)[0]
    if prefix in _LOCALE_REGISTRY:
        return prefix
    return _FALLBACK_LOCALE


def set_default_locale(locale: str) -> str:
    """设置全局默认语言代码并返回归一化后的语言标识。"""
    global _DEFAULT_LOCALE
    normalized = normalize_locale(locale)
    _DEFAULT_LOCALE = normalized
    return normalized


def get_default_locale() -> str:
    """获取当前全局默认语言代码。"""
    return _DEFAULT_LOCALE


def get_supported_locales() -> tuple[str, ...]:
    """返回当前已注册的全部语言代码。"""
    return tuple(_LOCALE_REGISTRY.keys())


def register_locale(locale: str, messages: Mapping[str, str]) -> None:
    """注册新语种或增量覆盖现有语种词条（用于业务定制或扩展更多语言）。"""
    key = locale.strip().lower().replace("_", "-")
    if not key:
        raise ValueError("locale cannot be empty")
    bucket = _LOCALE_REGISTRY.setdefault(key, {})
    for msg_key, template in messages.items():
        bucket[str(msg_key)] = str(template)


def t(msg_key: str, /, *, locale: str | None = None, **kwargs: Any) -> str:
    """按指定语言格式化输出词条；缺失词条自动回退至英文模板。"""
    lang = normalize_locale(locale)
    template = _LOCALE_REGISTRY.get(lang, {}).get(msg_key)
    if template is None:
        template = _LOCALE_REGISTRY[_FALLBACK_LOCALE].get(msg_key, msg_key)
    if not kwargs:
        return template
    try:
        return template.format(**kwargs)
    except (KeyError, IndexError, ValueError):
        return template
