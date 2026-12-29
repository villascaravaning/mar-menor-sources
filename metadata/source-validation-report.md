# Mar Menor Surveillance – fase 2: validering før dataindsamling
Dato: 2026-12-29. Status: STOP før etablering af produktions-collectors og automatisering.
## Omfang
Rekonstrueret register med 106 registreringer: 33 konkrete datasæt, 9 samlinger, 23 tjenester, 30 dokumenter og 11 portaler. Den oprindelige liste med 106 poster er ikke fundet; vi har tilføjet 33 dokumenterede ressourcer til de 73 tidligere. Overordnede kataloger og underliggende produkter er særskilte registreringer, men må aldrig tælles som uafhængige observationer. 31 betingede, 38 afventende, 37 link-only, 0 endeligt godkendte. Se `source-diagnostics.json` for individuel status og handling per registrering.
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
