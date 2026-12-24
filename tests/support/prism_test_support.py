"""Shared temporary environments and observable workflow checks."""

from __future__ import annotations

import contextlib
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / "scripts/latex-paper.sh"
RUNNER = ROOT / "scripts/lib/prism_run.py"
INTERMEDIATES = frozenset({".aux", ".bbl", ".bcf", ".blg", ".fdb_latexmk", ".fls",
                           ".log", ".out", ".spl", ".toc", ".lof", ".lot"})


def isolated_environment(temporary):
    env = os.environ.copy()
    env.update(TMPDIR=str(temporary), PYTHONDONTWRITEBYTECODE="1")
    for key in ("PRISM_PROJECT_DIR",):
        env.pop(key, None)
    return env


def inventory(directory):
    return {path.relative_to(directory).as_posix(): path.read_bytes()
            for path in directory.rglob("*") if path.is_file()}


def intermediates(directory):
    return sorted(path.relative_to(directory).as_posix() for path in directory.rglob("*")
                  if path.is_file() and path.suffix.lower() in INTERMEDIATES)


def pdf_text(pdf, mode="-layout"):
    return subprocess.run(["pdftotext", mode, str(pdf), "-"], capture_output=True,
                          text=True, check=True, timeout=30).stdout


def require_tex(case, resources=(), commands=("xelatex", "pdflatex", "latexmk", "bibtex", "kpsewhich", "pdftotext")):
    for command in commands:
        if not shutil.which(command):
            case.skipTest(f"Integration checks require {command}")
    for resource in resources:
        probe = subprocess.run(["kpsewhich", resource], capture_output=True, text=True, check=False)
        if probe.returncode or not probe.stdout.strip():
            case.skipTest(f"Integration checks require {resource}")


class TemplateSupport:
    """A test supplies its default alias; all fixtures remain synthetic."""

    default_template = "prism"

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="prism-template-test-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.env = isolated_environment(self.root)

    def cli(self, *arguments, env=None, timeout=180):
        command = [str(PAPER)] if env is None else [sys.executable, "-B", str(RUNNER), "paper"]
        return subprocess.run([*command, *map(str, arguments)], cwd=self.root,
                              env=self.env if env is None else env, capture_output=True,
                              text=True, check=False, timeout=timeout)

    def initialize(self, project, *, article_type=None, language="bilingual", force=False,
                   template=None, alias=None):
        from support import templates_api as templates
        with contextlib.redirect_stdout(io.StringIO()):
            templates.initialize(project, force, alias or template or self.default_template,
                                 language=language, article_type=article_type)

    def assert_missing_assets_keep_targets(self, template, article_type, relatives):
        """Each missing asset stops initialization before anything is backed up, replaced or created."""
        from support import templates_api as templates
        assets = self.root / f"{template} assets"
        shutil.copytree(templates.ASSET_DIR, assets)
        target = self.root / f"existing {template}"
        target.mkdir()
        (target / "keep.txt").write_text("synthetic author material")
        before = inventory(target)
        missing_parent = self.root / f"uncreated {template}" / "paper"
        for relative in relatives:
            with self.subTest(template=template, resource=relative):
                path = assets / relative
                content = path.read_bytes()
                path.unlink()
                try:
                    with mock.patch.object(templates, "ASSET_DIR", assets):
                        for destination, force in ((target, True), (missing_parent, False)):
                            with self.assertRaisesRegex(SystemExit, "missing"):
                                self.initialize(destination, template=template, article_type=article_type, force=force)
                    self.assertEqual(inventory(target), before)
                    self.assertFalse(list(self.root.glob(target.name + ".backup*")))
                    self.assertFalse(missing_parent.parent.exists())
                finally:
                    path.write_bytes(content)

    def assert_success(self, result, context=""):
        self.assertEqual(result.returncode, 0, context + "\n" + result.stdout + result.stderr)

    def inventory(self, directory):
        return inventory(directory)

    def assert_clean(self, directory):
        self.assertEqual(intermediates(directory), [])

    def text_of(self, pdf, mode="-layout"):
        return pdf_text(pdf, mode)


def install_fake_compiler(bin_dir):
    # The stub exercises CLI control flow and publication without requiring
    # TeX or rebuilding any user document. Real PDF smoke checks are separate.
    engine = bin_dir / "xelatex"
    engine.write_text(f"#!{sys.executable}\n", encoding="utf-8")
    engine.chmod(0o755)
    compiler = bin_dir / "latexmk"
    compiler.write_text(
        f"#!{sys.executable}\n"
        "import json, os, sys\n"
        "from pathlib import Path\n"
        "if any(arg in ('--version', '-v') for arg in sys.argv[1:]):\n"
        "    print('Latexmk, version: stub')\n"
        "    sys.exit(0)\n"
        "source = Path(sys.argv[-1])\n"
        "outdir = next((Path(arg.split('=', 1)[1]) for arg in sys.argv if arg.startswith('-outdir=')), Path.cwd())\n"
        "outdir.mkdir(parents=True, exist_ok=True)\n"
        "with open(os.environ['PRISM_TEST_LATEX_TRACE'], 'a', encoding='utf-8') as trace:\n"
        "    trace.write(json.dumps({'source': str(source), 'cwd': str(Path.cwd()), 'outdir': str(outdir), 'arguments': sys.argv[1:]}) + '\\n')\n"
        "(outdir / (source.stem + '.aux')).write_text('intermediate')\n"
        "mode = os.environ.get('PRISM_TEST_LATEX_MODE', 'success')\n"
        "if mode == 'failure' or (mode == 'editor-failure' and source.stem.endswith('_editor_notes')):\n"
        "    print('deliberate compiler failure')\n"
        "    sys.exit(42)\n"
        "log = 'Overfull \\\\hbox (5.0pt too wide)' if mode == 'strict-failure' else ''\n"
        "(outdir / (source.stem + '.log')).write_text(log)\n"
        "(outdir / (source.stem + '.pdf')).write_bytes(b'new PDF from stub')\n",
        encoding="utf-8",
    )
    compiler.chmod(0o755)


def separate_trash_filesystem():
    """Make renames into and out of trash/ fail as they do between filesystems."""
    import errno
    from unittest import mock

    rename = Path.rename

    def checked(source, target):
        if ("trash" in source.parts) != ("trash" in Path(target).parts):
            raise OSError(errno.EXDEV, "Invalid cross-device link", str(source))
        return rename(source, target)

    return mock.patch.object(Path, "rename", checked)


def saved_backup(path):
    """Find the backup for this test's unique temporary source."""
    import hashlib
    import os

    identity = hashlib.sha256(os.fsencode(path.resolve())).hexdigest()[:16]
    candidates = [folder / path.name for folder in (ROOT / "trash").glob(f"*-{identity}-*")]
    return max((item for item in candidates if item.exists()), key=lambda item: item.parent.stat().st_mtime_ns)
