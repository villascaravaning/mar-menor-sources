# Ilt, klorofyl og optiske indikatorer – 30. december 2026
> **Senere upstream-kontrol (30. december 2026):** SMARTLAGOON-iltningsprocentens harmoniserede NetCDF-medlem og de 63 private måneds-/dybdeposter er i karantæne pga. dokumenteret tids-/dybdeordensafvigelse fra originalen. Tidligere nøgletællinger er alene formelle array-labels. Se [priority-four-review.md](priority-four-review.md).

**39 pinned NetCDF-filer, 42 målearrays og 2.012.894 numeriske celler gennemgået.** Optællinger er kildeceller, inklusive satellitgridceller, ikke uafhængige prøver. Begge originale ZIP-filer og alle relevante medlemmers checksums matcher verificeret version 25014052. WGS84-tolkning foreløbig, når datum ikke er eksplicit; polygon ES070MSPF010300050. Ingen ny videnskabelig QC eller formel CF-test. Ingen rådata eller beregnede måleværdier committed.

| Variabel | Filer | Arrays | Numeriske celler | Flag 1 indenfor | Udenfor | Ukendt geografi |
|---|---:|---:|---:|---:|---:|---:|
| Ilt | 11 | 12 | 60.871 | 60.361 | 510 | 0 |
| Iltmætning | 3 | 4 | 46.655 | 46.480 | 175 | 0 |
| Klorofyl | 14 | 14 | 450.472 | 449.926 | 297 | 249 |
| Turbiditet | 8 | 9 | 1.454.002 | 1.453.474 | 528 | 0 |
| Kd | 2 | 2 | 536 | 536 | 0 | 0 |
| Lys ved bund | 1 | 1 | 358 | 358 | 0 | 0 |

Ingen numerisk/flag-inkonsistens i disse 42 arrays; det udelukker ikke videnskabelige anomalier. 5 negative klorofylceller, 4 negative turbiditetsceller og 1 negativ Kd-celle indenfor lagunen med flag 1; én lysprocent over 100. Værdierne er ikke ændret, afrundet eller slettet fra kilden. 21.758 iltmætningsceller over 100 % er ikke pr. definition fejl (overmætning kan forekomme). Ingen automatisk klassificering af miljøtilstand.

## Særskilte private kandidatprodukter

- DMMEM/BELICH iltfilen har niveauerne 0, 2,75 og 5,5 m, hvor de to dybere niveauer er repræsentative. **Ingen 4 m-celler**; ikke sammenkoblet med temperaturens 4 m-produkt. 1.062 kildeflag-1-celler indenfor lagunen, 2016-06-15 til 2024-11-19.
- SMARTLAGOON ilt og iltmætning har en enkelt, dokumenteret fast bøje med en singleton-stationkoordinat, hvor målearrays mangler samme stationsdimension. Kun denne eksplicit dokumenterede struktur accepteres til broadcast; ikke en generel antagelse om manglende koordinater. Kildedybder 1, 3, 6,5 m, 2022-10-14 til 2024-06-15. Hver fil har 39.712 flag-1-celler indenfor, ingen negative eller dublerede fulde nøgler. 37.605 nøgler matcher eksakt mellem serierne, 2.107 kun i hver serie. Ingen imputering eller afledning af procent fra mg/L.
- SMARTLAGOON-prototyper: 61 og 63 måneds-/dybdeposter for henholdsvis iltkoncentration og iltmætning, baseret på de faktiske 39.712 celler i hver fil. Det er aritmetiske prøve-gennemsnit, ikke tidsvægtede middelværdier. Huller, skiftende observationstæthed og manglende dækning skal fremgå af en privat visualisering; ingen lagunegennemsnit.
- DMMEM/BELICH klorofyl: 419 flag-1-celler i den samlede laboratoriebaserede fil (spektrofotometri); filens scalar-dybde er 4 m, ikke uafhængigt verificeret kastdybde. Efter afgrænsning til datoer fra 2022-10-26 og kilde-dybdelabel 4 m: 198 ikke-negative unikke måleceller, 106 månedlige stations-slotposter, gennem 2025-02-04. Datoafgrænsningen er for sammenlignelig tidsramme, ikke påstand om at klorofylmålemetoden skiftede denne dato. Hold adskilt fra fluorescens og satellitprodukter. Ingen påstand om stationsidentitet på tværs af filer.
- Turbiditet: NetCDF unit '1'; SMARTLAGOON-feltets kommentar angiver NTU og BELICH-instrumentmetoder angiver FTU. Andre datakilder og satellitter kræver konkret metodetjek; ingen fælles NTU/FTU-graf. Kd (m⁻¹) og procent lys ved bunden er særskilte optiske mål, ikke Secchi-dybde. Ingen Secchi-fil i de to gennemgåede arkivgrupper eller variabelkataloget. Ingen omregning til Secchi.

Metodekilde: [Zenodo-version 25014052](https://doi.org/10.5281/zenodo.25014052), medfølgende methods-workbook og [Scientific Data-artiklen](https://doi.org/10.1038/s41597-026-09151-6). Datasættets CC BY 4.0 kræver korrekt attribution og dokumentation af modifikationer; artiklen er ikke en generel genbrugslicens. Videnskabelig vurdering, repræsentativitet, stationer, datum, UTC/tidsgrænser, kalibrering og upstream produktrettigheder fortsat afventende.

## UPCT og nyere BELICH

[UPCT L4-katalog](https://marmenor.upct.es/thredds/catalog/L4/catalog.html) genkontrolleret som offentlig dokumentation. Fire tidligere hentede og checksum-matchende CSV-svar sammenholdt med [metodedokumentationen](https://marmenor.upct.es/docs/). Ingen ny CSV-hentning i denne runde. 380 forskellige datoer for både ilt og turbiditet, 374 for klorofyl, 352 for gennemsigtighed; sidste dato 2024-07-18. L4 afledt af interpolerede L2-produkter, ikke direkte prøver. Ingen enheder deklareret i CSV, vægtning og automatiseringsvilkår ikke afklaret. Transparency er dokumenteret som Secchi, men 361 negative middelværdier, tre datokonflikter, fortegn og konfliktregel er uafklarede. Ingen fortegnsændring eller sammenkobling med optiske produkter.

[BELICHs rapport 18.–25. juli 2025](https://belich.ieo.csic.es/wp-content/uploads/2025/08/Informe-semanal-del-sistema-de-monitorizacion-oceanografica-del-Mar-Menor-18-25-JULIO-2025.pdf) beskriver højfrekvent monitorering og laboratoriekalibrering, men har en udtrykkelig begrænsning på anvendelse og spredning af rapportdata uden tilladelse. Rapporten er kun link-reference, ikke det seneste verificerede produkt, og der er ikke bekræftet nyere struktureret, genbrugstilladt API til dashboardet. Rapportdata er ikke hentet som måleserie. Der er ikke verificeret aktuelle måleværdier.

## Reproduktion og status

System-Python med GDAL/NumPy/libnetcdf: `/usr/bin/python3 -m scripts.validators.audit_water_quality /sti/archivedir /sti/masas-agua-supp2022-27.zip`. Kun hvis der ønskes privat lokal prototype: `--private-preview /sti/candidate_private/water-quality.json`. Scriptet afviser output i repo-træet og overskrivning. Manifestets supplerende UPCT/BELICH-webkontrol er en dokumentationsgennemgang uden for det lokale audit-script. Tre lokale kandidatprodukter, i alt 230 måneds-/stations-/dybdeposter, ikke godkendt til produktion. Ingen website-publicering, Actions-ændring eller ny formel kildegodkendelse.
