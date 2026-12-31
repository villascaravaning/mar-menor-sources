# Samlet godkendelsesgennemgang – 30. december 2026
> **Efterfølgende konkret upstream-kontrol:** Den oprindelige 63-posters SMARTLAGOON-iltningsprocentkandidat i denne historiske optælling er karantænesat; en ny separat privat 61-posters kandidat stammer direkte fra originalfilen. Se [priority-four-review.md](priority-four-review.md). De historiske antal og prioriteringen er bevaret til sporbarhed; ikke en liste over godkendte produkter.

**Konklusion:** Alle 106 registerposter er nu individuelt samlet i én prioriteret godkendelses-/afklaringskø, inklusive deres konkrete tekniske status, licensstatus, rettighedsfelter, blokeringer og næste handling. Der er fortsat ingen godkendt miljømåleserie. Denne runde sammenholder tidligere undersøgelser og efterprøver private kandidaters struktur og periodedækning; den gentager ikke alle 106 live-forespørgsler. Det er en intern release-gate, ikke myndighedsgodkendelse eller juridisk rådgivning. Den oprindelige kildeliste er ikke genfundet; 106 er antal rekonstruerede registerposter, ikke 106 forskellige uafhængige udgivere.

## Prioritering

| Kø | Antal registerposter | Handling |
|---|---:|---|
| P0, godkendt reference | 3 | Bevar præcis enkeltpost og feltliste for BOE, Crossref og DataCite. Ingen rå svar, automatisering eller udvidelse. |
| P1, kernen | 21 | Historiske kandidater, UPCT/CKAN, nyere CARM/IMIDA/BELICH, CSIC, CHS og AEMET. Indhent de manglende oplysninger først. |
| P2, udvidelse | 52 | Kildespecifik adgang, faglig kontrol, rettigheder og lokal afgrænsning for de øvrige betingede/afventende produkter. |
| P3, link-only | 30 | Kildehenvisninger, ingen indsamling. Syv andre link-only poster er i P1, fordi de er centrale indgange til nyere data. |

Køen er en projektprioritering, ikke en ny status. Samlet status uændret: 3 godkendte manuelle referenceudsnit, 31 betingede, 35 afventende, 37 link-only.

## Tværgående resterende stopkriterier

Antallene overlapper; en post kan have flere problemer. Beregnet direkte fra de seneste diagnostikregistre, ikke fra ældre tabeller.

| Stopkriterium | Poster |
|---|---:|
| Automatisk adgang ikke afklaret | 56 |
| Geografisk scope ikke fuldt valideret | 56 |
| Indholdspayload ikke godkendt/valideret | 54 |
| Genbrugsscope uafklaret | 46 |
| Præcist maskinendpoint ukendt | 42 |
| Kun link, ingen ingestion | 37 |
| Måleenheder uverificerede | 26 |
| Tidsdækning ukendt | 20 |
| Begrænset live-prøve blokeret i tidligere runde | 9 |
| For gamle til aktuel visning | 8 |
| L4-aggregation uafklaret | 8 |
| Nyere struktureret serie ikke verificeret | 8 |
| L2-tid ikke monoton | 8 |

## 13 konkrete private kandidater

Der er ikke nye målinger. De tidligere genererede lokale produkter kontrolleres mod deres medlem-SHA i det oprindelige 154-filindeks og de respektive audittotaler. Alle 2.022 outputposter har gyldige månedslabels, entydig produktintern serienøgle/måned, positivt heltal for antal input og endelig numerisk værdi. Månedlige nedbørsposter indeholder hele nominelle kildekodede timer (kalenderdage × 24); tidszone/DST stadig uafklaret. 388.200 inputceller inkluderer overlappende og afledte observationer, ikke uafhængige prøver. Ingen private filer er committed.

| Produkt | Første/sidste måned med kandidatpost | Poster | Fraværende månedslabels inden for serier |
|---|---|---:|---:|
| BELICH vandtemperatur | 2022-10 – 2025-02 | 99 | 2 |
| SMARTLAGOON ilt mg/l | 2022-10 – 2024-06 | 61 | 2 |
| SMARTLAGOON iltmætning % | 2022-10 – 2024-06 | 63 | 0 |
| BELICH laboratorieklorofyl | 2022-10 – 2025-02 | 106 | 4 |
| Nitrat NO3 | 2016-06 – 2023-10 | 232 | 42 |
| Nitrit NO2 | 2016-06 – 2023-10 | 232 | 42 |
| Ammonium NH4 | 2016-06 – 2023-10 | 223 | 51 |
| Fosfat PO4 | 2016-06 – 2023-10 | 232 | 42 |
| Silikat SiO4 | 2016-06 – 2023-10 | 232 | 42 |
| pH, kildens total-skala-label | 2022-10 – 2024-11 | 98 | 0 |
| Ledningsevne, rå | 2022-10 – 2024-06 | 63 | 0 |
| Ledningsevne, 25°C normaliseret | 2022-10 – 2024-06 | 63 | 0 |
| SIAM stationsnedbør | 1996-07 – 2025-11 | 318 | 2.608 |
| **Samlet** | | **2.022** | **2.835** |

Fraværende månedslabels betyder kun, at en produktintern serie ikke har en kandidatpost mellem første og sidste post. Ikke enhver måned er nødvendigvis en forventet målemåned; tællingen er ikke konstaterede tabte observationer, og hele arkivets dækning er større end disse afgrænsede kandidater. Ingen gæt, ingen udfyldning, ingen lagunemiddel eller tværfil-stationsmapping. Månedens tal er en deskriptiv sample-statistik og ikke automatisk et tidsvægtet gennemsnit. Tidsfiltrering verificeret på alle 13 produkter (hele intervallet, 2023-interval, interval udenfor scope). 
Prioriter først temperatur, ilt, iltmætning og klorofyl efter præcise stations-/metode- og rettighedsafklaringer. Transparens/Secchi og salinitet er vigtige, men har ingen af de 13 private produkter i denne runde; ingen substitution med PAR, turbiditet eller ledningsevne. Nedbør er et oplandsprodukt, ikke lagunens vandmåling.

## Juridisk kontrol og visningspolitik

- [CC BY 4.0, licenstekst](https://creativecommons.org/licenses/by/4.0/legalcode.en), § 2–3: tilladelserne omfatter licenseret materiale under betingelserne, herunder kreditering og ændringsangivelse; kontrollér om tredjepartsindhold ligger udenfor licensen. Ingen yderligere begrænsning af de rettigheder som licensen giver. [Zenodo-version 25014052](https://zenodo.org/records/25014052) er tidligere verificeret CC BY, men præcise upstream-krediteringer og scope skal håndteres. [Forskningsartiklen](https://www.nature.com/articles/s41597-026-09151-6) og dens egen licens er særskilt fra dataarkivet; producenternes egne QC-procedurer er ikke en fælles efterfølgende QC-godkendelse.
- [CARM Datos Abiertos, aviso legal](https://datosabiertos.regiondemurcia.es/avisolegal): generelle genbrugsvilkår med mulige produktspecifikke betingelser. Seks CKAN-udtræk matcher de tidligere tilsvarende L4 CSV'er; dette er ikke bekræftelse af målemetode, nye værdier eller automatisk produktionsadgang.
- Hjemmesiden skal ikke have download/eksportfunktion. Forbud mod videreanvendelse vedrører kun projektets egne beskyttede materialer, ikke tredjepartslicenser eller lovbestemte undtagelser. En offentlig GitHub-fil er teknisk tilgængelig; der er ikke en garanti mod kopiering af data leveret til browseren. Se eksisterende DATA_LICENSES.md. 
- Ingen brugervilkår eller hjemmesiden er ændret i denne runde; ved integration skal vilkårene bevare denne afgrænsning.

## Konkrete næste handlinger (prioriteret)

1. CARM/UPCT: få officielle L4-definitioner, enheder, antal observationer bag aggregation, station/dybde, dublet-/konfliktpolitik, fortegn og nyere data. Ingen nuværende dashboardværdier fra den historiske 2024-snapshot.
2. Zenodo/BELICH/SMARTLAGOON: bekræft specifikke metodiske og geografiske scopes, upstream-attribution, anvendt QC og repræsentativitet; start med fire nævnte produkter, som separate produkter.
3. CSIC: afklar 136 strikt afgrænsede lagunerækker, matrix/depth/datum, analyseenheder og rettigheder. Ingen sammenblanding med grundvand.
4. CHS/IMIDA/AEMET: præcis oplandsdefinition, stationsudvalg, tidszone, interval- og enhedsdefinition, autoriseret adgang. Ingen følsomme eller personlige oplysninger. AEMET-nøgle kun via ejerens sikrede miljø; ingen credentials her.
5. Udvidelse: præcis afgrænset dokumentation på de øvrige 52 prioriterede poster og link-only som indgange. Ingen forcering af API adgang. 
6. Før faktisk produktgodkendelse: særskilt evidens pr. produkt for dataoprindelse, lovligt genbrug, enheder, scope, datoer, QC, privacy, transformation og præcis feltliste; godkendelse af en variabel er ikke godkendelse af hele kildearkivet. Produktion og automatiseringsruntime kontrolleres derefter særskilt.

## Integration, ikke release

Den genererede JSON indeholder et fail-closed planlagt display-policy: tre manuelle reference-scopes (kun metadata/feltliste, ingen nye payloads), tom liste over godkendte miljøprodukter og historiske grafer, temperatur/ilt/gennemsigtighed/nedbør som ikke verificeret på dashboard, ingen godkendte kortlag. Brugerens periodevalg må udelukkende filtrere eksisterende godkendte labels, bevare huller og ikke estimere. Model, observation og reanalyse adskilles. Link-only er ikke en godkendelse til at gengive dataværdier. Ingen eksportfunktion, ingen automation, ingen hjemmesideudgivelse. Ingen faktisk frontend-kode oprettet i denne runde.

Reproduktion (privat materiale forbliver udenfor repo): `python -m scripts.validators.audit_final_readiness --private-dir /privat/sti --output metadata/final-readiness-audit.json`. Koden gør ingen netværkskald. Offentlig audit har kun scope, diagnosticering, antal, checksums, enhedslabels og afgrænsning – ikke måleværdier, stations-ID'er eller koordinater. 13 nye tests (syntetiske gate-tests og registerkonsistens), samlet 150 lokale tests normalt og med -O.


## SMARTLAGOON original-source follow-up — 2026-12-31
SMARTLAGOON all-member crosscheck 2026-12-31: 18 pinned files compared against original QC workbook (DOI 10.5281/zenodo.14959846); 12 exact-key/mask tolerance passes, three quarantined (oxygen saturation and both conductivity variants), three V2 distinct timebases unresolved. Conductivity raw and 25C only 3/32317 and 5/32317 common numeric keys match; sorted numeric multisets match 36816 and 36815, but tested flatten/reshape permutations do not explain conductivity. Earlier 126 private conductivity summaries quarantined; original-source 56+56 new local month/depth records, not approved. No time shifting, repair or public measurements. See metadata/smlg-upstream-audit.json.


## SMARTLAGOON V2 lineage follow-up — 2026-12-31
SMARTLAGOON V2 follow-up 2026-12-31: nine additional original v1.0.1 files (55,949,905 bytes) hash verified, seven data exports/two dictionaries. Three V2 files contain 126,298 numeric cells. No hourly label overlap; limited five-minute label overlap is not interval equivalence, zero strict thermistor matches among 56,945 common cells, not proof of errors. 6,542 temperature cells dated after article's 2024-06-15 end; BELICH confirms buoy removed November 2024, so not inherently invalid. SeaBird salinity original column absent; 6m/3m header and 6m/6.5m depth documentation conflicts. Exact V2 export, timestamp/aggregation/QC and deployment depth remain unresolved; hold out of all display, no repair, no additional approvals. See metadata/smlg-v2-review.md and metadata/smlg-v2-audit.json.
