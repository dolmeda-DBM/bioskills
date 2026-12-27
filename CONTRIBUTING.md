# Contributing to BioSkills

## Suggest a skill or report a mismatch

[Open an issue](https://github.com/dolmeda-DBM/bioskills/issues/new) with a
link to the original skill, the research task and an example search. For a
correction, include the full ID and the relevant source passage or heading.
Use public examples, not patient data, private files or unpublished results.

## Add or revise a record

1. Check the original documentation. Write a short description in your own
   words: what does the researcher start with, what does the skill do and
   what result does it produce? Distinguish a measurement from a prediction,
   and raw data processing from downstream analysis. Do not copy upstream
   instructions or code.
2. In `catalog.json`, use the stable ID `source:name` and keep references
   tied to the source. For GitHub, use the full commit SHA and link directly
   to the skill’s `SKILL.md` at that revision. For an MCP server without a
   skill file, use the repository name, the `mcp-server` kind and the pinned
   root `README.md`. For servers bundled with a larger library, use a
   distinct ID and validate the exact upstream server guide, as for SpikeLab. For BioNeMo catalogue citations,
   cite the line in NVIDIA’s official Skill Catalog containing the exact name
   at that commit. Several records may cite the same row. When updating,
   check the names and line numbers against the new revision and update
   the coverage test. For ClawBio, use the directory
   anchor and the SHA-256 digest of the directory. Keep distinct sources
   separate even when names coincide.
3. Choose categories from `categories.json`. Use `other` only on its own.
   Include `areas` and `kinds` as empty lists if no legacy labels apply.
   Keep the description to 180 characters or fewer and add specific
   `keywords` for the method, assay, data type or software.
4. Record `inputs`, `outputs`, `software`, `requirements` and `execution` as
   lists of short strings when supported by the source. Use `license` for
   the skill’s licence, not the licence of a package it calls. Leave unknown
   fields out. Do not infer formats or hardware from a name alone.
5. For a new source include a label, the public project URL and a
   timezone-aware `checked_at` timestamp in UTC. Update that date only
   after checking the relevant source references. If the source is
   unavailable, keep the last verified revision and date.

For example, “Analyse sequencing data” does not tell a researcher whether a
skill accepts reads or counts. “Test for differential expression between
groups from a bulk RNA-seq count matrix” makes that distinction explicit.

## Check the change

Run from the root of the repository:

```sh
python3 bioskills.py sync-readme
python3 bioskills.py check
python3 -m unittest discover -s tests
```

The first command regenerates the README counts and the Markdown and HTML
views under `docs/`, as well as `counts.json`, `manifest.json`, `bioskills.zip` and
`bioskills.skill`. Commit them together. To update the GitHub stars that order
the results, run `python3 update_stars.py` first (it needs the GitHub CLI); a new
source also needs its count in `stars.json`. The laboratory website uses
`counts.json` to show separate totals for skills, MCP servers and sources.
The check command verifies these counts, the four
data digests and every file in both archives without contacting GitHub. The
website reads the same JSON files. To preview it locally, run
`python3 -m http.server 8000 --bind 127.0.0.1` and open
[localhost:8000](http://127.0.0.1:8000/).

For search changes, add realistic questions to `tests/search_cases.json`.
Specify which IDs should occur in the first three results by relevance (or set `top`)
and any misleading matches to exclude. Put English synonyms and
abbreviations in `search_terms.json`, not in special cases for individual IDs.
Use Node.js 20 or later alongside Python to run the browser parity test.
These tests measure retrieval, not the scientific validity of a method.
