# Supplerende afgrænsede API-tests — 29. december 2026

**Formål:** diagnostik før produktionsindsamling, ikke godkendelse af kilder, publicering af data eller juridisk tilladelse. 25 registerposter behandlet, heraf 22 forsøgt live og tre dokumenterede adgangsafklaringer. 13 afgrænsede API-kontroller bestod; fire relaterede CHS-lag bestod uden at verificere den registrerede tidsserie/rapport; tre HTML-portaler kunne læses; to automatiserede portalbesøg blev mødt af en adgangskontrol; tre adgangsafklaringer blev ikke afprøvet. Der er fortsat nul endeligt godkendte kilder.

## Grundvand, hydrologi og regional overvågning

- CHS MapServer er offentligt tilgængelig fra den aktuelle executor. Lag 1 Piezometría gav 36 poster ved eksakt vandforekomstkode 070.052 (Campo de Cartagena); lag 3 Calidad subterranea gav 66 ved samme kode. Antallet er kortlagsposter, ikke tidsserier eller verificeret antal særskilte stationer. Den officielle [piezometriformular](https://www.chsegura.es/es/cuenca/redes-de-control/piezometria/series-piezometria/) tilbyder parameter, punkt og periode, men ikke en verificeret maskinlæsbar tidsserie-API. Lag 3 er et relateret lag, ikke den registrerede kystgrundvandsviewers tidsserie.
- Lag 10 Caudal de cauces y canales gav seks navn-matchende Albujón-kandidater; ikke nødvendigvis seks særskilte målepunkter, ikke vandføringsværdier. Lag 319 om nitrat efter RD 47/2022 (© MITECO) gav nul for en navnebaseret Cartagena-søgning; ikke bevis på fravær af nitratforurening. Dette er ikke 2021-rapporten. Særskilte datarettigheder, enheder, stationer, periode og geografi skal afklares.
- Canal Mar Menor: hovedside og IMIDA-rapportindeks returnerede Radware-adgangskontrol til den automatiserede klient; ingen omgåelse. CTD-siden var læsbar men ingen direkte CSV/XLSX-links fundet ved den afgrænsede HTML-kontrol. Ingen nyere observationer eller måleserier valideret. Brug officielle rapportlinks som reference.
- MITECO MAPMM: projektsiden og fremskridtssiden var læsbare. Projektsiden havde ni unikke links til projektdetaljer under den pågældende sti. Det er ikke bevis på fuldstændighed, afsluttede projekter eller afholdte udgifter.

## Forskningsarkiver og bibliografi

- De syv yderligere Zenodo-ID'er returnerede matchende record-ID, DOI, offentlig record/filadgang og CC BY 4.0 som metadata-rettighedsidentifikator. To indledende timeouts (14929893 og 7142764) blev afklaret ved én manuel ny metadataforespørgsel hver; begge lykkedes. Ingen yderligere filer downloadet. Licensmetadata er ikke godkendelse af samtlige underliggende filer, tredjepartsrettigheder, persondata eller faglig kvalitet. De etablerede blokeringer fastholdes. Især nitrate 14865102 kræver geografisk afklaring pga. omtale af Ebro; modelprodukt og satellitbaseret chlorophyll må ikke præsenteres som direkte observationer.
- OpenAlex: tre bibliografiske kandidater, alle tre med Mar Menor i titlen. PubMed ESearch: 133 søgeresultater for præcis frase i titel/resumé; tre ID'er i stikprøven. Ikke en fuldstændigheds- eller relevansvurdering. Ingen abstracts eller artikler kopieret.

## Biodiversitet og marine observationer

- OBIS: 3.710 registerposter returneret som total for afgrænsende rektangel, ikke hele/kun lagunen. En forekomst havde koordinater inden for det brugerleverede MITECO-vandpolygon (kontrolleret lokalt, jf. geografimanifestet; ikke uafhængig udgiver-checksum). Kun klassifikationen gemmes, ingen rå artskoordinater. Antal er ikke bestandsstørrelse; præcis laguneafgrænsning, datasetlicens, usikkerhed, dubletter og sensitive artsdata kræver separat kontrol.
- WoRMS: præcist taksonomisk match og accepteret AphiaID for Hippocampus guttulatus; ikke dokumentation for lokal forekomst.
- EMODnet: WMS 1.3.0 GetCapabilities, 16 navngivne lag og et mean-lag annonceret; ingen dybdemålinger, opløsning eller lagunedækning valideret.
- Copernicus Data Space: én Sentinel-2-katalogpost i afgrænset periode 16.–18. juli 2024, der skærer et valgt lagunepunkt. Ingen billedpixels, skyfiltrering eller heldækkende lagunegeometri verificeret.

## Afventende adgang

- [AEMET OpenData](https://opendata.aemet.es/centrodedescargas/info) og [SOCIB](https://api.socib.es/home/) kræver API-nøgler til dokumenteret automationsadgang; ingen nøgler registreret/testet. Copernicus Marine-produktadgang er ikke testet. Vælg konkrete relevante datasæt før kontooprettelse/autorisation. Adgangsnøgler må kun opbevares sikkert og aldrig i repo.
- Kilderegistreringerne er en rekonstrueret liste på 106; den oprindelige nævnte liste er ikke genfundet. Ingen ændring af approval-status, runtime eller website.

## Reproduktion

Fra repo-roden: `python -m scripts.validators.probe_secondary_sources` (metadata og afgrænsede svar). Tilføj `--geometry /sti/til/masas-agua-supp2022-27.zip` med brugerens tidligere checksum-kontrollerede fil og GDAL/NumPy for den ene OBIS-stikprøve. Resultater kan variere med tid og adgang, og to Zenodo-timeouts blev manuelt genprøvet separat. Ingen output indeholder rå måleværdier, artskoordinater, artikler, adgangsnøgler eller downloadede datafiler.

`metadata/secondary-api-test-results.json` registrerer observationer, afgrænsning, offentlige URL'er, svarmetadata og blokeringer. 64 softwaretests bestået med GDAL tilgængelig, normalt og under python -O; 106 registerposter strukturelt valideret separat. Den fremtidige GitHub Actions-runner er ikke testet eller aktiveret.
