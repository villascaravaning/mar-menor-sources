# DECOMAR — original-source and internal consistency review
Review date: 2026-12-31. Harmonized source version [10.5281/zenodo.25014052](https://doi.org/10.5281/zenodo.25014052).

## Verified findings
All eight specifically named DECOMAR NetCDF files were independently re-read locally from publisher-matching pinned archives (Biogeochemical and Oceanography). Member and archive SHA-256 checked against the earlier validation manifest. Eight arrays, 998 finite cells, 238 missing cells. No finite cell marked missing by the exported source flag. Source flag 1/9 indicates good/available or missing, not independently validated sensor quality; the source itself says the export did not perform further spike, drift, range or sensor QC.

All 42 previously reported contradictions are exactly the declared missing/fill marker in the raw numeric array, while the paired QC array says 1. No original value exists in that exported cell. No zero substitution, estimation, flag repair or reconstruction. Mask precedence: discard from any candidate computation even if QC says good. The 42 conflicts correspond to 34 distinct station/time labels across the four parameters; do not describe them as 42 independent sampling events.

| Parameter | Finite | Missing | Missing flagged good |
|---|---:|---:|---:|
| Nitrite | 87 | 6 | 5 |
| Nitrate | 74 | 19 | 18 |
| Phosphate | 91 | 2 | 1 |
| Silicate | 40 | 18 | 18 |
| Oxygen | 134 | 83 | 0 |
| pH | 153 | 2 | 0 |
| Salinity | 256 | 54 | 0 |
| Temperature | 163 | 54 | 0 |

Conflicts on three exported calendar dates: 2010-02-03 (6), 2010-02-09 (24), 2011-01-27 (12). The cause (unmeasured sample, laboratory rejection, below detection limit, source transfer or export flag assignment issue) is unknown. Original raw worksheets / flags and laboratory methods needed. No inferred detection limits.

## Station identity, chronology and time
All eight files have actual station labels and WGS84 coordinates; seven have 31 station codes and silicate has 29. No explicit numeric depth. In 28 pairwise comparisons, 12 pairs have at least one same-code coordinate discrepancy at absolute tolerance 0.00001 decimal degrees (diagnostic threshold, not a scientific tolerance). Oxygen and pH use a different assignment than the six other files: when the full 31-station lists are compared with the latter full lists, 19 codes agree; the 12 remaining codes each uniquely match the coordinate pair of a different code in the other list (12 distinct targets). In comparison with the 29-station silicate file, 17 of 29 common codes agree. This strongly suggests a station-label alignment issue or differing historical mapping; no source code correction, coordinate relocation or cross-file station remapping is authorized or performed.

For example, oxygen vs temperature: 85 shared exact time/station labels; only 84 also agree in same-code coordinates. Comparing calendar day alone gives 128 shared labels, of which 84 also agree geographically. Day matching does not establish synchronized measurement. Salinity has 256 finite entries with midnight source labels; the other seven files all have non-midnight finite labels. For salinity vs temperature, zero exact time/station overlaps but 70 calendar-day/station labels with matching coordinates. These are source coordinate/time not scientific sampling equivalence. No timezone inferred, date shifting, join based on nearest time/depth, or derived multivariate product.

The primary article describes DECOMAR grant CTM2008-01832 (2009–2010). The fixed-grid nutrient files contain finite values in 2010–2011. Three files (temperature, salinity and oxygen) have 12 finite values each dated 27 April or 1 October 2015: 36 total parameter cells beyond 2011. Not automatically an error: campaign/project attribution, exact source and possible later monitoring need confirmation. Do not assign these values to another project on speculation. Keep all existing private candidate records quarantined from public display; no changes to measurements. The earlier geographic/polygon screening does not resolve station label identity.

## Original-source discovery
- [Scientific Data article](https://www.nature.com/articles/s41597-026-09151-6), DECOMAR section, identifies the grant, institute and research variables. The [Crossref article metadata](https://api.crossref.org/works/10.1038/s41597-026-09151-6) returned HTTP 200; reference 41 is [DOI 10.1016/j.scitotenv.2013.06.075](https://doi.org/10.1016/j.scitotenv.2013.06.075). The paper studies bioaccumulation of organic pollutants in bivalves in nine lagoon areas, not an independently obtained complete eight-file station measurement archive. No complete source table or standalone reuse entitlement established from this citation.
- [IEO 2020 report](https://www.ieo.es/documents/10640/38594/NP_290920_marmenor.pdf/fe56f8d6-6392-48a4-905c-24e1e15e103b#page=37) identifies DECOMAR 31-point surface nutrient sampling in spring/summer/autumn 2009, presented as interpolated maps. That report context does not independently verify the NetCDF nutrient dates (2010–2011). No reading/digitizing charts as raw data, no extrapolated dates or depth assignment from the report.
- [IEO 2016 release](https://www.ieo.es/documents/10640/38594/NP_010416_contaminantesmarmenor.pdf/eac8dac7-6bfe-4783-ba0e-a0605b2c2c29#page=2) identifies the DECOMAR research project, related BIOMARO/IMPACTA grants, thesis and coordinating research group. The related grants are leads, not verified attribution of the 2015 samples.
- [2016 doctoral thesis repository](https://hdl.handle.net/10803/396120) responded HTTP 200 and links a PDF, no separately advertised machine-readable raw measurement deposit identified on the landing page. The repository marks the thesis open access but includes a restrictive author-rights notice; public communication outside the repository is restricted. Maintain link-only, no public extraction or reproduction. [DIGITUM alternative handle](https://hdl.handle.net/10201/49583) responded 403 in this runtime.
- [NODC catalogue](https://nodc.ieo.es/geonetwork) CSW exact keyword searches for DECOMAR and CTM2008-01832 both returned HTTP 200 valid XML with zero matches. [DataCite search](https://api.datacite.org/dois?query=DECOMAR+OR+%22CTM2008-01832%22&page%5Bsize%5D=100) returned HTTP 200 zero records. Grant-specific RECOLECTA request returned 403; related grant-index search identified publications, not an observation file. This is bounded discovery, not proof no raw archive exists. No credentials, guessed protected file URLs, or external messages.

## Remaining questions
Request COMU/IEO-CSIC exact underlying original export versions and checksums for all eight parameters; original sample/quality flags, sentinel meaning and cause of 42 contradictions; original station-code coordinate mappings by campaign (including historical relocation, order or typo); true date/time convention; actual sampling depth and unit/method/instrument detection limits; reason for observation years 2011 and 2015 beyond the article's grant dates; data ownership, precise automation and public display scope. Link publications separately, never treat a project citation as a measurement feed. Zero independently matched or approved members. No new public physical values, no source-approval changes, no automation or publication. 
