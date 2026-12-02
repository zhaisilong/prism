# 开发与验证

日常修改先运行 `scripts/test.sh --quick`：它不需要 TeX，检查模板目录、初始化、渲染、隐私和失败保护。快速测试的模块清单在 `tests/support/quick_suite.py`：新增测试模块时，在这里将其登记为快速或仅完整测试，并运行快速测试确认；包含真实编译的测试留在完整测试中。提交前运行 `scripts/test.sh --full`；这与 `python3 -B -m unittest discover -s tests -v` 一样执行完整测试，需要安装 LaTeX 和 PDF 工具。

共享实现位于 `scripts/lib/prism_latex/`：`catalog_definitions.py` 登记期刊及构建配置，`catalog.py` 负责查询；`note_parser.py` 与 `review_parser.py` 处理各自的输入和解析；`runtime.py` 管理构建和成果发布；`export_rules.py` 保存公开导出的路径及隐私规则。`notes.py`、`reviewer.py` 和 `templates.py` 保留既有调用入口。

新增模板时，维护模板资源和中文说明，登记模板、稿型、文档角色和依赖，再运行 `scripts/latex-templates.sh --validate`、`python3 -B scripts/sync-template-docs.py --write` 和完整测试。新增公开文件逐项加入 `scripts/public-export-files.txt`，使用 `python3 -B scripts/export-public-code.py --check` 审核；研究文件和本地作者信息不进入公开清单。

测试按 `catalog`（模板目录）、`journals`（期刊）、`workflows`（构建流程）、`security`（公开导出与安装）和 `core`（测试运行器）组织；共享辅助代码在 `tests/support/`，合成材料保留在 `tests/fixtures/`。
