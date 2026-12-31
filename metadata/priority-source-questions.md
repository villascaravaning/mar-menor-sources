# Prioriterede kildespørgsmål (udkast, ikke afsendt)

Disse spørgsmål er forberedt til senere autoriseret kontakt med de respektive udgivere. Ingen mail er sendt, ingen konto oprettet, ingen eksterne vilkår accepteret. Identificér officiel kontaktkanal før afsendelse. Spørg først om dokumentation, ikke om at omgå adgangskontrol.

## CARM / UPCT – L4 og nyere CTD
- ¿Dónde se pueden consultar las series oficiales actualizadas en formato reutilizable, con fecha de observación, código de estación, profundidad, unidad e indicadores de calidad?
- ¿Cómo se calculan los productos de nivel 4 (agregación, ponderación, número de muestras, estaciones incluidas y tratamiento de valores faltantes)? ¿Cómo se interpretan los duplicados/conflictos de fecha y los signos de la transparencia?
- ¿Qué condiciones de reutilización, atribución, modificaciones y acceso automatizado se aplican exactamente a los recursos?
- ¿Existe una serie estructurada posterior al 18 de julio de 2024, distinta de las fechas de publicación de los informes?

## IEO-CSIC / autores del conjunto Zenodo 25014052 / BELICH / SMARTLAGOON
- ¿Qué documentación identifica los métodos, unidades, códigos de estación y profundidad, cambios de instrumentos y criterios de control de calidad para temperatura, oxígeno disuelto, saturación y clorofila de laboratorio?
- ¿Cómo deben interpretarse las banderas ausentes o en conflicto y qué crédito debe mantenerse para cada programa de observación?
- ¿Qué restricciones específicas de terceros afectan, si las hay, a los miembros del archivo bajo CC BY 4.0? ¿Existe documentación sobre la representatividad espacial y temporal de cada producto?
- ¿Hay un servicio oficial de datos recientes con condiciones de acceso automatizado documentadas?

## CSIC – DIGITAL.CSIC 10261/402365
- ¿Cuál es la definición exacta de las matrices/tipos de muestra, profundidad, datum geográfico, unidades, métodos y control de calidad?
- ¿Se puede identificar inequívocamente un subconjunto de muestras de agua de la laguna y su atribución y licencia propias?

## CHS / IMIDA / AEMET
- ¿Cuál es la delimitación oficial completa de la cuenca de aportación superficial y de la unidad hidrogeológica relevante, y su vigencia?
- ¿Cuál es el acceso documentado a las series de aforo, piezometría, nutrientes y precipitación de las estaciones pertinentes?
- ¿Se usa hora local o UTC? ¿Cómo se tratan los cambios de hora, ceros, faltantes, límites de detección, intervalos y medias?
- ¿Qué condiciones de atribución, reutilización y acceso automatizado son aplicables a cada producto concreto?

## Fælles kort forklaring til senere henvendelse
Somos un proyecto personal, de carácter informativo, sin financiación externa, centrado en facilitar la consulta de información verificable relativa al Mar Menor. Solo pretendemos presentar series debidamente documentadas, con indicación de la fuente, el periodo, la unidad y las limitaciones correspondientes, respetando las condiciones de reutilización de cada proveedor. Agradeceríamos información sobre los recursos oficiales y sus condiciones de acceso y uso.


## SMARTLAGOON original-source follow-up — 2026-12-31
SMARTLAGOON all-member crosscheck 2026-12-31: 18 pinned files compared against original QC workbook (DOI 10.5281/zenodo.14959846); 12 exact-key/mask tolerance passes, three quarantined (oxygen saturation and both conductivity variants), three V2 distinct timebases unresolved. Conductivity raw and 25C only 3/32317 and 5/32317 common numeric keys match; sorted numeric multisets match 36816 and 36815, but tested flatten/reshape permutations do not explain conductivity. Earlier 126 private conductivity summaries quarantined; original-source 56+56 new local month/depth records, not approved. No time shifting, repair or public measurements. See metadata/smlg-upstream-audit.json.


## SMARTLAGOON V2 lineage follow-up — 2026-12-31
SMARTLAGOON V2 follow-up 2026-12-31: nine additional original v1.0.1 files (55,949,905 bytes) hash verified, seven data exports/two dictionaries. Three V2 files contain 126,298 numeric cells. No hourly label overlap; limited five-minute label overlap is not interval equivalence, zero strict thermistor matches among 56,945 common cells, not proof of errors. 6,542 temperature cells dated after article's 2024-06-15 end; BELICH confirms buoy removed November 2024, so not inherently invalid. SeaBird salinity original column absent; 6m/3m header and 6m/6.5m depth documentation conflicts. Exact V2 export, timestamp/aggregation/QC and deployment depth remain unresolved; hold out of all display, no repair, no additional approvals. See metadata/smlg-v2-review.md and metadata/smlg-v2-audit.json.


## DMMEM/BELICH upstream review — 2026-12-31

2026-12-31 DMMEM/BELICH: 20 pinned members (17 station/3 satellite) checked; zero independent original matches. 72/136 station-pair coordinate agreements at 1e-5 degrees; other pairs cannot be silently joined. Reproduced DIN 261/261 strict arithmetic matches, NPR 16/261 at 1e-6 (rounding/underlying precision not resolved); hold NPR. Original observation exports, station/depth methods, 2022 instrument transition metrics and rights remain pending. NODC CSW catalogue responds but exact original measurement route not established. See metadata/belich-upstream-review.md. See [full review](belich-upstream-review.md) and [catalogue discovery](belich-upstream-discovery.json). No external requests sent. No data approval or website publication.


## DECOMAR upstream review — 2026-12-31

2026-12-31 DECOMAR: all eight pinned members re-read, 998 finite/238 missing cells. All 42 missing flagged good equal declared fill/missing markers; 34 distinct station/time keys across parameters. No repair or zero substitution. 12/28 member pairs differ in at least one same-code coordinate; oxygen/pH lists compared to six other products show 12 different-code spatial matches in full 31-code lists. 36 finite parameter cells dated 2015 in oxygen, salinity and temperature despite DECOMAR grant described as 2009–2010; attribution pending. Salinity has midnight source labels; exact time overlap not implied by shared calendar dates. No numeric sampling depth or independent original payload. Reference 41 identified through Crossref; NODC and DataCite exact searches returned no records; thesis and reports link-only. Keep hold and require original station/time/campaign/flags/methods and rights. See metadata/decomar-upstream-review.md. [Full review](decomar-upstream-review.md) and [discovery evidence](decomar-upstream-discovery.json). No external requests sent. No data approval or website publication.


## EUROGEL upstream review — 2026-12-31

2026-12-31 EUROGEL: all 12 pinned members/23 arrays re-read, 61,966 finite and 30,319 missing cells, zero flag/missing contradictions. 66/66 member pairs agree on shared code coordinates and common nominal bottom metadata; not independent verification. 1,750 finite cells outside later MITECO water polygon (E16 1,670; RAMBLA 80); retain separately pending original spatial scope. 1,192 common numeric bottom/profile nominal day-station-depth pairs match strict tolerance; do not pool or deduplicate without original sample identifiers. 6 negative turbidity cells, 402 zeros, unresolved turbidity unit, CHL sample depth and actual observation time. No repair, no values published. CORDIS grant and archived public project pages identified, NODC/DataCite/OpenAIRE v4 bounded searches zero; exact original payload/rights unverified. See metadata/eurogel-upstream-review.md. No new approval. [Full review](eurogel-upstream-review.md) and [discovery evidence](eurogel-upstream-discovery.json). No external correspondence.


## IEO COMUHIST upstream review — 2026-12-31

2026-12-31 IEO COMUHIST: 23 pinned members/23 arrays across three discontinuous groups (1981–82, 1986–87, 1988–92), 5,980 finite and 609 missing cells; zero flag/missing contradictions or negative finite cells. All finite inside later MITECO polygon; same-code A/B/C coordinates internally agree but differ from DMMEM/BELICH by approx. 913–1,065 m; group 3 E1–E4 separate. 4,695 finite cells use depth placeholders, 487 category-only, 798 source-reported depths; 2,319/2,331 group-2 common finite pairwise depth comparisons match, 12 mismatches at 2 distinct SPM keys. Kd 39 complete triplets repeated across levels; 19 zeros and 76 oxygen saturation values above 100%, unresolved instrument/LOD/semantics. Four direct and post-oxidation fractions distinct; no subtraction/substitution (6 NO2 and 4 SiO4 post-oxidation below direct beyond tolerance). 1981–82 oxygen and 1988–92 salinity not included; no gap filling. UAM restricted 1994 thesis metadata located; original cited 1995 Iberus paper read privately (single station method, not raw files); Crossref verifies 1997 paper. NODC/DataCite bounded checks no identified exact original export. Independent matches 0/23; original reuse, station/time/depth and campaign provenance pending. See metadata/comuhist-upstream-review.md. No values published or approval change. [Full review](comuhist-upstream-review.md) and [discovery evidence](comuhist-upstream-discovery.json). No external correspondence.


## IEO HOBO/SAT TEMP upstream review — 2026-12-31

2026-12-31 IEO HOBO/SAT TEMP: three pinned members re-read, 18,468 finite cells (3,858 HOBO, 14,610 derived SST) and 795 missing. Zero flag/missing contradictions. HOBO V1/V2 sites 11,631.74m apart, depths representative 2.25/3.5m not actual sample depths, first finite V2 after 21 missing days; V1 448-day longest gap. Both inside later lagoon polygon. Published calibration reference 1.5m and 97.33m from V1 coordinates; no exact deployment identity. SST no numeric footprint. 3,189 paired finite calendar labels (774 logger missing with satellite finite), mean absolute difference 0.9694°C, RMS difference 1.2183°C, r=0.982303; overlaps calibration period; not independent fit/skill. IEO 2023 Annex II and public 2024 Jiménez-Casero thesis p.72–73 establish day-of-year correction concept; no exact original logger or correction export, spatial weights, source product version, daily aggregation/leap method. Current CMEMS STAC item 202411 released after 2023 report; not exact source match. No values published, no fit, no independent original matches or approval. See metadata/hobo-sst-upstream-review.md. [Full review](hobo-sst-upstream-review.md) and [discovery evidence](hobo-sst-upstream-discovery.json). No external correspondence.
