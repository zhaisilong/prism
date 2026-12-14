"""Public identifiers. Hyphens delimit fields and underscores separate words."""
import re
from datetime import datetime

from .catalog import CATALOG

FIELD = r"[a-z0-9]+(?:_[a-z0-9]+)*"
REVIEW = re.compile(rf"({FIELD})-({FIELD})-r([1-9][0-9]*)")
NOTE = re.compile(rf"({FIELD})(?:-([0-9]{{8}}))?")
ASSET = re.compile(rf"(?:fig|tab)-s?[0-9]{{2,}}-{FIELD}")


def valid_note(stem):
    match = NOTE.fullmatch(stem)
    if not match:
        return False
    if match[2]:
        try:
            datetime.strptime(match[2], "%Y%m%d")
        except ValueError:
            return False
    return True


def template_name(alias, kind, version=None):
    version = version or CATALOG.templates[alias].version
    return f"{alias.replace('-', '_')}-{kind.replace('-', '_')}-{version}"


TEMPLATES = {
    template_name(alias, kind): (alias, kind)
    for alias, record in CATALOG.templates.items()
    for kind in record.article_types or (record.article_type,)
}
DEFAULTS = {name.rsplit("-", 1)[0]: name for name in TEMPLATES}


def select_template(name):
    pinned = DEFAULTS.get(name, name)
    if pinned not in TEMPLATES:
        raise ValueError(f"Unknown template or version: {name}. Run prism templates.")
    return TEMPLATES[pinned]


def parse_pinned(name):
    """Split a pinned name into alias, kind and version.

    The version may predate the registered one. Projects keep their own copy of
    the template files, so an older pin stays buildable after a registry update.
    """
    base, _, version = name.rpartition("-") if isinstance(name, str) else ("", "", "")
    if base not in DEFAULTS or not re.fullmatch(r"v[0-9]{8}", version):
        raise ValueError(f"Expected a registered journal-type-vYYYYMMDD template name: {name!r}")
    try:
        datetime.strptime(version, "v%Y%m%d")
    except ValueError as exc:
        raise ValueError(f"Invalid template date in {name}") from exc
    alias, kind = TEMPLATES[DEFAULTS[base]]
    return alias, kind, version


def template_drift(pinned):
    """Return a warning when a project pins a template date other than the registered one."""
    if not pinned:
        return None
    alias, kind, _ = parse_pinned(pinned)
    current = template_name(alias, kind)
    if current == pinned:
        return None
    return f"Project pins template {pinned}; this checkout registers {current}. Building with the project's own template files."
