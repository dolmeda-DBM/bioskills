![BioSkills — illustrative microscopy segmentation, UMAP and gene expression heatmap](assets/bioskills-microscopy-banner.webp)

BioSkills helps researchers find agent skills for bioinformatics, microscopy,
literature searches and scientific writing. Search by the question you want
to answer, the data you have or the software you use.

<!-- BEGIN CATALOGUE SIZE -->
**957 skills · 15 MCP servers · 50 sources**
<!-- END CATALOGUE SIZE -->

**[Search BioSkills in your browser](https://dolmeda-dbm.github.io/bioskills/)** · [Browse by category](docs/by-type.md) · [Browse by source](docs/by-source.md)

> **Disclaimer.** BioSkills only collects references to third-party skills and MCP servers. We have not evaluated or validated these tools. Inclusion does not imply endorsement. You use these tools at your own risk and are responsible for any consequences.

## How to install the skill

**Claude:** [Download bioskills.zip](https://raw.githubusercontent.com/dolmeda-DBM/bioskills/main/bioskills.zip).
In [Plugins](https://claude.ai/plugins), choose **Add → Upload plugin** and upload
the ZIP without unpacking it. If you see **Customize** instead, go to
**Skills → + → Create skill → Upload a skill**. Enable BioSkills and code
execution. Your organisation may need to allow both.
[Claude instructions](https://support.claude.com/en/articles/12512180-using-skills-in-claude).

**Other installers:** [Download bioskills.skill](https://raw.githubusercontent.com/dolmeda-DBM/bioskills/main/bioskills.skill)
(the same archive), or paste this prompt into an agent that can install skills:

```text
Install or update only the bioskills skill from https://github.com/dolmeda-DBM/bioskills
using your platform’s skill installer. The skill is at the repository root.
Keep SKILL.md, bioskills.py, catalog.json, categories.json, search_terms.json
and stars.json together. Do not install the tools it lists. If you cannot install it, tell me
what I need to do. Do not report a download as an installation.
From the installed folder, run python3 bioskills.py status, then search for
“proteomics databases” with BioSkills. Report the last successful catalogue
check and whether PRIDE appears in the results.
```

**Already using an offline-only copy?** Replace it once with this version.
After that, searches run locally and the Python tool checks for data updates
on first use and then at most once per 24 hours when it can keep a cache.
It only requests a manifest and changed JSON files from
`raw.githubusercontent.com`. It never sends your search terms or downloads
executable updates. A change to the Python code or instructions requires a new
installation.

If a check fails, the tool warns you and uses the last valid catalogue or the
bundled copy. A temporary environment may check again in a new session.
Without Python, browsing the bundled files does not refresh them.

For the full website, [download the repository ZIP](https://github.com/dolmeda-DBM/bioskills/archive/refs/heads/main.zip)
and extract it. Open `docs/by-type.html` or `docs/by-source.html` to browse
offline without Python.

## What can I find?

| Research question | Try a search |
|---|---|
| I have fluorescence images. How can I segment cells and measure their area? | [Cellpose](https://dolmeda-dbm.github.io/bioskills/#q=Cellpose) |
| I have FASTQ files. Which workflow produces gene counts? | [nf-core/rnaseq](https://dolmeda-dbm.github.io/bioskills/#q=nf-core%2Frnaseq) |
| I already have a count matrix. How can I compare expression between groups? | [Differential expression](https://dolmeda-dbm.github.io/bioskills/#q=bulk+RNA-seq+differential+expression) |
| Where can I find published mass spectrometry datasets? | [Proteomics databases](https://dolmeda-dbm.github.io/bioskills/#category=proteomics&category=databases) |
| How can I screen papers and document the search strategy? | [Literature screening](https://dolmeda-dbm.github.io/bioskills/#q=literature+screening) |
| Can I draft a Methods section from a pipeline run manifest? | [Methods section](https://dolmeda-dbm.github.io/bioskills/#q=methods+section+pipeline+manifest) |
| Can I revise a manuscript with tracked changes in Word? | [Word Track Changes](https://dolmeda-dbm.github.io/bioskills/#q=Word+Track+Changes) |
| How can I assess a paper without rewriting it? | [Review memo](https://dolmeda-dbm.github.io/bioskills/#q=review+memo) |

Search in English. The browser searches the downloaded catalogue
on your device. **Copy search link** includes the query and filters in the
link, so use general terms rather than patient details or unpublished results.

Open **Details** to compare inputs, outputs, software and requirements where
documented. Missing information means *not recorded*, not *not required*.
Check the original skill for current instructions, licence terms and data
handling. The source checks below cover catalogue metadata, not tool performance,
safety or compatibility with your system.

## Search from the command line

Run these examples from the repository folder with Python 3.10 or later.
No additional packages or API credentials are required. The search results are
JSON on standard output; the catalogue status goes to standard error. Use
`--offline` before the command to prevent all network requests. Checksums
detect incomplete or inconsistent downloads, not the trustworthiness of a tool.

```sh
python3 bioskills.py status
python3 bioskills.py --refresh status
python3 bioskills.py --offline search 'cell segmentation'
python3 bioskills.py search 'differential expression'
python3 bioskills.py search 'nf-core' --source clawbio
python3 bioskills.py search --category proteomics --category databases
python3 bioskills.py show clawbio:cell-detection
python3 bioskills.py facets
```

By default, `search` returns **all matches**, with those from the GitHub
repositories with most stars first. Matches from the same repository are ranked
by relevance. Use `--sort relevance` to ignore stars. Stars show how popular a
repository is, not how good a skill is, and they count the whole repository. Use
`--limit N` only if you want the first N results. The skill asks for the
total number of distinct matches and all relevant options grouped by task,
with an explanation of which fit best. Repeating `--category` requires
**all** the selected categories. Use `facets` for category and source IDs
and `show` for the full record. The older `--area` and `--kind` filters
remain available but cover only part of the catalogue.

## Entries by source

We count each entry once per source, even if it belongs to several
categories. Two projects may offer skills with the same name. Compare
the source and the full ID before choosing one.

<!-- BEGIN SOURCE COUNTS -->

| Original source | GitHub stars | Entries | Source checked (UTC date) |
|---|---:|---:|---|
| [Academic Research Skills](https://github.com/Imbad0202/academic-research-skills) | 62,361 | 1 | 2026-12-25 |
| [Academic Writing Skills](https://github.com/WenyuChiou/academic-writing-skills) | 893 | 2 | 2026-12-13 |
| [Adaptyv Bio Protein Design Skills](https://github.com/adaptyvbio/protein-design-skills) | 178 | 24 | 2026-12-15 |
| [Anthropic Knowledge Work Plugins](https://github.com/anthropics/knowledge-work-plugins) | 38,848 | 1 | 2026-12-15 |
| [Anthropic Life Sciences](https://github.com/anthropics/life-sciences) | 711 | 4 | 2026-12-13 |
| [ARIS - Auto-Research-In-Sleep](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep) | 21,610 | 99 | 2026-12-15 |
| [Bench to Paper Skills](https://github.com/javrodriguez/bench-to-paper-skills) | 0 | 2 | 2026-12-13 |
| [BenchAid](https://github.com/farnunglab/benchaid) | 78 | 8 | 2026-12-13 |
| [Bile Acid MS-MS Annotation](https://github.com/wilhan-nunes/bile-acid-msms-annotation) | 1 | 1 | 2026-12-19 |
| [Biomedical AI Skills](https://github.com/zamushwani/biomedical-ai-skills) | 10 | 16 | 2026-12-27 |
| [Citation Snowball](https://github.com/Andy-LZH/citation-snowball) | 63 | 1 | 2026-12-19 |
| [ClawBio](https://clawbio.ai/skills.html) | 1,242 | 99 | 2026-12-13 |
| [EM-Skills](https://github.com/yanchaoz/EM-Skills) | 10 | 9 | 2026-12-13 |
| [Fiji Skill](https://github.com/YusukeKimata-Moo/fiji-skill) | 58 | 1 | 2026-12-13 |
| [Google DeepMind Science Skills](https://github.com/google-deepmind/science-skills) | 3,918 | 36 | 2026-12-18 |
| [NCI Imaging Data Commons](https://github.com/ImagingDataCommons/imaging-data-commons-skill) | 65 | 1 | 2026-12-15 |
| [Jadense AI](https://github.com/jadense-ai/jds-figure) | 48 | 1 | 2026-12-18 |
| [jameshyojaelee Lab Skills](https://github.com/jameshyojaelee/lab-skills) | 2 | 5 | 2026-12-20 |
| [K-Dense Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills) | 62,377 | 160 | 2026-12-13 |
| [K-Dense Drug Discovery Agent Skills](https://github.com/K-Dense-AI/drug-discovery-agent-skills) | 117 | 37 | 2026-12-15 |
| [KalarisLabs Research Agent Skills](https://github.com/KalarisLabs/research-agent-skills) | 388 | 2 | 2026-12-18 |
| [LabClaw](https://github.com/wu-yc/LabClaw) | 1,096 | 194 | 2026-12-13 |
| [DBM-OlmedaLab](https://github.com/DBM-OlmedaLab/lisaR) | 0 | 1 | 2026-12-14 |
| [Literature Review Skills by Xuzhen Li](https://github.com/Xuzhen-Li/literature-review-skills) | 9 | 18 | 2026-12-14 |
| [Research Papers by marciob](https://github.com/marciob/skill-research-papers) | 28 | 1 | 2026-12-13 |
| [Microsoft Research](https://github.com/microsoft/vibe-kit) | 38 | 2 | 2026-12-18 |
| [Mobility Manuscripts](https://github.com/alnyuan2512137-afk/Mobility-Manuscripts) | 8 | 1 | 2026-12-18 |
| [MyWB](https://github.com/MasaakiU/MyWB-releases) | 0 | 1 | 2026-12-25 |
| [Brightfield Neurite Quant by Tingxi Tang](https://github.com/TingxiTang/brightfield-neurite-quant) | 4 | 1 | 2026-12-15 |
| [NVIDIA BioNeMo Agent Toolkit](https://github.com/NVIDIA-BioNeMo/bionemo-agent-toolkit) | 555 | 52 | 2026-12-13 |
| [NVIDIA MedTech Medical AI Skills](https://github.com/NVIDIA-Medtech/medical-AI-skills) | 244 | 26 | 2026-12-14 |
| [NVIDIA Skills - Biomedical selection](https://github.com/NVIDIA/skills) | 4,688 | 23 | 2026-12-18 |
| [OpenAI Life Science Research](https://github.com/openai/plugins/tree/HEAD/plugins/life-science-research) | 13,824 | 45 | 2026-12-13 |
| [OpenAI NGS Analysis](https://github.com/openai/plugins/tree/HEAD/plugins/ngs-analysis) | 13,824 | 16 | 2027-01-01 |
| [OpenAI Zotero](https://github.com/openai/plugins/tree/HEAD/plugins/zotero) | 13,824 | 1 | 2027-01-01 |
| [OptimusKG - Zitnik Lab at Harvard Medical School](https://github.com/mims-harvard/OptimusKG) | 172 | 2 | 2026-12-17 |
| [Paper Search Pro](https://github.com/O0000-code/paper-search-pro) | 310 | 1 | 2026-12-13 |
| [PaperJury](https://github.com/Spark-To-Paper-Skills/paperjury) | 1,259 | 1 | 2026-12-13 |
| [Patsnap Life Sciences](https://github.com/patsnap/lifescience-plugin) | 3 | 2 | 2026-12-25 |
| [Rebuttal Skill by TobiasLee](https://github.com/TobiasLee/Rebuttal-Skill) | 543 | 1 | 2026-12-17 |
| [Researcher Skills by Vadym Khodak](https://github.com/vadym-khodak/researcher-skills) | 17 | 28 | 2026-12-16 |
| [Royer Lab napari-mcp](https://github.com/royerlab/napari-mcp) | 48 | 1 | 2026-12-14 |
| [Scientific Figure Design](https://github.com/qhy991/Scientific-Figure-Design) | 70 | 1 | 2026-12-19 |
| [SciVisAgentSkills](https://github.com/KuangshiAi/SciVisAgentSkills) | 56 | 1 | 2026-12-13 |
| [Seqera Nextflow Plugin](https://github.com/seqeralabs/nextflow-plugin) | 15 | 5 | 2026-12-13 |
| [Braingeneers SpikeLab](https://github.com/braingeneers/SpikeLab) | 28 | 6 | 2026-12-14 |
| [Bioinformatics Agent Skills by ssinder](https://github.com/ssinder/bioinformatics-agent-skills) | 141 | 17 | 2026-12-14 |
| [St Jude CAB](https://github.com/stjudecab/CAB-aiSkills) | 18 | 2 | 2026-12-18 |
| [HKUSTDial Supervisor-Skills](https://github.com/HKUSTDial/Supervisor-Skills) | 15,809 | 10 | 2026-12-17 |
| [GYQ66 Transcriptome Kit](https://github.com/GYQ66/transcriptome-kit) | 3 | 2 | 2026-12-18 |
| **Total** | | **972** | |

<!-- END SOURCE COUNTS -->

Dates refer to source checks in UTC. GitHub links point to the revisions
we checked. ClawBio links open the current catalogue; the stored checksum
identifies the version of the directory we consulted. Coverage is selective.
A source check confirms that a reference exists, not that the workflow runs.

The [Academic Writing Skills](https://dolmeda-dbm.github.io/bioskills/#source=academic-writing-skills)
filter shows the two English entries. Choose `academic-writing-skills` for
drafting and revision or `paper-review` for a critique without edits by
default. Translations are not counted as separate tools.

The [NVIDIA BioNeMo](https://dolmeda-dbm.github.io/bioskills/#source=nvidia-bionemo)
filter covers all 52 entries in the [official Skill Catalog](https://github.com/NVIDIA-BioNeMo/bionemo-agent-toolkit/blob/f53daaafc9e6292a15a1c521f46f9bf76dc082ca/README.md#skill-catalog):
11 library skills, 26 open-model skills, 13 NIM skills and 2 workflows.
Each name has its own record, even when NVIDIA lists several names in one
table row. Copies distributed with plugins do not count as additional skills.

[NVIDIA MedTech](https://dolmeda-dbm.github.io/bioskills/#source=nvidia-medtech)
lists 17 [research tools](https://dolmeda-dbm.github.io/bioskills/#source=nvidia-medtech&q=MedTech+wrapper) and 9 [technical verifiers](https://dolmeda-dbm.github.io/bioskills/#source=nvidia-medtech&q=verifier).
The verifiers inspect outputs or records; they do not establish clinical
accuracy. The two test fixtures are not catalogue entries.

[K-Dense Drug Discovery Agent Skills](https://dolmeda-dbm.github.io/bioskills/#source=k-dense-drug-discovery)
covers 37 topics, from genetic evidence for drug targets to clinical trials
and post-marketing safety. Each reference points to the corresponding row
in the K-Dense catalogue. Use the source filter to distinguish these skills
from those with the same name in K-Dense Scientific Agent Skills.

[Literature Review Skills by Xuzhen Li](https://dolmeda-dbm.github.io/bioskills/#source=literature-review-skills)
covers 18 tasks from scoping a review to responding to reviewers.
Its `review-writing` entry revises an existing draft, whereas LabClaw’s
entry of the same name starts from an outline.

[Bioinformatics Agent Skills by ssinder](https://dolmeda-dbm.github.io/bioskills/#source=ssinder)
includes 17 skills for tasks such as analysing RNA-seq data, exploring
protein structures, searching the literature and preparing figures.
The source filter distinguishes `bulk-rnaseq` and `literature-search`
from the skills of the same name in K-Dense and LabClaw, respectively.

[SpikeLab](https://dolmeda-dbm.github.io/bioskills/#source=spikelab)
includes five skills and a separate MCP server. For raw electrophysiology
recordings, look for spike sorting. For spike times already assigned to
units, look for spike train analysis and visualisation.

[Royer Lab’s napari-mcp](https://dolmeda-dbm.github.io/bioskills/#q=napari-mcp)
is an MCP server and viewer plugin, not an installable skill. It can control
a running napari session, execute Python and install packages. Use it only
in a trusted environment. Searching BioSkills does not start the server.

[Anthropic’s bio-research plugin](plugins/bio-research.md) is listed
separately. Its six skills and eleven MCP connectors are not included in
these totals.

## Contribute and cite

[Suggest a skill or correct a description](CONTRIBUTING.md). Please include
a link to the original source and an example of a question the skill answers.

To cite BioSkills, use [CITATION.cff](CITATION.cff) and identify the revision
you used. Cite the original methods, software and datasets separately.

The [MIT licence](LICENSE) applies to the original BioSkills code. Each
third-party skill, dataset and software package retains its own terms.
