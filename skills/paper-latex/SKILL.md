---
name: paper-latex
description: 初始化学术 LaTeX 论文、把已有稿件适配到 Prism 期刊模板，或编译带参考文献和补充材料的论文；用于论文项目，普通单文件笔记请转交 notes-latex。(Initialize academic LaTeX manuscripts, adapt layouts to Prism journal templates, or compile papers with bibliography and supplements.)
---

# 论文 LaTeX（Paper LaTeX）

以完整的 Prism 仓库为唯一事实来源。在仓库之外请用绝对路径调用它的根入口脚本；已安装的技能只是入口。仓库移动后遵循 `PRISM_PROJECT_DIR`，不要回退到旧的已安装构建实现副本。

## 选择任务

作者资料仅在稿件需要署名时读取。优先使用用户指定的 CSV，否则读取仓库旁的 `../informations/authors.csv`。按用户指定的作者和顺序填写目标模板，缺少或重名时核实身份。

- **创建**：选择已实现的模板，模板支持时再选稿型。只阅读目录中 `guide_path` 指向的该模板指南；[模板总览](../../docs/templates.md)链接了全部指南。
- Nature 用 `--template nature`，Nature Machine Intelligence 用 `--template nmi`。两者都创建离线草稿，请查阅所选期刊的指南。
- **适配**：先读[版式指引](references/layout.md)。确认实际使用的模板、文档类、样式、覆盖项和构建入口；在范围内主动修正已确认的历史格式冲突，同时保留科学内容、精度、单位、引用键和图板标识。
- **构建或排错**：先检查现有项目，按其实际的正文与补充材料跨文档步骤构建。除非用户要求或模板需要，保持其引擎和语言设置。选项与排错见[高级用法](../../docs/reference.zh-CN.md)。

## 执行

```bash
scripts/latex-templates.sh
scripts/latex-templates.sh --show TEMPLATE
scripts/latex-paper.sh --init TARGET_DIR --template TEMPLATE
scripts/latex-paper.sh TARGET_DIR --strict
```

默认的起始模板离线初始化，并支持中英混排。**编译以英文为底**：英文字体和英文期刊模板是基础，中文通过 CJK 宏包叠加。期刊模板使用 XeLaTeX，通用 Prism 模板也支持 LuaLaTeX。初始化时 `--language english` 会选择期刊的 pdfLaTeX 模式，它不翻译文字；中文稿译成英文时结构不变。参考文献条目保持英文。日常用法见[中文简明指南](../../docs/guide.zh-CN.md)。

- 保持现有项目结构和跨文档构建步骤。仅要求预览时，使用临时副本。交付前要替换示例文字、作者和引用；不得编造科学结论、数据或参考文献。
- 编译独立的补充材料或示例时保留主 `prism-build.sh`：使用 `--main supplementary.tex --no-build-script` 或 `--main examples.tex --no-build-script`。Science Advances 的补充材料与正文合并在一起。

## 验证与交付

按正常阅读比例，对照目标模板检查首页、参考文献、密集的图表、长图注和有代表性的分页。严格编译不能证明模板合规，嵌入图中的文字要单独检查。修改时保持矢量质量和科学内容。

给出最终 PDF 的链接和实际的入口命令，包括项目特有的目标。只有本次生成了 `prism-build.sh`，或你已确认它能重建这份输出时，才推荐它；被保留的无关脚本不是重建入口。构建使用临时目录，失败时保留之前的 PDF；成功后 PDF 旁有 `<名称>.build-info.json` 记录构建环境。`--keep-work` 仅用于调试，并报告保留的路径。

## 选项与边界

- `--check-deps` 检查已初始化项目的引擎和资源；`--version` 不需要 TeX。缺少依赖时如实报告，不要悄悄安装。
- 初始化拒绝非空目录，除非显式使用 `--force`（会先备份）。除非要求 `--force-build-script`，否则保留无关的构建脚本。
- Nature 默认是 Prism 维护的 `article` 草稿。已有的 `sn-jnl` 项目仍受支持；显式导入本地官方包使用 `--template-source`。仅在需要时阅读[高级用法](../../docs/reference.zh-CN.md)。
- 目录会列出支持的 `--article-type`、文档角色、来源和指南路径。只阅读所选模板的期刊规则；它们是写作指引，不等于自动满足投稿要求。独立的图形摘要使用 `--no-build-script`；部分模板把目录图放在正文最后一页。
- 现有项目保持其引擎和语言模式，除非用户要求或所选模板需要变更。需要改成双语时，按文档中的手动步骤并显式指定引擎。保留无关的重建脚本。
- 仅在用户要求时，用 `scripts/install-paper-skill.py` 安装或更新本地入口。不要把共享实现复制进全局技能，也不要修改其他技能。
- 研究文件和本机安装路径保持私密。排版过程中不得投稿、发布研究成果或上传项目内容。
- 单文件笔记转交 `notes-latex`，已有的同行评审草稿转交 `reviewer-latex`。不要把 Markdown、DOCX 或 PDF 文档转换成完整的科学论文。

桌面端编辑 TeX 时，优先使用宿主自带的编辑器和编译器；模板初始化和可复现的严格构建使用 Prism 入口脚本。
