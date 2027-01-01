from collections import Counter
import copy
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import tempfile
import unittest

import bioskills
from render_catalogue import render_pages


class PageLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if "id" in values:
            self.ids.append(values["id"])
        if tag == "a":
            self.links.append(values["href"])


class CatalogueTest(unittest.TestCase):
    def setUp(self):
        self.data = bioskills.load_catalog(bioskills.ROOT / "catalog.json")

    def test_research_writing_figures_and_transcriptomics(self):
        for source, names in {
            "kalaris-labs": {"citation-verification", "ml-paper-writing"},
            "jadense": {"jds-figure"},
            "stjude-cab": {"bioinformatics-reporting", "custom-ES-plot-GSEApy"},
            "mobility-manuscripts": {"mobility-manuscripts"},
            "transcriptome-kit": {"bulk-rnaseq-analysis", "msigdb-pathway-gene-lookup"},
        }.items():
            rows = [r for r in self.data["entries"] if r["source"] == source]
            self.assertEqual({r["name"] for r in rows}, names)
            for row in rows:
                self.assertIn(row["id"], {m["id"] for m in
                              bioskills.search(self.data, row["name"], source=source)})
                self.assertTrue(row["license"])

    def test_biomedical_ai_skills_references(self):
        rows = [r for r in self.data["entries"] if r["source"] == "biomedical-ai-skills"]
        self.assertEqual(len(rows), 16)
        self.assertTrue(all(r["license"] == "MIT" for r in rows))
        for query, name in (("immune deconvolution", "immune-deconvolution"),
                            ("radiotherapy", "radiotherapy-response"),
                            ("Kaplan-Meier", "survival-analysis")):
            ids = [m["id"] for m in bioskills.search(self.data, query)]
            self.assertIn("biomedical-ai-skills:" + name, ids)

    def test_openai_zotero_and_ngs_references(self):
        ngs = {r["name"] for r in self.data["entries"] if r["source"] == "openai-ngs-analysis"}
        self.assertEqual(len(ngs), 16)
        self.assertFalse(ngs & {"ngs-amplicon-microbiome", "ngs-shotgun-metagenomics"})
        for query, key in (("Zotero", "openai-zotero:zotero"),
                           ("CUT&RUN", "openai-ngs-analysis:ngs-chip-cutrun-peaks-qc"),
                           ("demultiplexing", "openai-ngs-analysis:ngs-bcl-to-fastq"),
                           ("somatic variants", "openai-ngs-analysis:ngs-dna-somatic-variants")):
            self.assertIn(key, [m["id"] for m in bioskills.search(self.data, query)])

    def test_academic_paper_reviewer_reference(self):
        rows = [r for r in self.data["entries"] if r["source"] == "academic-research-skills"]
        self.assertEqual([r["name"] for r in rows], ["academic-paper-reviewer"])
        self.assertEqual(rows[0]["license"], "CC BY-NC 4.0")
        matches = list(bioskills.search(self.data, "simulated peer review"))
        self.assertIn(rows[0]["id"], [m["id"] for m in matches[:3]])

    def test_patsnap_and_asset_comps_references(self):
        rows = {r["id"]: r for r in self.data["entries"]}
        patsnap = [r for r in rows.values() if r["source"] == "patsnap-lifescience"]
        self.assertEqual(sorted(r["name"] for r in patsnap),
                         ["ls-biomarker-analysis", "ls-drug-development-pathway"])
        for row in patsnap:
            self.assertTrue(any("Patsnap Open account" in v for v in row["requirements"]))
        self.assertIn("anthropic-life-sciences:asset-comps", rows)
        matches = list(bioskills.search(self.data, "companion diagnostics"))
        self.assertIn("patsnap-lifescience:ls-biomarker-analysis", [m["id"] for m in matches[:3]])

    def test_mywb_mcp_reference(self):
        rows = [r for r in self.data["entries"] if r["source"] == "mywb"]
        self.assertEqual([r["name"] for r in rows], ["MyWB-releases"])
        self.assertEqual(rows[0]["kinds"], ["mcp-server"])
        self.assertIn("Proprietary", rows[0]["license"])
        matches = list(bioskills.search(self.data, "western blot"))
        self.assertIn(rows[0]["id"], [m["id"] for m in matches[:3]])

    def test_clawbio_december_additions(self):
        rows = {r["name"]: r for r in self.data["entries"] if r["source"] == "clawbio"}
        for name in ['analyze-fasta', 'bio-orchestrator', 'busco-assessor', 'crispr-screen-triage', 'ena-fetch', 'genome-build-check', 'illumina-bridge', 'ncbi-datasets', 'nfcore-rnastructurome-wrapper', 'omics-target-evidence-mapper', 'seq-wrangler', 'struct-predictor', 'target-validation-scorer']:
            self.assertEqual(rows[name]["references"], ["https://clawbio.ai/skills.html#" + name])
        for name in ("genome-match", "recombinator", "claw-metagenomics"):
            self.assertNotIn(name, rows)
        matches = list(bioskills.search(self.data, "GRCh37 GRCh38", source="clawbio"))
        self.assertIn("clawbio:genome-build-check", [m["id"] for m in matches[:3]])

    def test_k_dense_december_additions(self):
        rows = {r["name"]: r for r in self.data["entries"] if r["source"] == "k-dense"}
        for name in ['alphagenome', 'genomic-intelligence', 'lab-hardware-cad', 'opentrons-integration', 'pacsomatic', 'phylogenetics', 'primer-design', 'pylabrobot']:
            row = rows[name]
            self.assertEqual(row["references"], [
                f"https://github.com/K-Dense-AI/scientific-agent-skills/blob/{row['revision']}/skills/{name}/SKILL.md"
            ])
        self.assertNotIn("dhdna-profiler", rows)
        matches = list(bioskills.search(self.data, "primer design", source="k-dense"))
        self.assertIn("k-dense:primer-design", [m["id"] for m in matches[:3]])

    def test_jameshyojaelee_lab_skills_scope(self):
        source = "jameshyojaelee-lab-skills"
        rows = [r for r in self.data["entries"] if r["source"] == source]
        self.assertEqual(sorted(r["name"] for r in rows), [
            "cell-count", "gel-quant", "library-quant", "qpcr-quant", "tapestation-qc",
        ])
        for row in rows:
            self.assertEqual(row["references"], [
                f"https://github.com/jameshyojaelee/lab-skills/blob/{row['revision']}/skills/{row['name']}/SKILL.md"
            ])
        matches = bioskills.search(self.data, "TapeStation", source=source)
        self.assertIn(f"{source}:tapestation-qc", [m["id"] for m in matches])

    def test_citation_snowball_root_skill(self):
        source = "citation-snowball"
        rows = [r for r in self.data["entries"] if r["source"] == source]
        self.assertEqual([r["name"] for r in rows], ["citation-snowball"])
        self.assertEqual(rows[0]["references"], [
            f"https://github.com/Andy-LZH/citation-snowball/blob/{rows[0]['revision']}/SKILL.md"
        ])
        matches = bioskills.search(self.data, "snowball", source=source)
        self.assertEqual([m["id"] for m in matches], [rows[0]["id"]])

    def test_bile_acid_msms_annotation_root_skill(self):
        source = "bile-acid-msms-annotation"
        rows = [r for r in self.data["entries"] if r["source"] == source]
        self.assertEqual([r["name"] for r in rows], ["bile-acid-msms-annotation"])
        self.assertEqual(rows[0]["references"], [
            f"https://github.com/wilhan-nunes/bile-acid-msms-annotation/blob/{rows[0]['revision']}/SKILL.md"
        ])
        matches = bioskills.search(self.data, "bile acid", source=source)
        self.assertEqual([m["id"] for m in matches], [rows[0]["id"]])

    def test_scientific_figure_design_root_skill(self):
        source = "scientific-figure-design"
        rows = [r for r in self.data["entries"] if r["source"] == source]
        self.assertEqual([r["name"] for r in rows], ["Scientific-Figure-Design"])
        self.assertEqual(rows[0]["references"], [
            f"https://github.com/qhy991/Scientific-Figure-Design/blob/{rows[0]['revision']}/SKILL.md"
        ])
        matches = bioskills.search(self.data, "Draw.io", source=source)
        self.assertEqual([m["id"] for m in matches], [rows[0]["id"]])

    def test_microsoft_research_biology_selection(self):
        source = "microsoft-research"
        rows = [r for r in self.data["entries"] if r["source"] == source]
        self.assertEqual({r["name"] for r in rows}, {"msresearch-bioemu", "msresearch-dayhoff"})
        for row in rows:
            self.assertEqual(row["references"], [
                f"https://github.com/microsoft/vibe-kit/blob/{row['revision']}/skills/{row['name']}/SKILL.md"
            ])
            matches = bioskills.search(self.data, row["name"].split("-")[-1], source=source)
            self.assertEqual([m["id"] for m in matches], [row["id"]])

    def test_google_deepmind_selection(self):
        source = "google-deepmind"
        rows = [r for r in self.data["entries"] if r["source"] == source]
        self.assertEqual(len(rows), 36)
        self.assertTrue({"credentials", "uv", "workflow_skill_creator", "predictingthepast"}
                        .isdisjoint(r["name"] for r in rows))
        for row in rows:
            self.assertEqual(row["references"], [
                f"https://github.com/google-deepmind/science-skills/blob/{row['revision']}/skills/{row['name']}/SKILL.md"
            ])
        for term, expected in (("AlphaGenome", 3), ("JASPAR", 1), ("UniBind", 1),
                               ("OpenAlex", 1), ("arXiv", 1)):
            self.assertEqual(len(list(bioskills.search(self.data, term, source=source))), expected)
        self.assertGreater(len({r["source"] for r in self.data["entries"]
                                if r["name"].replace("_", "-") == "clinvar-database"}), 1)

    def test_nvidia_biomedical_selection(self):
        rows = [r for r in self.data["entries"] if r["source"] == "nvidia-skills"]
        self.assertEqual(len(rows), 23)
        for prefix, total in (("bioir-", 3), ("digital-health-", 4),
                              ("ambient-healthcare-", 1), ("i4h-", 15)):
            self.assertEqual(sum(r["name"].startswith(prefix) for r in rows), total)
        for row in rows:
            self.assertEqual(row["references"], [
                f"https://github.com/NVIDIA/skills/blob/{row['revision']}/skills/{row['name']}/SKILL.md"
            ])
        for term, name in (("clinical speech recognition", "digital-health-clinical-asr-eval"),
                           ("medical robotics", "i4h-workflow"),
                           ("BioIR", "bioir-bench-perf-oss")):
            results = bioskills.search(self.data, term, source="nvidia-skills")
            self.assertIn(name, [r["name"] for r in results])

    def test_optimuskg_interfaces(self):
        rows = list(bioskills.search(self.data, "optimuskg", source="optimuskg"))
        self.assertEqual(len(rows), 2)
        by_kind = {"mcp-server" in row["kinds"]: row for row in rows}
        for server, path in [(False, "skills/optimuskg/SKILL.md"), (True, "README.md")]:
            row = by_kind[server]
            self.assertEqual(row["references"], [
                f"https://github.com/mims-harvard/OptimusKG/blob/{row['revision']}/{path}"
            ])
        self.assertIn("selected tables", by_kind[False]["description"])
        self.assertIn("first use", by_kind[True]["description"])

    def test_supervisor_scope_and_origin(self):
        rows = list(bioskills.search(self.data, source="supervisor-skills"))
        self.assertEqual(len(rows), 10)
        for row in rows:
            name = row["name"]
            self.assertNotIn(name, {"tech-paper-template", "benchmark-paper-template"})
            folder = "others" if name in {"drawio-reconstruction", "rebuttal-guidance"} else "skills"
            self.assertIn("not biomedical research", row["description"])
            self.assertEqual(row["references"], [
                f"https://github.com/HKUSTDial/Supervisor-Skills/blob/{row['revision']}/{folder}/{name}/SKILL.md"
            ])

    def test_rebuttal_skill_by_declared_name(self):
        rows = list(bioskills.search(self.data, "academic-rebuttal", source="rebuttal-skill"))
        self.assertEqual([r["id"] for r in rows], ["rebuttal-skill:Rebuttal-Skill"])
        self.assertEqual(rows[0]["references"], [
            f"https://github.com/TobiasLee/Rebuttal-Skill/blob/{rows[0]['revision']}/SKILL.md"
        ])

    def test_intersection(self):
        ids = {x["id"] for x in bioskills.search(self.data, area="proteomics", kind="database")}
        self.assertIn("clawbio:pride-fetch", ids)
        self.assertNotIn("clawbio:proteomics-de", ids)

    def test_category_filters_are_intersections(self):
        def ids(*categories):
            return {row['id'] for row in bioskills.search(self.data, categories=categories)}

        hits = ids('proteomics', 'databases')
        self.assertIn('clawbio:pride-fetch', hits)
        self.assertEqual(hits, ids('proteomics') & ids('databases'))
        self.assertTrue(ids('other'))
        self.assertFalse(ids('other', 'proteomics'))

    def test_spatial_transcriptomics_and_aliases(self):
        self.assertIn("clawbio:spatial-transcriptomics",
                      {x["id"] for x in bioskills.search(self.data, "spatial transcriptomics")})
        self.assertIn("openai-life-science:cellxgene-skill",
                      {x["id"] for x in bioskills.search(self.data, "scRNAseq")})

    def test_checks_readme(self):
        bioskills.sync_readme(self.data, bioskills.ROOT / "README.md")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "README.md"
            path.write_text("<!-- BEGIN CATALOGUE SIZE -->\nstale\n<!-- END CATALOGUE SIZE -->\n"
                            f"{bioskills.BEGIN}\nstale\n{bioskills.END}\n")
            with self.assertRaisesRegex(ValueError, "out of date"):
                bioskills.sync_readme(self.data, path)
            bioskills.sync_readme(self.data, path, write=True)
            bioskills.sync_readme(self.data, path)
            skills = sum("mcp-server" not in row["kinds"] for row in self.data["entries"])
            self.assertIn(f"{skills:,} skills", path.read_text())
            servers = len(self.data["entries"]) - skills
            self.assertIn(f"{servers} MCP server" + ("s" if servers != 1 else "") + " ·", path.read_text())
            stale = path.read_text().replace(" skills ·", "stale skill count")
            path.write_text(stale)
            with self.assertRaisesRegex(ValueError, "out of date"):
                bioskills.sync_readme(self.data, path)

    def test_napari_server_is_distinct_from_napari_skill(self):
        rows = list(bioskills.search(self.data, "napari", kind="mcp-server"))
        self.assertEqual([r["id"] for r in rows], ["royerlab:napari-mcp"])
        self.assertTrue(rows[0]["references"][0].endswith("/README.md"))
        self.assertIn("scivisagentskills:napari-viz",
                      {r["id"] for r in bioskills.search(self.data, "napari")})

    def test_lisar_workflow(self):
        self.assertEqual(self.data["sources"]["lisar"]["label"], "DBM-OlmedaLab")
        self.assertEqual(self.data["sources"]["lisar"]["url"], "https://github.com/DBM-OlmedaLab/lisaR")
        results = list(bioskills.search(self.data, source="lisar",
            categories=["bulk-rna-seq", "proteomics", "pathways-and-multiomics"]))
        self.assertEqual(len(results), 1)
        record = results[0]
        self.assertEqual(record["id"], "lisar:lisa-r-analysis")
        self.assertEqual(record["references"], [
            f"https://github.com/DBM-OlmedaLab/lisaR/blob/{record['revision']}/skills/lisa-r-analysis/SKILL.md"
        ])
        self.assertFalse(list(bioskills.search(self.data, "raw RNA-seq counts", source="lisar")))

    def test_anthropic_nextflow_pipelines(self):
        for pipeline, category in (("rnaseq", "bulk-rna-seq"), ("sarek", "genomics"),
                                   ("atacseq", "epigenomics")):
            rows = list(bioskills.search(self.data, "nf-core/" + pipeline,
                                         source="anthropic-knowledge-work",
                                         categories=["workflow-management", category]))
            self.assertEqual([r["name"] for r in rows], ["nextflow-development"])

    def test_idc_original_and_k_dense_are_distinct(self):
        rows = list(bioskills.search(self.data, "imaging-data-commons",
                                     categories=["medical-imaging", "databases"]))
        matches = {r["source"]: r for r in rows if r["name"] == "imaging-data-commons"}
        self.assertIn("k-dense", matches)
        original = matches["idc"]
        self.assertEqual(original["references"], [
            f"https://github.com/ImagingDataCommons/imaging-data-commons-skill/blob/{original['revision']}/SKILL.md"
        ])

    def test_neurite_quant(self):
        rows = list(bioskills.search(self.data, "neurite tracing", source="neurite-quant",
            categories=["microscopy", "neuroscience", "data-preparation-qc"]))
        self.assertEqual([r["id"] for r in rows], ["neurite-quant:neurite-quant"])
        self.assertEqual(rows[0]["references"], [
            f"https://github.com/TingxiTang/brightfield-neurite-quant/blob/{rows[0]['revision']}/skills/neurite-quant/SKILL.md"
        ])

    def test_k_dense_drug_discovery(self):
        source = "k-dense-drug-discovery"
        lines = {
            "open-targets": 140,
            "chembl": 141,
            "uniprot-rcsb": 142,
            "chemical-space": 143,
            "patent-landscape": 144,
            "depmap": 150,
            "primekg": 151,
            "ncats-arax": 152,
            "target-safety": 153,
            "rdkit": 159,
            "datamol": 160,
            "medchem": 161,
            "molfeat": 167,
            "deepchem": 168,
            "pytdc": 169,
            "admet-prediction": 170,
            "autodock-vina": 176,
            "boltz": 177,
            "diffdock": 178,
            "molecular-dynamics": 179,
            "esm": 180,
            "binding-site-analysis": 181,
            "free-energy-perturbation": 182,
            "antibody-engineering": 188,
            "glycoengineering": 189,
            "protein-binder-design": 190,
            "immunogenicity": 191,
            "rowan": 197,
            "tamarind": 198,
            "adaptyv": 199,
            "generative-design": 205,
            "retrosynthesis": 206,
            "clinicaltrials": 212,
            "openfda": 213,
            "pkpd-translation": 214,
            "degraders": 220,
            "oligonucleotides": 221,
        }
        rows = list(bioskills.search(self.data, source=source))
        self.assertEqual(len(rows), 37)
        self.assertEqual({row["name"] for row in rows}, set(lines))
        self.assertEqual(list(bioskills.search(self.data, source=source,
                                               categories=["drug-discovery"])), rows)
        for row in rows:
            self.assertIn("drug discovery", row["keywords"])
            self.assertEqual(row["references"], [
                f"https://github.com/K-Dense-AI/drug-discovery-agent-skills/blob/{row['revision']}/README.md?plain=1#L{lines[row['name']]}"
            ])
        matches = {r["source"] for r in bioskills.search(self.data, "depmap") if r["name"] == "depmap"}
        self.assertTrue({"k-dense", source} <= matches)

    def test_ssinder_source_and_namesakes(self):
        rows = list(bioskills.search(self.data, source="ssinder"))
        self.assertEqual(len(rows), 17)
        for row in rows:
            self.assertEqual(row["references"], [
                f"https://github.com/ssinder/bioinformatics-agent-skills/blob/{row['revision']}/skills/{row['name']}/SKILL.md"
            ])
        for name, other in [("bulk-rnaseq", "k-dense"), ("literature-search", "labclaw")]:
            matches = {r["source"] for r in bioskills.search(self.data, name) if r["name"] == name}
            self.assertTrue({"ssinder", other} <= matches)

    def test_researcher_skills_and_mageck(self):
        rows = list(bioskills.search(self.data, source="researcher-skills"))
        self.assertEqual(len({r["name"] for r in rows}), 28)
        for row in rows:
            self.assertEqual(row["references"], [
                f"https://github.com/vadym-khodak/researcher-skills/blob/{row['revision']}/skills/{row['name']}/SKILL.md"
            ])
        for query, source, category, target in [
            ("figure legends", "researcher-skills", "visualization", "figure-caption"),
            ("rebuttal", "researcher-skills", "manuscript-review", "peer-review-response"),
            ("MAGeCK", "k-dense", "statistics", "mageck"),
        ]:
            hits = bioskills.search(self.data, query, source=source, categories=[category])
            self.assertIn(target, {r["name"] for r in hits})

    def test_adaptyv_bio_catalogue(self):
        lines = {
            "alphafold": 32,
            "bindcraft": 22,
            "binder-design": 62,
            "binding-characterization": 56,
            "boltz": 31,
            "boltzgen": 21,
            "campaign-manager": 64,
            "cell-free-expression": 55,
            "chai": 30,
            "esm": 33,
            "foldseek": 48,
            "germinal": 25,
            "ipsae": 40,
            "ligandmpnn": 28,
            "mosaic": 24,
            "pdb": 46,
            "protein-design-workflow": 63,
            "protein-qc": 39,
            "proteinmpnn": 27,
            "protenix": 26,
            "rfdiffusion": 23,
            "setup": 49,
            "solublempnn": 29,
            "uniprot": 47,
        }
        rows = list(bioskills.search(self.data, source="adaptyv-bio"))
        self.assertEqual({row["name"] for row in rows}, set(lines))
        for row in rows:
            self.assertEqual(row["references"], [
                f"https://github.com/adaptyvbio/protein-design-skills/blob/{row['revision']}/"
                f"docs/skills.md?plain=1#L{lines[row['name']]}"
            ])

    def test_aris_canonical_references(self):
        rows = list(bioskills.search(self.data, source="aris"))
        self.assertEqual(len({r["name"] for r in rows}), 99)
        servers = {r["name"] for r in rows if "mcp-server" in r["kinds"]}
        self.assertEqual(servers, set(['antigravity-exec', 'claude-review', 'codex-exec', 'codex-image2', 'cursor-exec', 'gemini-review', 'grok-exec', 'llm-chat', 'manual-review', 'minimax-chat', 'model-worker']))
        for row in rows:
            name = row["name"]
            filename = "server.py" if name in ("llm-chat", "minimax-chat") else "README.md"
            path = f"mcp-servers/{name}/{filename}" if name in servers else f"skills/{name}/SKILL.md"
            self.assertEqual(row["references"], [self.data["sources"]["aris"]["url"] +
                                                  "/blob/" + row["revision"] + "/" + path])
        self.assertIn("aris:citation-audit", {r["id"] for r in bioskills.search(
            self.data, "citation verification", source="aris", categories=["literature"])})

    def test_spikelab_roles(self):
        results = list(bioskills.search(self.data, source="spikelab"))
        self.assertEqual(len(results), 6)
        self.assertEqual(sum(r["references"][0].endswith("/SKILL.md") for r in results), 5)
        servers = list(bioskills.search(self.data, source="spikelab", kind="mcp-server"))
        self.assertEqual([r["name"] for r in servers], ["spikelab-mcp"])
        self.assertTrue(servers[0]["references"][0].endswith("/guides/mcp_server.rst"))
        hits = bioskills.search(self.data, source="spikelab", categories=["neuroscience", "visualization"])
        self.assertEqual({r["name"] for r in hits}, {"spikelab-analysis-implementer", "spikelab-spikesorter"})

    def test_description_is_searchable(self):
        hits = list(bioskills.search(self.data, "mass spectrometry datasets", kind="database"))
        self.assertIn("clawbio:pride-fetch", {row["id"] for row in hits})

    def test_markdown_views_cover_exact_catalogue(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bioskills.sync_markdown_views(self.data, root, write=True)
            bioskills.sync_markdown_views(self.data, root)
            source = (root / "docs" / "by-source.md").read_text()
            grouped = (root / "docs" / "by-type.md").read_text()
            # A source table can list several entries in the same row.
            counts = Counter()
            grouped_counts = Counter()
            for row in self.data["entries"]:
                for ref in row["references"]:
                    counts[ref] += 1
                    grouped_counts[ref] += len(row["categories"])
            for ref, count in counts.items():
                self.assertEqual(source.count(f"({ref})"), count)
                self.assertEqual(grouped.count(f"({ref})"), grouped_counts[ref])
            (root / "docs" / "by-source.md").write_text("stale")
            with self.assertRaisesRegex(ValueError, "out of date"):
                bioskills.sync_markdown_views(self.data, root)

    def test_html_views_link_to_every_entry_and_have_valid_anchors(self):
        for path, html in render_pages(self.data).items():
            with self.subTest(path=path):
                page = PageLinks()
                page.feed(html)
                self.assertEqual(len(page.ids), len(set(page.ids)))
                self.assertLessEqual({link[1:] for link in page.links if link.startswith("#")},
                                     set(page.ids))
                for row in self.data["entries"]:
                    self.assertLessEqual(set(row["references"]), set(page.links))
                    self.assertIn(escape(row["description"]), html)

    def test_rejects_duplicate_and_unapproved_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "catalog.json"
            (path.parent / 'categories.json').write_text(json.dumps(self.data.category_labels))
            duplicate = copy.deepcopy(self.data)
            duplicate["entries"].append(duplicate["entries"][0])
            path.write_text(json.dumps(duplicate))
            with self.assertRaisesRegex(ValueError, "duplicate"):
                bioskills.load_catalog(path)
            extra = copy.deepcopy(self.data)
            extra["entries"][0]["private_notes"] = "not for export"
            path.write_text(json.dumps(extra))
            with self.assertRaisesRegex(ValueError, "entry fields"):
                bioskills.load_catalog(path)

    def test_bionemo_catalogue_coverage(self):
        # NVIDIA Skill Catalog at the cited revision, grouped by source line.
        revision = "f53daaafc9e6292a15a1c521f46f9bf76dc082ca"
        rows = [r for r in self.data["entries"] if r["source"] == "nvidia-bionemo"]
        self.assertEqual(len(rows), 52)
        self.assertEqual({r["revision"] for r in rows}, {revision})
        prefix = self.data["sources"]["nvidia-bionemo"]["url"] + "/blob/" + revision + "/"
        expected = {
            43: {"protein-binder-design", "complexa-binder-design"},
            44: {"drug-discovery-pipeline"},
            45: {"msa-structure-prediction-pipeline"},
            46: {"boltz2-nim"},
            47: {"diffdock-nim"},
            48: {"evo2-nim"},
            49: {"genmol-nim"},
            50: {"molmim-nim"},
            51: {"msa-search-nim"},
            52: {"openfold2-nim"},
            53: {"openfold3-nim"},
            54: {"proteinmpnn-nim"},
            55: {"rfd4-proteina-nim"},
            56: {"rfdiffusion-nim"},
            57: {
                "rfd4-proteina-setup", "rfd4-proteina-annotated-cif", "rfd4-proteina-generate",
                "rfd4-proteina-search", "rfd4-proteina-evaluate", "rfd4-proteina-autoresearch",
                "rfd4-proteina-commitment-curves", "rfd4-proteina-campaign",
                "rfd4-proteina-package"
            },
            58: {
                "complexa-setup", "complexa-target", "complexa-design", "complexa-sweep",
                "complexa-evaluate-pdbs"
            },
            59: {
                "kermt-setup", "kermt-infer", "kermt-embed", "kermt-finetune",
                "kermt-continue-pretrain", "kermt-pretrain-scratch", "kermt-add-cmim-pretrain",
                "kermt-monitor"
            },
            60: {"codonfm-setup", "codonfm-embed", "codonfm-score", "codonfm-finetune"},
            61: {"parabricks", "genomics-workflow-acceleration"},
            62: {"nvmolkit-usage"},
            63: {"cuequivariance", "cuequivariance-jax", "cuequivariance-torch"},
            64: {
                "cupotential-install", "cupotential-openmm", "cupotential-custom-potentials",
                "cupotential-validate", "cupotential-benchmark"
            },
        }
        lines = {name: line for line, names in expected.items() for name in names}
        self.assertEqual({row["name"] for row in rows}, set(lines))
        for row in rows:
            self.assertEqual(len(row["references"]), 1)
            ref = row["references"][0]
            name = row["name"]
            if ref.startswith(prefix + "README.md?"):
                self.assertEqual(ref, prefix + "README.md?plain=1#L" + str(lines[name]))
            else:
                self.assertTrue(ref.endswith("/" + name + "/SKILL.md"))

    def test_medtech_roles(self):
        rows = list(bioskills.search(self.data, source="nvidia-medtech"))
        self.assertEqual(len(rows), 26)
        for query, folder, count in (("MedTech wrapper", "skills", 17),
                                     ("verifier", "verifiers", 9)):
            expected = {r["id"] for r in rows if r["references"][0].endswith(
                f"/{folder}/{r['name']}/SKILL.md")}
            self.assertEqual(len(expected), count)
            results = bioskills.search(self.data, query, source="nvidia-medtech")
            self.assertEqual({r["id"] for r in results}, expected)

    def test_scientific_metadata(self):
        for row in self.data["entries"]:
            with self.subTest(id=row["id"]):
                self.assertTrue(row.get("keywords"))
                self.assertNotIn("See the original entry", row["description"])

    def test_rejects_malformed_skill_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "categories.json").write_text(json.dumps(self.data.category_labels))
            path = root / "catalog.json"
            for field, value in (("keywords", []), ("inputs", "FASTQ"),
                                 ("outputs", [""]), ("execution", [True]),
                                 ("software", ["Scanpy", "scanpy"]),
                                 ("requirements", ["API key\n"]), ("license", ["MIT"])):
                with self.subTest(field=field):
                    bad = copy.deepcopy(self.data)
                    bad["entries"][0][field] = value
                    path.write_text(json.dumps(bad))
                    with self.assertRaisesRegex(ValueError, "invalid " + field):
                        bioskills.load_catalog(path)

    def test_reference_is_bound_to_source_and_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "catalog.json"
            (path.parent / 'categories.json').write_text(json.dumps(self.data.category_labels))
            row = self.data["entries"][0]
            row["references"] = [row["references"][0].replace(row["revision"], "0" * 40)]
            path.write_text(json.dumps(self.data))
            with self.assertRaisesRegex(ValueError, "unbound"):
                bioskills.load_catalog(path)


if __name__ == "__main__":
    unittest.main()
