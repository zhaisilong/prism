"""Review identity, ownership and coordinated publication."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil

from .names import FIELD, REVIEW
from .paths import backup_path
from .provenance import sha256_file
from .review_parser import ReviewInputError
from .runtime import Artifact, build_info_path, publish_artifacts


def review_name(source, report):
    match = REVIEW.fullmatch(source.stem)
    if match:
        report.journal_short = report.journal_short or match[1].upper()
        report.short_title = report.short_title or match[2]
        report.review_round = report.review_round or match[3]
    fields = []
    for label, value in (("--journal-short", report.journal_short), ("--short-title", report.short_title)):
        field = re.sub(r"\s+", "_", value.lower())
        if not re.fullmatch(FIELD, field):
            raise ReviewInputError(f"Supply {label} using English words separated by underscores.")
        fields.append(field)
    if not re.fullmatch(r"[1-9][0-9]*", report.review_round):
        raise ReviewInputError("Supply a positive review round with --round or Review Round.")
    return "-".join([*fields, "r" + report.review_round])


def destinations(source, basename, args):
    directory = args.outdir.expanduser().resolve() if args.outdir else source.parent
    author = args.out.expanduser().absolute() if args.out else directory / f"{basename}-author.pdf"
    if args.no_compile:
        author = author.with_suffix(".tex")
    elif author.suffix != ".pdf":
        raise SystemExit("Expected a .pdf output path.")
    author = author.parent.resolve() / author.name
    editor = author.with_name(author.stem.removesuffix("-author") + "-editor" + author.suffix)
    if source in (author, editor) or author == editor:
        raise SystemExit("Review output paths must be distinct from the source and each other.")
    return author, editor


def review_owner(source, directory):
    """Identify the source relative to the output directory so moving both keeps ownership."""
    relative = os.path.relpath(Path(source).resolve(), Path(directory).resolve())
    return hashlib.sha256(os.fsencode(Path(relative).as_posix())).hexdigest()


CONFLICT_HELP = (
    "Keep the existing files and .prism records together. "
    "Rebuild with --outdir pointing to an empty directory and omit --out."
)


def check_outputs(source, identity, author, editor):
    directory = author.parent / ".prism"
    manifest = directory / (author.name + ".json")
    if directory.is_symlink() or manifest.is_symlink():
        raise SystemExit(f"Refusing linked review metadata. {CONFLICT_HELP}")
    owner = review_owner(source, author.parent)
    # Records written before v0.5.1 hashed the absolute source path.
    accepted = {owner, hashlib.sha256(os.fsencode(source)).hexdigest()}
    state = {"owner": owner, "identity": identity, "outputs": {}}
    if manifest.exists():
        try:
            previous = json.loads(manifest.read_text())
            if previous["owner"] not in accepted or previous["identity"] != identity or not isinstance(previous["outputs"], dict):
                raise ValueError
            state = {**previous, "owner": owner}
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise SystemExit(
                "Review destination belongs to another source or round, or its record is invalid. "
                f"Record: {manifest}. {CONFLICT_HELP}"
            ) from exc
    paths = [author, editor]
    if author.suffix == ".pdf":
        paths.append(build_info_path(author))
    for path in paths:
        if path.is_symlink() or (path.exists() and (
                not path.is_file() or state["outputs"].get(path.name) != sha256_file(path))):
            raise SystemExit(f"Refusing to replace an unmanaged or modified review output: {path}. {CONFLICT_HELP}")
    return manifest, state


def publish_review(source, identity, artifacts, editor):
    author = artifacts[0].destination
    author.parent.mkdir(parents=True, exist_ok=True)
    # Serialize checks and publication across processes, including overlapping explicit names.
    fd = os.open(author.parent, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        manifest, state = check_outputs(source, identity, author, editor)
        state["outputs"] = {a.destination.name: sha256_file(a.source) for a in artifacts}
        record = artifacts[0].source.parent / "ownership.json"
        record.write_text(json.dumps(state, indent=2) + "\n")
        manifest.parent.mkdir(mode=0o700, exist_ok=True)
        retired = None
        if editor.name not in state["outputs"] and editor.exists():
            retired = backup_path(editor)
            shutil.move(editor, retired)
        try:
            publish_artifacts([*artifacts, Artifact(record, manifest)])
        except BaseException:
            if retired:
                shutil.move(retired, editor)
            raise
        if retired:
            print(f"Retired previous editor copy: {retired}")
    finally:
        os.close(fd)
