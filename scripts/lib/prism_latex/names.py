"""Public identifiers. Hyphens delimit fields and underscores separate words."""
import re

FIELD = r"[a-z0-9]+(?:_[a-z0-9]+)*"
REVIEW = re.compile(rf"({FIELD})-({FIELD})-r([1-9][0-9]*)")
