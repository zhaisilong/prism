"""Execute explicit LaTeX jobs and publish explicit artifacts.

Rendering and destination selection belong to the workflow adapters. Compilation
never publishes files; a batch is published only after every job has succeeded.
"""

from __future__ import annotations

import datetime as dt
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Mapping, Sequence

from .build_support import DEFAULT_OVERFULL_LIMIT, enforce_strict, latexmk_command, warning_summary


@dataclass(frozen=True)
class BuildJob:
    engine: str
    tex_input: str
    cwd: Path
    output_dir: Path
    env: Mapping[str, str] | None = None
    strict: bool = False
    compile_log: Path | None = None
    failure_context: str | None = None
    tail_lines: int = 80
    outdir_argument: bool = False
    failure_log: Path | None = None  # 编译失败时保存完整输出的位置
    overfull_limit: float = DEFAULT_OVERFULL_LIMIT

    def __post_init__(self) -> None:
        if not self.tex_input or self.tail_lines < 1:
            raise ValueError("构建需要 TeX 输入文件和正的日志尾部行数。")
        if self.env is not None:
            object.__setattr__(self, "env", MappingProxyType(dict(self.env)))


@dataclass(frozen=True)
class BuildResult:
    pdf: Path
    log: str
    stdout: str
    warnings: tuple[str, ...]


def execute_build(job: BuildJob) -> BuildResult:
    """Compile one task and validate its result, without publishing anything."""
    result = subprocess.run(
        latexmk_command(
            job.engine, job.tex_input,
            job.output_dir if job.outdir_argument else None,
        ),
        cwd=job.cwd,
        env=job.env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    if job.compile_log is not None:
        job.compile_log.write_text(result.stdout, encoding="utf-8")
    if result.returncode:
        tail = "\n".join(result.stdout.splitlines()[-job.tail_lines:])
        context = job.failure_context or str(job.cwd / job.tex_input)
        saved = ""
        if job.failure_log is not None:
            try:
                job.failure_log.parent.mkdir(parents=True, exist_ok=True)
                job.failure_log.write_text(result.stdout, encoding="utf-8")
                saved = f"\n完整日志已保存：{job.failure_log}"
            except OSError:
                pass
        raise SystemExit(f"LaTeX 编译失败：{context}\n{tail}{saved}")
    pdf = job.output_dir / f"{Path(job.tex_input).stem}.pdf"
    if not pdf.is_file():
        raise SystemExit(f"LaTeX 已结束，但未生成 {pdf}")
    log_path = pdf.with_suffix(".log")
    try:
        log = log_path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        raise SystemExit(f"无法读取 LaTeX 日志：{log_path}") from exc
    if job.strict:
        enforce_strict(log, job.overfull_limit)
    return BuildResult(pdf, log, result.stdout, tuple(warning_summary(log)))


class Workspace:
    """Own temporary build directories while retaining explicitly chosen ones."""

    def __init__(self, prefix: str, path: Path | None = None, *, keep: bool = False):
        self.managed = path is None
        self.keep = keep
        self.path = (
            Path(tempfile.mkdtemp(prefix=prefix))
            if self.managed else path.expanduser().resolve()
        )
        self.path.mkdir(parents=True, exist_ok=True)

    def __enter__(self) -> "Workspace":
        return self

    def __exit__(self, *exc_info) -> None:
        if self.managed and not self.keep:
            shutil.rmtree(self.path, ignore_errors=True)


@dataclass(frozen=True)
class Artifact:
    source: Path
    destination: Path


def _staging_file(destination: Path) -> Path:
    fd, filename = tempfile.mkstemp(
        prefix=f".{destination.name}.", suffix=".tmp", dir=destination.parent,
    )
    os.close(fd)
    return Path(filename)


def publish_artifacts(artifacts: Sequence[Artifact]) -> None:
    """Publish only named files, restoring old outputs if a replacement fails.

    Files and backups are staged beside each destination before any replacement.
    This protects ordinary I/O failures; it is not a cross-filesystem crash
    transaction. If rollback itself fails, its backup is retained for recovery.
    """
    batch = tuple(artifacts)
    destinations = [Path(os.path.abspath(item.destination)) for item in batch]
    if len(set(destinations)) != len(destinations):
        raise ValueError("Artifact destinations must be distinct.")
    sources = [Path(os.path.abspath(item.source)) for item in batch]
    if any(source in destinations for source in sources):
        raise ValueError("Published outputs must not replace artifact sources.")
    for source, destination in zip(sources, destinations):
        if not source.is_file():
            raise ValueError("Every artifact source must be an existing file.")
        if destination.exists() and not destination.is_file() and not destination.is_symlink():
            raise ValueError("An artifact destination must be a file path.")

    staged: list[Path] = []
    backups: list[Path | None] = []
    installed: list[int] = []
    retained: set[Path] = set()
    try:
        for source, destination in zip(sources, destinations):
            destination.parent.mkdir(parents=True, exist_ok=True)
            stage = _staging_file(destination)
            staged.append(stage)
            shutil.copy2(source, stage)
            backup = None
            if os.path.lexists(destination):
                backup = _staging_file(destination)
                backups.append(backup)
                # Preserve a destination symlink itself, including a dangling
                # link, rather than copying the data at its target.
                if destination.is_symlink():
                    backup.unlink()
                shutil.copy2(destination, backup, follow_symlinks=False)
            else:
                backups.append(None)
        for index, (stage, destination) in enumerate(zip(staged, destinations)):
            os.replace(stage, destination)
            installed.append(index)
    except BaseException as original:
        rollback_errors = []
        for index in reversed(installed):
            destination, backup = destinations[index], backups[index]
            try:
                if backup is None:
                    destination.unlink(missing_ok=True)
                else:
                    os.replace(backup, destination)
            except OSError:
                if backup is not None:
                    retained.add(backup)
                rollback_errors.append(str(destination))
        if rollback_errors:
            raise RuntimeError(
                "Artifact publication failed and some outputs could not be restored; "
                "recovery backups were retained beside: " + ", ".join(rollback_errors)
            ) from original
        raise
    finally:
        for temporary in (*staged, *(path for path in backups if path is not None)):
            if temporary not in retained:
                temporary.unlink(missing_ok=True)


def build_info_path(pdf_destination: Path) -> Path:
    """PDF 旁的构建溯源文件路径。"""
    return pdf_destination.with_name(f"{pdf_destination.stem}.build-info.json")


FAILURE_LOGS_KEPT = 20


def failure_log_dir() -> Path:
    """失败日志目录：PRISM_FAILURE_LOG_DIR，否则 $XDG_CACHE_HOME/prism/failures。

    日志不写入源目录或输出目录，以保持项目目录整洁。
    """
    explicit = os.environ.get("PRISM_FAILURE_LOG_DIR")
    if explicit:
        return Path(explicit).expanduser()
    cache = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(cache) / "prism" / "failures"


def failure_log_path(pdf_destination: Path) -> Path:
    """编译失败时完整日志的保存位置，文件名带时间戳；只保留最近若干份。"""
    directory = failure_log_dir()
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    try:
        old = sorted(directory.glob("*.log"), key=lambda path: path.stat().st_mtime)
        for path in old[: max(0, len(old) - FAILURE_LOGS_KEPT + 1)]:
            path.unlink(missing_ok=True)
    except OSError:
        pass
    return directory / f"{pdf_destination.stem}-{stamp}.log"
