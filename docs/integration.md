# markdown-mermaid-py 跨仓对接契约

`markdown-mermaid-py` 负责在 Python 服务端预清洗模型生成的 Mermaid 语法并注入安全引号，与 TypeScript 前端包 `@tidaltolabs/markdown-mermaid` 共同守住从文本生成到浏览器 SVG 渲染的双向安全与正确性边界。

---

## 1. 上下游协作链

```mermaid
flowchart LR
    LLM["大模型生成工具 / Markdown"] --> PyMM["markdown-mermaid-py (normalize_mermaid_code / MermaidToolkit)"]
    PyMM -- "包裹中文与特殊字符双引号 + 拦截 XSS/init" --> Report["安全 Mermaid 源码"]
    Report --> TSMM["@tidaltolabs/markdown-mermaid (validateMermaidSource -> renderBundledMermaidElkSvg)"]
```

---

## 2. 重点对齐契约

1. **ELK 布局双端严格同源**：
   - `ELK_SUPPORTED_DIAGRAM_TYPES = {'flowchart', 'stateDiagram-v2', 'classDiagram'}` 与前端 `@tidaltolabs/markdown-mermaid` 的 `ELK_COMPATIBLE_TYPES` 保持逐项一致。
2. **安全策略双端核心对齐（各自依据运行期防御特化）**：
   - 后端与前端共同拦截 `%%{init}%%`、`on*=`、`<script>`/`<iframe>`、`javascript:` 与危险 `click` 链接；其中 Python 侧更保守（拦截所有 `%%{init`、`https?://`、`file:`、`data:(text/html|image/svg+xml)`、`click ... href`，大小上限为 `32 KiB`），TS 侧着重拦截影响 `securityLevel`/`themeCSS` 的提权配置与危险调用（字符上限为 `50_000`）。
3. **与 `agent-plugins[report]` 协同**：
   - 在 AI 生成结构图或 `fix_mermaid_fences` 后处理阶段，使用双引号语法规范保护可大幅降低浏览器端 `mermaid.render()` 语法崩溃率。
