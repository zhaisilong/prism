# Prism 工作区

在 Prism 工作区中检出 `prism/` 主仓库。三个工作流的命令入口位于 `scripts/`，Python 实现位于 `scripts/lib/prism_latex/`，技能说明和模板位于 `skills/`。构建过程在临时目录进行，成功后发布 PDF。

研究项目位于同级的 `projects/Notes`、`projects/Papers` 和 `projects/Reviews`。在首次创建的工作区中运行以下命令。

```bash
mkdir -p projects/{Notes,Papers,Reviews} informations
ln -s ../projects prism/projects
```

作者名录位于 `informations/authors.csv`，共享文献库可放在 `informations/references.bib`。已有项目应保留自己的文献与附件。干净检出可以直接接受工作区之外的项目路径。
