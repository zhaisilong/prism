"""Stable repository paths shared by catalog, initialization and workflows."""
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[3]
ASSET_DIR = PROJECT_DIR / "skills" / "paper-latex" / "assets"
METADATA_NAME = "prism-template.json"


def backup_path(source: Path) -> Path:
    """Reserve a private directory per backup without clobbering another project."""
    import hashlib
    import os
    import tempfile
    from datetime import datetime, timezone

    trash = PROJECT_DIR / "trash"
    if trash.is_symlink():
        raise OSError("Refusing to store backups through a trash symlink")
    trash.mkdir(mode=0o700, exist_ok=True)
    identity = hashlib.sha256(os.fsencode(source.parent.resolve() / source.name)).hexdigest()[:16]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return Path(tempfile.mkdtemp(prefix=f"{stamp}-{identity}-", dir=trash)) / source.name
