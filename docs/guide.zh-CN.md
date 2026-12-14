# 使用 Prism

[English](guide.md) · **简体中文**

在工作区中先按[布局说明](../ARCHITECTURE.md)连接研究目录。以下命令从 `prism/` 仓库执行，也可以传入其他位置的源文件。

## 笔记与审稿

```bash
prism build projects/Notes/binding_analysis-20261214.md --as note --strict
prism build projects/Reviews/jcim-binding_model/jcim-binding_model-r1.md --as review --strict
```

审稿输入可包含仅供编辑阅读的意见。交付作者版前，核对保密段落只出现在单独的编辑文件中。只导出 TeX 时使用 `--no-compile`。

## 论文署名

将跨项目使用的作者资料存为仓库旁的 `../informations/authors.csv`。表头可包含 `name,email,affiliation,orcid,notes,github_email`。使用 paper-latex 时指定作者、署名顺序，或明确提供另一份 CSV 路径。技能按所选期刊的结构填写作者信息；构建命令只编译稿件中已有的署名。

## 论文模板

Prism 以目标期刊的英文稿结构和版式为基础，默认支持中文和中英混排。中文支持主要补充中文字体，保留原有英文与数学排版。你可以先用中文组织内容，再整理为英文投稿稿；系统不会自动翻译。

- 标题、作者、正文、图表说明和补充材料均支持中文；默认章节标题仍为英文，可自行修改。
- 参考文献目前使用英文条目。
- 创建期刊项目时加上 `--language english` 可选择英文编译模式；它不执行翻译，已有项目也不会自动转换。

也可以直接告诉 Codex：

> 用 $paper-latex 的 Nature 模板创建论文，放在 `projects/Papers/peptide_affinity`，并编译。

第一次使用先在完整仓库中运行 `.venv/bin/python scripts/install-paper-skill.py` 安装入口（见[安装指南](install.zh-CN.md)）。

自己操作时，在 Prism 根目录完成下面三步。

## 1. 选模板并创建

字段内用下划线连接英文单词，字段之间用连字符。期刊模板用 `期刊简称-稿型-vYYYYMMDD`，省略日期时选择当前默认版。每次初始化都会将实际版本写入 `prism.toml`。

```bash
prism templates --group-by publisher
prism templates --show nature_methods-resource
prism init projects/Papers/peptide_affinity --template jacs-research
```

[模板目录](templates.zh-CN.md)列出所有稿型。Nature 使用 `nature-research`，Nature Machine Intelligence 使用 `nmi-article`。新论文将内容与版式分开，历史项目保持现状。

## 2. 写内容

打开项目文件夹，修改：

- `main.tex`：标题、作者和正文；Prism 模板的正文在 `sections/`。
- `references.bib`：参考文献。
- `supplementary.tex`：补充材料，需要时再写；Science Advances 的补充材料在 `main.tex` 中。

图表公式可参考 `examples.tex`。模板里的示例文字和数据在正式使用前替换。

已有稿件可以直接说：“用 $paper-latex 按 JACS 模板整理这份论文，纠正遗留图表格式，保留内容和数据，先给我副本预览。”系统会以目标模板为准逐项调整；图片内部的字体需要可编辑源图才能可靠修改。

新图表可用 `fig-01-model_overview.pdf`、`fig-s01-binding_distribution.pdf` 和 `tab-01-performance.tex`。正文和补充材料共用本地 `references.bib`，保留已引用的键。

## 3. 生成 PDF

```bash
prism doctor projects/Papers/peptide_affinity
prism build projects/Papers/peptide_affinity --all
```

打开项目文件夹里的 `main.pdf`；旁边的 `main.build-info.json` 记录了本次构建的引擎、字体和源文件哈希。修改后重复这一步即可。

独立补充材料使用：

```bash
prism build projects/Papers/peptide_affinity --main supplementary.tex --no-build-script
```

输出为同目录下的 `supplementary.pdf`，并保留主文重建入口。独立图文摘要或示例同样指定实际文件名。

更多操作交给 Codex，例如：“编译补充材料”“把宽表排得更清楚”“修复编译报错”。官方模板导入、笔记、review 和排错见[高级用法](reference.zh-CN.md)。
