"""TidaltoLabs Mermaid 结构图安全校验、引号保护与 AI 工具包。"""

from __future__ import annotations

from .errors import MermaidDiagramError
from .i18n import (
    get_default_locale,
    get_supported_locales,
    normalize_locale,
    register_locale,
    set_default_locale,
)
from .sanitizer import (
    ELK_SUPPORTED_DIAGRAM_TYPES,
    MAX_MERMAID_SOURCE_BYTES,
    SUPPORTED_MERMAID_DIAGRAM_TYPES,
    build_mermaid_diagram_from_tool_args,
    get_mermaid_fix_hint,
    normalize_mermaid_code,
)
from .schemas import (
    ToolSchemaFormat,
    get_mermaid_diagram_parameters_schema,
    get_mermaid_tool_definition,
)
from .toolkit import MermaidToolkit

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "ELK_SUPPORTED_DIAGRAM_TYPES",
    "MAX_MERMAID_SOURCE_BYTES",
    "SUPPORTED_MERMAID_DIAGRAM_TYPES",
    "MermaidDiagramError",
    "MermaidToolkit",
    "ToolSchemaFormat",
    "build_mermaid_diagram_from_tool_args",
    "get_default_locale",
    "get_mermaid_diagram_parameters_schema",
    "get_mermaid_fix_hint",
    "get_mermaid_tool_definition",
    "get_supported_locales",
    "normalize_locale",
    "normalize_mermaid_code",
    "register_locale",
    "set_default_locale",
]
