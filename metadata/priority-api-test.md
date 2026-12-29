# Prioriterede API- og THREDDS-forbindelser – fase 2

Dato: 2026-12-29. Manuel, read-only test i projektets nuværende execution environment efter Zenodo-testen. Ingen produktionsindsamling, ingen Actions, ingen hjemmesideudgivelse. Formålet er at fastslå faktisk adgang og datatyper, ikke at godkende alle 106 registreringer.

## Reproduktion

Fra repositoryroden, Python 3.10+ (standardbibliotek):

`python -m scripts.validators.probe_priority_sources`

Maskinlæsbar rapport sendes til stdout; pr-kilde status til stderr. Exit 1 betyder mindst én primær test blokeret; en bestået forbindelse er ikke en kilde- eller målegodkendelse. Adskilte HTTP-, schema- og datakvalitetsresultater. Ingen måleværdier, rå GBIF-poster, personoplysninger eller råfiler skrevet i repo. Kun afgrænsede GET-forespørgsler til kendte HTTPS-værter, 2 MiB pr. svar, timeout og begrænset retry ved 429/5xx. To sekventielle UPCT-arbejdere, ingen store NetCDF-downloads. Ingen adgangsnøgler.

## Første bølge – 23 registreringer

| Område | Test | Begrænsning |
|---|---|---|
| UPCT L4 (8) | Fuld lille CSV, SHA-256 mod tidligere browserdownload, daterækker og fejldiagnose | Afledte L4-data; ingen enhed i CSV, ingen automatisk korrektion |
| UPCT L2 (8) | OPeNDAP DDS, DAS, tids- og geografiske akser | Interpolerede griddede data; ingen måle-array eller vandmaske, ikke direkte observationer |
| Open-Meteo (1) | 3 dage, 16.–18.07.2024, ved dokumenteret SIAM-stationsposition TP22, ERA5-Land og ERA5 separat | Reanalyse og returneret grid, ikke måling ved SIAM eller lagunens vand. Missing beholdes; modeller blandes ikke |
| GBIF (2) | Metadata for eksakt søhestedatasæt og én forekomst fra samme dataset-ID | Resultattotal er forekomstregistreringer, ikke dyr; NC-licens og følsomme koordinater skal respekteres |
| Crossref (1) | 3 bibliografiske kandidater med DOI/titel | Ikke komplet forskningsoverblik; relevans og licens per felt kræver kontrol |
| DataCite (1) | Eksakt DOI for Zenodo v4 | Kun bibliografisk metadata |
| BOE (2) | Afgrænsede XML-metadata for Ley 3/2020 og Ley 19/2022, identitetskontrol | Ikke juridisk vurdering af gældende fuld lovtekst; ingen automatisk lovanalyse |

BOE's dokumenterede `/legislacion-consolidada/id/{id}/metadatos` gav i første test HTTP 400 med generisk Accept; eksplicit `application/xml` gav gyldigt svar. UPCT's Transparency L2 er et særskilt 3D-spatiotemporalt grid (tid, lat, lon, uden dybdeakse); variabel `temp` er ifølge DAS **Secchi-dybde**, m, ikke temperatur. Tid i dage siden 0001-1-2, gregorian, kræver kalenderkorrekt dekodning, ikke naiv proleptisk Python-dato. Ingen dato fra denne akse omdannet i testen. Øvrige L2-aksers nulværdi svarer matematisk til 01.01.1970; afklar om det er manglende data, dummy-indeks eller faktisk oprindelse, og kontrollér målearrayets tidsmæssige dækning.

## Dokumentation

- [UPCT metodebeskrivelse](https://marmenor.upct.es/docs/), [L4-katalog](https://marmenor.upct.es/thredds/catalog/L4/catalog.html), [L2-katalog](https://marmenor.upct.es/thredds/catalog/L2/catalog.html).
- [Open-Meteo historisk API](https://open-meteo.com/en/docs/historical-weather-api), [vilkår](https://open-meteo.com/en/terms).
- [GBIF teknisk API](https://techdocs.gbif.org/en/openapi/), [Crossref REST](https://www.crossref.org/documentation/retrieve-metadata/rest-api/), [DataCite REST](https://support.datacite.org/docs/api).
- [BOE API](https://www.boe.es/datosabiertos/api/api.php?lang=es), [Ley 3/2020](https://www.boe.es/eli/es-mc/l/2020/07/27/3/con), [Ley 19/2022](https://boe.es/buscar/act.php?id=BOE-A-2022-16019).

AEMET ikke aktivt testet: kræver autorisation/valg af stationer. Andre kilder fortsætter i separate bølger; 23 kontroller er ikke alle 106. Ingen rettigheds- eller faglig godkendelse afledt af netværksadgangen; fremtidig GitHub-runner forbliver utestet.

Resultater: `metadata/priority-api-test-results.json`.
