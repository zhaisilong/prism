# 代理指南

Prism 是单仓库的本地 LaTeX 工作流（笔记、审稿意见、论文）。本指南面向项目维护和后续自动化。

## 语言与编译原则

- **文档以中文为主、英文为辅**：README、`docs/`、AGENTS、CHANGELOG、SKILL.md 等默认用中文，英文只作术语或辅助说明。
- **代码与命令行一律用英文**：标识符、注释、docstring、`--help`、命令行输出和报错信息都用英文，测试中的断言也据此编写。
- 编译以**英文为底**：英文字体（TeX Gyre）和英文期刊模板是基础，中文通过 xeCJK 或 luatexja 叠加（`prism-cjk.sty`、`--language bilingual`）。
- 中文稿翻译为英文时，只需切换 `--language english`，章节结构、模板和构建流程不变，不要把中文写进模板结构里。

## 代码与事实来源

- 构建实现只在 `scripts/lib/prism_latex/`。`skills/<工作流>/scripts/*_latex.py` 是仅有的三个入口，不再保留 `build_support.py`、`build_script.py` 兼容外壳；不要新增。
- 工作流说明和模板位于 `skills/`；优先使用 `scripts/latex-note.sh`、`latex-review.sh`、`latex-paper.sh`，不要直接调用全局工具或临时编译命令。
- 不要依赖已删除的全局 reviewer-latex 技能。仅在用户要求时用 `scripts/install-paper-skill.py` 安装或更新 paper-latex 入口。
- 公开文件必须逐个列入 `scripts/public-export-files.txt`；新增或修改后先审阅再导出。详见 `docs/public-sync.md`。
- 工作区布局见 `ARCHITECTURE.md`，决策记录见 `DECISIONS.md`。

## 构建约定

- 所有 PDF 构建都在临时目录进行，成功后发布 PDF、`<名称>.build-info.json` 和可选的 `prism-build.sh`。
- `<名称>.build-info.json` 记录引擎与 latexmk 版本、字体文件哈希、源文件哈希和警告摘要，用于日后还原构建环境。
- `latexmk` 默认带 `-no-shell-escape`。需要开启时必须显式传参，不得默认放开。
- 编译失败时完整日志保存到 `$PRISM_FAILURE_LOG_DIR`（默认 `~/.cache/prism/failures/`，保留最近 20 份），不写入源目录或输出目录；`--keep-work` 仅用于调试。
- `--strict` 默认容忍不超过 2pt 的 Overfull，可用 `--overfull-limit` 调整。
- `prism-build.sh` 不记录本机绝对路径，按 `PRISM_PROJECT_DIR`、向上查找、工作区同级 `prism/` 的顺序定位仓库。

## 本地数据

- 研究项目放在仓库同级的 `projects/Notes`、`Papers`、`Reviews`，通过被忽略的 `projects` 符号链接访问；共享资料在 `../informations/`。
- `archives/`、根目录 `.bib`、`projects`、`authors.csv` 等本地内容保持未跟踪，不要提交。
- 不要把历史研究 PDF 当作构建测试输出；测试一律使用合成夹具。

## 修改流程

- 每项实质性的工作流、目录策略或构建变更都要更新 `CHANGELOG.md`；进行中放在 `Unreleased`，完成后写入带日期的条目。
- 版本号放在根目录 `VERSION`（`YYYY.MM.DD`，同日再发为 `.1`、`.2`，时区 `Asia/Shanghai`）。CHANGELOG 最新条目必须包含当前 VERSION，由测试保证。
- 新增工作流放在 `skills/<名称>/`，附简明的 `SKILL.md` 和可复用资源，并在 `scripts/` 提供稳定的根入口。

## 验证

```bash
scripts/test.sh --quick   # 不依赖 TeX，CI 中覆盖 Python 3.9–3.13
scripts/test.sh --full    # 完整工具链，需要 TeX Live
python3 -B scripts/export-public-code.py --check
```

涉及 PDF 的变更，用合成夹具在临时目录编译，并目视检查首页和代表性分页；覆盖保密性、文献解析、失败时保留旧输出和源目录整洁。

提交前确认本地数据未被跟踪，下面第二条命令必须无输出：

```bash
git status --short --ignored
git ls-files | rg '^(projects|archives|latex-templates|Latex-tmplates-todo)/|^[^/]+\.bib$'
```
