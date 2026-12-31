# IEO COMUHIST historical source review — 2026-12-31

## Scope and pinned evidence

All 23 files/23 arrays of IEO COMUHIST 1, 2 and 3 from [integrated Zenodo v4](https://doi.org/10.5281/zenodo.25014052) were re-read; archive and member hashes and prior per-array missing/finite counts match. The [data descriptor](https://doi.org/10.1038/s41597-026-09151-6) describes discontinuous historical field campaigns led by the IEO Centro Oceanográfico de Murcia, including Argeo Rodríguez de León (1981–82), Julio Más (1981–82 and 1986–87) and Juana Cano (1988–92, OSTRAS oyster monitoring). The files share an OSTRAS global project label; exact earlier campaign-level attribution remains to be verified, rather than assuming all dates refer to the oyster programme. The 2020 IEO report separately refers to the 1981–82 measurements (Argeo de León and Fulgencio Martínez) and 1990–92 oyster study. The methods workbook and station PDF hashes match pinned publisher evidence. All numeric counts are array cells, not independent samples.

| Group | File count | Source dates with finite values | Finite | Missing |
|---|---:|---|---:|---:|
| 1 | 11 | 1981-04-14 – 1982-03-15 | 674 | 34 |
| 2 | 7 | 1986-02-15 – 1987-02-15 | 798 | 3 |
| 3 | 5 | 1988-02-03 – 1992-12-23 | 4,508 | 572 |
| Total | 23 | Discontinuous | 5,980 | 609 |

Group 1 contains CHL, temperature, salinity and four direct plus four post-oxidation nutrients, **no oxygen member**. Group 2 contains CHL, temperature, salinity, oxygen, oxygen saturation, Kd and SPM. Group 3 contains CHL, temperature, oxygen, pH and SPM, **no salinity member** despite the data descriptor mentioning salinity in the broader 1988–92 programme. 204 group-3 cells occur in 1988–89 (CHL, oxygen and temperature); pH and SPM start in 1990. No continuous series or values for missing years are implied. All time axes unique and increasing, all labels midnight; do not treat as actual collection hour or timezone.

## Spatial and vertical checks

- All 5,980 finite cells within the pinned 2022–27 MITECO polygon ES070MSPF010300050 (version 2023-09-25, scale 1:25,000). This is a later geometry, not independent validation of historical shoreline or station location.
- All shared station codes agree across the 253 pair comparisons at 1e-5 degree (not all pairs share codes). Group 1 and 2 have A/B/C; group 3 E1–E4. The station PDF documents shared locations for 1 and 2. Compared with pinned DMMEM/BELICH temperature member: all three shared codes disagree spatially, with approximate projected distances A 912.72 m, B 1,064.84 m and C 1,050.90 m. Group 3 shares no station code. The descriptor identifies later core areas; this does not establish exact coordinate continuity. Preserve station identity by campaign and coordinate; no silent join or coordinate replacement.
- 4,695 finite cells use placeholder 0/5.25 m labels, explicitly not measured depths; 487 use dimensionless surface/bottom categories. 798 group-2 finite cells have source-reported per-date/station/level depths. In group 2 all finite values have a finite corresponding depth and no negative or unordered adjacent finite depths. Three missing SPM values have missing depths. Pairwise strict depth screen (rtol=atol=1e-6) across 21 member pairs: 2,319/2,331 common finite matches. The 12 mismatches are two distinct date/station/level keys in SPM versus six other group-2 members. No depth replacement or cross-variable row join without original separate sampling-event IDs. Do not equate group-2 physical depths to group-1/3 nominal categories.
- Kd: all 39 complete date/station triplets repeat equal numeric values across three levels (117 cells). This is consistent with a possible water-column coefficient repeated across levels, not proof; do not triple-count or infer layer-specific optical measurements. Original method unavailable in supplied workbook. Not Secchi depth.
- Workbook describes a documented 1990–92 Horiba campaign sampling temperature 1 m above bottom; the archived 1995 study describes a single station at 5 m. Neither substantiates the nominal 5.25 m placeholder or all station depths. The paper and the workbook refer to documented measurement protocols, not an independently matched sample identifier.

## Flags, units and analytical comparability

No missing flagged good, finite flagged missing, or negative finite cells. Flag 1 is source-value presence only, not comprehensive scientific quality certification. Nineteen zeros (7 CHL group 3, 1 NO2 and 11 NO3 group 1) retain their source meaning pending detection/censoring/rounding interpretation. No zero substitution. 76/117 group-2 oxygen saturation values exceed 100%; supersaturation is possible, not automatically invalid. Unknown oxygen-saturation derivation and historical instrument calibration. Group-3 pH metadata names total scale; workbook says method/instrument not sufficiently documented, so original pH scale not verified. Historical salinity is harmonized as practical salinity, but original instrument/scale/calibration unresolved; no equivalence inferred across eras. Lab chlorophyll and gravimetric SPM distinct from fluorescence, satellite estimates and turbidity.

Direct versus post-oxidation fractions are distinct laboratory products. The workbook describes Technicon analysis, UV oxidation for nitrogen and UV/H2O2 for phosphate; procedure details for oxidized silicate incomplete. The common date/station/relative-layer keys are not confirmed sample identifiers. Strict count screen, not proof of errors:

| Fraction | Common finite paired keys | Post-oxidation below direct beyond tolerance |
|---|---:|---:|
| NO2 | 56 | 6 |
| NO3 | 62 | 0 |
| PO4 | 62 | 0 |
| SiO4 | 51 | 4 |

There are also 12 direct silicate finite cells at keys absent in the oxidized series. Never substitute OX for direct dissolved values, calculate a total or organic pool from differences, or merge the pairs into a single nutrient concentration without the original analytical protocol and sample IDs. No scientific threshold imposed by this count.

## Upstream research and reuse

1. [IEO 2020 report](https://www.ieo.es/documents/10640/7708614/2_Informe%2BMar%2BMenor%2Bjulio%2B2020_VERSION%2BFINAL.pdf/61c3f4df-9a1a-457c-b86e-dfdfe6beeadf) identifies unpublished 1981–82 chlorophyll measurements (section 2.5.1) and historical project/thesis references. It does not provide the exact original station-level export for these 23 NetCDF files.
2. [Julio Más 1994 thesis, UAM handle 10486/671291](https://hdl.handle.net/10486/671291) located via DSpace search. Although [Dialnet](https://dialnet.unirioja.es/servlet/tesis?codigo=37628) labels its link open access, current UAM API item metadata states restricted access. Public bundle metadata lists thumbnail, text and license bundles, not an authorized original data export. No restricted file or derived text accessed. The 2020 report names the Rosique 1994 and Cano 1997 theses and Rosique 2000 technical report; exact open original underlying data not established.
3. [Rosique, Cano and Rocamora 1995, Iberus 13:9–22](https://www.biodiversitylibrary.org/part/98446) (integrated reference 34) found with a public [BioStor PDF](https://archive.org/download/biostor-133415/biostor-133415.pdf), HTTP 200, 14 pages, exact SHA-256 in discovery record. Read privately. Article p.12 documents water temperature measured with Horiba U7, Niskin sampling and laboratory CHL/SPM (SCOR/UNESCO and AFNOR methods), latter two at fortnightly intervals, at one oyster study station in 1990 at reported 5 m depth. Figure 2 contains time evolution, not an exact original station/time/depth export; no curves digitized. Its BHL record states CC BY-NC-SA 3.0 for the digitized article; distinct from the Zenodo CC BY 4.0 dataset and not an independent authorization for original observation files.
4. [Cano, Rosique and Rocamora 1997, J. Molluscan Stud.](https://doi.org/10.1093/mollus/63.2.187) (reference 36) bibliographic record confirmed through Crossref HTTP 200; publisher DOI resolution HTTP 403 here. Crossref supplies no license in the record. [Oxford issue listing](https://academic.oup.com/mollus/issue/63/2) is reference-only. Reference 35 is Cano's 1997 thesis, not a separately verified dataset. No external correspondence.
5. NODC CSW exact COMUHIST, OSTRAS and Ostrea edulis queries return zero. Broader Mar Menor/COMU searches return mixed cruise records without an identified exact original campaign product (one broad query 2,336 matches, first 50 only; title-filtered 96 results and COMU title query 35). DataCite exact combined query zero. Bounded results, not proof of absence. UAM exact thesis metadata and public historic article establish provenance context, not numeric validation.

## Decision and reproducibility

0/23 exact original member matches. Continue conditional status; no measurement publication, no new private derived data candidate, no data ingestion, no site publication, no new automation. Request exact historical originals including campaign and station IDs, physical depth records/labels, date/time, sampling/analysis methods, QC/limits, cruise logs, conversion code and checksum/version; scope original reuse/attribution and access conditions before any approval. Keep separate campaigns and direct/OX products; no corrections or guessed values. Full [diagnostic manifest](comuhist-upstream-audit.json) and [source discovery](comuhist-upstream-discovery.json). Re-run with system Python, NumPy, GDAL and libnetcdf: `python -m scripts.validators.audit_comuhist_upstream --archive-dir /private/zenodo --geometry /private/masas-agua-supp2022-27.zip --output metadata/comuhist-upstream-audit.json`.
