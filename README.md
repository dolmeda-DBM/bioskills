# BioSkills

![BioSkills — illustrative microscopy segmentation, UMAP and gene expression heatmap](assets/bioskills-microscopy-banner.webp)

BioSkills is a catalogue of agent skills for biomedical research. Use it
to find tools for tasks such as analysing single-cell RNA-seq data, segmenting
microscopy images, searching proteomics databases or reviewing the literature.
Browse the catalogue on GitHub or search it with the **`bioskills` skill**.

<!-- BEGIN CATALOGUE SIZE -->
**510 indexed skills · 15 sources**
<!-- END CATALOGUE SIZE -->

## How to install the skill

Copy this prompt into your agent:

> Install the `bioskills` skill from
> https://github.com/dolmeda-DBM/bioskills using your platform's skill
> installer. The skill is at the repository root. Keep `SKILL.md`,
> `catalog.json`, `categories.json` and `bioskills.py` together. Install only
> the index, not the skills it lists. After installation, check that you
> can find PRIDE by searching for proteomics databases.

## Browse the catalogue

- [By source](docs/by-source.md): browse the skills from each project.
- [By category](docs/by-type.md): find skills by field or task. For example,
  PRIDE appears under both **Proteomics** and **Databases and data retrieval**.

Both lists open directly on GitHub. For standalone browser views, download
[the repository ZIP](https://github.com/dolmeda-DBM/bioskills/archive/refs/heads/main.zip),
extract it, and open
`docs/by-source.html` or `docs/by-type.html`. Neither requires Python.

## Skills by source

Each skill is counted once per source, even if it appears in several categories.
Follow the link to the original skill for details on its scope and use.

<!-- BEGIN SOURCE COUNTS -->

| Original source | Skills indexed | Source checked (UTC date) |
|---|---:|---|
| [Anthropic Life Sciences](https://github.com/anthropics/life-sciences) | 3 | 2026-12-11 |
| [Bench to Paper Skills](https://github.com/javrodriguez/bench-to-paper-skills) | 2 | 2026-12-11 |
| [BenchAid](https://github.com/farnunglab/benchaid) | 8 | 2026-12-11 |
| [ClawBio](https://clawbio.ai/skills.html) | 86 | 2026-12-11 |
| [EM-Skills](https://github.com/yanchaoz/EM-Skills) | 9 | 2026-12-11 |
| [Fiji Skill](https://github.com/YusukeKimata-Moo/fiji-skill) | 1 | 2026-12-12 |
| [K-Dense Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills) | 151 | 2026-12-11 |
| [LabClaw](https://github.com/wu-yc/LabClaw) | 194 | 2026-12-11 |
| [Research Papers by marciob](https://github.com/marciob/skill-research-papers) | 1 | 2026-12-11 |
| [NVIDIA BioNeMo Agent Toolkit](https://github.com/NVIDIA-BioNeMo/bionemo-agent-toolkit) | 2 | 2026-12-11 |
| [OpenAI Life Science Research](https://github.com/openai/plugins/tree/HEAD/plugins/life-science-research) | 45 | 2026-12-11 |
| [Paper Search Pro](https://github.com/O0000-code/paper-search-pro) | 1 | 2026-12-11 |
| [PaperJury](https://github.com/Spark-To-Paper-Skills/paperjury) | 1 | 2026-12-11 |
| [SciVisAgentSkills](https://github.com/KuangshiAi/SciVisAgentSkills) | 1 | 2026-12-11 |
| [Seqera Nextflow Plugin](https://github.com/seqeralabs/nextflow-plugin) | 5 | 2026-12-11 |
| **Total** | **510** | |

<!-- END SOURCE COUNTS -->

The date shows when we last checked the source links, in UTC. Links to GitHub
skills point to the revisions we checked.

## Search from the command line

Run these examples from the repository folder with Python 3.10 or later.
No extra packages are needed.

```sh
python3 bioskills.py search --category proteomics --category databases
python3 bioskills.py search --category other
python3 bioskills.py search 'transcriptómica espacial' --source clawbio
python3 bioskills.py show scivisagentskills:napari-viz
python3 bioskills.py facets
```

`search` returns JSON. It matches skill names, descriptions and categories.
Repeat `--category` to combine categories, as in the proteomics example above.
`facets` lists the category IDs and sources, and `show` looks up a skill by ID.
The older `--area` and `--kind` filters are still available for legacy tags.

## Plugins

[Anthropic's bio-research](plugins/bio-research.md) lists 6 skills and 11 MCP
connectors. It is listed separately and is not included in the catalogue totals.

## Updating the index

To add or update a skill in `catalog.json`, check the original source, record
its revision and date, and use the IDs in `categories.json`. Use `other` on
its own if no category fits. Describe what the skill does in your own words.
Do not copy the source instructions or code. If a source cannot be checked,
keep its last successful date.

```sh
python3 bioskills.py sync-readme
python3 bioskills.py check
python3 -m unittest discover -s tests
```

`sync-readme` regenerates the source counts and both browse views. The GitHub
check compares them with the catalogue.
