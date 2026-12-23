"""Make repository Markdown work in the published docs portal.

The files in docs/ are read both on GitHub and through MkDocs. GitHub alerts
and links that leave docs/ only work on GitHub, so convert them at build time.
"""

import re

ALERT = re.compile(r"^> \[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\n((?:^>.*(?:\n|\Z))+)", re.MULTILINE)
ALERT_TYPES = {"IMPORTANT": "info", "CAUTION": "danger"}
OUTSIDE_LINK = re.compile(r"\]\(\.\./([^)\s]+)\)")


def _admonition(match: re.Match[str]) -> str:
    kind = match[1]
    body = "\n".join("    " + line[1:].removeprefix(" ") for line in match[2].splitlines())
    return f'!!! {ALERT_TYPES.get(kind, kind.lower())} "{kind.title()}"\n\n{body}\n'


def on_page_markdown(markdown: str, config, **_) -> str:
    markdown = ALERT.sub(_admonition, markdown)
    return OUTSIDE_LINK.sub(rf"]({config['repo_url'].rstrip('/')}/blob/main/\1)", markdown)
