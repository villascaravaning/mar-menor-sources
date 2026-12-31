# Historical source-review closeout — 2026-12-31

Mar Menor Surveillance · Zenodo [version 25014052](https://doi.org/10.5281/zenodo.25014052)

This public closeout contains only source-level provenance, documentation and decision rules. Private numerical diagnostics, sample comparisons, raw records and derived series are excluded. The source register and its approval states remain unchanged. No production collection, automation change or website publication. Source-review completion is not complete scientific validation, legal approval or an original-payload match.

## Remaining programme documentation and release gates

| Source group | Public source documentation | Conditions before production |
|---|---|---|
| IMIDA CTD | [2022 technical publication](https://doi.org/10.3390/s22176507), [official SDC campaign report](https://canalmarmenor.carm.es/wp-content/uploads/informe_marmenor_comisiongobierno_imida_2024-04-15-final-copia-3.pdf#page=6) | Exact original exports and station-code/coordinate mapping; casting and depth-bin methodology, instrument calibration and units, optical sensor/fluorescence distinction, time stamps and polygon scope. Do not equate profiles to laboratory samples or whole-lagoon statistics. |
| OSMOGRASS | [Integrated descriptor](https://doi.org/10.1038/s41597-026-09151-6), [related research](https://doi.org/10.1016/j.ecss.2012.09.008) | Exact recorder export, depth and sample/aggregation dates; distinguish source labels from recording frequency. Local meadow, not lagoon-wide series. |
| VENOM | [IEO network](https://mareografo.ieo.es/), [instrumentation](https://upcommons.upc.edu/server/api/core/bitstreams/6eaac406-b062-4029-a100-2c59c0c3f6f7/content#page=1), [descriptor](https://doi.org/10.1038/s41597-026-09151-6) | Exact Lo Pagán deployments, coordinates, clock, operational and export periods, calibration and reference median/datum. Do not mix air and water measurements or absolute sea level. Other network pages do not establish this station's QC. |
| CARM Albujón | [Public portal](https://canalmarmenor.carm.es/mar-menor-en-directo/), [descriptor](https://doi.org/10.1038/s41597-026-09151-6) | Access resulted in protection loader, not an original payload. Confirm campaign samples, temperature compensation, lab methods and LOD, conversion, dates and rights. External pressure only, not lagoon water. |
| CHS Albujón | [ALB1](https://www.chsegura.es/es/cuenca/redes-de-control/calidad-en-aguas-superficiales/acceso-a-los-datos/?punto=ALB1), [SAIH](https://saihweb.chsegura.es) | Public form distinct from download; SAIH sign-in observed, no bypass. Obtain authorized samples and interval exports, time zone and provenance. Hourly/daily series are distinct products; no silent substitution, no inferred entire-catchment inflow or nutrient mass loads. |
| SIAM | [Provider](https://www.imida.es/siam/), [open-data catalogue](https://datosabiertos.regiondemurcia.es/imida/catalogo/medio-ambiente/informe-meteorologico-de-datos-medios-para-el-dia-en-curso) | Separate daily/hourly products, station installations, null/zero semantics, time zone/DST and interval boundaries. Full terrestrial catchment geometry with definition and version. Do not use partial polygons or equate station rainfall to lagoon average. |
| DMMEM Lagoon / Estacio | [IEPNB catalogue](https://pro.iepnb.gob.es/catalogo/en/dataset/0ddc1380-5ab5-553b-a06d-8a3b5053810b), [IEO report](https://www.ieo.es/documents/10640/7712860/Informe%2Bcientifico%2Btecnico_HYDROGRAFIA%2BE%2BHIDRODINAMICA.pdf/90ffc39c-8c9d-4c22-99be-4ecf0105d90b#page=1) | Exact original profile, sample and ADCP files, campaign time/coordinate/depth keys, ship vs mooring references, calibration/QC and derived quantities' methods. Campaign report PDF is not equivalent to raw data. Channel height above sea floor is not depth below water surface; no extrapolated exchange/transport. |
| IEO PR ANNUAL | [Integrated descriptor](https://doi.org/10.1038/s41597-026-09151-6) | Historical station identity, instrumentation, input frequency and percentile computation unresolved. P99 is a precipitation percentile, not annual rainfall sum. |

Public [metadata discovery](historical-closeout-discovery.json) records bounded checks, source impediments and references. The 2022 IMIDA technical publication describes specific instruments, but does not prove the equipment or data version of the pinned export. Public report access is not permission to automate, extract charts or republish measurement data. Regional open-data [licensing guidance](https://datosabiertos.regiondemurcia.es/ayuda-soporte/terminos-de-uso-3750/terminos-de-licencia-3661) identifies default CC BY 3.0 unless otherwise stated and source/date/meaning conditions. Apply dataset-specific and upstream conditions separately, including Zenodo version's CC BY 4.0, article/report licenses and CHS authorization. The private checks do not authorize any public measurements.

## Reproducible private review

The validators operate on checksum-pinned local archives. Their outputs must be outside the repository. Do not copy private numerical outputs to this public repository.

```bash
/usr/bin/python3 -m scripts.validators.audit_final_six_upstream --archive-dir /private/zenodo --geometry /private/masas-agua-supp2022-27.zip --output /private/final-six-audit.json
/usr/bin/python3 -m scripts.validators.audit_remaining_campaigns_upstream --archive-dir /private/zenodo --output /private/remaining-campaigns-audit.json
```

The previous historical reviews cover SMARTLAGOON, BELICH, DECOMAR, EUROGEL, COMUHIST, HOBO and SAT TEMP/CORR; see existing metadata reviews, including [SAT CORR source review](sat-corr-upstream-review.md). Existing source validation and all new tests are checked. Do not treat successful software tests as validation of the physical measurements.

## Transition to implementation — gates, not approvals

1. **Build private UI without invented measurements**: mandatory versioned terms acceptance; dark theme; vertical nav; top-right language picker; mobile layout; scope only Mar Menor. Use the existing source register for reference links/status. Period controls filter only approved records, do not download data. When unavailable, show explicitly that no confirmed series is available.
2. **Manual reference scope only**: existing approvals concern specific BOE, Crossref and DataCite metadata and do not authorize arbitrary full-text publication, new records, legal conclusions or environmental values.
3. **Product release gate**: each parameter/station/period must separately pass rights, source-product/version, geospatial scope, unit/method/quality, completeness, timestamp, and comparable-estimand checks. No aggregate measurement data or private diagnostics may go to the public repository.
4. **Automation gate**: independently establish permitted access and test GitHub Actions runner behavior with safe staging, no secrets exposed, no fallback fabricated data, source-specific version/change checks and controlled approval. No immediate automation.
5. **Launch gate**: confirm Danish/EU legal documentation and source-specific permissions, privacy/terms UX, provenance labels and publication approval from the project owner. No website publication during this stage.

The private project report records the concrete numerical findings and remaining source-specific blockers. The public source registry remains unchanged.
