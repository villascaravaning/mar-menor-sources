# Temperatur og salinitet – historiske dataprodukter, 30. december 2026

**Et privat, ikke-godkendt temperaturprototypeprodukt er dannet lokalt af faktiske værdier.** Ingen rå måledata, stationkoordinater eller prototypeværdier er committed. Ingen produktionsjobs, site-publicering eller nye formelle godkendelser. Status 3 manuelle referencegodkendelser, 31 betingede, 35 afventende, 37 link-only.

## 1. Historisk Zenodo

Version [25014052](https://doi.org/10.5281/zenodo.25014052) er pinned. Oceanography.zip og alle 38 relevante NetCDF-medlemmers SHA-256 matchede tidligere kontroller. 22 temperaturfiler/23 arrays og 16 salinitetsfiler/17 arrays. Flag-1/cellekoordinater klassificeret mod vores tidligere kontrollerede MITECO-polygon; WGS84 er eksplicit i flere filer, ellers foreløbig tolkning. Optællinger er celler, ikke unikke prøver; versioner eller instrumenter kan overlappe.

| Variabel | Numeriske celler | Flag 1 indenfor | Flag 1 udenfor | Flag 1 ukendt geografi |
|---|---:|---:|---:|---:|
| Temperatur | 319.815 | 292.614 | 12.591 | 14.610 |
| Salinitet | 64.024 | 51.439 | 12.585 | 0 |

Ingen flag/celle-inkonsistens i netop disse 40 arrays. Det er ikke bevis for hele det historiske arkiv eller en ny videnskabelig QC. Særskilt: Estacio-kanalen (ikke laguneinteriør), satellitprodukt med 14.610 temperaturceller (ingen eksakte koordinater i filen), forskellige HOBO-deployments med repræsentativ dybde, overlappende SMARTLAGOON-versioner (V2 har UTC+1-kildekommentar; versioner må ikke ukritisk sammensmeltes), og historiske nærbunds-/overflademarkører (IEO COMUHIST 1/3 har nominelle positionsmarkører, ikke målte dybder). Temperatur: °C; praktisk salinitet er dimensionsløs (NetCDF-enhed 1, katalog PSU), ikke g/L. Ingen omregning.

Det nye [Scientific Data-studie, 22. december 2026](https://doi.org/10.1038/s41597-026-09151-6) beskriver udgivernes kildespecifikke QC, kalibrering og standardisering. Flag 1 er bekræftet kildeværdi; harmoniseringen har ikke anvendt én fælles retrospektiv QC for alle kilder. Forfatterne rapporterer selv CF Checker 4.1.0; vi har ikke kørt denne uafhængigt. Artiklen (CC BY-NC-ND) og datasættet (CC BY 4.0) har forskellige licenser; ingen artikeltekst, illustrationer eller tabeller kopieres. Dataudgiver krediteres via versions-DOI, forfattere, originale institutioner og konkrete filtre/modifikationer. Ingen blanket-godkendelse af underliggende materialer.

## 2. Første lokale temperaturprototype

Kildens DMMEM/BELICH-udstyr skifter 26. oktober 2022 ifølge studiet. Vi har valgt de efterfølgende rækker ved **nominel 4 m**, ikke en påstået præcis faktisk dybde ved hvert tidspunkt. Fire eksakte koordinatpar inden for MITECO-polygonen og kildeflag 1.

| | Temperatur | Salinitet |
|---|---:|---:|
| Numeriske celler i afgrænset kandidat | 200 | 199 |
| Særskilte kildedage | 53 | 52 |
| Start | 2022-10-26 | 2022-10-26 |
| Slut | 2025-02-18 | 2024-11-19 |
| Uden for dokumenteret instrumentnøjagtighedsinterval | 0 | 176 |

199 par på eksakte tid/dybde/koordinatnøgler; én temperaturcelle uden salinitetsmatch. Tidsværdier kan ligge på samme kildedag; tælles ikke som separate dage. Metodedokumentation angiver nøjagtighedsområde for salinitet 2–42, temperatur -3–45 °C. 176 salinitetsværdier er over 42. Det er **ikke** en konstatering af ugyldige data: hypersalinitet er en fysisk relevant egenskab; instrumentets oplyste nøjagtighed ved disse niveauer er uafklaret. Salinitet holdes tilbage, ikke korrigeret eller kasseret.

Der er lokalt dannet et lille JSON-prototypeprodukt bestående af **99 månedlige stations-slot-gennemsnit** beregnet af de 200 faktiske temperaturceller. Hver post indeholder antal prøver; kun observerede måneder; ingen interpolation, ingen ensartet tidsdækning, ingen lagunegennemsnit, ingen eksakte koordinater eller stationnavne. Interne slots er sorteringsindeks for koordinatpar, ikke officielle kodebetegnelser. Output er eksplicit markering private_candidate_not_approved, uden produktionsmulighed. Skal verificeres mod officielle stationslabels, prøvetagningsfrekvens og validerings-/rettighedsscope før integration; ingen værdier er gemt i GitHub.

## 3. UPCT direkte kontrol

Officiel [UPCT-dokumentation](https://marmenor.upct.es/docs/) skelner L1 kvalitetskontrollerede observationer, L2 interpolerede grids, L3 kort og L4 produkter udledt af L2. L0 og det aktuelt låste L1 i viseren må ikke omgås. Temperatur/PSU er forklaret som parametre; L4 CSV indeholder ikke enhedsfelter. [CARM vilkår](https://datosabiertos.regiondemurcia.es/avisolegal), [salinitet](https://datos.gob.es/es/catalogo/a14002961-parametros-fisico-quimicos-biologicos-del-mar-menor-salinidad) og [temperaturressource](https://datosabiertos.regiondemurcia.es/admin/dataset/parametros-fisico-quimicos-biologicos-del-mar-menor-temperatura/resource/dbafcaf1-820c-4fee-9209-e7dd10560a8b) kontrolleret. Temperaturressourcens licensfelt er ikke udfyldt; generelle vilkår er ikke alene bevis for alle produktrettigheder eller automatiseret drift.

Begge L4 CSV og begge L2 DAS/akser gav HTTP 200 og samme SHA som tidligere (seks svar). To begrænsede L2-målearray-forespørgsler fejlede (HTTP-fejl, præcist statusnummer ikke registreret); ingen arrayværdier hentet. Hver L4 CSV har 384 rækker, 380 unikke datoer, fire identiske gentagelser og ingen datokonflikter, 2017-03-22 til 2024-07-18; længste interval 35 dage. Alle 380 datoer matcher præcis de unikke ikke-nul datoer på tilsvarende L2-tidsakse (388 indekser, 1 epoch-nul, 7 gentagne, uordnet). Dette fastslår sammenfaldende datoer, men ikke reproduceret L4-vægtning eller standardafvigelser. L2-aksedata er ikke måleværdier. Ingen af disse serier er aktuelle observationer, og der er ikke bekræftet nyere strukturerede produkter. Ingen ubekræftede enheder/aggregation, ingen nul- eller dubletreparation.

## 4. Reproduktion

System-Python med GDAL/NumPy og libnetcdf: `/usr/bin/python3 -m scripts.validators.audit_temperature_salinity /sti/Oceanography.zip /sti/masas-agua-supp2022-27.zip /sti/upct_snapshot`. UPCT snapshot indeholder de to pinned .csv, .das og .axes. For eksplicit privat, lokal output: `--private-preview /sti/candidate_private/preview.json`; ikke tilladt i repo-træet, må ikke overskrive eksisterende output. Scriptets normale rapport viser kun optællinger. 96 softwaretests bestået normalt og med -O i system-Python. Alle 106 registerposter strukturelt valideret. Ingen runner testet. Se `metadata/temperature-salinity-audit.json`.


## IEO HOBO/SAT TEMP upstream review — 2026-12-31

2026-12-31 IEO HOBO/SAT TEMP: three pinned members re-read, 18,468 finite cells (3,858 HOBO, 14,610 derived SST) and 795 missing. Zero flag/missing contradictions. HOBO V1/V2 sites 11,631.74m apart, depths representative 2.25/3.5m not actual sample depths, first finite V2 after 21 missing days; V1 448-day longest gap. Both inside later lagoon polygon. Published calibration reference 1.5m and 97.33m from V1 coordinates; no exact deployment identity. SST no numeric footprint. 3,189 paired finite calendar labels (774 logger missing with satellite finite), mean absolute difference 0.9694°C, RMS difference 1.2183°C, r=0.982303; overlaps calibration period; not independent fit/skill. IEO 2023 Annex II and public 2024 Jiménez-Casero thesis p.72–73 establish day-of-year correction concept; no exact original logger or correction export, spatial weights, source product version, daily aggregation/leap method. Current CMEMS STAC item 202411 released after 2023 report; not exact source match. No values published, no fit, no independent original matches or approval. See metadata/hobo-sst-upstream-review.md. [Full review](hobo-sst-upstream-review.md) and [discovery evidence](hobo-sst-upstream-discovery.json). No external correspondence.
