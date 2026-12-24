"""Review source extraction and confidentiality-aware parsing."""
from __future__ import annotations
import argparse
import re
import shutil
import subprocess
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from . import markdown

SECTION_ALIASES = {
    "overall": {
        "overall",
        "overall assessment",
        "overall comment",
        "overall comments",
        "general comment",
        "general comments",
        "summary",
        "comments to author",
        "comments to authors",
    },
    "major": {
        "major",
        "major concern",
        "major concerns",
        "major comment",
        "major comments",
        "major issue",
        "major issues",
        "major revision concern",
        "major revision concerns",
        "critical concern",
        "critical concerns",
    },
    "minor": {
        "minor",
        "minor concern",
        "minor concerns",
        "minor comment",
        "minor comments",
        "minor issue",
        "minor issues",
    },
    "notes": {
        "note",
        "notes",
        "note to editor",
        "notes to editor",
        "confidential comment",
        "confidential comments",
        "confidential comments to editor",
        "confidential notes to editor",
        "confidential notes to the editor",
        "confidential comments to the editor",
        "confidential notes",
        "confidential comment to editor",
        "confidential",
        "private",
        "private comment to editor",
        "private comments to editor",
        "comment to editor",
        "comments to editor",
        "editor only",
        "for editor only",
        "for the editor only",
        "editor note",
        "editor notes",
    },
}

CHINESE_SECTION_ALIASES = {
    "overall": {
        "总体意见", "總體意見", "总体评价", "總體評價", "总体评述", "總體評述",
        "总体评估", "總體評估", "总体评论", "總體評論", "整体意见", "整體意見",
        "整体评价", "整體評價", "综合意见", "綜合意見", "综合评价", "綜合評價",
        "一般意见", "一般意見", "审稿意见", "審稿意見", "给作者的意见", "給作者的意見",
        "作者意见", "作者意見",
    },
    "major": {
        "主要问题", "主要問題", "主要意见", "主要意見", "主要关切", "主要關切",
        "重要问题", "重要問題", "重大问题", "重大問題", "重大意见", "重大意見",
        "关键问题", "關鍵問題",
    },
    "minor": {
        "次要问题", "次要問題", "次要意见", "次要意見", "小问题", "小問題",
        "其他问题", "其他問題",
    },
    "notes": {
        "给编辑的保密意见", "給編輯的保密意見", "给编辑的保密评论", "給編輯的保密評論",
        "给编辑的私密意见", "給編輯的私密意見", "给编辑的意见", "給編輯的意見",
        "致编辑的意见", "致編輯的意見", "致编辑保密意见", "致編輯保密意見",
        "编辑保密意见", "編輯保密意見", "编辑专属意见", "編輯專屬意見",
        "保密意见", "保密意見", "保密评论", "保密評論", "编辑备注", "編輯備註",
        "保密", "机密", "機密", "私密", "私密意见", "私密意見", "编辑意见", "編輯意見",
        "仅编辑可见", "僅編輯可見", "仅供编辑", "僅供編輯", "仅供编辑的意见", "僅供編輯的意見",
        "给编辑的机密意见", "給編輯的機密意見", "机密意见", "機密意見",
        "给编者的意见", "給編者的意見", "致编者的意见", "致編者的意見",
        "给编者的保密意见", "給編者的保密意見", "致编者的保密意见", "致編者的保密意見",
        "给主编的意见", "給主編的意見", "给主编的保密意见", "給主編的保密意見",
    },
}

LABEL_ALIASES = {
    "journal": "journal",
    "journal abbreviation": "journal_short",
    "journal short": "journal_short",
    "journal short name": "journal_short",
    "review round": "review_round",
    "round": "review_round",
    "short title": "short_title",
    "review id": "review_id",
    "reviewer id": "review_id",
    "review number": "review_id",
    "manuscript number": "review_id",
    "manuscript id": "review_id",
    "ms number": "review_id",
    "paper title": "title",
    "manuscript title": "title",
    "manuscript": "title",
    "title": "title",
    "decision": "decision",
    "recommendation": "decision",
}

CHINESE_LABEL_ALIASES = {
    "journal": {"期刊", "期刊名称", "期刊名稱", "期刊名"},
    "journal_short": {"期刊简称", "期刊簡稱", "期刊缩写", "期刊縮寫", "期刊简写", "期刊簡寫"},
    "review_round": {"审稿轮次", "審稿輪次", "轮次", "輪次"},
    "short_title": {"英文短题", "英文短題", "短标题", "短標題"},
    "review_id": {"稿件编号", "稿件編號", "稿件号码", "稿件號碼", "稿件id", "论文编号", "論文編號", "稿号", "稿號", "审稿编号", "審稿編號"},
    "title": {"论文题目", "論文題目", "论文标题", "論文標題", "稿件标题", "稿件標題", "题目", "題目", "标题", "標題"},
    "decision": {"审稿建议", "審稿建議", "审稿决定", "審稿決定", "处理建议", "處理建議", "处理意见", "處理意見", "建议", "建議"},
}

DEFAULT_TEXT = {
    "overall": r"\textit{No overall comments provided.}",
    "major": r"\textit{No major concerns specified.}",
    "minor": r"\textit{No minor concerns specified.}",
}

JOURNAL_SHORT_NAMES = {
    "npj science of food": "npj Sci Food",
}

class ReviewInputError(SystemExit):
    """A draft that was read as a review but lacks clear review structure."""


@dataclass
class ReviewPoint:
    text: str
    body: list[str] = field(default_factory=list)
    is_heading: bool = False


@dataclass
class Report:
    journal: str = "Journal not specified"
    journal_short: str = ""
    short_title: str = ""
    review_round: str = ""
    title: str = "Untitled manuscript"
    decision: str = "Not specified"
    sections: dict[str, list[str]] = field(
        default_factory=lambda: {"overall": [], "major": [], "minor": [], "notes": []}
    )


def read_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".md", ".txt", ".tex"}:
        return markdown.read_text(path)
    if suffix == ".docx":
        from .review_docx import read_docx  # it builds on this module

        return read_docx(path)
    if suffix == ".pdf":
        return read_pdf(path)
    raise SystemExit(f"Unsupported input type: {suffix}. Use .md, .txt, .docx, or text-based .pdf.")


def read_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        pdftotext = shutil.which("pdftotext")
        if not pdftotext:
            raise SystemExit(
                "PDF input requires either the optional pypdf package or the pdftotext command. "
                "Scanned PDFs are not supported."
            )
        result = subprocess.run(
            [pdftotext, str(path), "-"], capture_output=True, text=True, check=False
        )
        if result.returncode != 0:
            raise SystemExit(f"pdftotext failed for {path}: {result.stderr.strip()}")
        text = result.stdout.strip()
    else:
        reader = PdfReader(str(path))
        text = "\n\n".join((page.extract_text() or "") for page in reader.pages).strip()
    if not text:
        raise SystemExit("No extractable text found in PDF. OCR/scanned PDFs are not supported by this skill.")
    return text


def normalize_space(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()


def clean_markdown_heading(line: str) -> str:
    line = line.strip()
    line = re.sub(r"^#{1,6}\s*", "", line)
    # One span only: "**A** differs from **B**" is a sentence.
    line = re.sub(r"^\*\*((?:(?!\*\*).)+)\*\*$", r"\1", line)
    line = re.sub(r"^__((?:(?!__).)+)__$", r"\1", line)
    return line.strip()


def clean_content_line(line: str) -> str:
    line = line.rstrip()
    leading = line[: len(line) - len(line.lstrip())]
    content = clean_markdown_heading(line.lstrip())
    return f"{leading}{content}" if content else ""


def content_line(line: str) -> str:
    """Keep the Markdown of a content line, and accept headings without a space after the marks."""
    return re.sub(r"^(\s*)(#{2,6}|#(?!\d))(?=[^\s#])", r"\1\2 ", line.rstrip())


def trim_blank_lines(lines: list[str]) -> list[str]:
    trimmed = list(lines)
    while trimmed and not trimmed[0].strip():
        trimmed.pop(0)
    while trimmed and not trimmed[-1].strip():
        trimmed.pop()
    return trimmed


def normalize_key(text: str) -> str:
    text = clean_markdown_heading(text).lower()
    text = re.sub(r"^\s*(section\s+)?[a-z]?\d+(\.\d+)*[.)]?\s+", "", text)
    text = re.sub(r"^\s*[ivxlcdm]+[.)]\s+", "", text)
    text = text.strip(" :-–—\t")
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def normalize_chinese_label(text: str) -> str:
    text = unicodedata.normalize("NFKC", clean_markdown_heading(text)).casefold()
    text = re.sub(r"^\s*(?:[一二三四五六七八九十]+[、.)]|\d+(?:\.\d+)*[、.)])\s*", "", text)
    return re.sub(r"\s+", "", text.strip(" :：-–—\t"))


def label_parts(text: str) -> list[str]:
    normalized = unicodedata.normalize("NFKC", clean_markdown_heading(text))
    # Parentheses and slashes commonly carry an English translation.
    return [normalized, *re.split(r"[()/|]+", normalized)]


def classify_heading(line: str) -> str | None:
    matched: set[str] = set()
    for part in label_parts(line):
        key = normalize_key(part)
        chinese_key = normalize_chinese_label(part)
        for section, aliases in SECTION_ALIASES.items():
            if key in aliases or chinese_key in CHINESE_SECTION_ALIASES[section]:
                matched.add(section)
    if len(matched) > 1:
        raise ReviewInputError(f'Ambiguous review section heading: "{line.strip()[:80]}". Use one recognized section heading.')
    return next(iter(matched), None)


def split_label_value(line: str) -> tuple[str, str] | None:
    raw = clean_markdown_heading(line)
    raw = re.sub(r"^\*\*(.+?)[：:]\*\*\s*(.*)$", r"\1: \2", raw)
    match = re.match(r"^([^:：]{1,80}?)[：:]\s*(.*)$", raw)
    return (match.group(1).strip(), match.group(2).strip()) if match else None


CONFIDENTIAL_CLUE = re.compile(
    r"保密|机密|機密|私密|不公开|不公開|(?:(?:仅|僅|只)(?:供|给|給)?(?:主编|主編|编辑|編輯|编者|編者))"
    r"|(?:编辑|編輯|编者|編者).{0,15}(?:专属|專屬|内部|內部)"
    r"|^(?:给|給|致)(?:主编|主編|编辑|編輯|编者|編者)"
    r"|\bconfidential\b|\bprivate\b|\beditor[ -]?only\b|\b(?:for |to )(?:the )?editor\b",
    re.IGNORECASE,
)


# Private or unpublished data is an ordinary topic of a review. Only phrases that
# name such data and nothing else are exempt, so a doubtful label still stops.
PRIVATE_DATA = re.compile(
    r"\bprivate\s+(?:(?:held-?out|hold-?out|in-house|internal|external|industrial|pharma(?:ceutical)?|clinical|patient"
    r"|academic|chemical|compound|molecular|ligand|protein|binding|affinity|assay|screening|test(?:ing)?|train(?:ing)?"
    r"|validation|evaluation|benchmark|github)\s+){0,3}"
    r"(?:data|datasets?|databases?|sets?|splits?|leaderboards?|benchmarks?|librar(?:y|ies)|compounds?|molecules?|ligands?"
    r"|assays?|cohorts?|collections?|corpus|repositor(?:y|ies)|repos?|servers?|cloud|hospitals?|compan(?:y|ies)|sector|code)"
    r"(?:\s+(?:results?|performance|scores?|accuracy|metrics|size))?(?=\s*(?:\(|$))"
    r"|^(?:(?:数据|數據|代码|代碼|源码|源碼|模型|权重|權重|(?:测试|測試|验证|驗證|训练|訓練)?集|化合物库|化合物庫)|[和与與及、])+(?:均|都|尚|仍|并|並)?不公[开開]$"
    r"|^不公[开開]的?(?:数据|數據|代码|代碼|模型|化合物库|化合物庫|(?:测试|測試|验证|驗證|训练|訓練|数据|數據)集)$",
    re.IGNORECASE,
)
ENUMERATOR = re.compile(
    r"^(?:[-*+]\s+)?(?:\(?(?:\d+(?:\.\d+)*|[一二三四五六七八九十]+|[ivx]+|[a-z])\s*[.、)]|\d+(?:\.\d+)+(?=\s))?\s*",
    re.IGNORECASE,
)


def unrecognized_confidential_label(line: str, label: str | None = None) -> bool:
    raw = line.strip()
    content = unicodedata.normalize("NFKC", label if label is not None else clean_markdown_heading(raw))
    content = clean_markdown_heading(ENUMERATOR.sub("", content))
    if not CONFIDENTIAL_CLUE.search(PRIVATE_DATA.sub("", content)):
        return False
    if label is not None or re.match(r"^#{1,6}\s*", raw) or re.fullmatch(r"(?:\*\*|__).+(?:\*\*|__)", raw):
        return True
    # Match section-like plain headings and labels, but do not treat an
    # ordinary sentence mentioning editors or confidentiality as a heading.
    if re.match(r"^(?:给|給|致)(?:编者|編者)", content) and len(content) <= 80 and not re.search(r"[。.!！？?]$", content):
        return True
    return bool(len(content) <= 80 and not re.search(r"[。.!！？?]$", content) and re.match(
        r"^(?:保密|机密|機密|私密|(?:给|給|致)(?:主编|主編|编辑|編輯)(?:的|之)?(?:其他|补充|補充|特殊|额外|額外|内部|內部)?(?:意见|意見|建议|建議|反馈|反饋|备注|備註|评论|評論|说明|說明|评语|評語|信件|信函)$|(?:给|給|致)(?:主编|主編|编辑|編輯).{0,20}(?:保密|机密|機密|私密|专属|專屬|内部|內部)|(?:编辑|編輯)(?:专属|專屬|保密|机密|機密|私密|内部|內部)|(?:仅|僅|只)(?:供|给|給)?(?:主编|主編|编辑|編輯)|(?:confidential|private)\s+(?:notes?|comments?|remarks?|feedback|editor)|editor(?:ial)?\s+(?:confidential|private|only|notes?|comments?|remarks?|feedback))",
        content, re.IGNORECASE,
    ))


def is_decision_label(label: str) -> bool:
    return any(
        LABEL_ALIASES.get(normalize_key(part)) == "decision"
        or normalize_chinese_label(part) in CHINESE_LABEL_ALIASES["decision"]
        for part in label_parts(label)
    )


# "Recommendation" and "建议" also label advice in ordinary notes. They mark a
# review only when they introduce a verdict on a manuscript.
SHARED_DECISION_LABELS = {"recommendation", "建议", "建議"}
VERDICT_CLUE = re.compile(
    r"accept|reject|declin|revis|resubmi|publi(?:sh|ca)|suitable|manuscript|journal|editor"
    r"|接收|接受|录用|錄用|拒|退稿|退修|大修|小修|修改|修订|修訂|返修|发表|發表|稿|期刊|编辑|編輯|编者|編者|主编|主編",
    re.IGNORECASE,
)


def is_shared_decision_label(label: str) -> bool:
    parts = [part for part in label_parts(label)[1:] if part.strip()]
    return all(
        normalize_key(part) in SHARED_DECISION_LABELS or normalize_chinese_label(part) in SHARED_DECISION_LABELS
        for part in parts
    )


def has_private_review_label(line: str, following: str = "") -> bool:
    """Route explicit private labels, even ambiguous ones, through the review parser.

    ``following`` is the next nonblank line, which holds the value of a bare heading.
    """
    pair = split_label_value(line)
    label = pair[0] if pair else line
    if unrecognized_confidential_label(line, label if pair else None):
        return True
    if is_decision_label(label):
        value = pair[1] if pair and pair[1].strip(" *_") else following
        return not is_shared_decision_label(label) or bool(VERDICT_CLUE.search(value))
    # Bare Note and Notes are common in ordinary notes. All other editor
    # aliases are audience-specific, including plain text and inline labels.
    for part in label_parts(label):
        key = normalize_key(part)
        if key in SECTION_ALIASES["notes"] and key not in {"note", "notes"}:
            return True
        if normalize_chinese_label(part) in CHINESE_SECTION_ALIASES["notes"]:
            return True
    return False


def is_structural_line(line: str) -> bool:
    """Whether the parser reads this line as a heading or label rather than as content."""
    pair = split_label_value(line)
    label = pair[0] if pair else line
    try:
        return bool(classify_heading(label) or is_decision_label(label)
                    or has_private_review_label(line) or parse_metadata_line(line))
    except ReviewInputError:
        return True


def parse_metadata_line(line: str) -> tuple[str, str] | None:
    pair = split_label_value(line)
    if pair is None or not pair[1]:
        return None
    label, raw_value = pair
    fields: set[str] = set()
    for part in label_parts(label):
        field = LABEL_ALIASES.get(normalize_key(part))
        if field:
            fields.add(field)
        chinese_key = normalize_chinese_label(part)
        fields.update(name for name, aliases in CHINESE_LABEL_ALIASES.items() if chinese_key in aliases)
    if len(fields) > 1:
        raise ReviewInputError("Ambiguous metadata label. Put each field on its own line.")
    if not fields:
        return None
    value = normalize_space(raw_value.strip(" *"))
    return next(iter(fields)), value


def parse_report(text: str) -> Report:
    report = Report()
    current = "overall"
    header = True
    lines = text.splitlines()
    fenced = 0  # index after the current fenced block, whose lines stay as written

    for index, source_line in enumerate(lines):
        stripped = source_line.strip()
        if index >= fenced and markdown.FENCE.match(source_line):
            fenced = markdown.fence_end(lines, index)[0]
        raw_line = source_line.rstrip() if index < fenced else content_line(source_line)
        if not stripped:
            if report.sections[current] and report.sections[current][-1] != "":
                report.sections[current].append("")
            continue

        pair = split_label_value(stripped)
        label = pair[0] if pair else stripped
        section = classify_heading(label)
        # Check the audience before metadata extraction: a label such as
        # "Title (confidential): ..." must not enter the author PDF as title.
        if section != "notes" and unrecognized_confidential_label(stripped, label if pair else None):
            raise ReviewInputError(
                f'Unrecognized confidential or editor-only heading or label: "{stripped[:80]}". '
                "Use a recognized editor-only section, or rephrase it if it is meant for the authors."
            )

        if current == "notes" and not (
            section == "overall" and not pair and (
                normalize_key(label) in ("comments to author", "comments to authors")
                or normalize_chinese_label(label) in ("给作者的意见", "給作者的意見")
            )
        ):
            report.sections["notes"].append(raw_line)
            continue

        if (section == "notes" and pair and pair[1].strip(" *_")
                and not stripped.startswith("#") and not has_private_review_label(stripped)):
            # "Note: ..." is often a remark to the authors. Reading it as an editor
            # section would drop every later comment from the author report.
            raise ReviewInputError(
                f'The audience of "{stripped[:80]}" is unclear. Use "Comments to Editor:" for a private '
                "comment, or rephrase it without the Note label for the authors."
            )

        metadata = parse_metadata_line(stripped)
        if not metadata and is_decision_label(label):
            current, header = "notes", False
            continue
        if metadata:
            if section == "notes":
                raise ReviewInputError("Ambiguous confidential metadata label; separate editor-only comments from public manuscript metadata before publishing.")
            field_name, value = metadata
            if header and field_name == "review_id":
                continue
            if not header or (field_name == "decision" and report.decision != "Not specified"):
                if field_name == "decision":
                    report.sections["notes"].append(raw_line)
                else:
                    report.sections[current].append(raw_line)
                continue
            if value and getattr(report, field_name) in {
                "",
                "Journal not specified",
                "Not specified",
                "Untitled manuscript",
            }:
                setattr(report, field_name, value)
            continue

        header = False
        if section:
            current = section
            if pair and pair[1]:
                report.sections[current].append(clean_content_line(pair[1]))
            continue

        report.sections[current].append(raw_line)

    trim_sections(report)
    return report


def trim_sections(report: Report) -> None:
    for key, lines in report.sections.items():
        while lines and not lines[0].strip():
            lines.pop(0)
        while lines and not lines[-1].strip():
            lines.pop()


def apply_overrides(report: Report, args: argparse.Namespace) -> None:
    for attr, value in {
        "journal": args.journal,
        "journal_short": args.journal_short,
        "review_round": args.review_round,
        "short_title": args.short_title,
        "title": args.title,
        "decision": args.decision,
    }.items():
        if value is not None:
            setattr(report, attr, value)
