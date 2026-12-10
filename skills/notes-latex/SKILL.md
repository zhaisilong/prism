---
name: notes-latex
description: 用项目内的 Prism 工作流把单篇研究笔记（Markdown、TXT 或 TeX）编译为整洁的 PDF，适合单文件笔记和中英混排；多文件论文项目请转交 paper-latex。(Compile one research note from Markdown, TXT, or TeX into a clean PDF; route multi-file manuscripts to paper-latex.)
---

# 笔记 LaTeX（Notes LaTeX）

使用 Prism 检出编译单篇 Markdown、文本或 TeX 笔记。保留研究结论与引用。笔记模板支持中英混排、公式、列表、代码和简单表格；完整的 TeX 文档保留自己的导言区和日期。

```bash
scripts/latex-note.sh SOURCE --strict
```

在检出目录之外请用绝对路径调用入口脚本。PDF 默认生成在源文件所在目录，可用 `--out` 指定其他位置；用户提供元数据时使用 `--title`、`--created-date` 或 `--updated-date`。在 Codex 桌面端编辑 TeX 时，优先使用宿主自带的编辑器和编译器。

成功构建后，PDF 旁会生成 `<名称>.build-info.json`，记录引擎、字体和源文件哈希。检查警告和有代表性的页面，给出 PDF 链接和重建命令。只有确认生成的 `prism-build.sh` 属于这篇笔记时才使用它；除非用户要求替换，否则保留冲突的脚本。构建失败时，完整日志保存在 `~/.cache/prism/failures/`，调试时可加 `--keep-work` 并报告保留的路径。引擎、依赖和重建选项见 `--help`。
