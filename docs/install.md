# Installing LaTeX and Prism

**English** · [简体中文](install.zh-CN.md)

Install TeX Live for your operating system. The full distribution includes mixed Chinese–English support and the common journal packages; downloading and installing it takes several GB of disk space. Prism also needs Python 3.13.x, Git and `latexmk`.

## macOS

1. Download and install the full MacTeX from the [official MacTeX download page](https://www.tug.org/mactex/mactex-download.html).
2. Open a new terminal and check:

   ```bash
   python3.13 --version
   xelatex --version
   latexmk --version
   ```

MacTeX configures `/Library/TeX/texbin`. If the terminal cannot find the commands, open a new terminal first; if that does not help, run `export PATH="/Library/TeX/texbin:$PATH"` in the current terminal. BasicTeX is a minimal distribution and may need Chinese fonts and journal packages installed separately, so the full MacTeX is recommended for first use.

## Linux

Use the command for your distribution. Installation needs administrator rights and downloads the full TeX Live.

**Ubuntu / Debian:**

```bash
sudo apt update
sudo apt install git texlive-full latexmk
```

**Fedora:**

```bash
sudo dnf install git texlive-scheme-full latexmk
```

**Arch Linux:**

```bash
sudo pacman -S git texlive-meta texlive-langchinese
```

On Arch, `texlive-meta` includes `latexmk`, and Chinese support needs the separate `texlive-langchinese` package. On other Linux distributions, follow the [official TeX Live installation instructions](https://tug.org/texlive/) to install the full distribution, and add the `bin` directory the installer reports to your `PATH`. Distribution repositories may ship an older TeX Live; if the dependency check still reports missing packages or engine features, use a newer distribution release or the official TeX Live.

## Install Prism and check dependencies

```bash
git clone https://github.com/zhaisilong/prism.git
cd prism
uv sync --locked --python 3.13 --extra pdf
export PATH="$PWD/scripts:$PATH"
prism --version
prism templates --validate
```

Install `uv` first. Prism requires Python 3.13.x. The locked environment includes `python-docx`. The PDF extra installs `pypdf`. You can omit the extra if you have `pdftotext`. To keep the command available across sessions, link `scripts/prism` into a personal directory on `PATH`.

The three optional Codex entries use the checkout directly. The installer keeps previous entries in `trash/skills/`.

```bash
for skill in notes-latex reviewer-latex paper-latex; do
  .venv/bin/python scripts/install-paper-skill.py --skill "$skill"
done
```

Follow the [user guide](guide.md) to create a paper. Run `prism doctor PAPER_DIR` to check local dependencies. Journals default to XeLaTeX. See [Advanced usage](reference.md) to import a local official Nature ZIP.
