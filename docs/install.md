# Installing LaTeX and Prism

**English** · [简体中文](install.zh-CN.md)

Install TeX Live for your operating system. The full distribution includes mixed Chinese–English support and the common journal packages; downloading and installing it takes several GB of disk space. Prism also needs Python 3.9+, Git and `latexmk`.

## macOS

1. Download and install the full MacTeX from the [official MacTeX download page](https://www.tug.org/mactex/mactex-download.html).
2. Open a new terminal and check:

   ```bash
   python3 --version
   xelatex --version
   latexmk --version
   ```

MacTeX configures `/Library/TeX/texbin`. If the terminal cannot find the commands, open a new terminal first; if that does not help, run `export PATH="/Library/TeX/texbin:$PATH"` in the current terminal. BasicTeX is a minimal distribution and may need Chinese fonts and journal packages installed separately, so the full MacTeX is recommended for first use.

## Linux

Use the command for your distribution. Installation needs administrator rights and downloads the full TeX Live.

**Ubuntu / Debian:**

```bash
sudo apt update
sudo apt install python3 git texlive-full latexmk
```

**Fedora:**

```bash
sudo dnf install python3 git texlive-scheme-full latexmk
```

**Arch Linux:**

```bash
sudo pacman -S python git texlive-meta texlive-langchinese
```

On Arch, `texlive-meta` includes `latexmk`, and Chinese support needs the separate `texlive-langchinese` package. On other Linux distributions, follow the [official TeX Live installation instructions](https://tug.org/texlive/) to install the full distribution, and add the `bin` directory the installer reports to your `PATH`. Distribution repositories may ship an older TeX Live; if the dependency check still reports missing packages or engine features, use a newer distribution release or the official TeX Live.

## Install Prism and check dependencies

```bash
git clone https://github.com/zhaisilong/prism.git
cd prism
python3 scripts/install-paper-skill.py
scripts/latex-paper.sh --check-deps --template nature
```

The installer step is optional: it registers the `paper-latex` skill for coding agents such as Codex (see [Advanced usage](reference.md#6-installing-and-updating-paper-latex)). The last command lists anything that is missing. New papers use XeLaTeX by default for mixed Chinese–English text, and the templates themselves need no network access. A full TeX installation does not include the official Nature `sn-jnl` template package; you only need to supply its local ZIP if you choose the official variant, as described in [Advanced usage](reference.md).

When you're ready, follow the [three-step guide](guide.md) to create and compile a paper. If a compiler, Chinese font or journal package is missing, run `--check-deps` to see the exact names and install them through your current TeX distribution's package manager. Don't mix your system package manager with `tlmgr` from a separate TeX Live installation. If a build fails, the error message points to the saved log, which you can hand to Codex or another coding agent to diagnose.

Installation commands and package names follow the official package information for [Debian](https://packages.debian.org/stable/texlive-full), [Fedora](https://packages.fedoraproject.org/pkgs/texlive/texlive-scheme-full/) and [Arch Linux](https://archlinux.org/packages/extra/any/texlive-meta/).
