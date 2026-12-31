# SMARTLAGOON: original data cross-check — 2026-12-31

All 18 SMARTLAGOON NetCDF members of pinned [integrated Zenodo v4](https://doi.org/10.5281/zenodo.25014052) inspected. Original [SMARTLAGOON v1.0.1](https://doi.org/10.5281/zenodo.14959846) QC workbook from [the project's official repository](https://github.com/SMARTLAGOON/SMLG_Buoy_Data/blob/v1.0.1/FinalBuoyData/MarMenor_60min_QC.xlsx), hash verified; previous evidence in priority-four-upstream-evidence.json. All file and archive hashes verified. Exact source second/depth keys; strict absolute and relative tolerances 1e-6; compare missing masks and omitted upstream numeric cells independently. No timezone inferred. Source license evidence: CC BY 4.0, exact scope and attribution still required; no production collection.

| Product | Result | Numeric match / common numeric keys |
|---|---|---:|
| Chlorophyll fluorescence | Pass | 5987/5987 |
| Dissolved oxygen | Pass | 39712/39712 |
| Oxygen saturation | Quarantine | 3/37605 |
| Air temperature | Pass | 13965/13965 |
| Relative humidity | Pass | 13965/13965 |
| Vapor pressure | Pass | 13965/13965 |
| Mean wind speed | Pass | 13965/13965 |
| Maximum wind speed | Pass | 13965/13965 |
| Conductivity | Quarantine | 3/32317 |
| Conductivity normalized to 25°C | Quarantine | 5/32317 |
| Salinity | Pass | 21980/21980 |
| Conductivity sensor temperature | Pass | 41892/41892 |
| Oxygen sensor temperature | Pass | 33890/33890 |
| Thermistor temperature | Pass | 72076/72076 |
| Turbidity | Pass | 5676/5676 |
| Three V2 files | Unresolved | No exact common QC-workbook timestamps |

All passes are private provenance checks, not scientific or publication approvals. Wind maximum uses WS_ms_TMx occurrence timestamp, not TIMESTAMP. Turbidity coverage ends 2023-06-25; omitted 8278 workbook timestamp labels have no numeric turbidity. Unit NTU explicit in variable comment despite unit attribute 1. Salinity workbook unit header blank; no inference of physical scale beyond file label. Fluorescence chlorophyll is not a laboratory series.

For raw conductivity 4499 numeric cells only on each respective keyed side; normalized 4498 each. Sorted values match 36816/36816 and 36815/36815 after explicitly converting microS/cm to S/m (factor 0.0001). Tested F-to-C and C-to-F reshapes do not explain conductivity; this does not establish cause. Oxygen saturation has evidence consistent with flattening order from prior review. Never repair by reordering. The earlier saturation 63 records and conductivity 63+63 derived monthly records are quarantined. Original workbook produces privately 61 saturation and 56+56 conductivity monthly depth records, all unapproved; arithmetic sample means not time-weighted. No raw or derived measurement values added to GitHub.

V2 SAL uses SeaBird 37 at 6 m, file labels 2023-05-26 through 2024-05-07 at :30; V2 temperature series at :10 from 2022-10-14 through 2024-07-31; source time comment UTC+1. No exact common QC workbook timestamps. Official original repository lists earlier/later raw tables and separate hourly/combined workbooks; no exact V2 lineage established. Next obtain explicitly corresponding source export and processing/time definitions; do not shift by an assumed offset.

Report: smlg-upstream-audit.json. No website publication, no automation, no environmental measurement approval.


## SMARTLAGOON V2 lineage follow-up — 2026-12-31
SMARTLAGOON V2 follow-up 2026-12-31: nine additional original v1.0.1 files (55,949,905 bytes) hash verified, seven data exports/two dictionaries. Three V2 files contain 126,298 numeric cells. No hourly label overlap; limited five-minute label overlap is not interval equivalence, zero strict thermistor matches among 56,945 common cells, not proof of errors. 6,542 temperature cells dated after article's 2024-06-15 end; BELICH confirms buoy removed November 2024, so not inherently invalid. SeaBird salinity original column absent; 6m/3m header and 6m/6.5m depth documentation conflicts. Exact V2 export, timestamp/aggregation/QC and deployment depth remain unresolved; hold out of all display, no repair, no additional approvals. See metadata/smlg-v2-review.md and metadata/smlg-v2-audit.json.
