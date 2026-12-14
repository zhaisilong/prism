# 安装 LaTeX 与 Prism

[English](install.md) · **简体中文**

选择对应系统安装 TeX Live。完整发行版包含中英混排和常用期刊宏包，下载及安装需要数 GB 空间。Prism 还需要 Python 3.13.x、Git 和 `latexmk`。

## macOS

1. 从 [MacTeX 官方下载页](https://www.tug.org/mactex/mactex-download.html)下载并安装完整 MacTeX。
2. 安装后重新打开终端，检查：

   ```bash
   python3.13 --version
   xelatex --version
   latexmk --version
   ```

MacTeX 会配置 `/Library/TeX/texbin`。如果终端找不到命令，先重新打开终端；仍有问题时可在当前终端运行 `export PATH="/Library/TeX/texbin:$PATH"`。BasicTeX 是精简发行版，可能需要另行补装中文字体和期刊宏包；首次使用建议完整 MacTeX。

## Linux

选择与你的发行版对应的命令。安装需要管理员权限，并会下载完整 TeX Live。

**Ubuntu / Debian：**

```bash
sudo apt update
sudo apt install git texlive-full latexmk
```

**Fedora：**

```bash
sudo dnf install git texlive-scheme-full latexmk
```

**Arch Linux：**

```bash
sudo pacman -S git texlive-meta texlive-langchinese
```

Arch 的 `texlive-meta` 包含 `latexmk`，中文支持需要另外安装 `texlive-langchinese`。其他 Linux 可参照 [TeX Live 官方安装说明](https://tug.org/texlive/)安装完整发行版，并把安装程序提示的 `bin` 目录加入 `PATH`。发行版的软件源可能提供较旧的 TeX Live；若依赖检查仍缺少宏包或编译器功能，请使用较新的发行版或官方 TeX Live。

## 安装 Prism 并检查

```bash
git clone https://github.com/zhaisilong/prism.git
cd prism
uv sync --locked --python 3.13 --extra pdf
export PATH="$PWD/scripts:$PATH"
prism --version
prism templates --validate
```

仅支持 Python 3.13.x。先安装 `uv`。如需解读 DOCX，锁定环境包含 `python-docx`。`--extra pdf` 安装 `pypdf`，也可以改用 `pdftotext`。要持久使用命令，可将仓库的 `scripts/prism` 链接到 `PATH` 中的个人目录。

可按需安装三个 Skill。它们读取仓库里的指令和代码，原目录保存在仓库的 `trash/skills/`。

```bash
for skill in notes-latex reviewer-latex paper-latex; do
  .venv/bin/python scripts/install-paper-skill.py --skill "$skill"
done
```

按照[使用指南](guide.zh-CN.md)创建论文。运行 `prism doctor 项目目录` 检查本机依赖。期刊模板默认使用 XeLaTeX。Nature 官方版的本地 ZIP 导入见[高级用法](reference.zh-CN.md)。
