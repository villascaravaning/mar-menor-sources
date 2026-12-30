# Fase 2 – samlet fejlliste og godkendelsesport (30. december 2026)

> Historisk status før den efterfølgende afgrænsede godkendelsesrunde samme dag: se `metadata/conditional-approval-review.md` for de tre manuelt godkendte referenceposter. Ingen produktions- eller miljømålekilder godkendt.

Alle 106 registreringer har nu en teknisk diagnostisk status (23 i prioriteret runde, 25 i anden runde og 58 i sidste runde). Registeret er rekonstrueret; den oprindelige liste over 106 kilder er ikke genfundet. Kataloger, datasæt, underprodukter, portaler og dokumenter er separate registreringer, ikke nødvendigvis uafhængige kilder. De to tidligere kontroller i sidste runde er referencer, ikke nye live-prøver. Samlet status er **0 godkendt til produktionsindsamling, 34 betingede, 35 afventende, 37 link-only**. Den faglige/juridiske godkendelsesport er ikke passeret.

## 1. Teknisk resultat pr. registerpost

| Diagnostisk udfald | Antal |
|---|---:|
| archive_structure_pass | 1 |
| blocked | 11 |
| bounded_api_pass | 26 |
| document_prefix_pass | 10 |
| manual_live_bounded_check_passed | 23 |
| not_tested | 7 |
| portal_only | 20 |
| previously_verified | 2 |
| related_api_pass | 6 |

Bemærk: en bestået begrænset forespørgsel kan være et katalog, kortlag, bibliografisk stikprøve eller metadata. Portal- og PDF-signaturkontrol er ingen kontrol af indhold. Antal poster er ikke antal individuelle arter, stationer, målinger, projekter, kontrakter eller beløb.

## 2. Fejltyper og løsningsforslag

| Fejl/udestående | Forslag før produktionsgodkendelse |
|---|---|
| Adgangskontrol, 403, Radware eller token | Kontakt udgiver eller anvend den dokumenterede, autoriserede adgang. Ingen omgåelse. Ny prøve kun efter afklaring. |
| 400, 500, 502, 503 og 900 i testklient | Kontroller korrekt endpoint, dokumenterede parametre, format og status. Skeln fejl hos klient, mellemliggende infrastruktur og kildeserver. Ingen kildedækkende nedetid antages. |
| Validering af svar fejlede | Afklar MIME/schema, korrekt identifikator og afgrænsning; ikke konvertere HTML til tal eller erstatte manglende data. |
| Tjenesten er kun katalog eller rapport | Identificer et specifikt relevant datasæt, dokumenteret dataadgang og licens. Link-only bevares, hvor indholdsgenbrug ikke er afklaret. |
| Rettigheder og API-vilkår | Kontrollér konkret fil/datasæt, automatisk adgang, attribution, offentlig redistribution, ændring og tredjepartsrettigheder. CC BY-NC-ND-annonce for CSIC-supplement er særskilt blokering. |
| Persondata og sensitive artsdata | Undlad ejere, personlige tilskudsoplysninger, GPS-spor og sensitive lokaliteter uden passende særskilt afklaring og minimering. |
| Geografisk dækning | Vandpolygon og opland er forskellige; kræv verificerede koordinater/stationskoder, produktmasker og relevant periode. |
| Kvalitet, enheder, tid, dubletter | Verificér målemetode, flag, negative værdier, nul-epoke, kalender, enheder og versionsspecifikke dubletter; behold mangler. |
| Model, reanalyse og interpolation | Hold adskilt fra direkte målinger. Ikke erstatte manglende observationer eller vise historiske data som aktuelle. |
| Projekter og offentlige midler | Skeln tilsagn, bevillinger, kontrakter, udførelse og betalte beløb, undgå dobbeltregning. Ingen summer uden verificeret hændelses- og geografisk afgrænsning. |
| GitHub Actions | Ingen produktions-runner testet. Først isoleret runtime-test efter kildeautorisation og godkendelse af prøve. |

## 3. Registrerede faglige/juridiske stopkriterier

Antallene overlapper (én kilde kan have flere blokeringer). Tidligere blokeringer bibeholdes indtil den konkrete årsag er afklaret; at et nyt katalog er tilgængeligt løser ikke nødvendigvis adgang til dataindhold.

| Stopkriterium | Berørte registerposter |
|---|---:|
| GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED | 60 |
| MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED | 60 |
| AUTOMATION_PERMISSION_UNVERIFIED | 56 |
| REUSE_SCOPE_INCOMPLETE | 47 |
| MACHINE_ENDPOINT_UNKNOWN | 46 |
| LINK_ONLY_NO_INGESTION | 37 |
| VARIABLE_UNITS_UNVERIFIED | 27 |
| TIME_COVERAGE_UNKNOWN | 21 |
| MANUAL_PROBE_BLOCKED_2026_12_30 | 9 |
| STALE_FOR_CURRENT_DASHBOARD | 8 |
| L4_DERIVED_AGGREGATION_UNVERIFIED | 8 |
| NEWER_STRUCTURED_SERIES_NOT_VERIFIED | 8 |
| L2_NON_MONOTONIC_TIME | 8 |
| L2_EPOCH_ZERO_UNRESOLVED | 7 |
| IDENTICAL_REPEAT_ROWS | 6 |
| L2_DUPLICATE_TIME_INDICES | 6 |
| ACCESS_CONTROL | 4 |
| CDS_ACCOUNT_AND_LICENCE_ACCEPTANCE_REQUIRED | 2 |
| SAME_DATE_CONFLICTS | 1 |
| NEGATIVE_DEPTH_CONVENTION_UNVERIFIED | 1 |
| UNSORTED_DATES | 1 |
| SIGN_CONVENTION_UNRESOLVED | 1 |
| VARIABLE_UNITS_AND_SEMANTICS_REVIEW_REQUIRED | 1 |
| QUALITY_FLAG_CONFLICTS | 1 |
| SCIENTIFIC_AND_CF_VALIDATION_PENDING | 1 |
| UPSTREAM_RIGHTS_AND_PUBLIC_SCOPE_UNVERIFIED | 1 |
| CATCHMENT_BOUNDARY_NOT_INDEPENDENTLY_VERIFIED | 1 |
| PRODUCT_SPATIAL_SCOPE_REVIEW_REQUIRED | 1 |
| API_KEY_AND_STATION_SELECTION_REQUIRED | 1 |
| HTTP_502_OBSERVED | 1 |
| RUNTIME_ACCESS_UNVERIFIED | 1 |
| ERA5_LAND_PRECIPITATION_SAMPLE_MISSING | 1 |
| PRODUCT_SPECIFIC_TERMS_AND_MASK_REQUIRED | 1 |
| PRODUCT_LICENSE_AND_RESOLUTION_UNVERIFIED | 1 |
| NONCOMMERCIAL_AND_PERSONAL_DATA_REVIEW | 1 |
| SAMPLING_METHOD_CHANGE | 1 |
| L2_CF_CALENDAR_CONVERSION_REQUIRED | 1 |
| ADVERTISED_CC_BY_NC_ND_SCOPE_REVIEW_REQUIRED | 1 |

## 4. Prioriteret efterfølgende arbejde

1. Kontakt/API-nøgler: AEMET, SOCIB, Copernicus CDS/Marine og IUCN; særskilt rettigheds- og produktvalg. Canal Mar Menor: bed om autoriseret maskinlæsbar nyere observationsserie. 
2. UPCT: få forklaring på L2 epoch-zero/tidsorden/dubletter og Secchi-kalender; L4-enheder, fortegn, aggregation, konflikter og nyeste observationsdato. L1-katalogposterne er ikke direkte dataadgang.
3. Historisk Zenodo 25014052: faglig QC, upstream-rettigheder, præcis oplandsgeometri, forskellige instrument-/måletyper; de 9 filer er teknisk integritetsverificerede.
4. CHS/EEA/IGME: få præcise stationskoder, tidsserieendpoint og filtre; skel stationlag fra målinger. FEGA/SIGPAC/IGN: verificér relevant årgang, lokal polygon, enhed og rettigheder.
5. CSIC/CORA: afgrænset filindholdstest efter kilde- og rettighedsgodkendelse. Supplement med NC-ND behandles som ikke egnet til bearbejdet offentlig visning, før anvendelsen er afklaret.
6. Økonomi: BDNS-filter, PLACSP-datasæt, CORDIS specifikke projektposter; afklar databeskyttelse, ingen sammenblanding af tilsagn/kontrakter/betalinger.
7. For hver prioriteret kilde: dokumentér alle evidence checks, godkend kun præcis afgrænset scope; derefter isoleret test af GitHub-runner. Ingen godkendelse på baggrund af API-HTTP alene. Resten forbliver link-only eller afventende.

## 5. Komplet registreringsoversigt (106/106)

Se de respektive JSON-manifester for URL, svarformat og detaljer. Koderne i sidste kolonne er stopkriterier, ikke påstand om at hele kilden er defekt.

| Kilde-ID | Runde | Diagnostisk status | Godkendelsesstatus | Stopkriterier |
|---|---|---|---|---|
| catastro-inspire | remaining | bounded_api_pass | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| ign-siose | remaining | related_api_pass | conditional | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, TIME_COVERAGE_UNKNOWN, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| imida-siam | remaining | blocked | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, MANUAL_PROBE_BLOCKED_2026_12_30 |
| mapa-wms | remaining | bounded_api_pass | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| sigpac-mapa-fega | remaining | bounded_api_pass | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, TIME_COVERAGE_UNKNOWN, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| gbif-occurrences | priority | manual_live_bounded_check_passed | conditional | MACHINE_ENDPOINT_UNKNOWN, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| gbif-seahorse | priority | manual_live_bounded_check_passed | conditional | AUTOMATION_PERMISSION_UNVERIFIED, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, NONCOMMERCIAL_AND_PERSONAL_DATA_REVIEW, SAMPLING_METHOD_CHANGE |
| iepnb-marmenor-geoportal | remaining | portal_only | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED |
| iucn-redlist | remaining | not_tested | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| obis-occurrences | secondary | bounded_api_pass | conditional | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| worms-taxonomy | secondary | bounded_api_pass | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| bdns-api | remaining | blocked | conditional | MACHINE_ENDPOINT_UNKNOWN, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, MANUAL_PROBE_BLOCKED_2026_12_30 |
| cordis-services | remaining | portal_only | conditional | MACHINE_ENDPOINT_UNKNOWN, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| cordis-smartlagoon | remaining | portal_only | link_only | LINK_ONLY_NO_INGESTION |
| datos-gob-catalogue | remaining | blocked | conditional | MACHINE_ENDPOINT_UNKNOWN, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, MANUAL_PROBE_BLOCKED_2026_12_30 |
| eurostat-data | remaining | bounded_api_pass | conditional | MACHINE_ENDPOINT_UNKNOWN, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| ine-statistics | remaining | bounded_api_pass | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| placsp-open-data | remaining | document_prefix_pass | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| belich-2023-12 | remaining | blocked | link_only | LINK_ONLY_NO_INGESTION, MANUAL_PROBE_BLOCKED_2026_12_30 |
| belich-2024-08 | remaining | blocked | link_only | LINK_ONLY_NO_INGESTION, MANUAL_PROBE_BLOCKED_2026_12_30 |
| cora-sediment-metals | remaining | bounded_api_pass | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, TIME_COVERAGE_UNKNOWN, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| historical-integrated-24086446 | remaining | previously_verified | conditional | AUTOMATION_PERMISSION_UNVERIFIED, VARIABLE_UNITS_AND_SEMANTICS_REVIEW_REQUIRED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, QUALITY_FLAG_CONFLICTS, SCIENTIFIC_AND_CF_VALIDATION_PENDING, UPSTREAM_RIGHTS_AND_PUBLIC_SCOPE_UNVERIFIED, CATCHMENT_BOUNDARY_NOT_INDEPENDENTLY_VERIFIED, PRODUCT_SPATIAL_SCOPE_REVIEW_REQUIRED |
| nereidas | remaining | portal_only | link_only | LINK_ONLY_NO_INGESTION |
| smartlagoon-swatplus-14929893 | secondary | bounded_api_pass | conditional | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, TIME_COVERAGE_UNKNOWN, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| umu-monitoring-2023 | remaining | not_tested | link_only | LINK_ONLY_NO_INGESTION |
| upct-l1 | remaining | bounded_api_pass | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, ACCESS_CONTROL |
| upct-l1-oisma | remaining | bounded_api_pass | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, ACCESS_CONTROL |
| upct-l1-secchi | remaining | bounded_api_pass | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, ACCESS_CONTROL |
| upct-l1-serviciodepesca | remaining | bounded_api_pass | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, ACCESS_CONTROL |
| upct-l2 | remaining | bounded_api_pass | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| upct-l2-cdom | priority | manual_live_bounded_check_passed | pending | AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, TIME_COVERAGE_UNKNOWN, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, L2_EPOCH_ZERO_UNRESOLVED, L2_NON_MONOTONIC_TIME |
| upct-l2-clorofila | priority | manual_live_bounded_check_passed | pending | AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, TIME_COVERAGE_UNKNOWN, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, L2_EPOCH_ZERO_UNRESOLVED, L2_NON_MONOTONIC_TIME, L2_DUPLICATE_TIME_INDICES |
| upct-l2-oxigeno | priority | manual_live_bounded_check_passed | pending | AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, TIME_COVERAGE_UNKNOWN, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, L2_EPOCH_ZERO_UNRESOLVED, L2_NON_MONOTONIC_TIME, L2_DUPLICATE_TIME_INDICES |
| upct-l2-pe | priority | manual_live_bounded_check_passed | pending | AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, TIME_COVERAGE_UNKNOWN, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, L2_EPOCH_ZERO_UNRESOLVED, L2_NON_MONOTONIC_TIME |
| upct-l2-salinidad | priority | manual_live_bounded_check_passed | pending | AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, TIME_COVERAGE_UNKNOWN, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, L2_EPOCH_ZERO_UNRESOLVED, L2_NON_MONOTONIC_TIME, L2_DUPLICATE_TIME_INDICES |
| upct-l2-temperatura | priority | manual_live_bounded_check_passed | pending | AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, TIME_COVERAGE_UNKNOWN, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, L2_EPOCH_ZERO_UNRESOLVED, L2_NON_MONOTONIC_TIME, L2_DUPLICATE_TIME_INDICES |
| upct-l2-transparency | priority | manual_live_bounded_check_passed | pending | AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, TIME_COVERAGE_UNKNOWN, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, L2_NON_MONOTONIC_TIME, L2_DUPLICATE_TIME_INDICES, L2_CF_CALENDAR_CONVERSION_REQUIRED |
| upct-l2-turbidez | priority | manual_live_bounded_check_passed | pending | AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, TIME_COVERAGE_UNKNOWN, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, L2_EPOCH_ZERO_UNRESOLVED, L2_NON_MONOTONIC_TIME, L2_DUPLICATE_TIME_INDICES |
| upct-l3 | remaining | portal_only | link_only | LINK_ONLY_NO_INGESTION |
| zenodo-ect-track-6798292 | secondary | bounded_api_pass | conditional | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, TIME_COVERAGE_UNKNOWN, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| zenodo-nautilus-11359174 | secondary | bounded_api_pass | conditional | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| zenodo-sediment-carbon-23170105 | secondary | bounded_api_pass | conditional | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, TIME_COVERAGE_UNKNOWN, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| zenodo-system-dynamics-7142764 | secondary | bounded_api_pass | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, TIME_COVERAGE_UNKNOWN, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| chs-albujon-2025 | remaining | document_prefix_pass | link_only | LINK_ONLY_NO_INGESTION |
| chs-coastal-groundwater | secondary | related_api_pass | conditional | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED |
| chs-groundwater-2021 | remaining | document_prefix_pass | link_only | LINK_ONLY_NO_INGESTION |
| chs-groundwater-2022 | remaining | document_prefix_pass | link_only | LINK_ONLY_NO_INGESTION |
| chs-nitrates-2021 | secondary | related_api_pass | link_only | LINK_ONLY_NO_INGESTION |
| chs-piezometry | remaining | document_prefix_pass | link_only | LINK_ONLY_NO_INGESTION |
| chs-piezometry-series | secondary | related_api_pass | conditional | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED |
| chs-saih | secondary | related_api_pass | link_only | LINK_ONLY_NO_INGESTION |
| csic-sgd-general | remaining | archive_structure_pass | conditional | AUTOMATION_PERMISSION_UNVERIFIED, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, TIME_COVERAGE_UNKNOWN, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| csic-sgd-microbial-supplement | remaining | related_api_pass | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, TIME_COVERAGE_UNKNOWN, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, ADVERTISED_CC_BY_NC_ND_SCOPE_REVIEW_REQUIRED |
| eea-waterbase | remaining | portal_only | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, TIME_COVERAGE_UNKNOWN, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| igme-gr009 | remaining | portal_only | link_only | LINK_ONLY_NO_INGESTION |
| igme-isopiezas | remaining | blocked | link_only | LINK_ONLY_NO_INGESTION, MANUAL_PROBE_BLOCKED_2026_12_30 |
| wise-freshwater | remaining | blocked | link_only | LINK_ONLY_NO_INGESTION, MANUAL_PROBE_BLOCKED_2026_12_30 |
| zenodo-nitrate-14865102 | secondary | bounded_api_pass | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| assembly-sidi-0962 | remaining | blocked | link_only | LINK_ONLY_NO_INGESTION, MANUAL_PROBE_BLOCKED_2026_12_30 |
| boe-api | remaining | previously_verified | conditional | MACHINE_ENDPOINT_UNKNOWN, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| boe-ley-19-2022 | priority | manual_live_bounded_check_passed | link_only | LINK_ONLY_NO_INGESTION |
| boe-ley-3-2020 | priority | manual_live_bounded_check_passed | link_only | LINK_ONLY_NO_INGESTION |
| boe-rd-118-2024 | remaining | portal_only | link_only | LINK_ONLY_NO_INGESTION |
| boe-rd-90-2025 | remaining | portal_only | link_only | LINK_ONLY_NO_INGESTION |
| boe-stc-112-2021 | remaining | portal_only | link_only | LINK_ONLY_NO_INGESTION |
| boe-stc-126-2023 | remaining | portal_only | link_only | LINK_ONLY_NO_INGESTION |
| boe-stc-142-2024 | remaining | portal_only | link_only | LINK_ONLY_NO_INGESTION |
| borm-ley-3-2020 | remaining | document_prefix_pass | link_only | LINK_ONLY_NO_INGESTION |
| borm-repeal-dl-3-2023 | remaining | portal_only | link_only | LINK_ONLY_NO_INGESTION |
| cendoj | remaining | document_prefix_pass | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| tc-2024-115 | remaining | blocked | link_only | LINK_ONLY_NO_INGESTION, MANUAL_PROBE_BLOCKED_2026_12_30 |
| aemet-opendata | secondary | not_tested | conditional | REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, API_KEY_AND_STATION_SELECTION_REQUIRED |
| cds-agromet | remaining | not_tested | conditional | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, TIME_COVERAGE_UNKNOWN, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, CDS_ACCOUNT_AND_LICENCE_ACCEPTANCE_REQUIRED |
| cds-era5 | remaining | not_tested | conditional | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, TIME_COVERAGE_UNKNOWN, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, CDS_ACCOUNT_AND_LICENCE_ACCEPTANCE_REQUIRED |
| open-meteo-historical | priority | manual_live_bounded_check_passed | conditional | MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, HTTP_502_OBSERVED, RUNTIME_ACCESS_UNVERIFIED, ERA5_LAND_PRECIPITATION_SAMPLE_MISSING |
| canal-ctd | secondary | portal_only | link_only | LINK_ONLY_NO_INGESTION |
| canal-dashboard | secondary | blocked | link_only | LINK_ONLY_NO_INGESTION |
| canal-imida-nutrients | secondary | blocked | link_only | LINK_ONLY_NO_INGESTION |
| econet-environment | remaining | document_prefix_pass | link_only | LINK_ONLY_NO_INGESTION |
| murcia-annual-2025 | remaining | document_prefix_pass | link_only | LINK_ONLY_NO_INGESTION |
| upct-l4-cdom | priority | manual_live_bounded_check_passed | pending | AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, STALE_FOR_CURRENT_DASHBOARD, L4_DERIVED_AGGREGATION_UNVERIFIED, NEWER_STRUCTURED_SERIES_NOT_VERIFIED |
| upct-l4-chlorophyll | priority | manual_live_bounded_check_passed | conditional | AUTOMATION_PERMISSION_UNVERIFIED, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, STALE_FOR_CURRENT_DASHBOARD, L4_DERIVED_AGGREGATION_UNVERIFIED, IDENTICAL_REPEAT_ROWS, NEWER_STRUCTURED_SERIES_NOT_VERIFIED |
| upct-l4-oxygen | priority | manual_live_bounded_check_passed | conditional | AUTOMATION_PERMISSION_UNVERIFIED, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, STALE_FOR_CURRENT_DASHBOARD, L4_DERIVED_AGGREGATION_UNVERIFIED, IDENTICAL_REPEAT_ROWS, NEWER_STRUCTURED_SERIES_NOT_VERIFIED |
| upct-l4-pe | priority | manual_live_bounded_check_passed | pending | AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, STALE_FOR_CURRENT_DASHBOARD, L4_DERIVED_AGGREGATION_UNVERIFIED, NEWER_STRUCTURED_SERIES_NOT_VERIFIED |
| upct-l4-salinity | priority | manual_live_bounded_check_passed | conditional | AUTOMATION_PERMISSION_UNVERIFIED, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, STALE_FOR_CURRENT_DASHBOARD, L4_DERIVED_AGGREGATION_UNVERIFIED, IDENTICAL_REPEAT_ROWS, NEWER_STRUCTURED_SERIES_NOT_VERIFIED |
| upct-l4-temperature | priority | manual_live_bounded_check_passed | conditional | AUTOMATION_PERMISSION_UNVERIFIED, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, STALE_FOR_CURRENT_DASHBOARD, L4_DERIVED_AGGREGATION_UNVERIFIED, IDENTICAL_REPEAT_ROWS, NEWER_STRUCTURED_SERIES_NOT_VERIFIED |
| upct-l4-transparency | priority | manual_live_bounded_check_passed | conditional | AUTOMATION_PERMISSION_UNVERIFIED, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, STALE_FOR_CURRENT_DASHBOARD, L4_DERIVED_AGGREGATION_UNVERIFIED, IDENTICAL_REPEAT_ROWS, SAME_DATE_CONFLICTS, NEGATIVE_DEPTH_CONVENTION_UNVERIFIED, UNSORTED_DATES, NEWER_STRUCTURED_SERIES_NOT_VERIFIED, SIGN_CONVENTION_UNRESOLVED |
| upct-l4-turbidity | priority | manual_live_bounded_check_passed | conditional | AUTOMATION_PERMISSION_UNVERIFIED, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, STALE_FOR_CURRENT_DASHBOARD, L4_DERIVED_AGGREGATION_UNVERIFIED, IDENTICAL_REPEAT_ROWS, NEWER_STRUCTURED_SERIES_NOT_VERIFIED |
| crossref-works | priority | manual_live_bounded_check_passed | conditional | MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| datacite-metadata | priority | manual_live_bounded_check_passed | conditional | MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| digital-csic-pfas-study | remaining | document_prefix_pass | link_only | LINK_ONLY_NO_INGESTION |
| openaire-graph | remaining | bounded_api_pass | conditional | MACHINE_ENDPOINT_UNKNOWN, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| openalex-works | secondary | bounded_api_pass | conditional | MACHINE_ENDPOINT_UNKNOWN, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| pubmed-eutils | secondary | bounded_api_pass | conditional | MACHINE_ENDPOINT_UNKNOWN, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| mapmm | remaining | portal_only | link_only | LINK_ONLY_NO_INGESTION |
| miteco-buoys | remaining | portal_only | link_only | LINK_ONLY_NO_INGESTION |
| miteco-evaluation | remaining | portal_only | link_only | LINK_ONLY_NO_INGESTION |
| miteco-mapmm-progress | secondary | portal_only | link_only | LINK_ONLY_NO_INGESTION |
| miteco-mapmm-projects | secondary | portal_only | link_only | LINK_ONLY_NO_INGESTION |
| copernicus-dataspace | secondary | bounded_api_pass | conditional | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, PRODUCT_SPECIFIC_TERMS_AND_MASK_REQUIRED |
| copernicus-marine | secondary | not_tested | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED, PRODUCT_LICENSE_AND_RESOLUTION_UNVERIFIED |
| emodnet-bathymetry | secondary | bounded_api_pass | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, TIME_COVERAGE_UNKNOWN, VARIABLE_UNITS_UNVERIFIED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| portuscopia | remaining | portal_only | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| socib-data | secondary | not_tested | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED, GEOGRAPHIC_SCOPE_NOT_FULLY_VALIDATED |
| upct-current-model | remaining | bounded_api_pass | pending | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, REUSE_SCOPE_INCOMPLETE, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED |
| zenodo-sentinel-chl-18769187 | secondary | bounded_api_pass | conditional | MACHINE_ENDPOINT_UNKNOWN, AUTOMATION_PERMISSION_UNVERIFIED, MEASUREMENT_OR_DATA_PAYLOAD_NOT_VALIDATED |

**Ingen publicering, fiktive datamålinger, automatiseret produktionsindsamling eller fuld kildegodkendelse.**
