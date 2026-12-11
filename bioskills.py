#!/usr/bin/env python3
"""Offline search and validation for the BioSkills reference index."""

import argparse
from collections import Counter
from datetime import datetime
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
AREAS = {
    "pharmacology": "farmacologia pharmacology",
    "epigenomics": "epigenomica epigenomics",
    "neuroscience": "neurociencia neuroscience",
    "data-management": "gestion de datos data management",
    "metabolomics": "metabolomica metabolomics",
    "bulk-rna-seq": "bulk RNA-seq transcriptomica masiva",
    "clinical-research": "investigacion clinica clinical trials ensayos clinicos",
    "cytometry": "citometria flow cytometry",
    "genomics": "genomica genomics",
    "imaging": "imagen imaging microscopy microscopia",
    "literature": "literatura bibliografia publications",
    "proteomics": "proteomica proteomics",
    "research-methods": "metodos de investigacion research methods",
    "single-cell-rna-seq": "single cell scRNAseq scRNA-seq celula unica",
    "spatial-transcriptomics": "transcriptomica espacial spatial transcriptomics",
    "statistics": "estadistica statistics",
}
KINDS = {
    "analysis": "analisis analysis",
    "database": "base de datos database repositorio de datos",
    "planning": "planificacion planning",
    "visualization": "visualizacion visualization",
}


def load_categories(path=None):
    """Load editorial category labels from the adjacent JSON file.

    The missing-file case keeps pre-category catalogues usable during upgrades.
    """
    path = Path(path or ROOT / "categories.json")
    if not path.exists():
        return {}
    labels = json.loads(path.read_text(encoding="utf-8"))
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
    requirements(set(data) == {"schema_version", "sources", "entries"}
                 and data["schema_version"] == 1, "invalid catalogue schema")
    sources, entries = data["sources"], data["entries"]
    categories = load_categories(path.parent / "categories.json")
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
        requirements(set(row) == expected_fields, "invalid entry fields")
        key, sid, name = row["id"], row["source"], row["name"]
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
    return {**row, "source_label": source["label"], "source_url": source["url"]}


def search(data, query="", area=None, kind=None, source=None, categories=None):
    if categories is None:
        categories = []
    elif isinstance(categories, str):
        categories = [categories]
    words = normalize(query).split()
    for row in sorted(data["entries"], key=lambda item: item["id"]):
        if ((area and area not in row["areas"]) or (kind and kind not in row["kinds"])
                or (source and source != row["source"])
                or any(category not in row.get("categories", []) for category in categories)):
            continue
        category_labels = getattr(data, "category_labels", data.get("categories", {}))
        words_to_match = [row["id"], row["name"], row["description"], data["sources"][row["source"]]["label"],
                          *row["areas"], *row["kinds"],
                          *(AREAS[k] for k in row["areas"]), *(KINDS[k] for k in row["kinds"]),
                          *row.get("categories", []),
                          *(category_labels[k] for k in row.get("categories", [])
                            if k in category_labels)]
        haystack = normalize(" ".join(words_to_match)).replace("-", " ")
        if all(word.replace("-", " ") in haystack for word in words):
            yield with_source(data, row)


def render_counts(data):
    counts = Counter(row["source"] for row in data["entries"])
    lines = [BEGIN, "", "| Original source | Skills indexed | Source checked (UTC date) |",
             "|---|---:|---|"]
    for sid, source in sorted(data["sources"].items()):
        lines.append(f"| [{source['label']}]({source['url']}) | {counts[sid]} "
                     f"| {source['checked_at'][:10]} |")
    lines.extend([f"| **Total** | **{sum(counts.values())}** | |", "", END])
    return "\n".join(lines)


def sync_readme(data, readme, write=False):
    old = readme.read_text(encoding="utf-8")
    new = old
    size_begin = "<!-- BEGIN CATALOGUE SIZE -->"
    size_end = "<!-- END CATALOGUE SIZE -->"
    size = f"**{len(data['entries']):,} indexed skills · {len(data['sources']):,} sources**"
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


AREA_LABELS = {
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


def sync_markdown_views(data, root, write=False):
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
            for field, labels in (("areas", AREA_LABELS), ("kinds", {k: k.capitalize() for k in KINDS}))
            for tag, label in labels.items()
        }
    for view, groups in (("source", source_groups), ("type", type_groups)):
        other = "type" if view == "source" else "source"
        view_label = "category" if view == "type" else view
        other_label = "category" if other == "type" else other
        lines = [f"# Browse by {view_label}", "",
                 f"[By {other_label}](by-{other}.md) · [Home](../README.md)", ""]
        if view == "type":
            lines += ["A skill can appear under more than one category.", ""]
        for label, group in sorted(groups.items(), key=lambda item: item[0].casefold()):
            if not group:
                continue
            lines += [f"## {label} ({len(group)})", ""]
            for row in group:
                desc = re.sub(r"([\\\\`*{}\[\]<>_])", r"\\\1", row["description"])
                refs = row["references"]
                links = ", ".join(
                    f"[{'Original' if len(refs) == 1 else f'Original {i}'}]({ref})"
                    for i, ref in enumerate(refs, 1)
                )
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


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    find = sub.add_parser("search")
    find.add_argument("query", nargs="?", default="")
    find.add_argument("--area", choices=sorted(AREAS))
    find.add_argument("--kind", choices=sorted(KINDS))
    find.add_argument("--source")
    find.add_argument("--category", dest="categories", action="append")
    show = sub.add_parser("show")
    show.add_argument("id")
    sub.add_parser("facets")
    sub.add_parser("check")
    sub.add_parser("sync-readme")
    args = parser.parse_args(argv)
    try:
        data = load_catalog(ROOT / "catalog.json")
        if args.command == "search":
            requirements(args.source is None or args.source in data["sources"], "unknown source")
            category_labels = getattr(data, "category_labels", data.get("categories", {}))
            for category in args.categories or []:
                requirements(category in category_labels, f"unknown category: {category}")
            output = list(search(data, args.query, args.area, args.kind, args.source,
                                 args.categories))
        elif args.command == "show":
            output = next((with_source(data, row) for row in data["entries"]
                           if args.id == row["id"]), None)
            requirements(output is not None, f"unknown entry: {args.id}")
        elif args.command == "facets":
            output = {"areas": AREAS, "kinds": KINDS,
                      "categories": getattr(data, "category_labels", data.get("categories", {})),
                      "sources": sorted(data["sources"])}
        else:
            from render_catalogue import sync_pages
            write = args.command == "sync-readme"
            sync_readme(data, ROOT / "README.md", write=write)
            sync_markdown_views(data, ROOT, write=write)
            sync_pages(data, ROOT, write=write)
            output = {"entries": len(data["entries"]), "sources": len(data["sources"])}
        print(json.dumps(output, indent=2, ensure_ascii=False))
        return 0
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"bioskills: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
