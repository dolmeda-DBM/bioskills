---
name: bioskills
description: Find agent skills for bioinformatics, biomedical data analysis, literature search and evidence synthesis, and scientific writing or manuscript review.
---

# BioSkills

Use BioSkills when someone needs a skill or tool to analyse a biological
dataset, find and synthesise published evidence, or write or review a
manuscript. For example:

- “What can I use for differential expression in bulk RNA-seq?”
- “Is there a skill for nf-core pipelines?”
- “Find skills to search PubMed and screen papers for a literature review.”
- “Is there a skill that turns a pipeline run manifest into a Methods section?”

BioSkills searches a catalogue. It does not run the analysis, conduct the
literature review, or draft the manuscript itself.

## Find a skill

1. Pick search terms from the biological question, assay, analysis step,
   bibliographic source, writing task, or named tool. If the first search
   is too narrow, try a synonym, abbreviation, or category.
2. Read `catalog.json` directly, or use the CLI from this folder:

```sh
python3 bioskills.py facets
python3 bioskills.py search nextflow
python3 bioskills.py search --category proteomics --category databases
python3 bioskills.py search --category literature
python3 bioskills.py search --category research-writing
python3 bioskills.py show clawbio:pride-fetch
```

Use `categories.json` for category labels. In the JSON, filter `entries`
by `categories` or `source`; when a request combines categories, require
all selected categories unless the user asks for alternatives.

## Report what fits

Give a short list with the skill ID, what it does, why it fits the
requested analysis, and its original link from `references`. Distinguish
an analysis workflow from a database, reference, or visualisation tool.
Say when the description is too sparse to judge fit or when no match was
found in this catalogue. A listing is not proof of installation,
compatibility, or validation. Do not install or run a skill just because
it appears in the results.
