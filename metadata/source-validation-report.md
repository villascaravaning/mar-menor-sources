# Mar Menor Surveillance – fase 2: validering før dataindsamling
Dato: 2026-12-29. Status: STOP før etablering af produktions-collectors og automatisering.
## Omfang
Rekonstrueret register med 106 registreringer: 33 konkrete datasæt, 9 samlinger, 23 tjenester, 30 dokumenter og 11 portaler. Den oprindelige liste med 106 poster er ikke fundet; vi har tilføjet 33 dokumenterede ressourcer til de 73 tidligere. Overordnede kataloger og underliggende produkter er særskilte registreringer, men må aldrig tælles som uafhængige observationer. 31 betingede, 38 afventende, 37 link-only, 0 endeligt godkendte ved den første gennemgang (se punkt 7 nedenfor for den opdaterede status). Se `source-diagnostics.json` for individuel status og handling per registrering.
## Verificeret adgang
- Browserhentning via det officielle [UPCT L4-katalog](https://marmenor.upct.es/thredds/catalog/L4/catalog.html): 8 CSV-filer downloadet og analyseret lokalt, i alt 2.606 datarækker. SHA-256 og resultater i kilderegisteret. Ingen måleværdier er lagt på offentlig GitHub.
- [UPCT L2-katalog](https://marmenor.upct.es/thredds/catalog/L2/catalog.html): 8 navngivne NetCDF-produkter; HTML OPeNDAP-schema læst for temperatur, ilt, salinitet, turbiditet og CDOM. Ingen observationsarrays hentet.
- [Zenodo-version 25014052](https://zenodo.org/api/records/25014052): versionsspecifik JSON, licens CC BY 4.0, 5 ZIP-arkiver, 4 dokumentationsfiler. README og variabelbeskrivelse hentet; begge MD5 matchede. DataCite [metadata](https://api.datacite.org/dois/10.5281/zenodo.25014052) bekræfter. Første ZIP-download nåede ikke at afslutte inden tidsgrænsen; ingen NetCDF-måledata læst herfra.
- [GBIF](https://api.gbif.org/v1/dataset/cfe86372-1ca4-45f0-a828-b2c4b7758c02): gyldigt metadata-JSON, version 2.3, CC BY-NC 4.0, DOI 10.15470/8ekle2, temporal metadata 2011-03-10–2025-10-30. Projektets historie fra 2006 må ikke forveksles med online datasættets dækningsperiode.
- [Crossref](https://api.crossref.org/works?query.bibliographic=Mar%20Menor&rows=1): JSON-svar, metadata; kræver filtrering af relevans. Ikke en miljømåling.
- [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api): konkret browserforespørgsel gav 502 Bad Gateway (nginx). Årsag ikke bevist, ingen data verificeret.
## Faktiske fejl og afvigelser i L4
| Fil | Rækker | Første dato | Sidste dato | Identiske gentagelser | Datoer med forskellige værdier | Største hul (dage) |
|---|---:|---|---|---:|---:|---:|
| Temperatura | 384 | 2017-03-22 | 2024-07-18 | 4 | 0 | 35 |
| Transparencia | 361 | 2016-08-08 | 2024-07-18 | 6 | 3 | 149 |
| Salinidad | 384 | 2017-03-22 | 2024-07-18 | 4 | 0 | 35 |
| Oxigeno | 384 | 2017-03-22 | 2024-07-18 | 4 | 0 | 35 |
| Clorofila | 378 | 2017-05-19 | 2024-07-18 | 4 | 0 | 35 |
| Turbidez | 384 | 2017-03-22 | 2024-07-18 | 4 | 0 | 35 |
| PE | 164 | 2021-06-14 | 2024-07-18 | 0 | 0 | 16 |
| CDOM | 167 | 2021-05-25 | 2024-07-18 | 0 | 0 | 16 |

- Alle 8 CSV-filer er gyldigt parsede med kolonner Fecha, Medias, Desviaciones. Ingen ugyldige datoer eller ikke-numeriske/manglende værdier i de kontrollerede kolonner. Numerisk identiske dubletter betyder samme normaliserede dato og begge numeriske kolonneværdier. Ingen automatisk ændring eller sletning foretaget.
- Transparencia: 361 af 361 middelværdier har negativt fortegn, 9 gentagne datoer, heraf 3 med forskellige data (2023-01-25, 2023-02-23, 2023-04-20), rækkefølgen er ikke strengt kronologisk. Negativ synlighedsdybde kan være en dybdekoordinatkonvention; dette er en hypotese, ikke en dokumenteret rettelse. Anvend ikke abs(), gennemsnit eller vilkårlig deduplikering. Seks identiske gentagelser.
- Samtlige otte filer slutter 18. juli 2024. Det officielle THREDDS-katalog angiver ændring 22. juli 2024. Årsag til manglende nyere poster er uafklaret; der findes særskilte regionale rapporter fra 2026, så dette er ikke bevis for at overvågningen er ophørt.
- CSV-filerne indeholder ingen måleenheder i headeren. L2 metadata bekræfter visse enheder, men kan ikke automatisk overføres til L4; Fortegn, reference, interval, dybde-/arealvægtning og betydning af afvigelseskolonnen skal verificeres hos leverandøren. [UPCT metode](https://marmenor.upct.es/docs/).
- Filerne har tidsmæssige huller (op til 149 dage for transparens). Ingen interpolation af manglende punkter.
## Fejl-/risikoliste før sidste trin
| Nr. | Problem | Status/årsag | Handling |
|---|---|---|---|
| 1 | Original 106-liste mangler | Dokumenteret: listen er rekonstrueret, ikke original | Afstem hvis originalen foreligger; undgå dobbelttælling |
| 2 | Webværktøjet returnerede ikke læsbare payloads | Afhjulpet delvist via browser; forskel på værktøjsadgang og serverfejl | Test faktiske endpoints fra planlagt runtime; log HTTP-status og MIME |
| 3 | L4-data ikke aktuelle | Dokumenteret sidste dato 2024-07-18; årsag til manglende opdatering ukendt | Find nyere autoritativ serie; vis ellers historisk mærkning, aldrig nutidsindikator |
| 4 | Dubletter/modstridende datoer | Dokumenteret i 6 af 8 CSV-filer; årsag ikke fastslået | Behold rå data, få metodebekræftelse, håndter identiske rækker deterministisk; isoler modstridende |
| 5 | Negativ transparens | Dokumenteret; fortegnskonvention mulig, ikke bekræftet | Afklar variabeldefinition og fortegn med kilde før konvertering |
| 6 | Måleenheder/aggregation | CSV-header uden enheder; L2 interpoleret, L4 afledte beregninger | Separat måletype, dybde, metode, enhed, reference, aggregeringsperiode; skel FTU/NTU |
| 7 | Historiske ZIP-arkiver | Metadata/filinventar verificeret; ZIP-timeout, NetCDF-data ikke åbnet | Version-pinnede downloads, MD5, kontrollér CF, kvalitet, tids- og stedkoordinater; små udtræk |
| 8 | Open-Meteo HTTP 502 | Observeret; upstream/gateway/temporær årsag ukendt | Kontroller fra backend, begrænset retry og backoff, vis data utilgængelig |
| 9 | Nøgler, login og API-regler | L1 beskyttet ifølge UPCT; AEMET og andre kan kræve autorisation; intet er omgået | Ingen hemmeligheder i public repo, brug GitHub Secrets når nødvendigt; respekter begrænsninger |
| 10 | Licens og rettighedsafgrænsning | 19 af 33 konkrete datasæt mangler dokumenteret licensfelt; øvrige kræver scoped kontrol | Licens per produkt; ikke blot portal. CC BY, CC BY-SA, CC BY-NC skelnes |
| 11 | Brugsvilkårenes genanvendelsesforbud | Mulig konflikt med Creative Commons, som ikke tillader yderligere begrænsninger af licenseret materiale | Begræns forbuddet til eget originale materiale; angiv tredjepartslicenser tydeligt; vurder BY-SA og NC separat |
| 12 | Offentlig GitHub og direkte JSON | Repository public bekræftet. Fravær af downloadknap kan ikke forhindre hentning af offentligt tilgængelige filer | Ingen eksportfunktion, men lov ikke teknisk blokering. Godkend omfanget af offentlige, rensede data; ingen rå/sensitive data |
| 13 | Persondata og følsomme artslokaliteter | GBIF metadata kan indeholde kontaktfelter; landbrug/cadastral kan indeholde personrelationer | Dataminimering, screen dataset, udelad unødvendige personfelter; maskér følsomme artslokaliteter |
| 14 | Geografisk dækning og stationer | Flere kataloger er regionale/europæiske; stationer, officielle lagune-/oplandspolygoner og CRS endnu ikke valideret | Adskil indre lagune, opland, Middelhav og modeller; ingen udenforliggende måling som lagunemåling |
| 15 | Forveksling af observation, model og bibliografi | Bekræftet at L2 er interpoleret og flere ressourcer er modeller/metadata | Registrér datatyper og brug ikke modeller som målinger, forekomstposter som populationstal, budgetter som betalinger |
| 16 | Valideringsscriptets begrænsning | Eksisterende validator bruger assert og tjekker hovedsagelig ID/licens ved approved; ingen afprøvning af faktiske værdier, enhed, geografisk maskering, filhash, afvigelser eller kildematch | Skærp validering og test før enhver produktions-collector; blokér alt som ikke er approved |
## Juridiske kilder og forbehold
- [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/legalcode), [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Krediter, bevar licens og angiv ændringer; ingen yderligere begrænsninger af licenserede rettigheder. CHS [juridiske vilkår](https://www.chsegura.es/es/aviso-legal/) angiver CC BY-SA 4.0 med undtagelser.
- [GDPR art. 5](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/) – dataminimering og formålsbegrænsning. En licens er ikke selvstændig hjemmel til behandling/videregivelse af persondata.
- [GitHub repository visibility](https://docs.github.com/en/repositories/creating-and-managing-repositories/about-repositories) – offentlig adgang er uforenelig med løfte om at blokere enhver ekstern hentning. Kun brugerfladen kan være uden eksportknap.
## Beslutning
Ingen fuld source approval, ingen collector-scripts, ingen planlagte workflows, ingen måledata offentliggjort. Kun dokumentation og metadata. Sidste trin afventer brugerens gennemgang af ovenstående.

## Punkt 7 – opfølgende kontroller (2026-12-29)
Status efter opfølgning: **34 betingede, 35 afventende, 37 link-only, 0 endeligt godkendte**. Ingen produktionsindsamling. De 106 registreringer er fortsat det rekonstruerede register, ikke den oprindelige liste.
### 7.1 Nyere overvågning og transparens
- [Regionens officielle ugentlige rapportindex](https://canalmarmenor.carm.es/informe-semanal-consejo-de-gobierno-2/) lister rapporter til 23. december 2026 og beskriver bl.a. ilt, temperatur, transparens, salinitet, klorofyl og vandføring. Denne dato er rapportens indgang i indekset, ikke den seneste måledato. Rapporterne er selvstændig kontekst; ingen PDF-graf digitaliseret, ingen nyere tal importeret.
- [UPCT's metodevejledning](https://marmenor.upct.es/docs/) bekræfter L2-interpolation og L4-afledning, Secchi-metoden samt adskilte stationsnet for OISMA og Servicio de Pesca. Den beskriver generelle enheder for flere variabler og viser stationskoordinater; den fastlægger ikke i sig selv hver L4-filsemantik, referenceramme, fortegn, tidsaggregation, konfliktdubletter eller seneste filopdatering. Alle L4-filer forbliver blokeret.
- [NEREIDAS' tjenestebeskrivelse](https://nereidas.um.es/services) angiver en integreret fysisk-kemisk visning fra cirka midt 2017 til slut 2024 baseret på UPCT/IMIDA og særskilt AI-klorofylmodellering. Ikke en verificeret nyere måleserie. Ingen modeller må præsenteres som direkte observationer.
- Spørg UPCT/CARM om nyere maskinlæsbare serier, den konkrete definition af Medias og Desviaciones, transparensens fortegn/enhed, årsag til de tre konfliktdatoer og regler for aggregering/deduplicering. Ingen henvendelse sendt; spørgsmålene er næste manuelle handling.

### 7.2 Zenodo / IEO-CSIC version v4
[Post](https://zenodo.org/records/25014052) · [REST metadata](https://zenodo.org/api/records/25014052) · [versions-DOI](https://doi.org/10.5281/zenodo.25014052). Udgivers deklarerede dækning 1933–tidligt 2025, hovedparten fra 1981. Dækningen per variabel og station er ikke selvstændigt valideret. Rettighedsmetadata: CC BY 4.0, men dokumentér upstream-proveniens og metodik i de konkrete filer.
| Arkiv | Forventede bytes (udgiver) | Faktisk kontrol |
|---|---:|---|
| Biogeochemical.zip | 4164122 | Tidligere download-timeout; browserfane viste 504 Gateway Time-out |
| Hydrology.zip | 2165471 | Downloadhændelse udeblev inden 18 sekunder; slut-HTTP-status ukendt |
| Meteorology.zip | 4329907 | Ikke individuelt downloadtestet i denne omgang |
| Oceanography.zip | 9710763 | Ikke individuelt downloadtestet i denne omgang |
| Particles and Optics.zip | 6377279 | Ikke individuelt downloadtestet i denne omgang |
README.txt og variables_description.csv genkontrolleret lokalt med det nye preflight-script: udgivers MD5 og filstørrelse matchede. To øvrige dokumentationsfiler mangler lokalt. Ingen af de fem målearkiver er åbnet. NetCDF/CF-1.8 er udgivers oplysning, ikke vores egen gennemgang. En 504 eller timeout dokumenterer en observeret adgangsfejl, ikke korrupte data eller generelt nedbrud.
- Offline-kommando fra repositoryroden: `python -m scripts.validators.validate_historical_archive /sti/til/zenodo-filer`. Bevar udgivers præcise filnavne. Scriptet sammenholder størrelser og MD5, beregner SHA-256, undersøger ZIP-stier, duplicate members, CRC samt mulige NetCDF-signaturer og begrænser dekomprimeringsstørrelse. Ingen automatisk download eller udpakning. Manglende/afviste filer giver exit 1. Signatur og CRC er ikke bevis for korrekt CF-schema, enheder, variabeldækning eller kvalitet.
- Efter filintegritet: læs faktiske NetCDF-arrays med passende CF-læser, kontrollér enheder, tidskalender og mangler, stations-/dybdereference, geografiske masker, årsintervaller og sampling/proveniens; hold opland og lagune adskilt. Først derefter kan et afgrænset datasæt godkendes.

### 7.3 Rettigheds- og adgangskontrol
| Kilde | Fund / afgørelse |
|---|---|
| [AEMET OpenData](https://www.aemet.es/es/datos_abiertos/AEMET_OpenData) | Programmeret API-brug dokumenteret. [OpenAPI](https://opendata.aemet.es/dist/) beskriver ISO-8859-15 for midlertidige download-URL'er. Nøgle, stationsvalg og konkrete filbetingelser uafklarede. |
| [Open-Meteo](https://open-meteo.com/en/terms) | CC BY 4.0 data adskilles fra free API-vilkår: ikke-kommercielt brug og under 10.000 kald/døgn, 5.000/time, 600/min. Tidligere 502 uløst. |
| [ERA5 time-series](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels-timeseries?tab=download) | Produktets katalog viser CC-BY licence, DOI 10.24381/1cf1ad76. Flyttes til betinget; fulde vilkår skal gennemgås/accepteres i egen CDS-konto; ingen payload. |
| [AgERA5 time-series](https://cds.climate.copernicus.eu/datasets/sis-agrometeorological-indicators-timeseries?tab=download) | Produktets katalog viser CC-BY licence, DOI 10.24381/f9c1f09d. Betinget, samme adgangsforbehold. Reanalyse, ikke stationsmåling. |
| [Copernicus Sentinel](https://cds.climate.copernicus.eu/licences/ec-sentinel) | Tilladelse til genbrug og bearbejdning af Sentinel-data, med betingelser og kildeangivelse; [platformvilkår](https://dataspace.copernicus.eu/terms-and-conditions) skelner andre ressourcer. Katalogregistreringen betinget, ikke ethvert produkt godkendt. |
| [Copernicus Marine](https://help.marine.copernicus.eu/en/articles/4444611-citing-copernicus-marine-products-and-services) | Attributionsvejledning fundet, men eksakt aftale og produkt-DOI stadig nødvendige. |
| [EEA ICM 2023](https://sdi.eea.europa.eu/catalogue/datahub/api/records/beb570c1-4dd3-4edd-973c-9fe912cfaca5/formatters/xsl-view?approved=true&language=eng&output=pdf) | CC BY 4.0 ses for særskilt 2023-post, ikke den registrerede UUID. Ingen licens overføres mellem poster. |
Ingen kontoaftaler accepteret, ingen API-nøgler oprettet, ingen ekstern kontakt. Det er en kildeafgrænset juridisk screening, ikke endelig juridisk godkendelse af alle 106.

### 7.4 Skærpet validator
`python -m scripts.validators.validate_sources` sammenholder register, licensmanifest, diagnostik og status, også under `python -O`. Samtlige 106 ID'er kontrolleret. Approval kræver bl.a. konkret HTTPS-endpoint, payloadhash og størrelse, datoer, dataart, enheder, afgrænset rettigheds- og geografiomfang, positivt dokumenteret kontrol af payload, runtimeadgang, skema, kvalitet, privacy og public-repo scope. Diagnostikken skal matche og have nul blokerende forhold. For nutidsvisning kræves en dokumenteret aktualitetsgrænse. Gate validerer dokumentationens struktur og interne konsistens, ikke sandhed af en indtastet godkendelse eller nye måledata. En fremtidig collector skal genkontrollere reelt indhold og friskhed for hver kørsel. `python -m unittest discover -s tests -v`: 15 bestået, både normal Python og `python -O`. Syntetiske testfixtures er kun i testkode, aldrig måledata.
### 7.5 Stopkriterium
Før production collector eller GitHub Actions: fuldfør actual payload/CF-kontrol, løs UPCT-problemer, indhent adgangsaftaler/nøgler hvor nødvendigt, verificér aktuelle lagune-/oplandspolygoner og kilde-specifikke tilladelser. Kræv mindst én selvstændigt og afgrænset godkendt kilde før planlagt indsamling. Ingen website-publicering, eksportfunktion eller rådata lagt i repo ved denne opfølgning.

## Punkt 7 – efter brugerens upload af de fem originale arkiver (2026-12-29)

Alle fem ZIP-arkiver blev tilgængelige via brugerens upload og matcher den selvstændigt verificerede Zenodo v4-filoversigt (version DOI 10.5281/zenodo.25014052). Tidligere browserfejl er derfor afhjulpet for **lokal inspektion**, ikke nødvendigvis automatisk adgang. ZIP-størrelser, publiceret MD5, CRC, sikre stier og NetCDF-signaturer bestod. SHA-256 registreret. Tre dokumentationsfiler verificeret: README, variabelbeskrivelse (tidligere manuelt hentet) og metode-regneark. Den fjerde, sampling_and_monitoring_locations.pdf, mangler stadig.

### Faktisk datalæsning
Read-only libnetcdf C API + NumPy åbnede alle 154 NetCDF-filer (133 klassisk NetCDF, 21 NetCDF4 classic model), alle deklarerer CF-1.8. Det er ikke en formel CF-conformance-test. Alle 188 målevariabel-arrays blev læst; koordinater, QC-arrays og CRS tælles ikke som målevariabler. Maskering af fill/missing og NaN/nonfinite (ingen ændring af originaler). Datoer nedenfor stammer fra tidskoordinater tilknyttet ikke-manglende endelige numeriske celler, ikke nødvendigvis uafhængige eller kvalitetsgodkendte observationer.

| Arkiv | NetCDF | Måle-arrays | Ikke-manglende numeriske celler | Manglende celler | Tidligst–senest |
|---|---:|---:|---:|---:|---|
| Biogeochemical | 63 | 70 | 582945 | 445173 | 1981-04-14 – 2025-04-23 |
| Hydrology | 11 | 13 | 3273401 | 1292895 | 1933-01-01 – 2025-12-31 |
| Meteorology | 7 | 7 | 911525 | 144530 | 2022-10-14 – 2025-10-09 |
| Oceanography | 57 | 80 | 1458415 | 253309 | 1981-04-14 – 2025-09-30 |
| Particles and Optics | 16 | 18 | 1468117 | 688866 | 1986-02-15 – 2025-02-18 |
| Total | 154 | 188 | 7694403 | 2824773 | 1933-01-01 – 2025-12-31 |

Samlet 10.519.176 celler; 2.824.773 manglende (26,9 %). Mangler kan skyldes planlagt maskering, gitter/land, vertikale og tidsmæssige strukturer, manglende observationer m.v. Ikke nødvendigvis fejl. Ingen mangler udfyldt. Tidsserier kan overlappe; hver celle er ikke en særskilt observation. Faktisk datadækning går længere end den overordnede tekst “early 2025”: CHS hourly flow og SIAM-nedbør til 31.12.2025; det er ikke 2026-data.

### Afvigelser før godkendelse
- 75 mål-arrays har en anden *enhedsbetegnelse* end katalogets tematiske enhed; dette er ikke 75 fejl. Eksempler: nedbrydning af strøm til retning i grader og hastighed i m/s, volumen i m³ og vandføring i m³/s, uS/cm vs mS/cm, S/m vs mS/cm, kPa vs hPa, mm vs m, Celsius- og iltækvivalenter. Saltholdighed har dimensionsløs enhed 1 i filerne, kataloget PSU; turbiditet har 1, kataloget NTU, filbeskrivelse skal afgøre metode/enhed. Ingen automatisk konvertering gennemført.
- 42 manglende celler er flagget 1 (good), fordelt på DECOMAR NO2 (5), NO3 (18), PO4 (1), SiO4 (18). Flag 1 og 9 deklareres som good/missing; flag 1 er ikke i sig selv faglig validering. Ét pH-array har ingen tilknyttet QC-variabel (DMMEM_LAGOON_SEP2017_pH). Ingen ukendte/manglende flags blandt tilknyttede arrays og ingen ikke-manglende celler flagget 9. Bevar original og gennemgå metode, ikke blind accept.
- Screening fundet 5 negative klorofylceller, 1 negativ KD-celle og 6 negative turbiditetsceller i relevante filer. Kræver kontekst og faglig vurdering, ikke automatisk sletning/fortegnskorrektion. Negative strømkomponenter, redoxpotentiale og havniveauanomali er ikke i sig selv fejl.
- 147 filer har numeriske lat/lon-koordinater, 7 mangler dem: 4 CARM Albujón-serier, historisk årlig P99-nedbør og 2 satellit-serier. Ingen koordinater udenfor globale lat/lon-intervaller, men dette beviser ikke lagoon-/oplands-medlemskab. Sted-PDF og verificerede geometrier nødvendig. Tre filer har manglende celler i multidimensionel tidskoordinat; ingen ikke-manglende numeriske måleceller manglede tilknyttet tid. Ingen gentagne eller faldende tidspunkter i endimensionelle tidsakser; gentagne tidspunkter mellem stationer/profiler er ikke dubletter i sig selv. Tværgående dubletter ikke vurderet.
- Metode-regnearket har 110 rækker med kildeangivelse, og 79 af disse i den relevante kolonne angiver “Not reported” for mindst dele af målenøjagtighed/præcision/resolution; det dokumenterer begrænsning i kildens metodeinformation, ikke en ny kvalitetsgaranti. Den tidligste serie er årlige 99-percentiler af nedbør, ikke årlige nedbørstotaler.

### Reproducerbarhed og beslutning
Se `metadata/zenodo-25014052-validation.json` for hashes, pr-fil diagnose, datoer, enheder, antal/mangler, kvalitetsflag og udeståender. Ingen rå måleværdier i rapporten. Den read-only audit køres fra repo-roden med NumPy og systembibliotek libnetcdf:
`python -m scripts.validators.audit_historical_netcdf /sti/til/arkiver /sti/til/variables_description.csv /sti/til/zenodo-25014052.json`
JSON-eksporten skal matche det registrerede, versionspinnede filinventar; audit genererer kun diagnostik. 19 softwaretests bestået normalt og med python -O (4 nye fakultative NetCDF-audittests). **5/5 arkiver integritetskontrolleret/fuldt læst, 0 endeligt godkendte kilder**, fortsat 34 betingede, 35 afventende, 37 link-only. Ingen produktions-collector, GitHub Actions, rådata eller website-publicering. Individuelle historiske produkter må først godkendes efter specifik kildegeografi, metode/QC/CF, enhedsnormalisering, upstream-rettigheder og runtimeadgang. 

## Punkt 7 – geografisk screening efter modtagelse af sted-PDF og MITECO-arkiv (2026-12-29)

**Denne opfølgning erstatter tidligere status om manglende sted-PDF og manglende lagunepolygon.** Alle ni Zenodo-filer (5 ZIP og 4 dokumenter) matcher udgivers filstørrelser og MD5. Sted-PDF er gennemgået, herunder kort, stationstabel og dokumenteret flytning af instrumenter.

- Officiel [MITECO-kartografi, PHC 2022–2027](https://www.miteco.gob.es/es/cartografia-y-sig/ide/descargas/agua/masas-de-agua-phc-2022-2027.html), opdateret 25.09.2023, målestok 1:25.000: © Ministerio para la Transición Ecológica y el Reto Demográfico. Brugerens originale ZIP (82.318.775 bytes) er CRC-kontrolleret, SHA-256 registreret. Ingen uafhængig udgiver-checksum foreligger. Landsdækkende lag indeholder 1.334 features, præcis én med kode ES070MSPF010300050, navn Mar Menor. Gyldig multipolygon, ETRS89 EPSG:4258; kildeattribut 135,128 km²; beregnet projiceret areal i EPSG:25830 135,146306 km². [CHS-planens officielle identifikation](https://www.chsegura.es/export/sites/chs/descargas/planificacionydma/planificacion21-27/docsdescarga/docplan2227Consolidado/A08_OMA/Anexos/Anexo_I_fichas/Anexo_Ia_Fichas_OMA_Masup.pdf) bekræfter vandforekomstkoden.
- Alle 154 filer genlæst og SHA-256 matchet første audit. 147 har 5.579 numeriske koordinatpar deduplikeret **inden for hver fil**, heraf 5.514 indenfor, 65 udenfor, 0 på matematisk grænse. 132 filer har mindst ét indvendigt punkt, 35 mindst ét udvendigt; 20 blandede, 15 kun udvendige. 7 filer uden eksakte numeriske koordinater. Gentagne stationer og gitterceller kan optræde i forskellige filer; antal er ikke antal unikke stationer.
- Skel mellem polygonmedlemskab og måletype: 9 DMMEM_ESTACIO-filer er forbindelseskanal, 5 CHS Albujón-filer er tilløb. 4 CARM Albujón-filer beskriver sidste ca. 200 m men mangler præcist målepunkt; ikke tilskrive CHS-koordinat. To satellitgitterfiler har hver to punkter udenfor. EUROGEL og IMIDA har blandede punkter. IEO HOBO flyttet 20. april 2023; adskil instrumentlokationer og afklar overgangsdag. VENOM er havnemålinger; vejr- og satellitprodukter er ikke direkte lagunevandmålinger. IEO_PR_ANNUAL er P99, ikke nedbørssum; to satellitserier uden koordinater kræver dokumenteret aggregeringsområde.
- SIAM: alle 17 stationers kode, dato, højde, lat/lon og oplandsflag stemmer mod PDF tabel 1 (koordinattolerance 0,000001°). 12 oplandsstationer: 2.170.522 ikke-manglende endelige numeriske nedbørceller, 985.370 manglende. 5 stationer udenfor dokumenteret opland: 1.008.050 ikke-manglende, 306.905 manglende. Sidstnævnte skal ikke regnes med i oplandsnedbør. Oplandsafgrænsningen er endnu ikke geometrisk kontrolleret uafhængigt. MITECO-vandpolygonen er ikke en oplandspolygon.
- Geometrisk screening anvender WGS84-tolkning af lat/lon til ETRS89/UTM30N; præcist datum/epoke for hver fil er ikke uafhængigt bekræftet. Historiske kystlinjer, kystnære usikkerheder og produktfootprints kræver særskilt vurdering. Punkter udenfor er ikke nødvendigvis fejl eller Middelhavet. Ingen måleværdier ændret eller slettet.

Detaljer: `metadata/zenodo-25014052-geography.json`. Read-only reproduktion med GDAL Python, NumPy, system libnetcdf og pdftotext: `python -m scripts.validators.audit_historical_geography /sti/til/zenodo-filer /sti/til/masas-agua-supp2022-27.zip`. Kun diagnostik; officiel geometri og rå måleværdier/koordinatpar ikke publiceret. Fortsat 0 endeligt godkendte kilder, 34 betingede, 35 afventende, 37 link-only. Ingen produktionsindsamling, Actions eller website-publicering.

## Punkt 7 – Zenodo REST API-forbindelsestest (2026-12-29)

En tidligere generisk JSON-forespørgsel gav HTTP 200, men det ældre Zenodo-schema (fil-listen og conceptrecid) afveg fra det allerede kontrollerede InvenioRDM-schema. Med `Accept: application/vnd.inveniordm.v1+json` returnerede den faktiske API det forventede schema. Den særskilte [Zenodo-version 25014052](https://zenodo.org/api/records/25014052) og `/versions/latest` viste begge v4. Ingen ny version fundet på testtidspunktet.

**Live test bestået:** Alle 9 originalfiler (29.308.073 bytes samlet, 5 ZIP med 154 NetCDF-kandidater og 4 dokumenter) hentet direkte via de publicerede individuelle indholdslinks uden adgangsnøgle, alle ved første filforsøg. Udgiverens størrelser og MD5 samt vores tidligere SHA-256 matchede. ZIP-integritet bestod, ingen råfiler blev gemt i repo eller publiceret. Separat offline genkontrol af alle ni brugerfiler bestod ligeledes. 43 softwaretests (19 nye) bestået normalt og med python -O; 106 kilderegistreringer valideret strukturelt.

- Testscript: `python -m scripts.validators.probe_zenodo_api` (metadata og seneste version); tilføj `--download` for manuel, fuld filintegritetstest i midlertidigt lager. Ny version kræver særskilt review; ingen automatisk publicering, ændring af råfiler eller download af ukendt version.
- [Officiel Zenodo API-dokumentation](https://developers.zenodo.org/). Konfiguration, begrænsninger og reproduktion: `metadata/zenodo-api-test.md`; resultater og oprindelse pr. fil: `metadata/zenodo-api-test-results.json`.
- Testet i nuværende projekt-executor, **ikke** i den fremtidige GitHub Actions-runtime. Kildens automatiserede anvendelsesrettigheder, faglige kvalitet, produktgeografi og offentlig scope er fortsat ikke godkendt. Ingen produktionsautomatisering, Actions eller website-publicering. 0 endeligt godkendte kilder.

## Prioriterede API- og THREDDS-tests efter Zenodo (2026-12-29)

23 afgrænsede registreringskontroller bestået fra projektets nuværende executor; 23 er ikke antallet af endeligt godkendte kilder. 8/8 L4 CSV fuldt hentet (2.606 rækker), alle SHA-256 identiske med tidligere browserhentning; samtlige stadig senest 18.07.2024. Transparencia: fortsat 361 negative middelværdier, tre konfliktdatoer, uordnet tidsakse; fortegn ikke rettet og ingen enheder infereret. Ingen aktualitetsgaranti.

8/8 UPCT L2 DDS/DAS og fulde tid/lat/lon-akser tilgængelige. 7 filer med 1970-epoke har hver én tidskoordinat nul, svarende matematisk til 01.01.1970; dette er **ikke en verificeret observationsdato**. Alle 8 tidsakser er ikke monotont ordnede, seks indeholder gentagne tidsindeks (5 × 7, Transparency 8). Årsag ikke fastslået. Transparency har et 3D-grid (tid/lat/lon), variabelnavn temp men standard_name secchi_depth_of_sea_water, enhed m; anden kalenderreference (days since 0001-1-2, gregorian). Kalenderkorrekt CF-konvertering afventer, ingen dato konstrueret. Øvrige syv akser slutter 18.07.2024; målecoverage ikke valideret. Geografisk grid rektangel er ikke en vandmaske; ingen fulde interpolerede målearrays hentet.

Open-Meteo: tidligere 502 blev ikke gentaget; to HTTP 200 prøver for 16.–18.07.2024 nær SIAM TP22 (ERA5-Land og ERA5). ERA5-Land returnerede 3/3 lufttemperatur og 0/3 ikke-manglende nedbør; ERA5 3/3 for begge variabler. Forskellige returnerede gridpositioner, ingen erstatning/udfyldning, reanalyse ikke direkte station. GBIF konkret datasætmetadata + en forekomst; rapporteret søgeresultat 1.110 forekomstregistreringer er ikke 1.110 individer. Crossref tre titler med Mar Menor, DataCite eksakt Zenodo-DOI. BOE to præcise lovmetadata (19/2022, 3/2020) via dokumenteret XML-format, ikke fuld juridisk analyse.

Detaljer og genkørsel: `metadata/priority-api-test.md`, `metadata/priority-api-test-results.json`, `python -m scripts.validators.probe_priority_sources`. 56 softwaretests (13 nye) bestået normalt og med python -O. Alle 106 registerposter strukturelt valideret; approval-status uændret, 0 endeligt godkendte. AEMET afventer autorisation og stationsvalg. Ingen rå måleceller, artslokaliteter eller dokumenttekster publiceret, ingen Actions eller website-publicering. Den fremtidige GitHub-runner er ikke testet.

## Supplerende API-tests (2026-12-29)

25 registerposter gennemgået: 13 afgrænsede API-kontroller, 4 relaterede CHS-kortlagskontroller, 3 portal-only, 2 adgangskontroller blokerede, 3 adgangsafklaringer ikke testet. CHS-kode 070.052: 36 piezometriposter og 66 grundvandskvalitetsposter; Albujón-navnesøgning 6 kandidater. Ingen egentlige tidsserier valideret. Syv Zenodo-records verificeret som offentlig metadata med CC BY 4.0-rettighedsidentifier; to timeouts løst ved én manuel genprøvning. OBIS rektangel 3.710 kandidater og én lokal polygonstikprøve, ikke bestandstal. Ingen rådata, artskoordinater, nye godkendelser, Actions eller website-publicering. 64 softwaretests bestået normalt og med python -O; 106 registerposter strukturelt valideret. Se `metadata/secondary-api-test.md` og `metadata/secondary-api-test-results.json`.

## Afsluttende diagnostisk kilderunde (2026-12-30)

58 resterende registreringer, 52 live forsøgt, 10 ekstra afgrænsede probes; 13 afgrænsede API/katalogtests bestået, 2 relaterede metadata, 1 ZIP-struktur, 17 portaler, 10 PDF-signaturer, 9 blokeret, 4 afventende, 2 tidligere prøver genbrugt. Alle 106 registerposter har nu en diagnostisk status – ikke fuld juridisk/faglig validering. 78 softwaretests; ingen nye approvals, produktions-Actions, rådata eller website-publicering. Særskilt CC BY-NC-ND-problem i CSIC-supplement; SIGPAC-alternativ og FEGA katalog verificeret. Se `metadata/remaining-api-test.md` og `metadata/phase2-blocker-review.md`.

## Godkendelsesrunde for de 34 betingede registreringer (2026-12-30)

Tre eksakte faktuelle referenceudsnit (Crossref DOI 10.1016/j.marpolbul.2025.118347, DataCite DOI 10.5281/zenodo.25014052, BOE-A-2022-16019/metadatos) godkendt internt, udelukkende til manuel reference. 31 betingede, 35 afventende, 37 link-only. 0 miljømålekilder og 0 produktionskilder godkendt. CSIC regneark 272 rækker, 57 kolonner, 2021-03-09 til 2022-05-10; 188 rækker inden for, 82 uden for og 2 ugyldige koordinatpar; ikke endelig geografisk eller faglig godkendelse. Ny fail-closed runtime-port kræver en eksplicit produktionskildeliste og verificeret runtime, og manuel reference kan ikke planlægges. Se `metadata/conditional-approval-review.md`, `metadata/conditional-approval-review.json` og `metadata/csic-sgd-workbook-audit.json`. Ingen automatisering, råfiler eller website-publicering.

84 lokale softwaretests bestået både normalt og med python -O; alle 106 registerposter strukturelt valideret.

## Miljødata-kandidater – 2026-12-30

CSIC's to ZIP-medlemmer matcher Zenodo 17045205 publicerede MD5/byteantal (CC BY 4.0). 136 inde-lagune-rækker opfylder alle tre Lagoon-labels og geografifilteret, 112 med kendt numerisk ikke-negativ prøvedybde. 52 af de 188 punktrækker inden for polygonen har anden prøvetype. 11 kildeenheder og varierende datoperioder verificeret. Metoder/QC/datum og produktgodkendelse afventer. Zenodo sediment 23170105: metadata og præcist endpoint bekræftet, to HTTP 406 ved payload; manuel originalfil ønskes. 90 lokale system-Python-tests bestået normalt og med -O, 106 poster strukturelt valideret. Se `metadata/environmental-candidate-review.md` og `metadata/environmental-candidate-audit.json`. Ingen ændring i godkendelsestællinger, ingen råfiler, måleværdier, produktionsjobs eller website-publicering.

## Temperatur/salinitet – 2026-12-30

38 pinned historiske NetCDF-filer, 40 arrays med celler klassificeret separat. BELICH efter 2022-10-26, nominel 4 m: 200 temperaturceller og 199 salinitetsceller (199 eksakte par). 176 salinitetsceller over dokumenteret instrumentnøjagtighedsinterval, ikke automatisk ugyldige. 99 private, lokale stations-slot/måneds-gennemsnit dannet af temperaturceller, ingen prototypeværdier committed. Seks UPCT HTTP 200 svar matched SHA (to L4 CSV, to L2 DAS, to L2 akser); 380 fælles datoer per variabel, 2 begrænsede L2-arrayforespørgsler fejlede. 96 lokale softwaretests bestået normalt og -O. Ingen produktion, ændring i godkendelsesstatus eller site-publicering. Se `metadata/temperature-salinity-review.md` og `metadata/temperature-salinity-audit.json`.

## Ilt, klorofyl og optiske indikatorer – 2026-12-30

39 yderligere pinned NetCDF-filer, 42 arrays, 2.012.894 numeriske celler. DMMEM/BELICH ilt har repræsentative dybdeetiketter 0/2,75/5,5 m og ingen 4 m; SMARTLAGOON har 37.605 eksakte ilt/iltmætningspar, og særskilt laboratorieklorofyl er afgrænset. Tre private, ikke-godkendte produkter, 230 måneds-/stations-/dybdeposter. Turbiditetsenheder, optiske anomalier og Secchi-fortegn uafklaret; UPCT tidligere CSV-resultater genbrugt og nyere BELICH API ikke verificeret. Ingen rå eller afledte måleværdier committed. 103 lokale softwaretests normalt og -O. Godkendelser, automatisering og site-publicering uændret. Se `metadata/water-quality-review.md` og `metadata/water-quality-audit.json`.

## Nyere miljømonitorering / CARM CKAN – 2026-12-30

7 nye softwaretests, 110 bestået både normalt og -O. Seks offentlige CKAN-pakker og komplette DataStore-svar, seks nye UPCT CSV-svar: 2.275 rækker per format, 6/6 eksakte dato-/Decimal-multisæt inklusive dubletter; alle UPCT SHA-256 som før. Ingen værdier efter 2024-07-18. Katalog præcist titelfilter seks pakker, hver én ressource. Officielle regionalrapporter til 2026-12-23 indekseret, direkte tilgang blokeret; den særskilte rapport 2026-12-10 dokumenterer CTD-måledato 2026-12-02. BELICH2 oktoberrapportens omslag giver perioden 2026-09-27 til 2026-10-13, inkonsistent indeksetiket. Ingen nyere struktureret API verificeret for IMIDA/BELICH; ingen omgåelse. Artikel 11 Ley 3/2020 og CARM-vilkår afklaret som basis for adgangsanmodning; ingen ny godkendelse, automatisering eller website-publicering. Se `metadata/current-monitoring-review.md` og `metadata/carm-ctd-datastore-audit.json`.

## Næringsstoffer og Albujón – 2026-12-30

31 pinned NetCDF-filer, 38 arrays, 102.851 numeriske celler: 9.475 i lagunestudiets filer (360 udenfor polygon), 93.376 i tilløbsfiler (koncentration/flow/volumen, ikke uafhængige prøver). 42 DECOMAR-mangler med godt kildeflag udelukket; 240 post-oxidationsceller separeret, 261/261 eksakte DIN-summer, 16/261 NPR matcher streng numerisk screening (ikke videnskabelig fejlklassifikation). Fem private DMMEM/BELICH 4 m fil-label produkter, 1.341 inputceller og 1.151 stations-slot/måneds-poster 2016-06-15–2023-10-25. CARM fosfat LOD-ændring 2024-04-17 og nulrecoding, CHS nulkodning og stations-/tidssammenhæng uafklaret; ingen beregnet næringsstofmasse. IMIDA rapportindgang 2026-12-14 indekseret; ikke måledato eller nyt datapayload. CHS ALB1 dokumenteret, ikke verificeret nyt endpoint. 119 lokale softwaretests normalt og -O. Godkendelser, produktionsstatus, Actions og site-publicering uændret; ingen måleværdier committed. Se `metadata/nutrient-review.md` og `metadata/nutrient-audit.json`.

## Hydrologi, meteorologi, CHS og grundvandskort – 2026-12-30

11 yderligere pinned NetCDF-filer/11 arrays (4.091.550 numeriske celler), 2 flowfiler/4 arrays genkontrolleret (90.415 celler). SIAM 12 kildemarkerede oplandsstationer: 318 hele kodede station-måneder med 233.208 inputceller, 2.844 ufuldstændige, 18 delmåneder. 23:50-mærkning flyttet af udgiver, lokal tidszone/DST uafklaret; kun fuld månedsdækning, ingen estimering eller oplandsmiddel. Historisk P99 298 numeriske celler, ikke årssum. CHS to eksakte Mar Menor-delpolygoner geometrisk ens (181,033104 km²), særskilt Albujón-delpolygon 19,076351 km²; kun TP22 matcher, 11/12 kildemarkerede stationer ligger udenfor; komplet opland ikke verificeret. Flow × kodet sekunder stemmer for alle 1.847 daglige og 43.350 timepar; på tværs af eksakte 24-time/dagslabels kun 30 af 1.800 flowpar og 30 af 1.801 volumenpar i streng numerisk screen. Ingen substitution, ingen masseberegning. Maksimalvindens tid er tidspunkt for maksimum, ikke almindelig hourly mean-slutlabel. 7 meteorologifiler, 911.525 numeriske.
Zenodo 14865102: 2/2 originale filer hentet og checksums matchet (22.928.316 bytes); 2021 IDW Int16 25 m raster, CRS ækvivalent EPSG:25830, 22.438.578 numeriske pixelceller, 38.918.270 NoData/ikke-endelige, **0 numeriske i vandpolygonen**, band-enhed og Ebro/Segura tekstmodsigelse uafklaret, pending. CHS ALB1 kortpost og formular, 36 grundvands-piezometri-kortposter med begge typer serie-links; tre offentlige dataservice-GET returnerede 404, ingen beregnede eller nyere måleværdier. 127 lokale softwaretests normalt og -O; 106 registerposter strukturelt valideret. Godkendelser uændret, ingen måleværdier, geometrier, automatik eller website-publicering. Se `metadata/hydrometeorology-review.md`, `metadata/hydrometeorology-audit.json`, `metadata/groundwater-map-audit.json` og `metadata/chs-hydrology-access-review.json`.
