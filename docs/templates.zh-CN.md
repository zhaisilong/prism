# 论文模板选型与来源

[English](templates.md) · **简体中文**

按投稿目标选择模板，再阅读对应的详细说明。Prism 版本与上游版本分别记录；可初始化表示已提供写作与构建支持，投稿要求仍以期刊当前指南为准。字数、提案和提交规则由维护者核对并记录，不由严格编译自动认证。

模板名使用 `期刊简称-稿型-vYYYYMMDD`。字段内部用下划线，例如 `nature_methods-resource-v20261214`。省略日期时使用默认版本。旧脚本和各期刊指南中的历史别名仍可通过原脚本使用。

```bash
prism templates
prism templates --show advanced_science-review
prism templates --show advanced_science-review --json
```

## 可直接初始化

<!-- prism:template-catalog:start -->
| 指南 | 期刊 / 用途 | 出版社 | 模板名称 |
| --- | --- | --- | --- |
| [`science_advances`](templates/science-advances.zh-CN.md) | Science Advances | AAAS | `science_advances-research-v20261214` |
| [`chemrev`](templates/chemrev.zh-CN.md) | Chemical Reviews | ACS | `chemrev-review-v20261214` |
| [`jcim`](templates/jcim.zh-CN.md) | Journal of Chemical Information and Modeling | ACS | `jcim-research-v20261214` |
| [`jmc`](templates/jmc.zh-CN.md) | Journal of Medicinal Chemistry | ACS | `jmc-research-v20261214`、`jmc-perspective-v20261214` |
| [`jacs`](templates/jacs.zh-CN.md) | Journal of the American Chemical Society | ACS | `jacs-research-v20261214` |
| [`ddt`](templates/ddt.zh-CN.md) | Drug Discovery Today | Elsevier | `ddt-review-v20261214` |
| [`dyes`](templates/dyes.zh-CN.md) | Dyes and Pigments | Elsevier | `dyes-research-v20261214`、`dyes-review-v20261214` |
| [`ejmc`](templates/ejmc.zh-CN.md) | European Journal of Medicinal Chemistry | Elsevier | `ejmc-research-v20261214`、`ejmc-review-v20261214` |
| [`bioinformatics`](templates/bioinformatics.zh-CN.md) | Bioinformatics | Oxford University Press | `bioinformatics-original-v20261214` |
| [`bib`](templates/bib.zh-CN.md) | Briefings in Bioinformatics | Oxford University Press | `bib-manuscript-v20261214` |
| [`nar`](templates/nar.zh-CN.md) | Nucleic Acids Research | Oxford University Press | `nar-research-v20261214`、`nar-database-v20261214`、`nar-web_server-v20261214` |
| [`rsc_advances`](templates/rsc-advances.zh-CN.md) | RSC Advances | Royal Society of Chemistry | `rsc_advances-research-v20261214`、`rsc_advances-review-v20261214` |
| [`jcheminformatics`](templates/jcheminformatics.zh-CN.md) | Journal of Cheminformatics | Springer Nature | `jcheminformatics-research-v20261214` |
| [`nature`](templates/nature.zh-CN.md) | Nature | Springer Nature | `nature-research-v20261214` |
| [`nature_communications`](templates/nature-communications.zh-CN.md) | Nature Communications | Springer Nature | `nature_communications-research-v20261214` |
| [`nmi`](templates/nmi.zh-CN.md) | Nature Machine Intelligence | Springer Nature | `nmi-article-v20261214`、`nmi-analysis-v20261214`、`nmi-review-v20261214` |
| [`nature_methods`](templates/nature-methods.zh-CN.md) | Nature Methods | Springer Nature | `nature_methods-article-v20261214`、`nature_methods-resource-v20261214`、`nature_methods-analysis-v20261214` |
| [`advanced_science`](templates/advanced-science.zh-CN.md) | Advanced Science | Wiley-VCH | `advanced_science-research-v20261214`、`advanced_science-review-v20261214`、`advanced_science-perspective-v20261214` |
| [`angew`](templates/angew.zh-CN.md) | Angewandte Chemie International Edition | Wiley-VCH | `angew-research-v20261214`、`angew-communication-v20261214`、`angew-review-v20261214`、`angew-minireview-v20261214` |
| [`prism`](templates/prism.zh-CN.md) | Prism | 通用 | `prism-manuscript-v20261214` |
<!-- prism:template-catalog:end -->

全部默认模板离线初始化，默认支持中文和中英混排；期刊模板使用 XeLaTeX，通用 `prism` 也支持 LuaLaTeX。创建期刊项目时可用 `--language english` 选择 pdfLaTeX；这不翻译文字，也不转换已有项目。参考文献目前使用英文条目。

期刊草稿以英文稿结构和版式为基础，中文支持仅补充中文字体，不叠加 Prism 通用英文与数学排版。各模板均附合成 `examples.tex`；Science Advances 在 `main.tex` 中合并补充材料，其余模板提供独立 `supplementary.tex`。独立材料和示例使用 `--no-build-script` 保留主文重建入口。

各期刊的来源、稿型、写作范围和人工投稿提示，都在上表链接的模板说明里，这里不重复。

## 其他高质量官方模板

以下为精选参考入口，本版本没有将它们注册为可初始化选项，也没有承诺在 Prism 中完成编译验证。

| 家族 | 适合场景 | 来源与注意事项 |
| --- | --- | --- |
| Elsevier `elsarticle` / CAS | Elsevier 期刊，含单双栏结构 | [elsarticle](https://ctan.org/pkg/elsarticle)、[CAS](https://ctan.org/pkg/els-cas-templates)；LPPL。按目标期刊选择 class，不自动替换现有稿件 |
| IEEEtran | 工程、电子、计算机期刊与会议 | [官方 CTAN 包](https://ctan.org/pkg/ieeetran)；LPPL。采用目标 venue 指定配置，稳定版本的更新时间不代表使用价值低 |
| ACM `acmart` | ACM 期刊与会议 | [官方 CTAN 包](https://ctan.org/pkg/acmart)；LPPL。生产稿使用正式发布版，格式参数由 venue 决定 |
| REVTeX | APS / AIP 等物理论文 | [APS 官方入口](https://journals.aps.org/revtex)、[CTAN](https://ctan.org/pkg/revtex)；LPPL。保留 class 的引用与版式规则 |

模板质量以官方来源、许可清晰、数学与图表能力和可重建性判断，不只看成刊视觉效果。接入更多模板时先在临时目录验证，再标记为支持；不从历史研究目录回收未知版本的第三方文件。

## 维护上游版本

原创 demo 与上游文件分开维护。`skills/paper-latex/assets/upstream/manifest.json` 记录逐文件来源、版本、大小及 SHA-256；LICENSE 和 NOTICE 随所需文件复制到新项目。上游文件不适用 Prism 的 MIT 许可。

更新时由维护者从官方来源取得新版本，检查许可，保留原字节和署名，更新 manifest 及已审核版权文件的导出哈希，再运行测试、严格编译并检查页面后随 Prism 发布。用户创建或编译项目时不自动检查或下载更新。官方示例图和 PDF 不进入仓库；生成的论文也不会随模板升级被改写。

模板字段、分层和新增模板步骤见[维护说明](template-registry.md)（英文）。
