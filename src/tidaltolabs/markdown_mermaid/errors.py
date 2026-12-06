"""Mermaid 结构图校验与语法保护异常定义。"""

from __future__ import annotations


class MermaidDiagramError(ValueError):
    """Mermaid 结构图语法或安全策略校验异常。

    继承标准 ``ValueError``，保留稳定的 ``error_code`` 与本地化 ``fix_hint``，
    便于上层 AI Agent 框架捕获并执行自动重试。
    """

    def __init__(
        self,
        error_code: str,
        message: str,
        *,
        fix_hint: str | None = None,
    ) -> None:
        self.error_code = error_code
        self.message = message
        self.fix_hint = fix_hint
        super().__init__(message)
