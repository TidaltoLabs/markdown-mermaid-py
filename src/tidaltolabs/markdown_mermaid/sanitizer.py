"""Mermaid 结构图语法清洗、自动引号保护与安全策略校验核心模块。

核心职责：
- 清洗外层 Markdown 围栏、控制字符与 ``<br>`` 换行标签；
- 自动为大模型生成的中文/括号/冒号/斜杠裸文本节点补全英文双引号，避免渲染器崩溃；
- 严格拦截 ``%%{init}%%`` 提权、``<script>``、``javascript:``、``click`` 回调与外链 URI；
- 支持 8 种主流 Mermaid 图型，并自动为支持图型推断 ELK 或 Dagre 布局引擎。
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from .errors import MermaidDiagramError
from .i18n import t

SUPPORTED_MERMAID_DIAGRAM_TYPES: tuple[str, ...] = (
    "flowchart",
    "mindmap",
    "sequenceDiagram",
    "stateDiagram-v2",
    "erDiagram",
    "classDiagram",
    "gantt",
    "timeline",
)
_SUPPORTED_DIAGRAM_SET = frozenset(SUPPORTED_MERMAID_DIAGRAM_TYPES)

ELK_SUPPORTED_DIAGRAM_TYPES = frozenset({"flowchart", "stateDiagram-v2", "classDiagram"})

MAX_MERMAID_SOURCE_BYTES = 32 * 1024

_DANGEROUS_MERMAID_RE = re.compile(
    r"(?is)(?:%%\{\s*init\b|<\s*(?:script|iframe|object|embed)\b|\bon[a-z]+\s*=|"
    r"(?<![a-z0-9_-])(?:javascript|vbscript|blob|file):|"
    r"(?<![a-z0-9_-])data:(?:text/html|image/svg\+xml)|https?://)"
)
_UNSAFE_CLICK_RE = re.compile(r"(?im)^\s*click\s+\S+\s+(?:call|javascript:|https?:|href\b)")
_FRONTMATTER_UNSAFE_SECURITY_RE = re.compile(r"(?im)(?:^|[{,\s])[\"']?securityLevel[\"']?\s*:")
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_BR_TAG_RE = re.compile(r"<br\s*/?>", re.IGNORECASE)
_FENCE_WRAPPER_RE = re.compile(r"^\s*`{3,}(?:mermaid)?\s*\n(.*?)\n`{3,}\s*$", re.DOTALL | re.IGNORECASE)

# 需要用英文双引号保护节点文本的特征（非 ASCII 中文、括号、斜杠、冒号、分号、空白、特殊标点）
_NEEDS_QUOTES_RE = re.compile(r"[^\x00-\x7f]|[\s()（）\[\]{}:;/\\,?!@#%^&*+=<>|~`]")
_NODE_ID_START_RE = re.compile(r"[A-Za-z0-9_.-]")
_DIRECTIVE_LINE_RE = re.compile(
    r"^\s*(?:%%|style\b|classDef\b|class\b|linkStyle\b|click\b|direction\b|end\s*$)",
    re.IGNORECASE,
)
_SUBGRAPH_RE = re.compile(r"^(\s*subgraph\s+)(.+?)\s*$", re.IGNORECASE)

# 成对形状定界符（按开闭长度倒序匹配）
_SHAPE_DELIMS: tuple[tuple[str, str], ...] = (
    ("([", "])"),
    ("[(", ")]"),
    ("[[", "]]"),
    ("((", "))"),
    ("{{", "}}"),
    ("[/", "/]"),
    ("[\\", "\\]"),
    ("[/", "\\]"),
    ("[\\", "/]"),
    ("[", "]"),
    ("(", ")"),
    ("{", "}"),
)


def get_mermaid_fix_hint(diagram_type: str | None = None, *, locale: str | None = None) -> str:
    """按图型返回简洁精准的多语言自愈修复提示。"""
    key = str(diagram_type or "").strip()
    if key in _SUPPORTED_DIAGRAM_SET:
        return t(f"hint.{key}", locale=locale)
    return t("hint.default", locale=locale)


def _strip_outer_fence(raw_code: str) -> str:
    text = (raw_code or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    m = _FENCE_WRAPPER_RE.match(text)
    if m:
        text = m.group(1).strip()
    return text


def _split_mermaid_frontmatter(lines: list[str]) -> tuple[list[str], list[str], bool]:
    """拆分闭合 YAML frontmatter 区块与正文行；孤立未闭合 ``---`` 不跳过。"""
    open_idx = -1
    for i, line in enumerate(lines):
        trimmed = line.strip()
        if not trimmed or trimmed.startswith("%%"):
            continue
        if trimmed == "---":
            open_idx = i
        break
    if open_idx == -1:
        return [], list(lines), False
    close_idx = -1
    for j in range(open_idx + 1, len(lines)):
        if lines[j].strip() == "---":
            close_idx = j
            break
    if close_idx == -1:
        return [], list(lines), False
    return lines[: close_idx + 1], lines[close_idx + 1 :], True


def _has_unsafe_frontmatter_config(frontmatter_lines: list[str]) -> bool:
    """检查闭合 YAML frontmatter 是否包含禁止覆写的安全配置项（如 ``securityLevel``）。"""
    return any(_FRONTMATTER_UNSAFE_SECURITY_RE.search(line) for line in frontmatter_lines)


def _detect_header_diagram_type(body_lines: list[str]) -> str | None:
    for line in body_lines:
        trimmed = line.strip()
        if not trimmed or trimmed.startswith("%%"):
            continue
        low = trimmed.lower()
        if low.startswith("flowchart") or re.match(r"^graph(?:\s|$)", low):
            return "flowchart"
        if low == "mindmap" or low.startswith("mindmap "):
            return "mindmap"
        if low == "sequencediagram":
            return "sequenceDiagram"
        if low in ("statediagram", "statediagram-v2"):
            return "stateDiagram-v2"
        if low == "erdiagram":
            return "erDiagram"
        if low == "classdiagram":
            return "classDiagram"
        if low == "gantt":
            return "gantt"
        if low == "timeline":
            return "timeline"
        return None
    return None


def _match_balanced_delimiter(line: str, open_pos: int, open_tok: str, close_tok: str) -> int | None:
    """从 ``open_pos`` 后寻找配对的闭合定界符位置，跳过已加引号片段与嵌套同类括号。"""
    i = open_pos + len(open_tok)
    n = len(line)
    in_quotes = False

    if open_tok in ("(", "[", "{"):
        close_ch = close_tok
        depth = 1
        while i < n:
            ch = line[i]
            if ch == '"':
                in_quotes = not in_quotes
            elif not in_quotes:
                if ch == open_tok:
                    depth += 1
                elif ch == close_ch:
                    depth -= 1
                    if depth == 0:
                        return i
            i += 1
        return None

    while i < n:
        ch = line[i]
        if ch == '"':
            in_quotes = not in_quotes
            i += 1
            continue
        if not in_quotes and line.startswith(close_tok, i):
            return i
        i += 1
    return None


def _quote_label_if_needed(inner: str) -> str:
    """为含中文、括号或特殊符号且尚未加英文双引号的节点文本包裹安全双引号。"""
    stripped = inner.strip()
    if not stripped:
        return inner
    if len(stripped) >= 2 and stripped.startswith('"') and stripped.endswith('"'):
        return stripped
    if _NEEDS_QUOTES_RE.search(stripped):
        safe_inner = stripped.replace('"', "'")
        return f'"{safe_inner}"'
    return stripped


def _protect_flowchart_line(line: str, sg_counter: list[int]) -> str:
    """对单行 flowchart 源码中的 subgraph 标题与节点标签执行自动引号保护。"""
    if _DIRECTIVE_LINE_RE.match(line):
        return line

    sg_match = _SUBGRAPH_RE.match(line)
    if sg_match:
        prefix, rest = sg_match.group(1), sg_match.group(2).strip()
        if "[" in rest and "]" in rest:
            pass
        elif rest.startswith('"') and rest.endswith('"'):
            return line
        else:
            sg_counter[0] += 1
            if _NEEDS_QUOTES_RE.search(rest):
                safe_title = rest.replace('"', "'")
                return f'{prefix}sg_{sg_counter[0]}["{safe_title}"]'
            return line

    out: list[str] = []
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if ch == '"':
            end_q = line.find('"', i + 1)
            if end_q == -1:
                out.append(line[i:])
                break
            out.append(line[i : end_q + 1])
            i = end_q + 1
            continue
        if ch == "|":
            end_p = line.find("|", i + 1)
            if end_p != -1:
                pipe_inner = line[i + 1 : end_p]
                out.append(f"|{_quote_label_if_needed(pipe_inner)}|")
                i = end_p + 1
                continue

        prev_is_id = bool(out) and bool(_NODE_ID_START_RE.match(out[-1][-1:]))
        matched_delim: tuple[str, str] | None = None
        if prev_is_id and ch in ("(", "[", "{"):
            for op, cl in _SHAPE_DELIMS:
                if line.startswith(op, i):
                    matched_delim = (op, cl)
                    break

        if matched_delim is not None:
            op, cl = matched_delim
            close_pos = _match_balanced_delimiter(line, i, op, cl)
            if close_pos is not None:
                inner = line[i + len(op) : close_pos]
                protected = _quote_label_if_needed(inner)
                out.append(f"{op}{protected}{cl}")
                i = close_pos + len(cl)
                continue

        out.append(ch)
        i += 1

    return "".join(out)


def _protect_mindmap_lines(lines: list[str], *, locale: str | None) -> list[str]:
    """校验 mindmap 根节点与缩进层级，并为含特殊符号的节点补全双引号。"""
    protected: list[str] = []
    header_seen = False
    root_count = 0
    root_indent: int | None = None
    hint = get_mermaid_fix_hint("mindmap", locale=locale)

    for line in lines:
        expanded = line.replace("\t", "  ")
        trimmed = expanded.strip()
        if not trimmed or trimmed.startswith("%%"):
            protected.append(expanded)
            continue
        if re.match(r"^::icon\(\s*\)\s*$", trimmed, re.IGNORECASE):
            continue
        if not header_seen and trimmed.lower().startswith("mindmap"):
            header_seen = True
            protected.append("mindmap")
            continue

        indent = len(expanded) - len(expanded.lstrip(" "))
        if root_indent is None:
            root_indent = indent
        if indent <= root_indent:
            root_count += 1
            if root_count > 1:
                raise MermaidDiagramError(
                    "DIAGRAM_SYNTAX_INVALID",
                    t("err.mindmap_multiple_roots", locale=locale),
                    fix_hint=hint,
                )

        m_shape_prefix = re.match(r"^([ \t]*)([A-Za-z0-9_.-]+)", expanded)
        if m_shape_prefix:
            lead, nid = m_shape_prefix.groups()
            rest_pos = m_shape_prefix.end()
            matched_shape = False
            trimmed_end = expanded.rstrip()
            for op, cl in _SHAPE_DELIMS:
                if (
                    trimmed_end.startswith(op, rest_pos)
                    and trimmed_end.endswith(cl)
                    and len(trimmed_end) > rest_pos + len(op) + len(cl)
                ):
                    body = trimmed_end[rest_pos + len(op) : len(trimmed_end) - len(cl)]
                    protected.append(f"{lead}{nid}{op}{_quote_label_if_needed(body)}{cl}")
                    matched_shape = True
                    break
            if matched_shape:
                continue

        if trimmed.startswith("::") or trimmed.startswith("root"):
            protected.append(expanded)
            continue
        if any(trimmed.startswith(k) for k in ("(", "[", "{", '"')):
            protected.append(expanded)
            continue

        if any(sym in trimmed for sym in ("(", ")", "[", "]", "{", "}", ":")):
            safe_txt = trimmed.replace('"', "'")
            protected.append(f'{" " * indent}"{safe_txt}"')
            continue

        protected.append(expanded)

    if root_count == 0:
        raise MermaidDiagramError(
            "DIAGRAM_SYNTAX_INVALID",
            t("err.mindmap_missing_root", locale=locale),
            fix_hint=hint,
        )
    return protected


def normalize_mermaid_code(
    raw_code: str,
    diagram_type: str | None = None,
    *,
    max_source_bytes: int = MAX_MERMAID_SOURCE_BYTES,
    locale: str | None = None,
) -> tuple[str, str]:
    """清洗、安全校验、语法保护 Mermaid 源码并返回 ``(规范图型, 规范化源码)``。"""
    hint = get_mermaid_fix_hint(diagram_type, locale=locale)
    cleaned = _CONTROL_CHARS_RE.sub("", _strip_outer_fence(raw_code))
    cleaned = _BR_TAG_RE.sub(r"\\n", cleaned)
    if not cleaned:
        raise MermaidDiagramError("DIAGRAM_SCHEMA_INVALID", t("err.code_empty", locale=locale), fix_hint=hint)

    if len(cleaned.encode("utf-8")) > max_source_bytes:
        raise MermaidDiagramError(
            "LIMIT_EXCEEDED",
            t("err.source_too_large", locale=locale, max_bytes=max_source_bytes),
            fix_hint=hint,
        )

    if _DANGEROUS_MERMAID_RE.search(cleaned) or _UNSAFE_CLICK_RE.search(cleaned):
        raise MermaidDiagramError("UNSAFE_DIAGRAM", t("err.unsafe_diagram", locale=locale), fix_hint=hint)

    raw_lines = cleaned.split("\n")
    frontmatter_lines, raw_body_lines, has_frontmatter = _split_mermaid_frontmatter(raw_lines)
    if has_frontmatter and _has_unsafe_frontmatter_config(frontmatter_lines):
        raise MermaidDiagramError("UNSAFE_DIAGRAM", t("err.unsafe_diagram", locale=locale), fix_hint=hint)

    body_lines = [ln.replace("\t", "  ") for ln in raw_body_lines]
    detected = _detect_header_diagram_type(body_lines)
    if detected is None:
        if diagram_type in _SUPPORTED_DIAGRAM_SET:
            raise MermaidDiagramError(
                "DIAGRAM_SYNTAX_INVALID",
                t("err.missing_header_for_type", locale=locale, diagram_type=diagram_type),
                fix_hint=hint,
            )
        raise MermaidDiagramError(
            "DIAGRAM_SYNTAX_INVALID",
            t("err.unknown_diagram_header", locale=locale, types=", ".join(SUPPORTED_MERMAID_DIAGRAM_TYPES)),
            fix_hint=hint,
        )

    if diagram_type and diagram_type != detected:
        raise MermaidDiagramError(
            "DIAGRAM_SCHEMA_INVALID",
            t("err.diagram_type_mismatch", locale=locale, diagram_type=diagram_type, detected=detected),
            fix_hint=hint,
        )

    resolved_hint = get_mermaid_fix_hint(detected, locale=locale)
    non_empty_lines = [ln.strip() for ln in body_lines if ln.strip() and not ln.strip().startswith("%%")]
    if len(non_empty_lines) < 2:
        raise MermaidDiagramError(
            "DIAGRAM_SYNTAX_INVALID",
            t("err.too_few_lines", locale=locale),
            fix_hint=resolved_hint,
        )

    if detected == "flowchart":
        sg_open = 0
        sg_close = 0
        for ln in non_empty_lines[1:]:
            if re.match(r"^subgraph(?:\s|$)", ln, re.IGNORECASE):
                sg_open += 1
            elif re.match(r"^end\s*$", ln, re.IGNORECASE):
                sg_close += 1
        if sg_open != sg_close:
            raise MermaidDiagramError(
                "DIAGRAM_SYNTAX_INVALID",
                t("err.unpaired_subgraph", locale=locale, sg_open=sg_open, sg_close=sg_close),
                fix_hint=resolved_hint,
            )
        sg_counter = [0]
        body_lines = [_protect_flowchart_line(ln, sg_counter) for ln in body_lines]
    elif detected == "mindmap":
        body_lines = _protect_mindmap_lines(body_lines, locale=locale)

    normalized_code = "\n".join([*frontmatter_lines, *body_lines]).strip()
    return detected, normalized_code


def build_mermaid_diagram_from_tool_args(
    args: Mapping[str, Any],
    *,
    max_source_bytes: int = MAX_MERMAID_SOURCE_BYTES,
    locale: str | None = None,
) -> dict[str, Any]:
    """根据 AI 工具入参构建并通过安全/语法保护校验的结构化 Mermaid 载荷。"""
    raw_type = str(args.get("diagram_type") or "").strip() or None
    hint = get_mermaid_fix_hint(raw_type, locale=locale)

    if raw_type is not None and raw_type not in _SUPPORTED_DIAGRAM_SET:
        raise MermaidDiagramError(
            "DIAGRAM_SCHEMA_INVALID",
            t("err.diagram_type_unsupported", locale=locale, types=", ".join(SUPPORTED_MERMAID_DIAGRAM_TYPES)),
            fix_hint=hint,
        )

    title = str(args.get("title") or "").strip()
    if not title or len(title) > 200:
        raise MermaidDiagramError("DIAGRAM_SCHEMA_INVALID", t("err.title_required", locale=locale), fix_hint=hint)
    if _DANGEROUS_MERMAID_RE.search(title):
        raise MermaidDiagramError("UNSAFE_DIAGRAM", t("err.title_unsafe", locale=locale), fix_hint=hint)

    raw_code = str(args.get("code") or "")
    resolved_type, normalized_code = normalize_mermaid_code(
        raw_code,
        diagram_type=raw_type,
        max_source_bytes=max_source_bytes,
        locale=locale,
    )

    raw_layout = str(args.get("layout") or "").strip().lower()
    if raw_layout in ("elk", "dagre"):
        resolved_layout = raw_layout if resolved_type in ELK_SUPPORTED_DIAGRAM_TYPES else "dagre"
    else:
        resolved_layout = "elk" if resolved_type in ELK_SUPPORTED_DIAGRAM_TYPES else "dagre"

    return {
        "version": 1,
        "theme": "document",
        "caption": title,
        "title": title,
        "chart_type": "mermaid",
        "option": {
            "code": normalized_code,
            "diagramType": resolved_type,
            "layout": resolved_layout,
        },
    }
