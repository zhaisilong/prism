# Prism LaTeX

Prism 将笔记、审稿意见和论文编译为 PDF，支持中英混排、期刊模板与项目级重建。需要 Python 3.9+、TeX Live 和 latexmk。依赖安装见[安装指南](docs/install.zh-CN.md)。编译以英文模板和英文字体为底，中文通过 CJK 宏包叠加；中文稿译成英文时，用 `--language english` 重新初始化或切换即可，结构不变。

## 第一次构建

```bash
git clone https://github.com/zhaisilong/prism.git
cd prism
scripts/latex-paper.sh --init ../first-paper --template prism
scripts/latex-paper.sh ../first-paper --strict
```

打开 `../first-paper/main.pdf` 查看结果；同目录的 `main.build-info.json` 记录了本次构建的引擎、字体和源文件哈希。编辑同目录的 `main.tex` 后可运行 `../first-paper/prism-build.sh` 重建。

## 日常使用

| 任务 | 入口 |
| --- | --- |
| 单篇笔记 | `scripts/latex-note.sh SOURCE` |
| 审稿意见与独立编辑意见 | `scripts/latex-review.sh SOURCE` |
| 初始化或构建多文件论文 | `scripts/latex-paper.sh --help` |
| 查询期刊、稿型和模板详情 | `scripts/latex-templates.sh` |

本地工作区通过 `prism/projects` 访问同级的研究目录；作者名录和共享文献位于 `informations/`。[工作区布局](ARCHITECTURE.md) · [使用指南](docs/guide.zh-CN.md) · [高级用法](docs/reference.zh-CN.md)

## 模板目录

<!-- prism:template-count:start -->
- **20 套离线模板**：覆盖化学、生物信息学与综合期刊，按出版社分组查询；可选稿型由目录统一列出，模板资源随仓库提供。
<!-- prism:template-count:end -->

<!-- prism:template-catalog:start -->
| 出版社 / 类别 | 模板短名称 |
| --- | --- |
| AAAS | [`science-advances`](docs/templates/science-advances.md) |
| ACS | [`chemrev`](docs/templates/chemrev.md)、[`jcim`](docs/templates/jcim.md)、[`jmc`](docs/templates/jmc.md)、[`jacs`](docs/templates/jacs.md) |
| Elsevier | [`ddt`](docs/templates/ddt.md)、[`dyes`](docs/templates/dyes.md)、[`ejmc`](docs/templates/ejmc.md) |
| Oxford University Press | [`bioinformatics`](docs/templates/bioinformatics.md)、[`bib`](docs/templates/bib.md)、[`nar`](docs/templates/nar.md) |
| Royal Society of Chemistry | [`rsc-advances`](docs/templates/rsc-advances.md) |
| Springer Nature | [`jcheminformatics`](docs/templates/jcheminformatics.md)、[`nature`](docs/templates/nature.md)、[`nature-communications`](docs/templates/nature-communications.md)、[`nmi`](docs/templates/nmi.md)、[`nature-methods`](docs/templates/nature-methods.md) |
| Wiley-VCH | [`advanced-science`](docs/templates/advanced-science.md)、[`angew`](docs/templates/angew.md) |
| 通用 | [`prism`](docs/templates/prism.md) |
<!-- prism:template-catalog:end -->

每个模板的依赖、来源和许可见[模板说明](docs/templates.md)。Prism 自有代码与模板采用 [MIT License](LICENSE)。

## 维护

运行 `scripts/test.sh --quick` 做快速检查，运行 `scripts/test.sh --full` 验证完整工具链。发布流程与逐文件审核见[公开同步说明](docs/public-sync.md)。[开发指南](docs/development.zh-CN.md) · [变更记录](CHANGELOG.md)
