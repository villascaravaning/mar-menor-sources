# Afsluttende diagnostisk kilderunde – 30. december 2026

**Afgrænsning:** 58 resterende registreringer, således at 106/106 nu har en eksplicit probestatus på tværs af tre runder. Det er en teknisk gennemgang, ikke fuld juridisk/faglig validering. 52 registreringer blev forsøgt live i denne runde; to tidligere prøver genbruges og fire blev ikke forsøgt (adgangsforudsætninger eller tidligere adgangskontrol). Ti supplerende afgrænsede forespørgsler er dokumenteret separat i manifestet, inklusive Discodata-hjælpesiden. Ingen ekstern dataindsamling aktiveret, ingen råfiler i repo, ingen hjemmesidepublicering.

## Resultater

| Udfald pr. registrering | Antal |
|---|---:|
| Afgrænset API-/katalogtest bestået | 13 |
| Relateret API-/metadataressource bestået | 2 |
| ZIP-struktur og CRC bestået | 1 |
| HTML-portal læsbar | 17 |
| PDF-signatur kontrolleret | 10 |
| Blokeret eller svar ikke valideret | 9 |
| Afventer adgang / ikke forsøgt | 4 |
| Genbrug af tidligere kontroller | 2 |
| I alt | 58 |

- **SIGPAC/FEGA:** det først dokumenterede WMS-endpoint gav HTTP 502; MAPA's alternative katalogtjeneste returnerede fem navngivne lag, herunder recintos og deklareret dyrkning. FEGA's officielle Atom-katalog gav fem poster. Ingen markpolygoner, hektar, årgang, ejere eller oplandsberegninger verificeret. [MAPA's tjenestekatalog](https://www.mapa.gob.es/es/cartografia-y-sig/ide/directorio_datos_servicios/agricultura).
- **MAPA, Catastro, IGN:** MAPA-kortet for 2000–2010 annoncerede ét landdækkelag; Catastro syv lag (bl.a. matrikelparceller); IDEE's relaterede SIOSE-tjeneste to (landdække og anvendelse). Ikke aktuelle dyrkningsarealer eller ejerskabsdata. [Catastro INSPIRE](https://www.catastro.hacienda.gob.es/webinspire/), [IDEE](https://www.idee.es/web/idee/segun-tema-inspire). IMIDA-stations-CSV'en kunne ikke valideres og alternativ dokumenteret REST-tjeneste gav 500; ingen observationsværdier. [SIAM-katalog](https://datos.gob.es/es/catalogo/a14002961-estaciones-meteorologicas-de-la-red-siam-carm1).
- **Hydrologi:** IGME's GR009-side tilgængelig; relateret hydrogeologisk WMS-test gav 500 og isopiezas-PDF'en blev ikke hentet i denne runde. EEA Waterbase's officielle 2026-katalog (angivet dækning 1900–2025) tilgængeligt; Discodata-hjælpesiden gav 503, WISE-portalen 502. Ingen lokalt validerede EEA-vandmålinger. [Waterbase](https://www.eea.europa.eu/en/datahub/datahubitem-view/fbf3717c-cd7b-4785-933a-d0cf510542e1), [IGME](https://mapas.igme.es/servicios/default.aspx).
- **INE og Eurostat:** INE-tabel 2883, seneste n=1, returnerede 138 serier og 12 navnematchende serier for relevante kommuner med ikke-manglende stikprøver. Eurostat returnerede én afgrænset celle for Murcia NUTS2 ES62 i 2024. Begge er demografisk kontekst, ikke lagunens oplandspopulation eller miljødata. Ingen tal for antal personer kopieret. [INE API](https://ine.es/dyngs/DAB/index.htm?cid=1100), [Eurostat API](https://ec.europa.eu/eurostat/en/web/user-guides/data-browser/api-data-access/api-introduction).
- **Offentlige midler:** BDNS indledende HTTP 400, alternativ afgrænset søgeforespørgsel kunne ikke verificeres mod responskravene; ingen personlige tilskudsoplysninger eller summer gemt. PLACSP's officielle PDF-manual har PDF-signatur, men ingen maskinlæsbare lagunespecifikke kontrakter valideret. CORDIS projekt SMARTLAGOON og serviceside tilgængelige; ingen betalte beløb eller SPARQL-resultat verificeret. [BDNS dokumentation](https://www.infosubvenciones.es/bdnstrans/doc/swagger), [CORDIS services](https://cordis.europa.eu/about/services/en).
- **UPCT:** L1-katalog havde 3 underkataloger; Servicio de Pesca 384, Secchi 125, OISMA 213. L2-katalog havde 14 NetCDF-poster og ét underkatalog. Strømmodellens katalog havde 2.659 NetCDF-poster og fem underkataloger. Det er katalogposter, ikke målestationer, unikke filer, målinger eller direkte observationer. Ingen målefiler eller modelarrays hentet i denne runde.
- **CSIC og CORA:** DataCite verificerede CORA-datasættets DOI 10.34810/data1894 med annonceret CC0-1.0; ingen datafiler læst. DIGITAL.CSIC 10261/402365 returnerede det konkret registrerede ZIP (242.707 bytes), SHA-256 og CRC kontrolleret; to filer, heraf én XLSX; ingen regnearksdata, filniveau-licens eller udgiverchecksum valideret. FECYT's forskningskatalog beskriver marts 2021–maj 2022; perioden skal bekræftes i de faktiske data. Supplementets DOI 10.20350/digitalCSIC/17911 matchede DataCite med annonceret **CC BY-NC-ND 4.0**; ingen filindhold hentet. Særskilt rettighedsafklaring før bearbejdning og publicering; ingen af de annoncerede licenser er en bred godkendelse af tredjepartsindhold. [CSIC generelt datasæt](https://datos.gob.es/es/catalogo/ea0041268-hydrological-physicochemical-and-microbial-characterization-of-the-mar-menor-lagoon-and-its-groundwater-sources-general-dataset-dataset).
- **Øvrige:** OpenAIRE Graph v4 returnerede to bibliografiske kandidater; den gamle Search API er i udfasning ifølge [Graph-dokumentationen](https://graph.openaire.eu/docs/next/apis/search-api/). datos.gob.es API returnerede HTTP 900 i denne klient; alternativ XML-respons kunne ikke parses, ikke en dokumenteret kildedækkende driftsfejl. BELICH PDF-prefix, Asamblea, TC og WISE har uafklarede adgangs-/formatfejl. IUCN og de to CDS-tjenester kræver den relevante autorisation/produktvilkår; automatisk UMU-PDF-forespørgsel er ikke forsøgt efter tidligere Radware-udfordringer på hosten.

## Reproduktion og begrænsninger

`python -m scripts.validators.probe_remaining_sources` udfører afgrænsede kontroller; `--followup` og `--extra` udfører de dokumenterede alternative stikprøver. Discodata-hjælpesiden blev kontrolleret manuelt særskilt. Kørsel i nuværende projekt-executor, ikke i en GitHub Actions-runner. PDF-signaturer er ikke validerede faglige indhold; en HTTP-fejl, kapabilitetskontrol eller portalstatus er ikke bevis for hele kildens tilstand. Der er fortsat ingen endeligt godkendte kilder.

Se `metadata/remaining-api-test-results.json`, `metadata/phase2-blocker-review.md` samt kilderegister og companion manifests. 78 softwaretests normalt og med python -O; 106 registerposter valideret strukturelt.
