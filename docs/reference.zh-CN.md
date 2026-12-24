# 高级用法与排错

[English](reference.md) · **简体中文**

日常使用只需[三步指南](guide.zh-CN.md)。下面是 Nature 官方包导入、补充材料、排错与维护细节，按需查阅；各期刊的细节见[模板说明](templates.zh-CN.md)。

## 项目配置与检查

新项目的 `prism.toml` 记录 `[project]` 下的 `name`、`template`、`language`，`[documents]` 下的 `main` 和可选 `supplementary`，`[build]` 下的 `engine`、`strict`，以及 `[bibliography]` 下的 `file`。路径必须在项目内部。模板和语言须与 `prism-template.json` 一致。新项目默认 `strict = true`，早期草稿可改为 `false`。`[bibliography]` 的 `file` 是 `prism doctor` 检查用的预期文献快照，实际构建仍使用 TeX 源码选择的文献库。若固定的模板日期早于当前登记版本，只会给出警告，因为项目自带一份模板文件，构建记录会同时写下两个名称。`--engine`、`--strict`、`--no-strict` 和 `--main` 优先。`--all` 构建正文和独立补充材料，保留正文重建入口。构建按 TeX 源码实际引用的文献库和样式生成哈希。

`prism doctor PATH` 仅读取文件，检查依赖、命名、括号与环境、文件引用、标签和本地文献键。动态宏可能跳过，仍须编译核实。它不审查内容。仅警告返回 0，检查失败返回 1，命令用法错误返回 2。旧脚本保留兼容性，现有项目无须新增配置。

## 1. 从一篇论文开始

```bash
prism --version
prism templates
scripts/latex-paper.sh --check-deps
prism init projects/Papers/peptide_affinity --template prism-manuscript
prism build projects/Papers/peptide_affinity --strict
```

默认 `prism` 模板使用 `article`，适合英文或中英混排草稿。修改 `main.tex` 的作者信息、`sections/` 的正文和 `references.bib` 的文献。初始化目录非空时会停止；只有明确使用 `--force` 才会把原目录整体备份后替换。

图表公式示例集中在 `examples.tex`，便于复制所需片段，不必让正式正文承载全部演示：

```bash
prism build projects/Papers/peptide_affinity \
  --main examples.tex --strict --no-build-script
prism build projects/Papers/peptide_affinity \
  --main supplementary.tex --strict --no-build-script
```

这些命令分别生成 `examples.pdf`、`supplementary.pdf`。上述独立补充材料的引用独立解析，不自动继承主文计数；Science Advances 的补充材料合并在主文中并共享参考文献。`--no-build-script` 保留主文的重建入口。

编译以英文为底：期刊模板保留英文版式，中文通过 XeLaTeX 的 `xeCJK` 和 Fandol 字体叠加（`prism` 也支持 LuaLaTeX）。参考文献使用英文条目。需要英文编译模式时，初始化指定 `--language english`（沿用 pdfLaTeX），它不翻译文字。双语稿用于写作，提交前应按期刊要求检查字体、引擎和文件格式。

已有项目不会被自动迁移。明确需要给旧稿增加中文时，先备份需编辑的文件，确认目标目录没有冲突的 `prism-cjk.sty`，将仓库 `skills/paper-latex/assets/prism-cjk.sty` 复制到论文目录，并在主文和需要中文的独立补充材料、示例的 `\documentclass` 后加入 `\usepackage{prism-cjk}`。然后运行：

```bash
scripts/latex-paper.sh PAPER_DIR --check-deps --language bilingual
scripts/latex-paper.sh PAPER_DIR --engine xelatex
```

如果旧稿已有中文宏包或字体配置，先检查其兼容性，避免重复设置。也可以让 Codex 在检查并备份后协助修改；现有研究内容和不相关的重建脚本应保留。

## 2. 使用 Nature / NMI 模板

```bash
prism init projects/Papers/nmi_paper --template nmi-article
prism build projects/Papers/nmi_paper --check-deps
prism build projects/Papers/nmi_paper --strict
```

Nature 本刊使用 `--template nature`，Nature Machine Intelligence 使用 `--template nmi`；两者默认离线创建 Prism 维护的标准 `article` 初稿。主文、参考文献和独立补充材料分别在 `main.tex`、`references.bib`、`supplementary.tex`；默认使用 XeLaTeX 与 BibTeX 支持中英混排。需要英文编译模式时，初始化加 `--language english`。旧 `family/nature-nmi` 标识及已有 `sn-jnl` 项目继续受支持，不会自动转换。

需要官方 `sn-jnl` / `sn-nature` 版式时，从[官方作者支持页](https://www.springernature.com/gp/authors/campaigns/latex-author-support)取得[固定版本原始 ZIP](https://cms-resources.apps.public.k8s.springernature.io/springer-cms/rest/v1/content/18782940/data/v12)，显式导入到新目录：

```bash
prism init projects/Papers/nature_official --template nature-research \
  --template-source path/to/official-template.zip
```

导入只读取本地文件，不自动下载。原始 ZIP 的 SHA-256 必须匹配，重新打包或 Overleaf 导出不等同于该原包；失败不会覆盖目标。官方 ZIP、class 和样式留在生成的本地项目中，保留上游许可。官方 class 已设置 bibliography style，不重复加载 `natbib` 或 Prism 字体版式。

初稿通常无需模仿成刊版面；最终投稿要求另行核对并整理，本版本没有自动完成最终投稿导出。Nature 见[本刊说明](templates/nature.zh-CN.md)，NMI 见[专用说明](templates/nmi.zh-CN.md)；不同稿型及投稿阶段以当前官方要求为准。

## 3. 图片、表格与公式较多时

图表与公式的排版规则集中在[版式指引](../skills/paper-latex/references/layout.md)，这里不重复。要点：图优先用矢量 PDF；宽表先调列宽再考虑横向页；示例数据均为合成内容，正式交付前全部替换。可复制的演示见模板中的 `examples.tex`。

## 4. 笔记和已有 review

```bash
prism build binding_analysis.md --as note --strict
prism doctor jcim-binding_model-r1.md --as review
prism build jcim-binding_model-r1.md --as review --strict
```

对于 Markdown 和文本文件，`prism build` 与 `prism doctor` 会根据 `期刊-短题-rN` 文件名、开头的审稿元数据（轮次、期刊简称或稿件编号），或主要、次要意见标题之一与另一个审稿标题的组合识别审稿稿件。文中任意位置出现审稿决定或编辑专属标签，也会进入审稿流程。`Recommendation` 或“建议”后面是审稿结论时才按审稿处理，例如“Major revision”或“小修后接收”，普通笔记里的建议仍按笔记处理。单独出现 `Note:` 或 `Notes` 标题仍按笔记处理。

不确定时请加 `--as review`。缺少必要的审稿信息时，构建会在编译前停止。如果审稿流程是 Prism 根据正文自动选择的，提示会说明可以加 `--as note`。仅当全部内容都可出现在同一份 PDF 中时，才使用 `--as note`。请在第一段正文前填写元数据。不同轮次沿用同一个英文短题，轮次为正整数。

Markdown、文本和 TeX 输入必须是 UTF-8，或带字节顺序标记（BOM）的 UTF-16。遇到 GBK、Big5 等其他编码会停止，因为猜错编码可能让保密标题无法识别。

笔记页眉的日期取自文件开头的 `标签: 内容` 信息块，标签为 `Created:`、`Updated:` 或“创建日期”“更新日期”，写在标题前后均可。只接受 `2026-12-24`、`2026年12月24日` 这样的日期，其他行一律保留在正文中。

笔记和审稿共用同一个 Markdown 渲染器，支持标题、粗体、斜体、链接、代码、公式、表格、引用、反引号或波浪号代码块，以及最多四层的嵌套列表。单词内部的 `*` 和 `_` 保持原样，例如 `HLA-A*02:01`。笔记会嵌入本地 PDF、PNG 和 JPEG 图片，过大时缩到版心以内。单独成段的图片用替代文字作图注。缺失的图片、网络图片和其他格式显示为 `[Image: ...]` 并给出警告，`--strict` 会停止构建。审稿不嵌入图片，只显示同样的占位文字。

审稿中带 Markdown 标记的行、整行加粗的行，以及前后都是空行且像标题的行，会作为小标题。编号意见可以分成多行书写。紧贴在说明文字上方的短标题会成为该条意见的标题。

Word 稿会保留自动编号和项目符号，合并单元格只读取一次。稿件含有修订插入、脚注、公式、文本框或内容控件时，构建会停止，因为这些文字会从报告中缺失。请先接受修订，或把内容粘贴为普通文字。

```text
Journal Short: JCIM
Short Title: binding_model
Review Round: 1
Paper Title: Example manuscript
Decision: Major Revision

## Comments to Authors
Please clarify the validation protocol.

## Confidential Comments to Editor
Please check the accompanying disclosure.
```

`--journal-short`、`--short-title`、`--round` 优先于元数据，其次使用规范文件名。作者版 `jcim-binding_model-r1-author.pdf` 显示轮次。审稿决定和保密意见只进入 `-editor.pdf`。私密段中的标题不会重设公开信息。只有明确的 `Comments to Authors` 或“给作者的意见”标题才恢复公开段。遇到不明确的保密标签会停止。公开意见中的行内 `Note: ...` 也会停止，因为无法判断写给谁：写给编辑的请用 `Comments to Editor:`，写给作者的请换一种说法。`--decision` 不写重建脚本。

`--outdir` 选择目录，`--out` 指定作者版路径，`--no-compile` 导出 TeX。保留本地 `.prism/`。未知文件、手动修改或其他稿件会阻止覆盖。发生冲突时，保留原文件及其 `.prism/` 记录，去掉 `--out`，用 `--outdir` 指向新建的空目录重新构建。同格式重建后已失效的受管编辑版会移到仓库 `trash/`。交付前分别核对两版。详见[审稿模板说明](../skills/reviewer-latex/references/template-notes.md)。

## 5. 重建、排错和在 Codex 中使用

主文成功构建并生成了对应的 `prism-build.sh` 后，可以运行：

```bash
cd projects/Papers/peptide_affinity
./prism-build.sh
```

脚本记录输入、输出和有效参数，不记录本机绝对路径，并按 `PRISM_PROJECT_DIR`、逐级向上查找（每一级先检查自身，再检查其下的 `prism/`）的顺序定位 Prism，因此 `projects/…` 下的项目和与 `prism/` 同级的独立项目（如 `../first_paper`）都能自动找到；放在其他位置时设置 `PRISM_PROJECT_DIR`，找不到时脚本会给出明确提示。升级前生成的旧 `prism-build.sh` 依赖已删除的 `skills/*/scripts/`，会误判仓库无效：用新版 wrapper 重新构建一次（`scripts/latex-paper.sh <项目目录>`）即可就地刷新，无需 `--force-build-script`。若使用了 `--no-build-script`，或同名的其他脚本被保留，直接重用实际 wrapper 命令，例如 `prism build projects/Papers/peptide_affinity --strict`；不要把保留的无关脚本当作当前输出的入口。仓库移动后可用 `PRISM_PROJECT_DIR` 指向新位置，或重新运行安装器；不要从全局 skill 寻找本项目的实现。

| 遇到的问题 | 处理方式 |
| --- | --- |
| 找不到编译器或宏包 | 运行对应 wrapper 的 `--check-deps`；按报告补齐 TeX Live 依赖 |
| 官方 Nature 项目缺少 class/BST | 用匹配的官方包在新目录初始化，再检查需要的原文件；不要覆盖原论文 |
| `??` 引用或 citation 未定义 | 检查 label、引用键、`.bib` 与文献路径；由 `latexmk` 完成所需轮次 |
| 宽表或公式越界 | 调整换行、列宽或公式分行，重新运行 `--strict` 并检查 PDF。严格构建容许最多 3 pt 的越界，可用 `--overfull-limit` 调整 |
| 构建失败需要日志 | 编译出错或严格检查未通过时，错误信息会给出完整日志的位置（默认 `~/.cache/prism/failures/`，`PRISM_FAILURE_LOG_DIR` 可改）；也可加 `--keep-work` 保留临时目录。旧 PDF 保留 |
| 已有 `prism-build.sh` 未被替换 | 检查是否为自有脚本；明确需要替换时用 `--force-build-script`，原文件会备份 |

构建不读取任何 `latexmkrc` 文件，包括个人配置和项目自带的文件，因为它们是可以执行任意命令的 Perl 代码。请在 `prism.toml` 或用 `--engine` 设置引擎。需要自定义 latexmk 规则的项目请直接用 latexmk 构建。

如果在受限环境使用 LuaLaTeX 时遇到 `no writeable cache path`，可以只为当前命令指定可写的临时字体缓存：

```bash
PRISM_TEX_CACHE="$(mktemp -d)"
TEXMFCACHE="$PRISM_TEX_CACHE" TEXMFVAR="$PRISM_TEX_CACHE" XDG_CACHE_HOME="$PRISM_TEX_CACHE" \
  scripts/latex-paper.sh PAPER_DIR --engine lualatex
```

同样的环境变量可用于笔记或审稿 wrapper；不需要修改系统或全局 TeX 配置。

可向 Codex 提出：“使用本仓库的 paper-latex，为我初始化 Nature 模板，并编译检查主文和补充材料”；或“按版式指引调整这张宽表，保持全部数值与结论”。桌面原生编辑器支持本地多文件项目；使用根 wrapper 获得这里约定的临时构建、严格检查和重建脚本。

运行 `prism --version` 可查看版本号和发布日期。四个命令都从根目录的 [VERSION](../VERSION) 文件读取同一行 `vX.Y.Z YYYY-MM-DD`。

## 6. 安装与更新 Skill

见[安装指南](install.zh-CN.md)。安装器一次更新一个入口，`--skill` 可选 `notes-latex`、`reviewer-latex` 或默认的 `paper-latex`。`--skills-dir` 指定安装位置。替换其他来源或手动修改的入口需要 `--force`。项目、重建脚本、旧编辑版和 Skill 的备份都保存在仓库忽略的 `trash/`，项目在另一块盘上时也一样。仓库移动后重新安装入口。
