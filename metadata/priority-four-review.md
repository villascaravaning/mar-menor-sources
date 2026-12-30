# Fire prioriterede historiske produkter – 30. december 2026

**Væsentligt fund: Zenodo 25014052's SMARTLAGOON-iltningsprocent har en dokumenteret tids-/dybdeordensafvigelse fra den originale kvalitetskontrollerede timefil. Den harmoniserede iltmætningsfil og alle hidtidige afledninger fra denne specifikke fil er i karantæne.** Dette ændrer konklusionen for den private prototype fra den tidligere vandkvalitetsrunde. Ingen rå værdier er committed, ingen publicering eller automation.

## 1. Kildesporbarhed

Kildeartiklen [Scientific Data 10.1038/s41597-026-09151-6](https://www.nature.com/articles/s41597-026-09151-6) henviser til [SMARTLAGOON/SMARTLAGOONBuoyData v1.0.1, DOI 10.5281/zenodo.14959846](https://doi.org/10.5281/zenodo.14959846), verificeret i Crossref-reference 9151_CR43; Crossref HTTP 200. DataCite HTTP 200 bekræfter version og CC BY 4.0, oprindeligt GitHub-link samt resourceType Software. Det er en kildehenvisning til upstream, ikke en ny selvstændigt godkendt registerpost. Zenodo-record-API returnerede HTTP 403, ingen download ad den vej. Den officielle DataCite-linkede GitHub-repo er omdøbt; 301 omdirigering til [SMARTLAGOON/SMLG_Buoy_Data](https://github.com/SMARTLAGOON/SMLG_Buoy_Data/tree/v1.0.1), direkte offentlig katalogrespons HTTP 200. [README](https://github.com/SMARTLAGOON/SMLG_Buoy_Data/blob/v1.0.1/README.md) angiver, at QC-time-/dagsfiler er anbefalede efter manuel screening, og udtrykkeligt CC BY 4.0 for data. Krediter WilliamColom, José M. Cecilia, Josegin, projektet under EU Horizon 2020 GA 101017861 og de angivne samarbejdspartnere, samt version, fil, bearbejdning og licens. Ingen artikeltekst kopieres.

Den [originale QC-timefil](https://github.com/SMARTLAGOON/SMLG_Buoy_Data/blob/v1.0.1/FinalBuoyData/MarMenor_60min_QC.xlsx) er hentet med HTTP 200, 9.425.824 bytes, Git blob SHA-1 839120601add64d02b80b64ab861cbd8eaaae73d, SHA-256 5da0d22159b08f5db393c1cf5f611cd765a6effb05b8a39487c2f73e39c5dfb7; ZIP CRC bestået. 13.965 ordnede, entydige TIMESTAMP-rækker, én tom række, 45 kolonner; de seks relevante kolonner har eksplicit dybde 1/3/6,5 m og enheder mg/l / procent. Originalen er privat lokal, ikke committed. Se `priority-four-upstream-evidence.json` og `priority-four-audit.json`.

## 2. Vandtemperatur og laboratorieklorofyl

De præcise originale datafiler rummer faktisk ASCII-stationskoder A, B, C og M. Samme koder og koordinatpar i samme rækkefølge med eksplicit WGS84 (EPSG:4326) i begge NetCDF-medlemmer; deres positioner er tidligere kontrolleret indenfor MITECO-vandpolygonen. Ingen koordinater offentliggjort. 118 fælles kildedage i fulde tidsakser, men **0 eksakt fælles tidslabels**; ikke samtidige prøver. Kun de valgte 4 m-kildelabels fra 2022-10-26; det er nominelt filniveau, ikke nøjagtig kastdybde. Efter instrumentskift dokumenteret AAQ176; temperaturscreen mod -3 til 45 °C ingen overskridelser. Laboratorieklorofyl målt ved spektrofotometri; metodearkets omtrentlige LOD 0,05 µg/l er numerisk identisk med 0,05 mg/m³; ingen under LOD i dette udsnit. Ingen sensorfluorescens eller satellitdata blandet ind. Kontrollerne er ikke en ny kalibrering.

| | Temperatur | Laboratorieklorofyl |
|---|---:|---:|
| Faktiske kildeceller i valgte udsnit | 200 | 198 |
| Måneds-/stationsposter | 99 | 106 |
| Poster med 1 prøve | 18 | 25 |
| Poster med højst 2 prøver | 83 | 95 |
| Tidligere private summer reproduceret præcist | 99/99 | 106/106 |

Månedsstatistik kan ikke være et tidsvægtet månedsgennemsnit eller en samlet tilstandsvurdering. Kildedatoer, ikke antaget UTC/lokal tid. Privat historisk review bestået for de to afgrænsede serier, med navngivne stationer. Fortsat ingen offentlig godkendelse af miljødata eller produktions-runtime – upstream-attribution, endelig publiceringsscope og måleusikkerhed skal håndteres.

## 3. Ilt og iltmætning: direkte sammenligning

Alle 13.965 kildetidslabels stemmer mellem hver harmoniseret array og originalen (nærmeste sekund, maksimal floating-afvigelse 6,44 µs; ingen tidszone antaget). Dybderne er identiske; begge harmoniserede arrays har 39.712 numeriske celler. Test atol=rtol=1e-6.

| | Iltkoncentration | Iltmætning |
|---|---:|---:|
| Numeriske celler i original | 39.712 | 39.712 |
| Fælles numeriske tids-/dybdeindeks | 39.712 | 37.605 |
| Match inden for tolerancen | 39.712 | **3** |
| Eksakt numeriske match | 39.704 | 3 |
| Kun numerisk i NetCDF | 0 | 2.107 |
| Kun numerisk i original | 0 | 2.107 |
| Manglende-cellemaske ens | Ja | Nej |

Hvis originalens iltmætningsmatrix flades ud i kolonnerækkefølge og formes igen efter rækker, reproduceres **alle 39.712 værdier og den manglende-cellemaske i den harmoniserede fil**. Det peger på en array-ordensforveksling ved eksport; årsagen kan ikke fastslås uden udgiverens konverteringskode. Originalen har identiske manglende-cellemasker for ilt og iltmætning. Der må ikke anvendes en omvendt permutation som uautoriseret datakorrektion: den verificerede original kan anvendes direkte. Tidligere optælling af 37.605 fælles nøgler vedrører den forkert placerede harmoniserede iltmætning, ikke den oprindelige sammenhæng. Tidligere 63 iltmætningsmåneds-/dybdeposter må ikke anvendes; originalen producerer 61 sådanne poster. Ingen offentlig payload er genereret.

[Producentens 2024 Optode-4531 guide](https://www.aanderaa.com/media/pdfs/2024-f1-quick-reference-oxygen-optode-selection-guide.pdf) angiver standardkalibreringsområdet 0–16 mg/l og 0–120 %; det kan udvides. 96 originale koncentrationsceller og 2.561 originale mætningsceller ligger over disse vejledende grænser (6 og 29 måneds-/dybdeposter berørt). Dette er **ikke automatisk ugyldige data**, særligt fordi overmætning er mulig og faktisk sensorkonfiguration ikke er bekræftet. Ingen værdier slettet, klippet eller estimeret; den oprindelige QC er dokumenteret, ikke en ny sensorvalidering. 18/61 poster for hvert originalprodukt ligger under 90 % af nominelt kalender-timetal. Kun en dækningsdiagnose; tidszone/DST og deployment-interval er uafklaret.

## 4. Beslutninger

- Temperatur og laboratorieklorofyl: privat historisk produktreview bestået, med klar kilde, stationsbetegnelse, nominelt dybdelabel og sample count; ingen udgivelse.
- Iltkoncentration: upstream-sammenligning bestået; privat historisk produkt med særskilt range-/kalibreringsforbehold.
- Iltmætning: **karantæne af Zenodo-medlem og tidligere kandidater**, separat ny privat kandidat fra original QC Excel, ikke fra repareret NetCDF; fortsat faglig afklaring.
- 4 private produkter, 327 måneds-/stations-/dybdeposter (99+106+61+61), ingen værdier i repository. De tidligere 329 poster havde 63 fra den nu karantænesatte iltmætning. Behold gamle auditantal til sporbarhed, aldrig som visningsklar data.
- Afklar med udgiveren og kontrollér andre harmoniserede variable mod deres originale kilder, især hvis de blev eksporteret med samme matrixkode. Ingen påstand om at hele arkivet er fejlbehæftet. Ingen kontakt afsendt.
- Ingen ændring af 106-posters overordnede formaliserede godkendelsesstatus; en kildekontrol er ikke publiceringsgodkendelse. Ingen website-publicering eller automation.

Reproduktion (privat original og tidligere private kandidater i samme parent): `python -m scripts.validators.audit_priority_four /sti/upload /sti/historical_private/smlg-upstream`. Kræver openpyxl, NumPy og libnetcdf; filhash og arkivchecksums verificeres. Valgfri `--private-output /sti/historical_private/ny-fil.json`, aldrig i repo. Tests syntetiske + real metadata konsistens; ingen falske målinger.
