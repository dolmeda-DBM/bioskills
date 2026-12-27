#!/usr/bin/env python3
"""Local search and validation for the BioSkills catalogue."""

import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from http.client import HTTPException
import os
import tempfile
import time
from urllib.request import build_opener, HTTPRedirectHandler
import json
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parent


class CatalogData(dict):
    """Dictionary catalogue with non-serialised category labels."""

    def __init__(self, *args, categories=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.category_labels = categories or {}


BEGIN = "<!-- BEGIN SOURCE COUNTS -->"
END = "<!-- END SOURCE COUNTS -->"
DETAIL_FIELDS = ("keywords", "inputs", "outputs", "software", "requirements", "execution")
AREAS = {
    "pharmacology": "Pharmacology",
    "epigenomics": "Epigenomics",
    "neuroscience": "Neuroscience",
    "data-management": "Data management",
    "metabolomics": "Metabolomics",
    "bulk-rna-seq": "Bulk RNA-seq", "clinical-research": "Clinical research",
    "cytometry": "Cytometry", "genomics": "Genomics", "imaging": "Imaging",
    "literature": "Literature", "proteomics": "Proteomics",
    "research-methods": "Research methods", "single-cell-rna-seq": "Single-cell RNA-seq",
    "spatial-transcriptomics": "Spatial transcriptomics", "statistics": "Statistics",
}
KINDS = {
    "analysis": "Analysis",
    "database": "Database",
    "planning": "Planning",
    "mcp-server": "MCP server",
    "visualization": "Visualization",
}


SORTS = ("stars", "relevance")
NO_STARS = {"checked_at": None, "stars": {}}


def load_categories(path=None):
    """Load editorial category labels from the adjacent JSON file.

    The missing-file case keeps pre-category catalogues usable during upgrades.
    """
    path = Path(path or ROOT / "categories.json")
    if not path.exists():
        return {}
    labels = json.loads(path.read_text(encoding="utf-8"))
    return validate_categories(labels)


def validate_categories(labels):
    requirements(isinstance(labels, dict) and bool(labels), "invalid categories file")
    for slug, label in labels.items():
        requirements(isinstance(slug, str) and re.fullmatch(r"[a-z0-9-]+", slug)
                     and isinstance(label, str) and label == label.strip()
                     and bool(label) and all(c.isprintable() for c in label),
                     f"invalid category: {slug}")
    return labels


def normalize(value):
    return "".join(
        c for c in unicodedata.normalize("NFKD", value.casefold())
        if not unicodedata.combining(c)
    )


def requirements(ok, message):
    if not ok:
        raise ValueError(message)


def load_catalog(path):
    path = Path(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    data = validate_catalog(data, load_categories(path.parent / "categories.json"))
    data.stars = validate_stars(json.loads(read_file(path.parent, "stars.json")), data["sources"])
    return data


def validate_stars(value, sources):
    """GitHub stars of each source repository, kept outside the catalogue schema."""
    requirements(isinstance(value, dict) and set(value) == {"checked_at", "stars"}
                 and isinstance(value["stars"], dict), "invalid stars file")
    requirements(value["checked_at"] is None
                 or datetime.fromisoformat(value["checked_at"]).tzinfo is not None,
                 "missing stars date timezone")
    for sid, count in value["stars"].items():
        requirements(sid in sources and type(count) is int and count >= 0,
                     f"invalid stars: {sid}")
    return value


def validate_catalog(data, categories):
    requirements(set(data) == {"schema_version", "sources", "entries"}
                 and data["schema_version"] == 1, "invalid catalogue schema")
    sources, entries = data["sources"], data["entries"]
    has_categories = bool(categories) or any("categories" in row for row in entries)
    requirements(bool(sources) and bool(entries), "empty catalogue")
    for sid, source in sources.items():
        requirements(re.fullmatch(r"[a-z0-9-]+", sid)
                     and set(source) == {"label", "url", "checked_at"}, f"invalid source: {sid}")
        url = urlsplit(source["url"])
        requirements(url.scheme == "https" and url.hostname in {"github.com", "clawbio.ai"}
                     and url.netloc == url.hostname and not url.query and not url.fragment,
                     f"invalid source URL: {sid}")
        requirements(re.fullmatch(r"[a-zA-Z0-9 .-]+", source["label"])
                     and re.fullmatch(r"/[A-Za-z0-9_./-]+", url.path),
                     f"invalid source reference: {sid}")
        requirements(datetime.fromisoformat(source["checked_at"]).tzinfo is not None,
                     f"missing source date timezone: {sid}")
    seen = set()
    for row in entries:
        expected_fields = {"id", "source", "name", "revision", "areas", "kinds", "references",
                           "description"}
        if has_categories:
            expected_fields.add("categories")
        allowed = expected_fields.union(DETAIL_FIELDS, {"license"})
        requirements(expected_fields <= set(row) <= allowed, "invalid entry fields")
        key, sid, name = row["id"], row["source"], row["name"]
        for field in DETAIL_FIELDS:
            if field not in row:
                continue
            values = row[field]
            requirements(isinstance(values, list) and 1 <= len(values) <= 32
                         and all(isinstance(v, str) and v == v.strip() and v.isprintable()
                                 and 0 < len(v) <= 140 for v in values)
                         and len({v.casefold() for v in values}) == len(values),
                         f"invalid {field}: {key}")
        if "license" in row:
            value = row["license"]
            requirements(isinstance(value, str) and value == value.strip()
                         and value.isprintable() and 0 < len(value) <= 90,
                         f"invalid license: {key}")
        desc = row["description"]
        requirements(isinstance(desc, str) and desc == desc.strip() and 0 < len(desc) <= 180
                     and all(c.isprintable() for c in desc), f"invalid description: {key}")
        requirements(sid in sources and re.fullmatch(r"[a-zA-Z0-9_.-]+", name)
                     and key == f"{sid}:{name}" and key not in seen,
                     f"invalid or duplicate ID: {key}")
        requirements(re.fullmatch(r"(?:[a-f0-9]{40}|sha256:[a-f0-9]{64})", row["revision"]),
                     f"invalid source revision: {key}")
        source_url = sources[sid]["url"]
        refs = row["references"]
        requirements(isinstance(refs, list) and bool(refs) and len(refs) == len(set(refs)),
                     f"invalid references: {key}")
        if source_url.startswith("https://github.com/"):
            repo = "/".join(urlsplit(source_url).path.strip("/").split("/")[:2])
            prefix = f"https://github.com/{repo}/blob/{row['revision']}/"
            if "mcp-server" in row["kinds"]:
                if sid == "aris":
                    filename = "server.py" if name in ("llm-chat", "minimax-chat") else "README.md"
                    valid_server = (repo == "wanshuiyin/Auto-claude-code-research-in-sleep"
                                    and refs == [prefix + f"mcp-servers/{name}/{filename}"])
                elif (sid, repo, name) == ("spikelab", "braingeneers/SpikeLab", "spikelab-mcp"):
                    valid_server = refs == [prefix + "docs/source/guides/mcp_server.rst"]
                else:
                    valid_server = name == repo.split("/")[-1] and refs == [prefix + "README.md"]
                requirements(valid_server and re.fullmatch(r"[a-f0-9]{40}", row["revision"]),
                             f"unbound Git reference: {key}")
            elif sid == "adaptyv-bio":
                requirements(repo == "adaptyvbio/protein-design-skills" and len(refs) == 1
                             and refs[0].startswith(prefix)
                             and re.fullmatch(r"docs/skills[.]md[?]plain=1#L[1-9][0-9]*",
                                              refs[0][len(prefix):]),
                             f"unbound Git reference: {key}")
            elif sid == "idc":
                requirements(repo == "ImagingDataCommons/imaging-data-commons-skill"
                             and name == "imaging-data-commons" and refs == [prefix + "SKILL.md"],
                             f"unbound Git reference: {key}")
            elif ((sid, repo) in {
                    ("nvidia-bionemo", "NVIDIA-BioNeMo/bionemo-agent-toolkit"),
                    ("k-dense-drug-discovery", "K-Dense-AI/drug-discovery-agent-skills"),
                    }
                    and len(refs) == 1 and refs[0].startswith(prefix + "README.md?")):
                requirements(re.fullmatch(r"README[.]md[?]plain=1#L[1-9][0-9]*",
                                          refs[0][len(prefix):]),
                             f"unbound Git reference: {key}")
            else:
                requirements(all(ref.startswith(prefix) and (
                                     ref.endswith(f"/{name}/SKILL.md")
                                     or (name == repo.split("/")[-1] and ref == prefix + "SKILL.md")
                                 )
                                 and re.fullmatch(r"[A-Za-z0-9_./-]+", ref[len(prefix):])
                                 and ".." not in ref[len(prefix):].split("/")
                                 for ref in refs), f"unbound Git reference: {key}")
        else:
            requirements(refs == [source_url + "#" + name], f"unbound catalogue reference: {key}")
        for field, values in (("areas", AREAS), ("kinds", KINDS)):
            tags = row[field]
            requirements(isinstance(tags, list) and len(tags) == len(set(tags))
                         and set(tags) <= values.keys(), f"invalid {field}: {key}")
        if has_categories:
            tags = row["categories"]
            requirements(isinstance(tags, list) and bool(tags) and len(tags) == len(set(tags))
                         and set(tags) <= categories.keys(), f"invalid categories: {key}")
            requirements("other" not in tags or tags == ["other"],
                         f"category 'other' must be exclusive: {key}")
        seen.add(key)
    requirements({row["source"] for row in entries} == sources.keys(),
                 "source without any references")
    # Keep labels available to search, facets, and renderers without changing
    # the on-disk catalogue schema (the attribute is deliberately not JSON data).
    return CatalogData(data, categories=categories)


def with_source(data, row):
    source = data["sources"][row["source"]]
    return {**row, "source_label": source["label"], "source_url": source["url"],
            "repository_stars": repository_stars(data, row["source"])}


def repository_stars(data, sid):
    """Return the last recorded count, or None when it is unknown."""
    return getattr(data, "stars", NO_STARS)["stars"].get(sid)


def _words(text):
    return re.findall(r"[a-z0-9]+", normalize(text))


def _search_terms():
    return json.loads((ROOT / "search_terms.json").read_text(encoding="utf-8"))


def _tokenizer(terms):
    """Translate the longest matching phrase first; do not stem tool names."""
    requirements(isinstance(terms, dict) and set(terms) == {"ignore", "optional", "aliases"},
                 "invalid search vocabulary")
    for field in ("ignore", "optional"):
        items = terms[field]
        requirements(isinstance(items, list) and all(isinstance(item, str) and
                     re.fullmatch(r"[a-z0-9]+", item) for item in items)
                     and len(items) == len(set(items)), f"invalid {field} terms")
    requirements(not set(terms["ignore"]).intersection(terms["optional"]),
                 "a search term cannot be both ignored and optional")
    requirements(isinstance(terms["aliases"], dict) and terms["aliases"], "missing aliases")
    phrases = {}
    for equivalent, aliases in terms["aliases"].items():
        requirements(re.fullmatch(r"[a-z0-9]+(?: [a-z0-9]+)*", equivalent)
                     and isinstance(aliases, list) and aliases, f"invalid aliases for {equivalent}")
        for alias in aliases:
            requirements(isinstance(alias, str) and alias == alias.strip() and alias.isprintable(),
                         f"invalid alias for {equivalent}")
            key = tuple(_words(alias))
            requirements(key and key not in phrases, f"invalid or repeated alias: {alias}")
            phrases[key] = equivalent.split()
    longest = max(map(len, phrases))
    ignored = set(terms["ignore"])

    def tokens(text):
        words = _words(text)
        i = 0
        while i < len(words):
            for n in range(min(longest, len(words) - i), 0, -1):
                mapped = phrases.get(tuple(words[i:i + n]))
                if mapped:
                    yield from mapped
                    i += n
                    break
            else:
                if words[i] not in ignored:
                    yield words[i]
                i += 1
    return tokens


def _fields(row, labels):
    # Higher weight for what the skill does than for where it is filed.
    yield 18, row["name"]
    for field in ("keywords", "software"):
        for value in row.get(field, []):
            yield 14, value
    yield 10, row["description"]
    for field in ("inputs", "outputs"):
        for value in row.get(field, []):
            yield 7, value
    for field in ("requirements", "execution"):
        for value in row.get(field, []):
            yield 4, value
    if row.get("license"):
        yield 4, row["license"]
    for slug in row.get("categories", []):
        yield 3, slug
        yield 3, labels.get(slug, "")
    for tag in row["areas"] + row["kinds"]:
        yield 2, tag


def _ranker(query, labels, sources, terms=None):
    """Reward terms in one field, especially in the original order.

    Keep scoring in sync with search.js. Optional words can improve a match
    but cannot stand in for a missing scientific term.
    """
    terms = terms or _search_terms()
    tokens = _tokenizer(terms)
    phrase = " ".join(tokens(query))
    wanted = set(phrase.split())
    required = wanted.difference(terms["optional"]) or wanted
    literal = " ".join(_words(query))

    def score(row):
        if not literal:
            return 0
        if literal in (" ".join(_words(row["id"])), " ".join(_words(row["name"]))):
            return 10000
        if not required:
            return 0
        source = row["source"]
        source_hit = literal in (" ".join(_words(source)), " ".join(_words(sources[source]["label"])))
        hits = {}
        # A full multi-word tool name embedded in a longer question.
        name = list(tokens(row["name"]))
        bonus = 18 if len(name) > 1 and wanted.issuperset(name) else 0
        lead = 0
        for weight, text in _fields(row, labels):
            words = list(tokens(text))
            for word in words:
                if word in wanted:
                    hits[word] = max(weight, hits.get(word, 0))
            if len(wanted) > 1 and wanted.issubset(words):
                intact = f" {phrase} " in " " + " ".join(words) + " "
                bonus = max(bonus, weight if intact else weight // 2)
                # The opening clause often names the main task, not a side use.
                if text == row["description"]:
                    lead = max(0, 9 - max(words.index(word) for word in wanted))
        if not required.issubset(hits):
            return 1 if source_hit else 0
        return sum(hits.values()) + bonus + lead

    return score


def search(data, query="", area=None, kind=None, source=None, categories=None, limit=None,
           sort="stars"):
    """Return matches by repository stars, then relevance, then source-qualified ID.

    Entries from one repository share its stars, so relevance orders them.
    Unknown counts come last. Use sort="relevance" to ignore stars.
    """
    requirements(sort in SORTS, f"unknown sort: {sort}")
    if isinstance(categories, str):
        categories = [categories]
    labels = getattr(data, "category_labels", data.get("categories", {}))
    score = (_ranker(query, labels, data["sources"], getattr(data, "terms", None))
             if query.strip() else None)
    ranked = []
    for row in data["entries"]:
        if ((area and area not in row["areas"]) or (kind and kind not in row["kinds"])
                or (source and source != row["source"])
                or any(tag not in row.get("categories", []) for tag in categories or [])):
            continue
        points = score(row) if score else 1
        if points:
            stars = repository_stars(data, row["source"]) if sort == "stars" else None
            ranked.append((-1 if stars is None else stars, points, row))
    ranked.sort(key=lambda hit: (-hit[0], -hit[1], hit[2]["id"]))
    for _, _, row in ranked[:limit]:
        yield with_source(data, row)


def render_counts(data):
    counts = Counter(row["source"] for row in data["entries"])
    lines = [BEGIN, "", "| Original source | GitHub stars | Entries | Source checked (UTC date) |",
             "|---|---:|---:|---|"]
    for sid, source in sorted(data["sources"].items()):
        stars = repository_stars(data, sid)
        lines.append(f"| [{source['label']}]({source['url']}) "
                     f"| {'unknown' if stars is None else format(stars, ',')} | {counts[sid]} "
                     f"| {source['checked_at'][:10]} |")
    lines.extend([f"| **Total** | | **{sum(counts.values())}** | |", "", END])
    return "\n".join(lines)


def sync_readme(data, readme, write=False):
    old = readme.read_text(encoding="utf-8")
    new = old
    size_begin = "<!-- BEGIN CATALOGUE SIZE -->"
    size_end = "<!-- END CATALOGUE SIZE -->"
    servers = sum("mcp-server" in row["kinds"] for row in data["entries"])
    parts = [f"{len(data['entries']) - servers:,} skills"]
    if servers:
        parts.append(f"{servers:,} MCP server" + ("s" if servers != 1 else ""))
    parts.append(f"{len(data['sources']):,} sources")
    size = "**" + " · ".join(parts) + "**"
    for begin, end, content in (
        (size_begin, size_end, "\n".join((size_begin, size, size_end))),
        (BEGIN, END, render_counts(data)),
    ):
        requirements(new.count(begin) == new.count(end) == 1
                     and new.index(begin) < new.index(end), "invalid README markers")
        new = new[:new.index(begin)] + content + new[new.index(end) + len(end):]
    if write:
        readme.write_text(new, encoding="utf-8")
    else:
        requirements(new == old, "README counts are out of date; run sync-readme")


def sync_markdown_views(data, root, write=False):
    from render_catalogue import DISCLAIMER, reference_labels

    rows = sorted(data["entries"], key=lambda row: (row["name"].casefold(), row["source"]))
    source_groups = {
        source["label"]: [row for row in rows if row["source"] == sid]
        for sid, source in data["sources"].items()
    }
    category_labels = getattr(data, "category_labels", data.get("categories", {}))
    if category_labels:
        type_groups = {
            label: [row for row in rows if tag in row.get("categories", [])]
            for tag, label in category_labels.items()
        }
    else:
        # Compatibility for catalogues created before category metadata.
        type_groups = {
            label: [row for row in rows if tag in row[field]]
            for field, labels in (("areas", AREAS), ("kinds", KINDS))
            for tag, label in labels.items()
        }
    for view, groups in (("source", source_groups), ("type", type_groups)):
        other = "type" if view == "source" else "source"
        view_label = "category" if view == "type" else view
        other_label = "category" if other == "type" else other
        lines = ['<img src="../assets/bioskills.svg" alt="BioSkills" width="182">', "",
                 f"# Browse by {view_label}", "",
                 f"[By {other_label}](by-{other}.md) · [Home](../README.md)", "",
                 f"> **Disclaimer.** {DISCLAIMER}", ""]
        if view == "type":
            lines += ["An entry can appear under more than one category.", ""]
        for label, group in sorted(groups.items(), key=lambda item: item[0].casefold()):
            if not group:
                continue
            lines += [f"## {label} ({len(group)})", ""]
            for row in group:
                desc = re.sub(r"([\\\\`*{}\[\]<>_])", r"\\\1", row["description"])
                refs = row["references"]
                links = ", ".join(f"[{title}]({ref})" for title, ref in reference_labels(refs))
                source = data["sources"][row["source"]]["label"]
                lines.append(f"- **`{row['name']}`** — {desc} {source} · {links}")
            lines.append("")
        path = root / "docs" / f"by-{view}.md"
        content = "\n".join(lines)
        if write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        else:
            requirements(path.read_text(encoding="utf-8") == content,
                         f"{path.name} is out of date; run sync-readme")


# The only online operation is a fixed, query-independent set of HTTPS GETs.
BASE = "https://raw.githubusercontent.com/dolmeda-DBM/bioskills/main/"
FILES = {"catalog.json": 12_000_000, "categories.json": 200_000, "search_terms.json": 500_000,
         "stars.json": 100_000}
INTERVAL = 86400
INVALID = (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError,
           OverflowError, HTTPException, RuntimeError)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(name):
    limit = 4096 if name == "manifest.json" else FILES[name]
    with build_opener(NoRedirect()).open(BASE + name, timeout=6) as response:
        requirements(response.status == 200, "unexpected response")
        raw = response.read(limit + 1)
    requirements(0 < len(raw) <= limit, "invalid response size")
    return raw.decode("utf-8")


def hashes(files):
    return {name: sha256(files[name].encode()).hexdigest() for name in FILES}


def manifest_text(files):
    """Keep "sha256" to the three original files: earlier versions reject any other."""
    digests = hashes(files)
    stars = digests.pop("stars.json")
    return json.dumps({"version": 1, "sha256": digests, "stars_sha256": stars}, indent=2) + "\n"


def read_manifest(text):
    manifest = json.loads(text)
    expected = {**manifest["sha256"], "stars.json": manifest["stars_sha256"]}
    requirements(manifest["version"] == 1 and len(manifest["sha256"]) == len(FILES) - 1
                 and set(expected) == FILES.keys()
                 and all(re.fullmatch("[0-9a-f]{64}", digest) for digest in expected.values()),
                 "invalid manifest")
    return expected


def read_file(root, name):
    path = Path(root) / name
    if name == "stars.json" and not path.exists():
        return json.dumps(NO_STARS)  # Installed from the earlier list of five files.
    return path.read_bytes().decode()


def snapshot(files):
    requirements(set(files) == FILES.keys(), "unexpected files")
    labels = validate_categories(json.loads(files["categories.json"]))
    data = validate_catalog(json.loads(files["catalog.json"]), labels)
    data.stars = validate_stars(json.loads(files["stars.json"]), data["sources"])
    data.terms = json.loads(files["search_terms.json"])
    _tokenizer(data.terms)
    return data


def cache_path(bundled):
    # A new installation must not inherit an older package's cached data.
    key = sha256(json.dumps(hashes(bundled), sort_keys=True).encode()).hexdigest()[:20]
    base = os.environ.get("XDG_CACHE_HOME")
    directory = Path(base) if base and Path(base).is_absolute() else Path.home() / ".cache"
    return directory / "bioskills" / ("v1-" + key + ".json")


def save_cache(path, state):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            handle.write(json.dumps(state, ensure_ascii=False).encode())
            handle.close()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


def utc(stamp):
    return datetime.fromtimestamp(stamp, timezone.utc).isoformat(timespec="seconds") if stamp else None


def current_catalog(offline=False, refresh=False):
    now = int(time.time())
    files = {name: read_file(ROOT, name) for name in FILES}
    data = snapshot(files)
    checked = attempted = 0
    failure = None
    path = None
    origin = "bundled"
    try:
        path = cache_path(files)
        requirements(path.stat().st_size <= 3 * sum(FILES.values()), "oversized cache")
        state = json.loads(path.read_bytes())
        last, attempt = state["checked"], state["attempted"]
        requirements(type(last) is int and type(attempt) is int and 0 <= last <= attempt <= now,
                     "invalid timestamps")
        requirements(hashes(state["files"]) == state["hashes"], "invalid cache")
        cached = snapshot(state["files"])
        error = state.get("failure")
        requirements(error in (None, "network", "validation"), "invalid cache status")
        failure = error
        files, data, checked, attempted = state["files"], cached, last, attempt
        origin = "cache" if checked else "bundled"
    except INVALID:
        pass  # A missing, corrupt or inaccessible cache never disables local search.

    saved = None
    if not offline and (refresh or now - attempted >= INTERVAL):
        attempted = now
        try:
            expected = read_manifest(fetch("manifest.json"))
            old = hashes(files)
            candidate = {name: files[name] if old[name] == expected[name] else fetch(name)
                         for name in FILES}
            requirements(hashes(candidate) == expected, "incomplete update")
            updated = snapshot(candidate)
            files, data, checked = candidate, updated, now
            origin = "download" if old != expected else origin
        except (OSError, HTTPException):
            failure = "network"
        except INVALID:
            failure = "validation"  # Never mix revisions after an incomplete transfer.
        else:
            failure = None
        if path is not None:
            try:
                save_cache(path, dict(checked=checked, attempted=attempted, failure=failure,
                                      files=files, hashes=hashes(files)))
                saved = True
            except INVALID:
                saved = False
        else:
            saved = False

    count = len(data["entries"])
    servers = sum("mcp-server" in row["kinds"] for row in data["entries"])
    sources = len(data["sources"])
    summary = f"{count - servers} skills, {servers} MCP servers, {sources} sources."
    if offline:
        status = "offline"
        note = "Offline mode; updates not checked."
    elif failure or not checked or attempted != checked:
        status = "unverified"
        note = ("Could not reach the catalogue." if failure == "network" else
                "Data validation failed. If this persists, reinstall the latest package.")
        note += " Local catalogue may be outdated. Retry with --refresh."
    else:
        status = "verified"
        note = "Catalogue checked within 24 hours."
    note += " Last successful check: " + (utc(checked) or "unknown") + "."
    if saved is False:
        note += " Cache unavailable; this session only."
    return data, dict(status=status, origin=origin, checked_at=utc(checked),
                      attempted_at=utc(attempted), cache_written=saved,
                      stars_checked_at=data.stars["checked_at"],
                      skills=count - servers, mcp_servers=servers, sources=sources,
                      message=summary + " " + note)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--offline", action="store_true", help="Never contact GitHub")
    mode.add_argument("--refresh", action="store_true", help="Check now, ignoring the 24-hour interval")
    sub = parser.add_subparsers(dest="command", required=True)
    find = sub.add_parser("search")
    find.add_argument("query", nargs="?", default="")
    find.add_argument("--area", choices=sorted(AREAS))
    find.add_argument("--kind", choices=sorted(KINDS))
    find.add_argument("--source")
    find.add_argument("--category", dest="categories", action="append")
    find.add_argument("--sort", choices=SORTS, default="stars",
                      help="Order by repository stars (default) or by relevance alone")
    find.add_argument("--limit", type=int, help="Return at most this many ranked results")
    show = sub.add_parser("show")
    show.add_argument("id")
    sub.add_parser("facets")
    sub.add_parser("status")
    sub.add_parser("check")
    sub.add_parser("sync-readme")
    args = parser.parse_args(argv)
    try:
        if args.command in ("check", "sync-readme"):
            data = load_catalog(ROOT / "catalog.json")
        else:
            data, info = current_catalog(args.offline, args.refresh)
            if args.command != "status":
                print("BioSkills:", info["message"], file=sys.stderr)
        if args.command == "search":
            requirements(args.limit is None or args.limit > 0, "limit must be positive")
            requirements(args.source is None or args.source in data["sources"], "unknown source")
            category_labels = getattr(data, "category_labels", data.get("categories", {}))
            for category in args.categories or []:
                requirements(category in category_labels, f"unknown category: {category}")
            output = list(search(data, args.query, args.area, args.kind, args.source,
                                 args.categories, args.limit, args.sort))
        elif args.command == "show":
            output = next((with_source(data, row) for row in data["entries"]
                           if args.id == row["id"]), None)
            requirements(output is not None, f"unknown entry: {args.id}")
        elif args.command == "status":
            output = info
        elif args.command == "facets":
            output = {"areas": AREAS, "kinds": KINDS,
                      "categories": getattr(data, "category_labels", data.get("categories", {})),
                      "sources": sorted(data["sources"])}
        else:
            from render_catalogue import sync_pages
            _tokenizer(_search_terms())
            write = args.command == "sync-readme"
            sync_readme(data, ROOT / "README.md", write=write)
            sync_markdown_views(data, ROOT, write=write)
            sync_pages(data, ROOT, write=write)
            from package_skill import sync_downloads
            sync_downloads(ROOT, write=write)
            output = {"entries": len(data["entries"]), "sources": len(data["sources"])}
        print(json.dumps(output, indent=2, ensure_ascii=False))
        return 0
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"bioskills: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
