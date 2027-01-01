# Controlled portal projection
The site's source register may read only data/portal/kilderegister.json,
not raw source responses, data/kilderegister.json, or private diagnostics.
The projection is an eight-field reference index derived from the reviewed
register. The snapshot date is the most recent source review date; the source
blob SHA is provenance, not a signature. The feed contains no measurements,
station coordinates, legal conclusions, research extracts or new approvals.

## Manual update after reviewing source changes
1. Update the register, license, diagnostic and update-status manifests together.
2. Run python -m scripts.processors.build_portal_feed
3. Run python -m scripts.processors.build_portal_feed --check
4. Run python -m unittest discover -s tests
5. Review the generated diff and commit the metadata projection together with
   the reviewed input changes. Do not copy private candidate files into this
   repository. A new approved environmental product requires a separate gate.

No network collection, scheduled jobs, or website publishing are enabled by this
procedure. The frontend polls no provider API and has no GitHub credentials.
At entry, the private draft can request the public projection directly from the
raw GitHub endpoint; fail-closed validation rejects unexpected fields/new approval
scopes and falls back to an explicitly dated local reference snapshot if needed.
The fallback is not current environmental information. A change to this schema,
source count or identities requires explicit frontend review.

## Manually approved reference details
The separate `data/portal/manual_references.json` contains only the three
previously approved, exact factual extracts (BOE, Crossref and DataCite), sourced
from the pinned 30 December 2026 audit and the reviewed registry. Build with
`python -m scripts.processors.build_manual_references` and check with
`python -m scripts.processors.build_manual_references --check`. The builder
rejects changed identity, digest, fields or scope, omits revoked references,
requires the matching registry projection and never contacts the providers.
The browser may read the exact released snapshot after terms acceptance and
only while the online registry has the same revision and the reference is
approved. If either check fails, hide the extracts and retain original source
links. New reference snapshots require review, and do not authorize any
environmental measurement or collection. Dates identify publication metadata
(not measurement periods, legal effectiveness dates, or current conditions).

## Combined cartography and historical release gate (2027-01-01)
`data/portal/lagoon_map.json` is a separately approved, supplemental official
cartographic reference, not an environmental measurement and not a new numbered
registry entry. MITECO's source page expressly permits free use with attribution
for the downloaded 2022–2027 surface-water polygon layer. The approved extract
contains exactly ES070MSPF010300050; the display outline is simplified 25 m,
reprojected and transformed to screen coordinates. The original source reports
135.128 km²; this is a plan reference, not a current measured area. See
`DATA_LICENSES.md` and the manifest for precise provenance and required credit.

For every subsequent controlled release, use the reviewed original archive in
private storage and reviewed canonical candidates (never commit these inputs):

```sh
python -m scripts.processors.build_lagoon_map --archive "$REVIEWED_MAP_ZIP" --check
python -m scripts.processors.build_environmental_release --candidate-dir "$PRIVATE_CANDIDATES" --archive "$REVIEWED_MAP_ZIP"
python -m scripts.processors.build_environmental_release --candidate-dir "$PRIVATE_CANDIDATES" --archive "$REVIEWED_MAP_ZIP" --check
python -m scripts.processors.build_portal_feed
python -m scripts.processors.build_manual_references
python -m scripts.processors.build_portal_feed --check
python -m scripts.processors.build_manual_references --check
python -m unittest discover -s tests
```

Require documented product-specific rights, quality/calibration, unit, period,
missing-value rules, geographic verification and approval digest before adding an
entry to `metadata/environmental-product-approvals.json`. The archive-backed
check is mandatory for nonempty environmental releases and establishes geographic
containment and the derived map display point. The current approval list is empty.
The site's private release must then regenerate reviewed product pins and map
fallback, regenerate registry/reference baselines if changed, run frontend tests,
review the diff and visually test actual inputs. Exact SHA-256 pins bind map and
environmental release to the reviewed bytes; mismatch or unavailability must fail
closed. No scheduled production collection or deployment is enabled.

## Read-only CI quality gate (2027-01-01)
`python -m scripts.validators.verify_public_release` checks the exact reviewed
public projections, reviewed map digest, registry and metadata references, plus
an empty observation approval ledger. It intentionally fails if a nonempty
release is introduced; that change requires an explicit reviewed policy revision
and archive-backed verification of candidate evidence. The CI quality check is
not a scheduler for provider access, nor a data release, nor legal sign-off.
The workflow `verify-public-release.yml` uses a standard Ubuntu runner, only
read permission, exact public commit checkout, OS test dependencies, and offline
checks (normal and optimized Python). No credentials, uploads, writes, data
provider calls, or site deployment. It runs on pushes to main or manual dispatch
if installed and permitted. Local archive-backed checks remain separate.

## Dated official references (2027-01-01)
A fifth public projection, `data/portal/timeline_references.json`, contains
nine manually verified bibliographic references to existing link-only entries:
seven BOE publication dates and two MITECO press-release publication dates.
These are not dates of entry into force, actual project completion, performance,
financial amounts, station data or approval of automated source ingestion.
The exact metadata tuple and registry links are pinned by
`scripts.processors.build_timeline_references`; run it with `--check` and
the aggregate read-only verifier. Public sources only; no external outreach.
The private site may read the exact release with the matching registry revision
and use the bundled reviewed reference snapshot if transport fails, labelled
with its review date. No observation approval or production schedule changes.

## Dated economic references (2027-01-01)
A sixth projection, `data/portal/funding_references.json`, contains six original
MAPMM report snapshots (million EUR) and three separately identified funding
references (EUR). These are manually reviewed factual extracts, not payment
transactions, audited accounts, complete historical series or an environmental
release. Never aggregate cumulative snapshots or sum individual project references
with the MAPMM framework. Amounts preserve the original report precision; null
means not extracted (2022 plan). December 2024 uses the original table rather than
a later chart; May 2025 is the report month, with its graph labelled March 2025;
December 2026 amounts are rounded in the original summary. December 2022 uses its
contemporaneous 97.307 rather than the later chart's 97.306. The CORDIS grant is
whole-project funding (not lagoon restoration expenditure), dated by grant signature
and separately identifies project duration. The award reference is the announced
contract value; agreement contributions are components, not additional totals.
Source rights: MITECO [legal notice](https://www.miteco.gob.es/es/atencion-al-ciudadano/aviso-legal.html)
allows reuse with source attribution except third-party rights; [CORDIS legal
notice](https://cordis.europa.eu/about/legal/es) generally permits reuse of EU-owned
editorial content under CC BY 4.0 with attribution and modifications indicated.
Only financial facts have been manually reformatted, not report text, images or
third-party content. Original dates, direct PDF pages and source identity retained.
No change to the link-only source statuses or to the observation release ledger.
Run `python -m scripts.processors.build_funding_references --check` and the
aggregate verifier; future report changes require review and a new site pin.

## Curated bibliography (2027-01-01)
A seventh projection, `data/portal/research_references.json`, contains 16
individually reviewed citation records: 13 journal articles, two dataset
references, and one model-setup archive. This is a finite editorial selection,
not a systematic literature review or a complete publication count. Only
bibliographic identifiers, titles, publication labels, resource type, venue,
portal subject/scope labels, and evidence/original links are stored. No author
contact details, abstracts, full text, figures, underlying observations, model
results or automated API expansion. Study scopes include the lagoon, its
watershed/adjacent waters and one explicitly marked comparative study (Ría de
Vigo and Mar Menor). No counts, effects or findings generalized from studies.

The selected issue publication dates are taken from PubMed and publisher
citation pages; online or archive dates are explicitly labelled. A year or month
is not an invented exact day. Jan 2027 Polychaeta study was already indexed on
review (article date 2026-11-06; issue month 2027-01).
The rainfall/flooding article DOI 10.3390/jmse10101521 uses the actual publisher
date 2022-10-18 rather than CORDIS's inconsistent year 2024. SMARTLAGOON project
associations: [CORDIS results](https://cordis.europa.eu/project/id/101017861/results)
and [project publication list](https://www.smartlagoon.eu/es/project/).
The two previously approved single-record Crossref/DataCite DOI/date references
are crosschecked against the existing manual projection. For Nautilus, version
DOI 10.5281/zenodo.11359174 (not concept DOI 11359173) matches the previous
secondary API audit and its record. Version DOI 25014052 remains conditional
for measurements, including all documented exclusions.
The public register revision and all exact referenced source statuses are pinned.
PubMed links are manually inspected citation pages, not approved E-utilities
ingestion. SMARTLAGOON direct publisher metadata is not a Crossref API fetch.
The current web lookup could not retrieve the Crossref, OpenAlex or DataCite API
responses; prior bounded audit evidence is retained, no new API approvals.
[Crossref metadata rights](https://www.crossref.org/documentation/retrieve-metadata/rest-api/rest-api-metadata-license-information/)
distinguish bibliographic facts from copyrighted abstracts; [DataCite metadata
rights](https://support.datacite.org/docs/harvesting-datacite-doi-metadata);
[NLM rights terms](https://www.nlm.nih.gov/databases/download.html) distinguish
citation information from protected material. OpenAlex's [access policy](https://help.openalex.org/access/pricing/)
describes CC0 metadata and limited keyless/key-based service budgets.
No credentials, registration, outreach, automated runtime, or new observations.
New items require explicit review, regenerated exact projection and Site pin.
Run `python -m scripts.processors.build_research_references --check` and the
public release verifier. Source statuses and original register are unchanged.
