# 审稿报告模板说明

用这份说明把已有的审稿意见对应到维护中的解析器。保留科学表述，并把仅编辑可见的意见与面向作者的输出分开。

## 元数据

元数据行由可识别的中文或英文标签、`:` 或 `：` 和取值组成，接受 Markdown 标题标记和常见的加粗标签格式。英文标签不区分大小写，双语标签也可识别：

| 字段 | 可识别的标签 |
| --- | --- |
| 期刊 | `Journal`、`期刊`、`期刊名称` |
| 页眉简称 | `Journal abbreviation`、`Journal short`、`Journal short name`、`期刊简称`、`期刊缩写` |
| 稿件或审稿编号 | `Review ID`、`Reviewer ID`、`Review number`、`Manuscript number`、`Manuscript ID`、`MS number`、`稿件编号`、`审稿编号` |
| 标题 | `Paper title`、`Manuscript title`、`Manuscript`、`Title`、`论文标题`、`稿件标题`、`标题` |
| 建议 | `Decision`、`Recommendation`、`建议`、`处理建议`、`审稿建议` |

取第一个非空的可识别值，命令行中显式给出的元数据选项优先于解析值。缺失字段保留明显的“未指定”占位符；不要编造期刊、标题、编号或建议。`--date` 独立于源文件元数据，设置印出的日期。

## 标题别名

- Overall：`Overall`、`Overall Assessment`、`Overall Comments`、`Summary`、`General Comments`、`Comments to Authors`、`总体评价`、`总体意见`、`给作者的意见`
- Major：`Major`、`Major Concerns`、`Major Comments`、`Major Issues`、`Major Revision Concerns`、`Critical Concerns`、`主要问题`、`主要意见`
- Minor：`Minor`、`Minor Concerns`、`Minor Comments`、`Minor Issues`、`次要问题`、`次要意见`
- 仅编辑可见：`Notes`、`Note to Editor`、`Notes to Editor`、`Confidential Comments`、`Confidential Comments to Editor`、`Editor Notes`、`给编辑的保密意见`、`致编辑保密意见`

匹配会忽略常见的标题标记和标点，也支持意见、关注点和问题的单数变体以及中英混合标题。无法识别的普通标题会留在当前章节，交付前请检查其位置。无法识别的保密或仅编辑可见标签，或有歧义的保密元数据，会使导出中止；修改这类标签前，先向用户确认其受众。特别注意，标题为 `Notes` 的部分属于保密的编辑材料。

Major 与 Minor 的条目编号连续。仅编辑可见的意见不会进入面向作者的报告，而是写入单独的 `_editor_notes` 文件。

## 输出

默认输出目录是输入文件所在目录。`--outdir` 选择其他最终输出目录，`--out` 覆盖作者版输出路径；配套的编辑意见使用该输出的文件名加 `_editor_notes`。

输入为 PDF 时，作者版默认文件名会加上 `_review`，以保护源 PDF。`--no-compile` 写出可长期保存的 TeX 而不是 PDF，不需要编译器；此模式下显式的 `--out` 路径后缀会改为 `.tex`。需要可移植的输出名时用 `--basename`，它只接受字母、数字、点、下划线和连字符，且以字母或数字开头。每次成功构建还会在 PDF 旁生成 `<名称>.build-info.json`，记录构建环境。

## 样式

当前模板使用单一强调色、清晰的元数据和无编号的章节标题。PDF 构建使用 XeLaTeX 或 LuaLaTeX 和 TeX Gyre 英文字体；出现中文时，再叠加 Fandol 字体和所选引擎的 CJK 宏包。DOCX 输入需要 `python-docx`，含文本层的 PDF 输入需要 `pypdf` 或 `pdftotext`；仅导出 TeX 时这些输入依赖同样适用。
