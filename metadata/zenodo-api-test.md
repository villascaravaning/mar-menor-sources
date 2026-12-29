# Zenodo REST API – læse- og forbindelsestest

Mar Menor Surveillance · fase 2 · 2026-12-29

## Formål og kilder

Dette er en manuel **testintegration** til den offentlige Zenodo-post v4, ikke en produktions-collector:
- [Zenodos officielle REST API-dokumentation](https://developers.zenodo.org/) og [dokumentationens kildekode](https://github.com/zenodo/developers.zenodo.org/tree/master).
- [Versionspost 25014052](https://zenodo.org/api/records/25014052) og [seneste version](https://zenodo.org/api/records/25014052/versions/latest).
- Koncept-DOI: 10.5281/zenodo.24086446. Versions-DOI: 10.5281/zenodo.25014052.
- Filinventar og tidligere verificerede MD5/SHA-256: `data/kilderegister.json`, kilde `historical-integrated-24086446`.

En live-forespørgsel med `Accept: application/json` returnerede HTTP 200 med det ældre Zenodo-skema (bl.a. `conceptrecid` og `files` som liste). Det oprindelige offline-JSON var derimod InvenioRDMs nyere skema. Kontrollen accepterer derfor udtrykkeligt `application/vnd.inveniordm.v1+json`; live-responsen med denne header returnerede det forventede skema med `versions.index = 4`, `files.entries` og individuelle `links.content`. Der bruges kun GET-forespørgsler til offentlige poster og ingen adgangsnøgle. Det er ikke en generel garanti for anonym adgang til alle Zenodo-ressourcer.

## Manuel kørsel fra repositoryroden

Python 3.10+; alene standardbiblioteket og eksisterende repository-validatorer.

1. Forbindelses- og versionskontrol uden hentning af filer:

   `python -m scripts.validators.probe_zenodo_api`

2. Forbindelses-, versions- og fuld integritetstest med midlertidig hentning af alle ni filer (29.308.073 bytes samlet):

   `python -m scripts.validators.probe_zenodo_api --download`

3. Samme live-metadata, genbrug allerede kontrollerede originaler, hent kun manglende/afvigende filer i midlertidigt lager. Originaler i den angivne mappe overskrives aldrig:

   `python -m scripts.validators.probe_zenodo_api --download --verify-local /sti/til/zenodo-filer`

4. Offline kontrol med den oprindelige JSON og de ni originale filer (ingen livekontrol af seneste version):

   `python -m scripts.validators.probe_zenodo_api --metadata-file /sti/til/25014052.json --verify-local /sti/til/zenodo-filer`

5. Softwaretests (transporttests med syntetiske svar, ikke miljømålinger eller bevis på netværksadgang):

   `python -m unittest discover -s tests -p test_zenodo_api_probe.py -v`

## Sikkerheds- og valideringsregler

- Metadata skal matche versions-ID, koncept-ID, DOI'er, publiceringsstatus, offentlig filadgang, licens, ni filnavne, filstørrelser, publiceret MD5 og de forventede downloadlinks; lokalt beregnet SHA-256 skal også matche den tidligere gennemgang.
- Hent kun den versionspinnede post efter en selvstændig kontrol af seneste version. Nye versioner stopper testen med `new_version_review_required`, så ingen ny fil godkendes blindt.
- Identificerende User-Agent, HTTPS, ingen tokens, ingen eksterne redirects; højst 3 forsøg ved 429 og udvalgte 5xx/netværksfejl; respekterer Retry-After (for lange ventetider afbryder testen frem for at genkalde for tidligt).
- Sekventielle downloads med tids-/størrelsesgrænser; kontrollér størrelse, MD5, SHA-256, ZIP-stisikkerhed, CRC og NetCDF-signaturer. Checksum er ikke en faglig kontrol af måleværdier. Hentede råfiler holdes i et OS-midlertidigt lager og fjernes ved normal afslutning/fejl. Hard kill kan efterlade midlertidige filer; slet i så fald zenodo-probe-mappen manuelt.
- Filfejl betyder ikke nødvendigvis kildefejl. JSON-status, fejltype, HTTP-status når kendt og faktisk verificeret oprindelse rapporteres uden serverens fulde respons eller rådata.
- Exit 0 betyder kun at den valgte integritets-/metadatatest er bestået. Exit 1 betyder blokeret test, ny version eller afvist fil. Oprindelse `existing_local_file` må ikke fortolkes som live-download.
- Ingen planlagte GitHub Actions, ingen test-trigger, ingen upload til Zenodo, ingen publicering af hjemmeside, ingen produktions-JSON, ingen automatiske rettigheds- eller kildestatusændringer. Alle kildens udestående faglige og juridiske godkendelser forbliver gældende.

Testresultater: `metadata/zenodo-api-test-results.json`.
