# 开发与验证

```bash
scripts/test.sh --quick   # 不需要 TeX：模板目录、初始化、渲染、隐私、失败保护
scripts/test.sh --full    # 完整测试，需要 LaTeX 和 PDF 工具；提交前运行
```

CI（`.github/workflows/test.yml`）在 Python 3.9 到 3.13 上跑快速测试，并在固定的 TeX Live 容器中跑完整测试。

- **测试分组：** `catalog`（模板目录）、`journals`（期刊）、`workflows`（构建流程）、`security`（技能安装）、`core`（测试运行器）；共享辅助代码在 `tests/support/`，合成材料在 `tests/fixtures/`。
- **登记新测试模块：** 在 `tests/support/quick_suite.py` 把它登记为快速或仅完整测试；含真实编译的测试留在完整测试里。
- **新增模板：** 按[模板注册与兼容性](template-registry.md)的维护步骤操作，并运行 `scripts/latex-templates.sh --validate` 与 `python3 -B scripts/sync-template-docs.py --write`。
- **约定：** 代码、`--help` 和报错用英文，文档用中文；每次实质变更更新 `CHANGELOG.md` 与 `VERSION`（二者的一致性由测试保证）。
