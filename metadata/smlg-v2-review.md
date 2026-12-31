# SMARTLAGOON V2 lineage and source coverage — 2026-12-31

## Evidence

Pinned integrated dataset DOI [10.5281/zenodo.25014052](https://doi.org/10.5281/zenodo.25014052); pinned original data DOI [10.5281/zenodo.14959846](https://doi.org/10.5281/zenodo.14959846), [official v1.0.1 repository](https://github.com/SMARTLAGOON/SMLG_Buoy_Data/tree/v1.0.1). Fetched 9 additional published files, 55,949,905 bytes; sizes and Git blob SHA-1 match the version listing, SHA-256 recorded. Four raw logger tables (before/after maintenance, 5/60-minute), three hourly workbooks and two column dictionaries. README and Files.txt at v1.0.1 verified by GitHub connector, recommending QC files. Original payloads kept offline; no source files or measurement values committed. The source documents CC BY 4.0; this is not approval of any unproven V2 lineage.

| V2 file | Numeric cells | Exact time labels common to any of 7 exports | Numeric cells with no exact label in those exports | Numeric cells dated after 2024-06-15 |
|---|---:|---:|---:|---:|
| CND_TEMP_SW | 44,589 | 11,181 | 12,414 | 3,252 |
| THM_TEMP_SW | 73,750 | 11,181 | 16,805 | 3,290 |
| SAL (SeaBird-37, nominal 6 m) | 7,959 | 6,108 | 2,136 | 0 |

All 60-minute files and previous QC workbook have zero exact V2 timestamps. At the same raw five-minute labels (not necessarily the same averaging intervals), 27,578 and 29,367 numeric thermistor cells pair with V2 from first and second raw tables respectively; zero strict matches (atol=rtol=1e-6). This is only a comparison of labelled values across distinct temporal products, NOT evidence that V2 is erroneous. The five-minute exports do not contain the conductivity sensor temperature or SeaBird salinity columns; hourly versions lack exact shared labels and no explicit SeaBird salinity column exists. No salinity reconstructed using conductivity/temperature/pressure. The 60-minute dictionary describes SDI_Temp_6m as 6.5 m, versus 6 m in the file-defined depth; workbook SB_*_6m headers describe 3 m, versus 6 m in V2 and provider report. These are documentation conflicts rather than a finding of sensor misplacement. Three malformed raw table rows were excluded without repair; 71 and 10 ambiguous raw timestamp labels were excluded entirely (before-maintenance five-minute and hourly tables respectively). No temporal offset, interpolation, averaging or reordering attempted. Source V2 comment UTC+1; original header does not establish a timezone.

## Independent timeline and platform access

- [Scientific Data article](https://www.nature.com/articles/s41597-026-09151-6), section 13 SMLG: reports original acquisition period 14 October 2022–15 June 2024 and references the original data DOI. V2 temperature series have 6,542 numeric cells on dates after 15 June, not merely padded empty time axes.
- [IEO-CSIC/BELICH June 2024 report](https://www.ieo.es/documents/10640/7712843/informe_junio24_BELICH.pdf/99433ef2-f8d6-48f0-a5c6-4251fb921c43#page=54): annex I documents additional SeaBird-37 CTDs installed at 1 and 6 m in May 2023; annex II describes continuously recorded thermistor temperatures at the six depths. No original V2 file or exact processing manifest established.
- [IEO-CSIC/BELICH December 2024 report](https://www.miteco.gob.es/content/dam/miteco/es/ministerio/planes-estrategias/mar-menor/Informe_IEO_DICIEMBRE24_BELICH.pdf), introduction: says pilot buoy removed in November 2024. [February 2025 report](https://www.miteco.gob.es/content/dam/miteco/es/ministerio/planes-estrategias/mar-menor/Informe-de-resultados-del-programa-de-seguimiento-del-Mar-Menor-febrero-2025.pdf) repeats this. July V2 labels therefore cannot be dismissed based on removal date; the actual additional observation export is still needed.
- [SMARTLAGOON tools](https://www.smartlagoon.eu/tools/) identifies MarMenorSensing and WWT. One bounded direct public check of https://marmenorsensing.com/ returned HTTP 503; no site-wide outage inferred. The linked [WWT public BGIS page](https://www.wwt-platform.com/bgis/4926e69c-9ab2-41d0-926d-de905bbee8c9) returned HTTP 200 HTML application shell, live map displayed an unsupported-browser error; its menu led to [report data connectors documentation](https://docs.wwt-platform.com/report/data-connectors/), which did not supply a documented V2 measurement archive route. No credentials, guessed endpoints or private data access sought. No additional numeric payload retrieved via either portal.

## Decision and owner-approved next action

All three V2 files remain unresolved, not proven erroneous. Hold out of every graph, dashboard and public data product until primary publisher supplies the exact source files/versions and methods. Ask IEO-CSIC/UPV/SMARTLAGOON or harmonized dataset authors for:
1. Original export/source ID/version of the three exact filenames, including post-15-June temperature records.
2. Meaning and timezone of the :10 and :30 source labels, hourly averaging/sample window and duplicate handling.
3. SeaBird-37 deployment/serial-to-depth mapping and calibrated salinity export (not derived by us); confirm discrepancy between nominal sensor label and workbook header.
4. Actual 6 m versus 6.5 m conductivity temperature sensor depth, QC/manual exclusion rules, attribution/use scope and checksum.
5. Clarify separately confirmed time/depth errors in the previous saturation and two conductivity products, without assuming the same cause for V2.

No publisher communication sent. No data approval or website publication. The three previously quarantined files remain quarantined. See smlg-v2-audit.json and smlg-v2-upstream-inventory.json.
