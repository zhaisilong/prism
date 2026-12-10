# 变更记录

版本号取自根目录 `VERSION`（日期版本）；GitHub 标签与之对应。早先的逐版本记录已并入文档，当前行为以 [ARCHITECTURE](ARCHITECTURE.md)、[DECISIONS](DECISIONS.md) 和 `docs/` 为准。

## Unreleased

## v0.2.0 — 2026.12.10.1

- 单仓库、中文文档为主；代码与命令行保持英文；编译以英文为底、中文叠加。
- 每次构建在 PDF 旁生成 `*.build-info.json`；`latexmk` 默认禁用 shell escape；失败日志保存到 `~/.cache/prism/failures/`。
- 删除 `skills/*/scripts/` 下的兼容外壳和 `PRISM_LATEX_SKILLS_DIR`；`prism-build.sh` 不再记录本机绝对路径，并可定位与 `prism/` 同级的独立项目（旧脚本重新构建即刷新）；`build-info.json` 只记录字体文件名和编译实际读取的项目文件（来自 `latexmk -recorder`，未被引用的草稿不会出现），警告只记录类别和数量（不写原文，避免带出本机路径）。
- 新增 `--overfull-limit` 与 GitHub Actions（Python 3.9–3.13 快速测试，固定 TeX Live 完整测试）。
- 移除公开代码同步（导出脚本、逐文件白名单、相关测试和文档）以及空的 `.codex_rc`、过时的 `.gitignore` 条目。
- 删除 `templates.py` 兼容门面和 `skills/*/scripts/` 下的 Python 入口，三个根入口共用 `scripts/lib/prism_run.py`；README 与指南不再各存一份模板表，模板表只由目录生成到 `docs/templates.md`。
- 起始模板契约由整文件哈希改为文件名与关键元数据。
- 文档去重并合并：模板细节只在 `docs/templates/` 与模板目录中维护。
