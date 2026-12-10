# Prism 工作区与构建架构

## 工作区

在 Prism 工作区中检出 `prism/` 主仓库。三个工作流的命令入口位于 `scripts/`，Python 实现位于 `scripts/lib/prism_latex/`，技能说明和模板位于 `skills/`。研究项目位于同级的 `projects/Notes`、`projects/Papers` 和 `projects/Reviews`，作者名录在 `informations/authors.csv`，共享文献库可放在 `informations/references.bib`。已有项目保留自己的文献与附件；干净检出可以直接接受工作区之外的项目路径。

```bash
mkdir -p projects/{Notes,Papers,Reviews} informations
ln -s ../projects prism/projects
```

## 构建流程

`scripts/latex-{note,review,paper}.sh` → `skills/<工作流>/scripts/*_latex.py`（仅入口）→ `scripts/lib/prism_latex/`。

1. 工作流适配器解析输入，决定输出路径（`notes.py`、`reviewer.py`、`paper.py`）。
2. `runtime.py` 在临时目录执行 `BuildJob`（latexmk，默认 `-no-shell-escape`），校验日志和严格检查。
3. 全部编译成功后，才按明确的 `Artifact` 列表发布 PDF、`*.build-info.json` 和可选的 `prism-build.sh`；发布失败时回滚。编译失败则保留旧 PDF，完整日志写入 `~/.cache/prism/failures/`。

模块职责与模板注册见[模板注册与兼容性](docs/template-registry.md)，决策原因见 [DECISIONS](DECISIONS.md)。
