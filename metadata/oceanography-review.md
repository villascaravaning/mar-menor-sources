# Oceanografi – afsluttende individuel historisk screening (2026-12-30)

## Omfang
Den checksum-pinnede Zenodo-version [25014052](https://zenodo.org/records/25014052) er grundlaget. 35 yderligere NetCDF-medlemmer, 57 arrays, 1.103.269 endelige numeriske og 179.062 manglende celler; tilsammen med de tidligere 119 unikke medlemmer er alle 154 filer, 188 arrays, 7.694.403 endelige numeriske og 2.824.773 manglende celler individuelt screenet. Alle per-array-antal matcher det oprindelige indeks. Celler kan være afledte, gentagne eller udenfor lagunen og er ikke et antal uafhængige observationer. Dette er teknisk screening, ikke fuld videnskabelig validering. Se `oceanography-audit.json`.

| Parameter | Filer | Arrays | Numeriske celler | Forbehold |
|---|---:|---:|---:|---|
| pH | 7 | 7 | 9.536 | 1.908 uden QC-reference; pH-skala og metode kræver bekræftelse; logaritmisk parameter. |
| Redox | 4 | 4 | 5.936 | Signeret potentiale; negative og nul kan være legitime; referenceelektrode og instrumentskift. |
| Ledningsevne | 3 | 3 | 76.388 | 297 udenfor polygon; S/m; rå og 25°C-normaliserede produkter adskilt. |
| Strøm | 7 | 28 | 585.700 | 559.716 celler udenfor vandpolygonen ved forbindelseskanalen; lagunetransekter ikke faste stationer. |
| Densitet | 4 | 4 | 7.457 | Beregningsmetode og referencebetingelser. |
| Potentiel temperatur | 4 | 4 | 7.458 | Ikke direkte vandtemperatur; referencepres og profilmatch. |
| Relativ vandstand | 1 | 1 | 397.573 | Havnestation, mm, relativ anomali; datum og referenceperiode uafklaret. |
| PAR | 3 | 4 | 12.302 | 524 udenfor; særskilt lysintensitet, ikke Secchi eller procent. |
| Suspenderet materiale | 2 | 2 | 919 | Gravimetriske diskrete prøver i mg/L; ikke turbiditet. |

### Metodefund
- Strøm: 146.421 eksakt samlokaliserede komponentpar, alle 146.421 hastigheder matcher streng matematisk screening (absolut og relativ tolerance 1e-6). 146.419 ikke-nul retninger matcher cirkulært indenfor 1e-6 grader; retningen, strømmen bevæger sig *mod*, måles med uret fra geografisk nord. To nulfartsposter har en kodet retning, som ikke må vises som en gyldig retning. 13 alene østlige og 3 alene nordlige komponenter. Tre Estacio ADCP-filer er forbindelseskanalen; højder er over bunden, ikke dybde under overfladen. Ingen volumenstrøm, vandudveksling eller transportberegning.
- Densitet/potentiel temperatur: alle fire par har ens tid-, position- og dybdeakser. De tilsvarende strømfiler har ikke eksakt matchende akser; kun juni har 2 eksakte tidslabels, øvrige 0, hver 3 fælles datolabels. Juni-kildekommentar beskriver anvendelse af ADCP-tider; forskel kræver afklaring, ikke en konstateret kildefejl.
- SMARTLAGOON ledningsevne: 36.808 eksakte fælles nøgler, 8 kun rå og 7 kun normaliseret. Normaliseringsmetoden ikke dokumenteret tilstrækkeligt; ikke uafhængige prøver eller salinitet. IMIDA-kildens enhedskonvertering bør bekræftes.
- VENOM: 488.871 minutlabels 2024-11-01–2025-09-30; 397.573 numeriske, 91.298 manglende. Samme tidslabels som lufttemperatur, 397.573 fælles numeriske labels, 4.244 ekstra kun lufttemperatur; positionslabels ikke eksakt ens. Nul fraværende og skæv fortegnsfordeling beviser ikke referencefejl. Ingen konvertering til absolut havniveau, volumen eller barometerkorrektion.
- pH: kildens total-skala-label ikke uafhængigt bekræftet for alle programmer; CTD-kalibrering allerede anvendt af udgiver, må ikke gentages. Post-instrumentskift 2022-10-26 adskilt.
- Private lokale, ikke-godkendte deskriptive kandidater: pH-overflade 198 inputceller / 98 station-måneder; rå ledningsevne 36.816 / 63, 25°C-produkt 36.815 / 63. Samlet 73.829 inputceller (inklusive afledt overlap), 224 poster. Ingen tidvægtning, interpolering eller lagunemiddel. Ingen rå eller afledte numeriske miljøværdier i repository.

## Øvrige marine kilder
- UPCT THREDDS: 2.659 katalogposter og 5 underkataloger (ikke gennemløbet). To afgrænsede ROMS/TOMS-prøver viser, at filnavnsdatoerne ikke er modellens tidslabels: 2022-01-20 08:00 i filnavn, men to modellabels 2021-12-31 05:00/05:50; 2021-11-03 10:00 i filnavn, men modellabel 2021-10-30 20:30. Ingen antaget tidszone. Gitter 334×334, u/v forskudte gitre, 10 vertikale s-niveauer er ikke metre. 121 stride-32 RHO-punkter ved første modellabel: 71 vand i begge masker, 35 indenfor den anvendte vandpolygon, 36 udenfor; 35 endelige zeta-celler indenfor. Kun afgrænset prøve; model ikke observation, zeta ikke absolut vandstand. Fuld domæne-, tids-, validerings-, rotations-, vertikal- og rettighedskontrol påkrævet. Se `upct-model-slice-audit.json`.
- EMODnet Bathymetry WMS: tre afgrænsede FeatureInfo-svar returnerer kodet Depth=0 ved indvendige punkter; ingen gyldig dybde eller dækningsklassifikation kan sluttes. Kontroller produktets land-/NoData-masker, højdedatum og original hydrografisk dækning; ingen batymetri vises.
- Portuscopia: officiel dokumentation adskiller observation og prognose, men præcist relevant lagunestations-ID, datapayload og genbrugs-/automatiseringsvilkår ikke verificeret. Ingen bølgeserie i de 154 historiske filer; ingen ny bølgepayload godkendt. COPERNICUS Marine og SOCIB fortsat uafklarede adgangs-/produktspecifikke betingelser.

## Gate
Ingen ændringer i godkendelsesstatus (3 manuelle, afgrænsede referencegodkendelser; 31 conditional; 35 pending; 37 link-only). 0 godkendte miljømålekilder, ingen planlagt indsamling, ingen website-publicering. Næste trin: samlet prioriteret godkendelses- og blockerreview på konkrete produkter, ikke blanketgodkendelse af udgivere.


## SMARTLAGOON original-source follow-up — 2026-12-31
SMARTLAGOON all-member crosscheck 2026-12-31: 18 pinned files compared against original QC workbook (DOI 10.5281/zenodo.14959846); 12 exact-key/mask tolerance passes, three quarantined (oxygen saturation and both conductivity variants), three V2 distinct timebases unresolved. Conductivity raw and 25C only 3/32317 and 5/32317 common numeric keys match; sorted numeric multisets match 36816 and 36815, but tested flatten/reshape permutations do not explain conductivity. Earlier 126 private conductivity summaries quarantined; original-source 56+56 new local month/depth records, not approved. No time shifting, repair or public measurements. See metadata/smlg-upstream-audit.json.
