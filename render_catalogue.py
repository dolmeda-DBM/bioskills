#!/usr/bin/env python3
"""Render the BioSkills catalogue as offline, static HTML pages.

The renderer deliberately has no network or JavaScript dependency.  It accepts
an already-loaded catalogue so callers can keep validation and provenance in
``bioskills.py``.
"""

from base64 import b64encode
from collections import defaultdict
from html import escape
from pathlib import Path
import re

DISCLAIMER = (
    "BioSkills only collects references to third-party skills and MCP servers. "
    "We have not evaluated or validated these tools. "
    "Inclusion does not imply endorsement. "
    "You use these tools at your own risk and are responsible for any consequences."
)


# Keep the labels local: the renderer can be imported by small static-site
# checks without requiring a particular version of bioskills.py.
_KIND_LABELS = {
    "analysis": "Analysis",
    "database": "Database",
    "planning": "Planning",
    "mcp-server": "MCP server",
    "visualization": "Visualization",
}
_AREA_LABELS = {
    "bulk-rna-seq": "Bulk RNA-seq",
    "clinical-research": "Clinical research",
    "cytometry": "Cytometry",
    "genomics": "Genomics",
    "imaging": "Imaging",
    "literature": "Literature",
    "proteomics": "Proteomics",
    "research-methods": "Research methods",
    "single-cell-rna-seq": "Single-cell RNA-seq",
    "spatial-transcriptomics": "Spatial transcriptomics",
    "statistics": "Statistics",
}

_CSS = """
:root { color-scheme: light; font-family: system-ui, sans-serif; line-height: 1.5; }
body { color: #17212a; background: #fff; margin: 0; }
header, main, footer { max-width: 72rem; margin: 0 auto; padding: 1rem; }
header { border-bottom: 1px solid #ccd5dc; }
h1 { margin: 0 0 .35rem; font-size: clamp(1.6rem, 3vw, 2.3rem); }
h2 { margin-top: 2rem; border-bottom: 2px solid #ccd5dc; padding-bottom: .25rem; }
h3 { margin-bottom: .25rem; }
a { color: #216b68; }
a:hover { color: #922f35; }
a:focus-visible { outline: 3px solid #f59e0b; outline-offset: 2px; }
nav ul, .index, .areas { display: flex; flex-wrap: wrap; gap: .45rem .9rem; list-style: none; padding: 0; }
nav a, .index a { display: inline-block; padding: .2rem .45rem; }
.summary { color: #405261; }
.group { margin: 1.5rem 0 2.25rem; }
.group > h2 { scroll-margin-top: 1rem; }
.card { border: 1px solid #cbd5e1; border-radius: .45rem; margin: .75rem 0; padding: .8rem 1rem; scroll-margin-top: 1rem; }
.card h3 { font-size: 1.1rem; overflow-wrap: anywhere; }
summary { cursor: pointer; color: #216b68; }
dt { font-weight: 600; }
dd { margin: 0 0 .4rem; overflow-wrap: anywhere; }
.card p { margin: .35rem 0 .6rem; }
.meta { color: #52616b; font-size: .92rem; }
.badge { background: #eef4f7; border-radius: 999px; display: inline-block; margin: .12rem .25rem .12rem 0; padding: .08rem .5rem; }
.badge a { text-decoration: none; }
.source-link { font-weight: 500; }
.area-index { border: 1px solid #cbd5e1; border-radius: .45rem; margin: 1.5rem 0; padding: .25rem 1rem 1rem; }
.area-index h2 { margin-top: 1rem; }
footer { border-top: 1px solid #ccd5dc; color: #52616b; font-size: .9rem; margin-top: 2rem; }
""".strip()


def _text(value):
    """Return escaped text, including safe handling of non-string values."""
    return escape(str(value), quote=True)


def _slug(value):
    """Make a deterministic fragment identifier from a catalogue identifier."""
    result = re.sub(r"[^A-Za-z0-9._-]+", "-", str(value)).strip("-")
    return result or "entry"


def _label(value, known):
    """Use the catalogue's editorial label, with a readable generic fallback."""
    value = str(value)
    if value in known:
        return known[value]
    return value.replace("-", " ").replace("_", " ").title()


def _tags(values, known, *, area=False, area_targets=None):
    bits = []
    for value in values:
        label = _text(_label(value, known))
        if area and area_targets is not None:
            target = area_targets.get(str(value))
            if target:
                bits.append(f'<span class="badge"><a href="#{_text(target)}">{label}</a></span>')
                continue
        bits.append(f'<span class="badge">{label}</span>')
    return " ".join(bits)


def reference_labels(references):
    for i, url in enumerate(references, 1):
        if len(references) > 1:
            label = f"Link {i}"
        elif url.startswith("https://github.com/"):
            label = "Repository"
        else:
            label = "ClawBio link"
        yield label, url


def _reference_links(row):
    links = []
    for label, reference in reference_labels(row.get("references", [])):
        href = _text(reference)
        links.append(f'<a href="{href}">{label}</a>')
    return " · ".join(links)


def _card(row, *, card_id, area_targets=None, category_labels=None):
    name = _text(row.get("name", row.get("id", "Unnamed resource")))
    description = row.get("description", "")
    description_html = f"<p>{_text(description)}</p>" if description else ""
    areas = _tags(row.get("areas", []), _AREA_LABELS, area=True, area_targets=area_targets)
    kinds = _tags(row.get("kinds", []), _KIND_LABELS)
    categories = _tags(row.get("categories", []), category_labels or {})
    metadata = []
    if categories:
        metadata.append(f"<span>Categories: {categories}</span>")
    if areas:
        metadata.append(f"<span>Areas: {areas}</span>")
    if kinds:
        metadata.append(f"<span>Types: {kinds}</span>")
    detail = []
    for field in ("inputs", "outputs", "software", "execution", "requirements", "license", "keywords"):
        if not row.get(field):
            continue
        label = "Skill licence" if field == "license" else field.title()
        value = row[field] if field == "license" else "; ".join(row[field])
        detail.append(f"<dt>{label}</dt><dd>{_text(value)}</dd>")
    extra = ("<details><summary>Skill details</summary><dl>" + "".join(detail)
             + "</dl></details>") if detail else ""
    references = _reference_links(row)
    if references:
        metadata.append(f"<span>{references}</span>")
    return (
        f'<article class="card" id="{_text(card_id)}">'
        f"<h3>{name}</h3>"
        f"{description_html}{extra}"
        f'<p class="meta">{"<br>".join(metadata)}</p>'
        "</article>"
    )


def _svg_uri(filename):
    """Keep branding available when a single HTML file is saved offline."""
    svg = (Path(__file__).parent / "assets" / filename).read_bytes()
    return "data:image/svg+xml;base64," + b64encode(svg).decode("ascii")


def _page(title, intro, contents):
    """Build a complete standalone HTML document with inline styling only."""
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_text(title)}</title>
<link rel="icon" type="image/svg+xml" href="{_svg_uri('favicon.svg')}">
<style>{_CSS}</style>
</head>
<body>
<header>
<img src="{_svg_uri('bioskills.svg')}" width="182" alt="BioSkills">
<h1>{_text(title.removeprefix('BioSkills ').capitalize())}</h1>
<p class="summary">{_text(intro)}</p>
<p role="note"><strong>Disclaimer.</strong> {_text(DISCLAIMER)}</p>
<nav aria-label="Catalogue views">
<ul>
<li><a href="by-source.html">By source</a></li>
<li><a href="by-type.html">By category</a></li>
</ul>
</nav>
</header>
<main>
{contents}
</main>
<footer><p>Offline view of the BioSkills reference catalogue. Links open the original sources.</p></footer>
</body>
</html>
'''


def _source_page(data):
    entries = sorted(data.get("entries", []), key=lambda row: str(row.get("id", row.get("name", ""))))
    by_source = defaultdict(list)
    for row in entries:
        by_source[str(row.get("source", "unknown"))].append(row)

    source_index = []
    sections = []
    for source_id in sorted(by_source):
        source = data.get("sources", {}).get(source_id, {})
        label = source.get("label", source_id)
        anchor = f"source-{_slug(source_id)}"
        source_index.append(f'<li><a href="#{_text(anchor)}">{_text(label)}</a> ({len(by_source[source_id])})</li>')
        source_link = ""
        if source.get("url"):
            source_link = f' · <a class="source-link" href="{_text(source["url"])}">Source</a>'
        stars = getattr(data, "stars", {"stars": {}})["stars"].get(source_id)
        if stars is not None:
            source_link += f" · {stars:,} GitHub stars"
        checked = source.get("checked_at", "")
        checked_text = f" · checked { _text(str(checked)[:10]) }" if checked else ""
        cards = "\n".join(
            _card(
                row,
                card_id=f"entry-{_slug(row.get('id', row.get('name', 'resource')))}",
                category_labels=getattr(data, "category_labels", {}),
            )
            for row in by_source[source_id]
        )
        sections.append(
            f'<section class="group" id="{_text(anchor)}">'
            f"<h2>{_text(label)} <span class=\"meta\">({len(by_source[source_id])})</span></h2>"
            f'<p class="meta">{source_link}{checked_text}</p>{cards}</section>'
        )

    contents = (
        f'<section aria-labelledby="source-index"><h2 id="source-index">Sources</h2>'
        f'<ul class="index">{"".join(source_index)}</ul></section>'
        + "\n".join(sections)
    )
    return _page(
        "BioSkills catalogue by source",
        f"{len(entries)} references grouped by their original source.",
        contents,
    )


def _type_page(data):
    """Render the historical by-type path as a category view.

    ``by-type`` is retained as a stable URL, but category metadata is the only
    grouping used once it is present.  The legacy fallback is useful while an
    older checkout is being migrated.
    """
    entries = sorted(data.get("entries", []), key=lambda row: str(row.get("id", row.get("name", ""))))
    category_labels = getattr(data, "category_labels", data.get("categories", {}))
    if category_labels:
        groups = defaultdict(list)
        for row in entries:
            for category in row.get("categories", []):
                groups[str(category)].append(row)
        known = category_labels
        prefix = "category-"
        heading = "Categories"
        intro = f"{len(entries)} references grouped by category."
    else:
        # Compatibility for catalogues created before category metadata.
        groups = defaultdict(list)
        for row in entries:
            for kind in row.get("kinds", []):
                groups[str(kind)].append(row)
        known = _KIND_LABELS
        prefix = "type-"
        heading = "Resource types"
        intro = f"{len(entries)} references grouped by resource type."

    group_index = []
    sections = []
    for group in sorted(groups):
        label = _label(group, known)
        anchor = f"{prefix}{_slug(group)}"
        group_index.append(f'<li><a href="#{_text(anchor)}">{_text(label)}</a> ({len(groups[group])})</li>')
        cards = "\n".join(
            _card(
                row,
                card_id=f"entry-{_slug(row.get('id', row.get('name', 'resource')))}-{_slug(group)}",
                category_labels=category_labels,
            )
            for row in groups[group]
        )
        sections.append(
            f'<section class="group" id="{_text(anchor)}">'
            f"<h2>{_text(label)} <span class=\"meta\">({len(groups[group])})</span></h2>{cards}</section>"
        )
    contents = (
        f'<section aria-labelledby="group-index"><h2 id="group-index">{heading}</h2>'
        f'<ul class="index">{"".join(group_index)}</ul></section>'
        + "\n".join(sections)
    )
    return _page("BioSkills catalogue by category", intro, contents)


def render_pages(data):
    """Return the two generated page contents keyed by their relative paths."""
    return {
        Path("docs") / "by-source.html": _source_page(data),
        Path("docs") / "by-type.html": _type_page(data),
    }


def sync_pages(data, root, write=False):
    """Generate or verify the static catalogue pages below ``root``.

    With ``write=True`` the two files are created or replaced.  With the
    default ``write=False`` they are checked byte-for-byte, which lets a
    catalogue validation command detect stale generated documentation.
    Returns the expected relative paths.
    """
    root = Path(root)
    pages = render_pages(data)
    for relative, expected in pages.items():
        path = root / relative
        if write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(expected, encoding="utf-8")
        else:
            try:
                actual = path.read_text(encoding="utf-8")
            except OSError as error:
                raise ValueError(f"generated page is missing: {relative}") from error
            if actual != expected:
                raise ValueError(f"generated page is out of date: {relative}; run python3 bioskills.py sync-readme")
    return tuple(pages)
