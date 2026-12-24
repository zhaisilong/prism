"""Stable repository paths shared by catalog, initialization and workflows."""
import errno
import shutil
import sys
import tempfile
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[3]
ASSET_DIR = PROJECT_DIR / "skills" / "paper-latex" / "assets"
METADATA_NAME = "prism-template.json"


def backup_path(source: Path) -> Path:
    """Reserve a private directory per backup without clobbering another project."""
    import hashlib
    import os
    from datetime import datetime, timezone

    trash = PROJECT_DIR / "trash"
    if trash.is_symlink():
        raise OSError("Refusing to store backups through a trash symlink")
    trash.mkdir(mode=0o700, exist_ok=True)
    identity = hashlib.sha256(os.fsencode(source.parent.resolve() / source.name)).hexdigest()[:16]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return Path(tempfile.mkdtemp(prefix=f"{stamp}-{identity}-", dir=trash)) / source.name


def move_directory(source: Path, destination: Path) -> None:
    """Move a directory, also to another filesystem, where a rename is impossible.

    One complete copy exists at every step, and a failed copy leaves the source in place.
    """
    try:
        source.rename(destination)
        return
    except OSError as exc:
        if exc.errno != errno.EXDEV:
            raise
    if destination.exists():
        raise FileExistsError(errno.EEXIST, "Destination already exists", str(destination))
    # Set the source aside first, so that nothing can edit it by name during the copy.
    holder = Path(tempfile.mkdtemp(prefix=f".{source.name}.prism-move-", dir=source.parent))
    aside = holder / source.name
    try:
        source.rename(aside)
        shutil.copytree(aside, destination, symlinks=True)
    except BaseException:
        shutil.rmtree(destination, ignore_errors=True)
        if aside.exists():
            aside.rename(source)
        holder.rmdir()
        raise
    shutil.rmtree(holder, ignore_errors=True)
    if holder.exists():
        print(f"Warning: Copied to {destination}, but could not remove {holder}", file=sys.stderr)
