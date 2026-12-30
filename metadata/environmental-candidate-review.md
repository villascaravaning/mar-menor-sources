# Miljødata-kandidater – afgrænset validering 30. december 2026

**Ingen miljømålekilde er godkendt endnu.** To tidligere betingede registreringer er fagligt og teknisk revurderet; statusfordeling fortsat 3 manuelle referencegodkendelser, 31 betingede, 35 afventende, 37 link-only. Ingen produktionsjobs, webpublicering, råfiler eller måleværdier er tilføjet. Den tidligere godkendelsesrunde er historisk; denne rapport opdaterer de to kilder.

## 1. DIGITAL.CSIC, grundvands- og laguneprøver

ZIP fra DIGITAL.CSIC (handle 10261/402365) blev læst og matchede tidligere SHA-256. Den officielle Zenodo-version [17045205](https://zenodo.org/records/17045205) har den samme arbejdsbog og README. De to ZIP-medlemmers byteantal og MD5 matcher præcis udgiverens offentlige metadata; disse metadata angiver CC BY 4.0. Det verificerer byte-identitet, ikke instrumenternes kvalitet. Anvendelse kræver kreditering af udgiverens ophavspersoner, DOI, CSIC-handle, licens og konkret angivelse af ændringer/filtre; README kræver desuden citation af relevante forskningsartikler. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) skal respekteres også uden eksportfunktion.

| Kildens prøvetype (System_1) | Inden for polygon | Udenfor | Ugyldig |
|---|---:|---:|---:|
| Lagoon | 136 | 0 | 2 |
| Lagoon_shore | 15 | 3 | 0 |
| Piezometer | 34 | 36 | 0 |
| Well | 0 | 16 | 0 |
| Soil | 3 | 18 | 0 |
| Rambla | 0 | 7 | 0 |
| Sea | 0 | 2 | 0 |
| **Samlet** | **188** | **82** | **2** |

Rækker, ikke unikke målestationer. Af 188 rækker inden for polygonen er 52 ikke mærket som indre lagunevand. Et rent punkt-i-polygon-filter er derfor ikke tilstrækkeligt. 'Soil ' og 'Soil' grupperes ved trimning af kategoritekst til diagnostiske optællinger, aldrig ændring af originalen. 136 rækker opfylder alle tre eksplicitte lagunelabels (System, System_1, Porewater_type), gyldigt datoformat og polygonens indre; 112 har tillige numerisk, ikke-negativ prøvedybde. De 136 rækker dækker 20 særskilte dage, 27 unikke stationslabelværdier og 2021-03-10–2022-05-10. Der er ingen gentagne station/dato/tid/dybde-nøgler i udsnittet. De to ugyldige koordinatpar repareres ikke. Geometri er den tidligere lokalt gennemgåede MITECO 2022–27 polygon; koordinater tolkes foreløbigt som WGS84, datum er ikke dokumenteret i workbook. 27 labels er ikke bekræftede unikke stationer.

| Variabel | Kildens enhed | Numeriske celler (136) | Mangler | Numeriske i dybdeudsnit (112) |
|---|---|---:|---:|---:|
| Temperatur | ºC | 133 | 3 | 109 |
| Opløst ilt | mg/L | 54 | 82 | 30 |
| Opløst ilt | % | 52 | 84 | 30 |
| Salinitet | PSU | 133 | 3 | 109 |
| pH | pH | 55 | 81 | 31 |
| Turbiditet | NTU | 54 | 82 | 54 |
| NO3 | µM | 77 | 59 | 53 |
| NO2 | µM | 77 | 59 | 53 |
| NH4 | µM | 75 | 61 | 51 |
| PO4 | µM | 77 | 59 | 53 |

Præcise enheder og individuelle datointervaller (inkl. COND) kontrolleret mod Definitions-arket. Ilt mg/L må ikke blandes med procent; ingen omregning, udfyldning eller fjernelse af nulværdier. To numeriske nuller i NO3 skal afklares med detektionsgrænser. Forskningsartiklen [Romano-Gude m.fl., 2025](https://doi.org/10.1111/mec.70201) dokumenterer feltmåling af bl.a. temperatur, ilt, pH og salinitet med YSI Professional Plus for de pågældende kampagner, men ikke alle rækker fra hele den sammensatte arbejdsbog. [SGD-studiet](https://doi.org/10.1016/j.jhydrol.2025.133616) er en separat relevant reference. Ikke verificeret: kalibrering, datum, øvrige kampagnespecifikke metoder, QC/detektionsgrænser og dybde-/tidsmæssig repræsentativitet. Prøvedato er ikke det samme som tidspunkt for offentliggørelse eller en daglig lagunemiddelværdi.

**Kandidat til første historiske dataprodukt:** de 112 dokumenterede dybderækker, med temperatur og salinitet som de mest komplette variable, derefter ilt mg/L som selvstændigt datasæt. Vis eventuelt punktmålinger efter dato og dybde, ikke som kontinuerlig eller aktuel lagunetilstand. Før godkendelse afklares ovenstående resterende forhold og præcis visningspolitik. Ingen måleværdier er offentliggjort.

## 2. Zenodo – sediment og kulstof

[Record 23170105](https://zenodo.org/records/23170105), DOI 10.5281/zenodo.23170105: præcis offentligt deklareret CC BY 4.0, én XLSX, **63.634 bytes**, MD5 3f1b305cecf210ada2759caf8307d378. API-metadata og dokumenteret content-endpoint er verificeret. Download gav HTTP 406 for både generisk binær og XLSX-medietype. Ingen fil blev hentet; det er ikke bevis for at kilden er utilgængelig fra en almindelig browser. Ingen flere automatiske forsøg. Den oprindelige Dataset_CN_Alorda-Montiel.xlsx kan hentes manuelt fra kilden og uploades. Før brug: match byteantal og MD5, undersøg enheder, sediment vs endmember, kernepositioner, prøvedato og aldre/aldersmodel. Sedimentalder er ikke automatisk prøvedato.

## 3. Reproduktion og tests

`python -m scripts.validators.audit_environmental_candidates --csic-zip /sti/til/CSIC.zip --csic-metadata /sti/til/17045205.json --geometry /sti/til/masas-agua-supp2022-27.zip --sediment-metadata /sti/til/23170105.json`. Tilføj kun `--sediment-xlsx` hvis den originale fil er tilgængelig. API-metadata anvender InvenioRDM-medietypen. Pinned checksums, enheder, labels og geometri kontrolleres fail-closed. Den strukturelle kandidat-audit afgiver udelukkende metadata og optællinger. 90 tests bestået under system-Python, normalt og med -O; under projekt-Python 85 bestået og fem GDAL-afhængige tests sprunget over, både normalt og -O. Ingen GitHub Actions-runner testet. De 106 poster er stadig strukturelt valideret. Se `metadata/environmental-candidate-audit.json`.
