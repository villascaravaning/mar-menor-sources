# EUROGEL upstream review — 2026-12-31

## Scope and reproducibility

All 12 EUROGEL members (23 measurement arrays) in pinned [integrated Zenodo v4, DOI 10.5281/zenodo.25014052](https://doi.org/10.5281/zenodo.25014052) were re-read, with pinned archive/member hashes verified. [Integrated article](https://doi.org/10.1038/s41597-026-09151-6) identifies monthly sampling at 24 stations in January 2003–December 2004 under EUROGEL. [CORDIS grant EVK3-CT-2002-00074](https://cordis.europa.eu/project/id/EVK3-CT-2002-00074) confirms the 2002–2005 research project. Published project scope is not an independent match of numeric observations. No original export was obtained. No original values, derived environmental values, or reconstructed observations are included here.

Reproduce with system Python, NumPy, GDAL and libnetcdf:
`python -m scripts.validators.audit_eurogel_upstream --archive-dir /private/zenodo --geometry /private/masas-agua-supp2022-27.zip --output metadata/eurogel-upstream-audit.json`.
See [cell/axis counts and source hashes](eurogel-upstream-audit.json) and [bounded public source discovery](eurogel-upstream-discovery.json).

## Internal screening

| Product | Finite cells | Outside present polygon | Common numeric same nominal date/station/depth profile and bottom |
|---|---:|---:|---:|
| CHL | 501 | 0 | 0 |
| NH4 | 1,388 | 72 | 42 |
| NO2 | 1,352 | 72 | 5 |
| NO3 | 1,352 | 72 | 5 |
| OXY | 8,661 | 213 | 174 |
| OXY_SAT | 6,826 | 175 | 137 |
| PO4 | 1,389 | 72 | 42 |
| SiO4 | 1,352 | 72 | 5 |
| SAL | 10,349 | 269 | 209 |
| TEMP_SW | 10,528 | 275 | 209 |
| PAR | 9,076 | 227 | 179 |
| TURB | 9,192 | 231 | 185 |
| Total | 61,966 | 1,750 | 1,192 |

30,319 missing cells; zero missing flagged good and zero finite flagged missing in these records. 66/66 member pairs agree on shared station-code coordinates within 1e-5 degree and common nominal bottom depth metadata within 1e-6 m, not independent GPS or depth verification. All source time axes are sorted unique midnight labels, 19–88 dates across 2003–2004. Midnight must not be interpreted as measured time, timezone or synchronized sampling. No finite profile cell is deeper than nominal station bottom; actual depth, sensor height, tide and sampling protocol remain unresolved. CHL is a discrete laboratory variable at six stations with no numeric sample depth specified; do not infer surface or bottom. Physical/optical profile nominal layers are 0–6 m; nitrogen/phosphate/silicate layers differ by analyte (NO2, NO3, SiO4 0–1 m; NH4, PO4 0–5 m).

Do not pool profile and bottom arrays: all 1,192 numeric common same nominal date/station/depth cells agree at relative and absolute tolerance 1e-6. All 10,602 finite bottom cells have at least one finite profile cell at the same nominal time/station for the respective parameter. This is potential repeated observations, not proof either of duplicate sampling or exact alignment of other depths. Keep products separate; only merge/deduplicate with original sample identifiers and methods.

The 2022–27 MITECO polygon ES070MSPF010300050 (version 2023-09-25, scale 1:25,000, exact pinned archive hash in audit) yields 60,216 finite inside cells, 1,750 outside, none on boundary. E16 accounts for 1,670 and is approximately 29.29 m outside; RAMBLA accounts for 80 and is approximately 74.98 m outside. These are geometric screens against a later boundary, not a reconstruction of 2003–2004 shoreline or confirmation of station type. Retain both separately pending original station coordinates and historical water/shoreline/interface classification; no relocation or inferred correction. Counts are numeric cells, not independent observations.

Six finite negative turbidity cells (five profile, one bottom) are inside. 402 finite zero cells (29 CHL, 2 PAR, 371 turbidity) are not declared missing; verify detection, rounding, censoring and instrument handling, without treating zero as missing or converting negatives. Turbidity machine unit '1' conflicts with descriptive NTU; verify original instrument and unit, no NTU/FTU conversion. Oxygen mass concentration and percent saturation are distinct products. No gap filling, smoothing, unit guess or reorder.

## Original-source discovery and rights

- [CORDIS project results](https://cordis.europa.eu/project/id/EVK3-CT-2002-00074/results) and [results brief](https://cordis.europa.eu/article/id/85139-major-advancements-in-jellyplankton-management) retrieved; project outputs describe an Irish jellyplankton database, a model and a Mar Menor video survey method, not an identified original Mar Menor water chemistry/physical observation export.
- [MarineInfo project metadata](https://marineinfo.org/en/imis?module=project&proid=1465) identifies original Bergen project homepage; legacy direct HTTPS 503 and HTTP 404. [Archived public homepage, 2005-12-25](https://web.archive.org/web/20051225151535/http://www.ifm.uib.no:80/eurogel/), [overview, 2005-09-14](https://web.archive.org/web/20050914160148/http://www.ifm.uib.no/eurogel/overview.asp), and [news, 2005-11-07](https://web.archive.org/web/20051107094529/http://www.ifm.uib.no/eurogel/News.asp) each returned HTTP 200. No original numeric export or its reuse terms identified in these public pages. Intranet link not accessed.
- NODC CSW EUROGEL and grant code: valid HTTP 200 XML, zero matches in each exact query. DataCite combined project/code query: HTTP 200, zero. OpenAIRE legacy route 405, current v4 exact project-code product query HTTP 200 with zero results. These bounded queries do not prove originals are unavailable elsewhere.
- Crossref confirms article references [19, Mercado et al.](https://doi.org/10.1016/j.marpolbul.2021.111989) and [22, Oosterbaan et al.](https://doi.org/10.1016/j.scitotenv.2025.179391). Publisher requests returned 403 in this environment; the indexed Oosterbaan publication states data available on request. Publications and public reports support research context, not independent original numeric verification. No chart extraction or publisher contacted.
- Integrated Zenodo v4 CC BY 4.0 does not resolve exact original EUROGEL reuse, attribution chain, automated access or measurement method documentation. The archived site and paper are reference links only. Obtain the exact original data export/version/hash and methods, sampling station/depth/time/flags and provenance; confirm rights and scope before re-use.

## Decision

0/12 independent original member matches; no new candidate or production approval. Geographic, original lineage, duplication, depth, time, detection, QC semantics, instrument unit and upstream rights gates remain open. No new data collection workflow, no publication of website or measured values, no external correspondence. No change in source approval classifications.
