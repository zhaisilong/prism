# 公开代码同步

公开仓库为 [zhaisilong/prism](https://github.com/zhaisilong/prism)，现已是唯一的代码仓库，研究数据留在本地。公开前先审计并导出一份不含 Git 历史的快照；`.gitignore` 不会从历史中删除文件，所以任何含研究资料的旧历史都不得并入。

## 审核与导出

```bash
python3 -B scripts/export-public-code.py --check
mkdir -p archives/示例日期
python3 -B scripts/export-public-code.py \
  --out archives/示例日期/public-code \
  --manifest archives/示例日期/public-export-manifest.json
```

输出目录与 manifest 文件都必须尚不存在，父目录需已存在。`scripts/public-export-files.txt` 逐项列出允许公开的文件，包括清单自身。新增维护文件须显式加入清单并审核；维护目录内有未列文件或清单文件缺失时，导出失败。清单只接受精确相对文件路径，不接受目录、通配符、重复项或越界路径。缓存等已有排除项继续忽略。

导出校验常规文件、大小、权限和 SHA-256；复制中源文件变化会中止。本地项目链接和资料目录均在公开清单之外。

发布涉及本地研究案例时，可重复使用 `--protect-file` 指定私有正文、文献、报告或数据文件；检查和导出均支持该参数：

```bash
python3 -B scripts/export-public-code.py --check \
  --protect-file PRIVATE_MAIN.tex \
  --protect-file PRIVATE_REFERENCES.bib
```

工具仅在内存中比较整文件 SHA-256，可拦截改名后的完整复制；不将私有文件路径、内容或哈希写入导出清单。保护文件必须为不经符号链接的常规文件，检查期间变化即中止。整文件哈希不能识别局部摘录、改写或重排，因此所有公开示例必须使用合成内容，并审核已允许文件的修改差异。私有预览、报告和保护文件参数记录均保留在临时目录或被忽略的 archives 中。

研究文件、archives、根目录 `.bib`、旧模板目录、机器配置、缓存和构建产物不导出。符号链接、嵌套 Git 元数据、意外二进制和敏感文本会阻止导出。扫描报告给出文件与规则，不回显凭证内容。扫描只能辅助检查，推送前仍需审阅文件清单和 diff。

维护的 demo `.tex/.bib` 与许可允许分发的 OUP、Science、Wiley 上游样式可以公开，保留来源、原始版权和许可。Nature `sn-jnl` 官方包仍只通过显式本地导入使用。模板内的演示 bibliography 可以公开；个人根 bibliography 不可公开。

上游版权中的必要邮箱只对代码内已审核的精确路径和 SHA-256 放行；改动字节、复制到其他路径或添加个人邮箱都会拒绝。凭证和个人路径扫描没有此例外。安装 skill 产生的本机路径、安装备份及研究内容不进入导出。

## 发布

从公开仓库的 main 检出代码，审阅变更与逐文件清单，执行完整测试和上面的导出检查。核对 Git 候选文件与审核快照后，以快进方式更新 main。不要合并任何含研究资料的旧仓库历史。

命令行版本取自 VERSION（上海日期），发布标签采用语义版本。v0.1.0 开启新版标签序列。在本地保存旧标签对象后，核对远端引用并原子发布标签变更。最后从发布标签检出并验证命令入口。
