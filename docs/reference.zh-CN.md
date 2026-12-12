# 高级用法与排错

[English](reference.md) · **简体中文**

日常使用只需[三步指南](guide.zh-CN.md)。下面是离线导入、补充材料、排错与维护细节，按需查阅；各期刊的细节见[模板说明](templates.zh-CN.md)。

## 1. 从一篇论文开始

```bash
scripts/latex-paper.sh --version
scripts/latex-paper.sh --list-templates
scripts/latex-paper.sh --check-deps
scripts/latex-paper.sh --init projects/Papers/my-paper --template prism
scripts/latex-paper.sh projects/Papers/my-paper --strict
```

默认 `prism` 模板使用 `article`，适合英文或中英混排草稿。修改 `main.tex` 的作者信息、`sections/` 的正文和 `references.bib` 的文献。初始化目录非空时会停止；只有明确使用 `--force` 才会把原目录整体备份后替换。

图表公式示例集中在 `examples.tex`，便于复制所需片段，不必让正式正文承载全部演示：

```bash
scripts/latex-paper.sh projects/Papers/my-paper \
  --main examples.tex --strict --no-build-script
scripts/latex-paper.sh projects/Papers/my-paper \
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
scripts/latex-paper.sh --init projects/Papers/nmi-paper --template nmi
scripts/latex-paper.sh projects/Papers/nmi-paper --check-deps
scripts/latex-paper.sh projects/Papers/nmi-paper --strict
```

Nature 本刊使用 `--template nature`，Nature Machine Intelligence 使用 `--template nmi`；两者默认离线创建 Prism 维护的标准 `article` 初稿。主文、参考文献和独立补充材料分别在 `main.tex`、`references.bib`、`supplementary.tex`；默认使用 XeLaTeX 与 BibTeX 支持中英混排。需要英文编译模式时，初始化加 `--language english`。旧 `family/nature-nmi` 标识及已有 `sn-jnl` 项目继续受支持，不会自动转换。

需要官方 `sn-jnl` / `sn-nature` 版式时，从[官方作者支持页](https://www.springernature.com/gp/authors/campaigns/latex-author-support)取得[固定版本原始 ZIP](https://cms-resources.apps.public.k8s.springernature.io/springer-cms/rest/v1/content/18782940/data/v12)，显式导入到新目录：

```bash
scripts/latex-paper.sh --init projects/Papers/nature-official --template nature \
  --template-source path/to/official-template.zip
```

导入只读取本地文件，不自动下载。原始 ZIP 的 SHA-256 必须匹配，重新打包或 Overleaf 导出不等同于该原包；失败不会覆盖目标。官方 ZIP、class 和样式留在生成的本地项目中，保留上游许可。官方 class 已设置 bibliography style，不重复加载 `natbib` 或 Prism 字体版式。

初稿通常无需模仿成刊版面；最终投稿要求另行核对并整理，本版本没有自动完成最终投稿导出。Nature 见[本刊说明](templates/nature.zh-CN.md)，NMI 见[专用说明](templates/nmi.zh-CN.md)；不同稿型及投稿阶段以当前官方要求为准。

## 3. 图片、表格与公式较多时

图表与公式的排版规则集中在[版式指引](../skills/paper-latex/references/layout.md)，这里不重复。要点：图优先用矢量 PDF；宽表先调列宽再考虑横向页；示例数据均为合成内容，正式交付前全部替换。可复制的演示见模板中的 `examples.tex`。

## 4. 笔记和已有 review

```bash
scripts/latex-note.sh projects/Notes/note.md --strict
scripts/latex-review.sh projects/Reviews/Others/draft.md \
  --journal "Example Journal" --review-id "DEMO-001" \
  --title "Example manuscript" --decision "Major Revision" --strict
```

review 支持中英文“总体意见”“主要问题”“次要问题”和“给编辑的保密意见”等标题；编辑备注只出现在独立的 `_editor_notes.pdf` 中。遇到不明确的保密标题会停止并提示先明确读者。交付前分别核对作者版和编辑版。`--outdir` 选择输出目录，`--out` 优先指定作者版路径。仅导出 TeX 可使用 `--no-compile`，无需 LaTeX 编译器；DOCX 输入可选依赖 `python-docx`，文本型 PDF 可用 `pypdf` 或 `pdftotext`。

## 5. 重建、排错和在 Codex 中使用

主文成功构建并生成了对应的 `prism-build.sh` 后，可以运行：

```bash
cd projects/Papers/my-paper
./prism-build.sh
```

脚本记录输入、输出和有效参数，不记录本机绝对路径，并按 `PRISM_PROJECT_DIR`、逐级向上查找（每一级先检查自身，再检查其下的 `prism/`）的顺序定位 Prism，因此 `projects/…` 下的项目和与 `prism/` 同级的独立项目（如 `../first-paper`）都能自动找到；放在其他位置时设置 `PRISM_PROJECT_DIR`，找不到时脚本会给出明确提示。升级前生成的旧 `prism-build.sh` 依赖已删除的 `skills/*/scripts/`，会误判仓库无效：用新版 wrapper 重新构建一次（`scripts/latex-paper.sh <项目目录>`）即可就地刷新，无需 `--force-build-script`。若使用了 `--no-build-script`，或同名的其他脚本被保留，直接重用实际 wrapper 命令，例如 `scripts/latex-paper.sh projects/Papers/my-paper --strict`；不要把保留的无关脚本当作当前输出的入口。仓库移动后可用 `PRISM_PROJECT_DIR` 指向新位置，或重新运行安装器；不要从全局 skill 寻找本项目的实现。

| 遇到的问题 | 处理方式 |
| --- | --- |
| 找不到编译器或宏包 | 运行对应 wrapper 的 `--check-deps`；按报告补齐 TeX Live 依赖 |
| 官方 Nature 项目缺少 class/BST | 用匹配的官方包在新目录初始化，再检查需要的原文件；不要覆盖原论文 |
| `??` 引用或 citation 未定义 | 检查 label、引用键、`.bib` 与文献路径；由 `latexmk` 完成所需轮次 |
| 宽表或公式越界 | 调整换行、列宽或公式分行，重新运行 `--strict` 并检查 PDF |
| 编译失败需要日志 | 错误信息会给出完整日志的位置（默认 `~/.cache/prism/failures/`，`PRISM_FAILURE_LOG_DIR` 可改）；也可加 `--keep-work` 保留临时目录。旧 PDF 保留 |
| 已有 `prism-build.sh` 未被替换 | 检查是否为自有脚本；明确需要替换时用 `--force-build-script`，原文件会备份 |

如果在受限环境使用 LuaLaTeX 时遇到 `no writeable cache path`，可以只为当前命令指定可写的临时字体缓存：

```bash
PRISM_TEX_CACHE="$(mktemp -d)"
TEXMFCACHE="$PRISM_TEX_CACHE" TEXMFVAR="$PRISM_TEX_CACHE" XDG_CACHE_HOME="$PRISM_TEX_CACHE" \
  scripts/latex-paper.sh PAPER_DIR --engine lualatex
```

同样的环境变量可用于笔记或审稿 wrapper；不需要修改系统或全局 TeX 配置。

可向 Codex 提出：“使用本仓库的 paper-latex，为我初始化 Nature 模板，并编译检查主文和补充材料”；或“按版式指引调整这张宽表，保持全部数值与结论”。桌面原生编辑器支持本地多文件项目；使用根 wrapper 获得这里约定的临时构建、严格检查和重建脚本。

运行 `scripts/latex-paper.sh --version` 可查看版本号和发布日期。四个命令都从根目录的 [VERSION](../VERSION) 文件读取同一行 `vX.Y.Z YYYY-MM-DD`。

## 6. 安装与更新 paper-latex

从完整仓库运行 `python3 scripts/install-paper-skill.py`。不要只下载 `skills/paper-latex/`，它需要仓库共享实现。安装器优先更新已有 Prism 入口；新装默认使用 `~/.agents/skills/paper-latex`，也可用 `--skills-dir PATH` 指定其他 skills 目录。新入口保持自动调用；未显示时重启 Codex。目录发现行为参见 [OpenAI Docs](https://learn.chatgpt.com/docs/build-skills)。

安装器只修改 paper-latex，先把旧目录备份到 skills 目录外的 `prism-skill-backups`；重复安装同一入口不重复备份。非 Prism 同名 skill 或改过的入口需显式 `--force` 才会备份替换；符号链接、重叠路径和并发变化会停止。安装器输出的本机路径和备份留在本地。

从 GitHub 克隆的代码副本可运行 `git pull --ff-only` 更新模板；安装后的入口始终指向当前仓库，不另存模板副本。迁移仓库后重新运行安装器即可更新路径。
