# Afgrænset godkendelsesrunde – 30. december 2026

**34 tidligere betingede registerposter er revurderet. Tre er nu internt godkendt til en meget snæver, manuelt kontrolleret referencefunktion. Ingen miljømålinger eller automatisk produktionsindsamling er godkendt.** De resterende 31 har specifikke stopkriterier. Samlet register: 3 godkendte referenceposter, 31 betingede, 35 afventende, 37 link-only.

## 1. Godkendte referenceudsnit

| Registerpost | Præcist godkendt objekt | Tilladte felter |
|---|---|---|
| Crossref | DOI 10.1016/j.marpolbul.2025.118347, én verificeret artikelreference | DOI, trykt publikationsmåned 2025-11, dokumenttype, DOI-link |
| DataCite | DOI 10.5281/zenodo.25014052, publiceret versionsreference | DOI, Issued 2026-12-09, datasættype, DOI-link |
| BOE API | BOE-A-2022-16019/metadatos, Ley 19/2022 | ID, lovnummer, publiceringsdato 2022-10-03, udgiverens metadata-opdatering, officielt BOE-link |

Godkendelsen vedrører **kun de præcise endpoints, en enkelt registrering pr. endpoint og de angivne felter**. Den gælder ikke hele Crossref, DataCite, BOE, andre versionsnumre, artikler, abstracts, forfatternavne, hele lovtekster, juridiske konklusioner, rå svar eller forskningsfiler. Der er ikke publiceret et nyt datasæt i repo. Ændret svar eller større scope kræver ny kontrol. Ingen aktivering af hjemmeside eller planlagte jobs.

- Crossref: [Metadata Retrieval](https://www.crossref.org/documentation/retrieve-metadata/rest-api/rest-api-metadata-license-information) og [API-adgang](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication). Bibliografiske faktuelle oplysninger kan genbruges; abstracts og øvrigt beskyttet indhold er udelukket. Den første test krævede fejlagtigt online-publikationsdag; kilden har kun trykt publikationsmåned for denne DOI. Kalenderintervallet 1.–30. november er en månedsafgrænsning, ikke angivelse af en bestemt publikationsdag.
- DataCite: [Data File Use Policy](https://support.datacite.org/docs/datacite-data-file-use-policy), [Public API](https://support.datacite.org/docs/rest-api) og [Rate Limits](https://support.datacite.org/docs/rate-limit). CC0 gælder offentlig metadata; ingen rettighed til linked files udledes deraf. Præcis versionsidentitet verificeret.
- AEBOE: [Adgang til åbne data](https://www.boe.es/datosabiertos/api/api.php?lang=es) og [genbrugsvilkår](https://www.boe.es/informacion/aviso_legal/index.php) (standardvilkår af 27. juni 2024). Bevar betydning, kildelink, dato for udgiveropdatering og angiv udtræk/ændringer; ingen logo/endorsement. Godkendelsen er ikke en konklusion om lovens aktuelle materielle gyldighed. Konsolidering er informativ, officiel originaltekst åbnes hos BOE. 

De tre godkendelser bruger det allerede eksisterende fail-closed evidence-schema. `validation_evidence.approval_scope_type=manual_reference_snapshot` kræver `reference_only`, eksplicit feltliste, ingen planlægning og ingen produktions-runtime. Ny separat guard kræver en eksplicit produktionskildeliste, godkendt scope, `scheduled_collection_allowed=true` og `production_runtime_verified=true` for hver planlagt kilde. En manuel reference kan ikke aktivere automation.

## 2. CSIC: konkret indholds- og geografikontrol

Det tidligere identificerede arkiv DIGITAL.CSIC 10261/402365 matchede tidligere SHA-256 og ZIP CRC. Regnearket er åbnet read-only. Data-arket har **272 ikke-tomme datarækker og 57 kolonner**, Day-datoer 2021-03-09–2022-05-10, ingen gentagne Sample_ID blandt de 272 rækker. 270 numerisk gyldige koordinatpar, 2 ugyldige. Foreløbig WGS84-tolkning mod tidligere lokalt gennemgåede MITECO ES070MSPF010300050 (2022–27): 188 rækker indenfor, 82 udenfor. Dette er rækker, ikke unikke målestationer; datum, historisk kystlinje, type og kvalitet er ikke uafhængigt verificeret. Udenfor kan være relevante grundvands- eller tilløbsmålinger. Ingen rå målinger, sample-ID'er eller arts-/stedkoordinater er committed. Ingen punkter slettet eller omklassificeret som en anden vandtype.

| Variabelkolonne (kildens navn) | Numeriske celler | Tomme celler |
|---|---:|---:|
| TEMP | 248 | 24 |
| DO | 166 | 106 |
| DO_mgL | 164 | 108 |
| SAL | 248 | 24 |
| pH | 169 | 103 |
| Turbidity | 54 | 218 |
| NO3 | 190 | 82 |
| NO2 | 190 | 82 |
| NH4 | 188 | 84 |
| PO4 | 190 | 82 |

Der er definition-labelmatch for de 11 screenede variabler, men enheder, matrix, QC, målemetode, sentinelværdier, tidsperioder pr. målevariabel og licensscope skal stadig godkendes. DO og DO_mgL må ikke blandes. Ingen tal for faktiske målte koncentrationer eller temperaturer er gemt. Se `metadata/csic-sgd-workbook-audit.json`.

## 3. De øvrige kilder

Alle 34 har individuel revurdering, rettighedsreferencer, stopkriterier og næste handling i `metadata/conditional-approval-review.json`. Live-audit med ni registreringer: tre referencekontroller, CSIC regnearksstruktur, fem Zenodo-filinventarer. Otte bestod afgrænset (inklusive Crossref-retry), Nautilus gav timeout denne gang. Tidligere fungerende metadata er ikke bevis på en driftsfejl. Modelarkiver (260 MB SWAT+, Sentinel-chlorophyll samlet ca. 820 MB) er ikke hentet. Sediment-carbon annoncerer ét lille XLSX på 63.634 bytes; særskilt indholdstest afventer. Ingen GPS-spor, pakker med software eller billeder hentet til projektet.

Første miljødata-kandidater: (1) CSIC's klart afgrænsede sample-typer efter enheds- og metodekontrol, (2) den historiske Zenodo-pakke efter produktvis QC og upstream-rettigheder, (3) UPCT L4 efter udgiverafklaring om enheder, aggregation, fortegn og aktualitet. De bør ikke godkendes samlet alene pga. en fungerende API.

## 4. Reproduktion

Fra repo-roden: `python -m scripts.validators.audit_conditional_sources` (afgrænset live audit; `--crossref-only` rettet postkontrol). `python -m scripts.validators.audit_csic_workbook --geometry /sti/til/masas-agua-supp2022-27.zip` med openpyxl og systemets GDAL Python. Kun samme pinned CSIC ZIP accepteres; ingen raw data-output. Officiel MITECO-geometri er den brugerleverede checksum-kontrollerede fil, ikke uafhængigt udgiversigneret.

Ingen GitHub Actions-runner testet. Interne godkendelser er ikke en ekstern juridisk godkendelse, ingen ny kilde er godkendt til automatisk måleindsamling. Tidligere fase-2-rapport er historisk status; denne revurdering er den nye præcise scope-status.

84 lokale softwaretests bestået både normalt og med python -O; alle 106 registerposter strukturelt valideret.
