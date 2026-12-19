# Changelog

## [0.8.1] - 2026-12-19

- 全 14 仓锁步对齐 `v0.8.1`（无功能行为变更）。

## 0.7.4 - 2026-12-18

- 随 `markdown-kit` 全生态锁步统一升版至 `0.7.4`。

## 0.7.3 - 2026-12-18

- 随 `markdown-kit` 全生态锁步统一升版至 `0.7.3`。

## 0.7.2 - 2026-12-17

- 随 `markdown-kit` 全生态锁步统一升版至 `0.7.2`。

## 0.7.1 - 2026-12-17

- 随 `markdown-kit` 全生态锁步统一升版至 `0.7.1`。

## 0.7.0 - 2026-12-17

- 与前端 `@tidaltolabs/markdown-mermaid@0.7.0` 完成 Mermaid v1（16 条黄金夹具）100% 字节级一致校验。
- 随 `markdown-kit` 全生态锁步统一升版至 `0.7.0`。

## 0.6.0 - 2026-12-15

- 随 `markdown-kit` 全生态锁步统一升级版本号至 `0.6.0`（与 `@tidaltolabs/markdown-mermaid@0.6.0` 保持跨端基线对齐）。

## 0.1.0

- 首次发布 `tidaltolabs-markdown-mermaid`（PEP 420 命名空间包 `tidaltolabs.markdown_mermaid`，零第三方运行依赖）。
- 完整支持 8 种 Mermaid 图型声明识别、安全策略拦截（`%%{init}%%` / `click` / XSS / 外链）与 `flowchart` / `mindmap` 幂等引号保护。
- 提供 `MermaidToolkit` 初始化语言选择、`zh`/`en` 双语 i18n 词条、自定义语言注册及 `json_schema`/`openai`/`anthropic`/`mcp` Tool Schema 导出。
- 接入 GitHub Actions CI 与基于 PyPI OIDC Trusted Publishers 的自动发版工作流。

## [0.8.0] - 2026-12-19

### 变更
- 随 `markdown-kit v0.8.0` 全仓锁步升版发布，保持对外 API 与契约完全兼容。
