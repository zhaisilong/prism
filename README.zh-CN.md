# Prism LaTeX

[English](README.md) · **简体中文**

Prism 将笔记、审稿意见和论文编译为 PDF，支持中英混排、期刊模板与项目级重建。需要 Python 3.13.x、uv、TeX Live 和 latexmk。依赖安装见[安装指南](docs/install.zh-CN.md)。编译以英文模板和英文字体为底，中文通过 CJK 宏包叠加；中文稿译成英文时，用 `--language english` 新建英文项目，结构不变。

## 第一次构建

```bash
git clone https://github.com/zhaisilong/prism.git
cd prism
uv sync --locked --extra pdf
export PATH="$PWD/scripts:$PATH"
prism init ../first_paper --template prism-manuscript
prism doctor ../first_paper
prism build ../first_paper --strict
```

打开 `../first_paper/main.pdf` 查看结果；同目录的 `main.build-info.json` 记录了本次构建的引擎、字体和源文件哈希。编辑同目录的 `main.tex` 后可运行 `../first_paper/prism-build.sh` 重建（`first_paper` 与 `prism/` 同级即可自动定位仓库；其他位置请设置 `PRISM_PROJECT_DIR`；旧版生成的 `prism-build.sh` 重新运行一次 `prism build ../first_paper` 即可刷新）。

## 日常使用

| 任务 | 入口 |
| --- | --- |
| 单篇笔记 | `prism build binding_analysis.md --as note` |
| 审稿意见与独立编辑意见 | `prism build jcim-binding_model-r1.md --as review` |
| 构建正文和补充材料 | `prism build peptide_affinity --all` |
| 查询期刊、稿型和模板详情 | `prism templates` |
| 只读检查文件、语法和引用 | `prism doctor peptide_affinity` |

本地工作区通过 `prism/projects` 访问同级的研究目录；作者名录和共享文献位于 `informations/`。[架构（英文）](ARCHITECTURE.md) · [决策（英文）](DECISIONS.md) · [使用指南](docs/guide.zh-CN.md) · [高级用法](docs/reference.zh-CN.md)

## 模板目录

<!-- prism:template-count:start -->
- **20 套离线模板**：覆盖化学、生物信息学与综合期刊，按出版社分组查询；可选稿型由目录统一列出，模板资源随仓库提供。
<!-- prism:template-count:end -->

完整的模板、出版社与稿型列表见[模板目录](docs/templates.zh-CN.md)，也可运行 `prism templates` 查询。

每个模板的依赖、来源和许可见各模板说明。Prism 自有代码与模板采用 [MIT License](LICENSE)。

## 维护

运行 `scripts/test.sh --quick` 做快速检查，运行 `scripts/test.sh --full` 验证完整工具链。[开发指南（英文）](docs/development.md) · [变更记录](CHANGELOG.md)

## 语言

英文是代码和文档的主要语言。面向用户的指南保留简体中文译本（文件名以 `.zh-CN.md` 结尾），中英文内容不一致时以英文版为准；维护者和代理文档只提供英文。
