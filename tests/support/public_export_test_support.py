from __future__ import annotations

import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "export-public-code.py"
SPEC = importlib.util.spec_from_file_location("prism_public_export", SCRIPT)
EXPORT = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = EXPORT
SPEC.loader.exec_module(EXPORT)


class PublicExportSupport:
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.source = self.root / "source"
        self.source.mkdir()
        self.reviewed = {EXPORT.PUBLIC_FILE_LIST}
        self.write("README.md", "# Portable workflow\n")
        self.write("LICENSE", "MIT attribution retained.\n")
        self.write("projects/.gitkeep", "")
        self.output = self.root / "public snapshot"
        self.manifest = self.root / "inventory.json"

    def approve(self, *paths):
        self.reviewed.update(paths)
        listing = self.source / EXPORT.PUBLIC_FILE_LIST
        listing.parent.mkdir(parents=True, exist_ok=True)
        listing.write_text("\n".join(sorted(self.reviewed)) + "\n", encoding="utf-8")

    def write(self, relative, content, *, reviewed=True):
        path = self.source / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        parts = Path(relative).parts
        generated = (any(part in EXPORT.CACHE_DIRS | EXPORT.METADATA_NAMES for part in parts)
                     or path.suffix in EXPORT.GENERATED_SUFFIXES or path.name == ".DS_Store"
                     or path.name.endswith((".run.xml", ".synctex.gz")))
        if (reviewed and not generated and (relative in EXPORT.ROOT_FILES
                or relative == "projects/.gitkeep" or parts[0] in EXPORT.SOURCE_DIRS)):
            self.approve(relative)
        return path

    def run_cli(self, *options):
        return subprocess.run([sys.executable, "-B", str(SCRIPT), "--source", str(self.source), *map(str, options)],
                              text=True, capture_output=True, check=False, timeout=20)
