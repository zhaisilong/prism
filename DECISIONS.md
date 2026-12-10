# 决策记录

## 单仓库与本地工作区

三个 LaTeX 工作流共享构建代码和版本，一起发布。研究项目和可复用的个人资料放在仓库旁边，支持独立备份。GitHub 标签从 v0.1.0 起，命令版本沿用上海日期（`VERSION`）。

## 语言约定

文档以中文为主、英文为辅；代码、注释、`--help`、命令行输出和报错一律英文。编译以英文字体和英文模板为底（TeX Gyre、期刊英文版式），中文通过 `prism-cjk.sty`（xeCJK 或 luatexja）叠加。中文稿翻译成英文时只需切换 `--language english`，结构不变；系统不做自动翻译。

## 可复现与最小信任

- 每次成功构建在 PDF 旁写 `<名称>.build-info.json`（引擎、latexmk、字体与源文件哈希），日后可还原环境。
- `latexmk` 默认 `-no-shell-escape`；开启必须显式传参。
- 构建在临时目录进行，成功后才发布；失败保留旧 PDF，完整日志写入缓存目录而不是项目目录。
- `prism-build.sh` 不记录本机绝对路径，按 `PRISM_PROJECT_DIR`、向上查找、同级 `prism/` 的顺序找仓库。

## 单一实现，不留兼容外壳

构建实现只在 `scripts/lib/prism_latex/`，由共用启动器 `scripts/lib/prism_run.py` 调用；`skills/` 下没有 Python 文件。不再维护向后兼容的外壳、`templates.py` 门面和覆盖变量。

## 移除公开代码同步

仓库已是唯一的公开代码仓库，研究数据留在仓库之外（`.gitignore` 保证），因此删除了 `export-public-code.py`、逐文件白名单和相关测试。提交前仍按 AGENTS 检查本地数据未被跟踪。
