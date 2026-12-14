"""Starter contracts: which files and metadata each template/type/language creates.

The fixture records file names and key metadata, not whole-file hashes, so editing
template prose does not require regenerating it. Regenerate after an intentional
change with: python3.13 -B tests/workflows/test_starter_contracts.py --write
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests/fixtures/starter-contracts.json"
sys.path.insert(0, str(ROOT / "scripts/lib"))
sys.path.insert(0, str(ROOT / "tests"))
from support import templates_api as templates  # noqa: E402


def starter_contract(key: str, root: Path) -> dict:
    alias, kind, language = key.split("/")
    target = root / alias / kind / language
    with contextlib.redirect_stdout(io.StringIO()):
        templates.initialize(target, False, alias, language=language,
                             article_type=None if kind == "default" else kind)
    metadata = json.loads((target / templates.METADATA_NAME).read_text(encoding="utf-8"))
    return {
        "files": sorted(p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_file()),
        "metadata": {k: metadata.get(k) for k in ("template", "template_id", "engine", "language", "article_type", "variant")},
    }


class StarterContractTests(unittest.TestCase):
    def test_starters_create_the_expected_files_and_metadata(self):
        expected = json.loads(FIXTURE.read_text(encoding="utf-8"))["projects"]
        with tempfile.TemporaryDirectory(prefix="prism-contracts-") as temporary:
            for key, contract in expected.items():
                with self.subTest(project=key):
                    self.assertEqual(starter_contract(key, Path(temporary)), contract)


def write_fixture() -> None:
    keys = list(json.loads(FIXTURE.read_text(encoding="utf-8"))["projects"])
    with tempfile.TemporaryDirectory(prefix="prism-contracts-") as temporary:
        projects = {key: starter_contract(key, Path(temporary)) for key in keys}
    FIXTURE.write_text(json.dumps({"schema_version": 2, "projects": projects}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if "--write" in sys.argv:
        write_fixture()
    else:
        unittest.main()
