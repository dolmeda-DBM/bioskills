# bio-research

- **Publisher:** Anthropic.
- **Kind:** third-party plugin reference.
- **Source:** [anthropics/knowledge-work-plugins · bio-research](https://github.com/anthropics/knowledge-work-plugins/tree/ac1fedc80c3113d3e2dee55b7c5a17ff887d0c25/bio-research).
- **Version:** 1.2.0. **Checked:** 2026-12-10.
- **Coverage:** six upstream skill files and eleven upstream MCP declarations.
- **Scope:** this is the public bio-research plugin, not the complete
  built-in Claude Science catalogue.

## MCP connector inventory

The [pinned upstream manifest](https://github.com/anthropics/knowledge-work-plugins/blob/ac1fedc80c3113d3e2dee55b7c5a17ff887d0c25/bio-research/.mcp.json)
is the source for connector IDs and endpoints. The table is a reference, not a
configuration file.

| Upstream ID | Service |
|---|---|
| pubmed | PubMed |
| biorender | BioRender |
| biorxiv | bioRxiv |
| consensus | Consensus |
| c-trials | ClinicalTrials.gov |
| chembl | ChEMBL |
| synapse | Synapse |
| wiley | Wiley |
| owkin | Owkin |
| ot | Open Targets |
| benchling | Benchling (deployment-specific endpoint placeholder) |

## Public MCP smoke tests

On 2026-12-10, five connectors initialized, listed tools, and returned a result
from a public read: PubMed (PMID 35243878), bioRxiv (one recent preprint),
ClinicalTrials.gov (NCT04753177), ChEMBL (aspirin, CHEMBL25), and Open Targets
(BRCA1). BioRender, Consensus, Synapse, Wiley and Owkin returned HTTP 401.
Benchling declares a deployment-specific endpoint placeholder and was not
called. No credentials were used. This confirms limited public reads at the
time of the check, not client integration, API parity or scientific validation.

Where a provider supports external MCP clients, an individual connector can
be evaluated without installing the plugin. Verify provider terms,
authentication, data handling, tool scopes and read-only behaviour before
using it. Prefer an existing authorised connector over duplication. Retain
direct APIs for established workflows unless the alternative is validated
for equivalent coverage and provenance.
