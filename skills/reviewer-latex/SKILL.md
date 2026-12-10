---
name: reviewer-latex
description: 把已有的同行评审草稿（Markdown、TXT、DOCX 或含文本层的 PDF）整理为面向作者的 PDF，并可另出保密的编辑意见 PDF；用于规范审稿元数据与 Overall、Major、Minor 意见，不改变审稿人的科学判断。(Format an existing peer-review draft into an author-facing PDF plus an optional confidential editor-notes PDF.)
---

# 审稿意见 LaTeX（Reviewer LaTeX）

整理已有的审稿意见，保留作者的措辞、建议和科学判断。支持 Markdown、TXT、DOCX（需要 python-docx）和含文本层的 PDF（需要 pypdf 或 pdftotext）。中英文元数据与标题的对应关系见[模板说明](references/template-notes.md)。保密内容的受众不明确时，导出前先向用户确认。

```bash
scripts/latex-review.sh INPUT --strict
```

在检出目录之外请用绝对路径调用入口脚本。用 `--journal`、`--review-id`、`--title` 或 `--decision` 补充元数据。作者版包含 Overall、Major、Minor 意见，条目连续编号；仅编辑可见的内容放入单独的 `_editor_notes` 文件。

用 `--outdir` 指定输出目录，或用 `--out` 覆盖作者版路径。`--no-compile` 只导出可长期保存的 TeX，不需要编译器。在 Codex 桌面端编辑 TeX 时，优先使用宿主自带的编辑器和编译器。

交付前检查两份输出，确认保密内容只出现在编辑版中，并按受众标注每个链接。构建失败而旧输出仍在时，要如实报告失败。只有核对过输入与输出后才使用生成的重建脚本。引擎、日期和脚本选项见 `--help`。
