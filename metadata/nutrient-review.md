# Næringsstoffer og Albujón – 30. december 2026

**31 versionspinnede NetCDF-filer, 38 måle-/afledte arrays, 102.851 numeriske celler** screenet fra Zenodo v4, [DOI 10.5281/zenodo.25014052](https://doi.org/10.5281/zenodo.25014052). Optællinger er ikke uafhængige prøver. Biogeochemical.zip, Hydrology.zip og metodeworkbook kontrolleret mod registreret størrelse, MD5 og SHA-256; alle 31 medlems-SHA-256 matchede. Genbrug af tidligere verificerede lokale originalfiler, ikke en ny live-download. Ingen rå- eller afledte miljømåleværdier i repo, ingen produktionsgodkendelse.

## 1. Lagunens koncentrationer

| Direkte parameter | Numeriske celler | Inden for polygonen, flag 1 | Udenfor | Mangler med flag 1 |
|---|---:|---:|---:|---:|
| Nitrat NO3 | 1.759 | 1.687 | 72 | 18 |
| Nitrit NO2 | 1.766 | 1.694 | 72 | 5 |
| Ammonium NH4 | 1.649 | 1.577 | 72 | 0 |
| Fosfat PO4 | 1.813 | 1.741 | 72 | 1 |
| Silikat SiO4 | 1.726 | 1.654 | 72 | 18 |

Samlet biogeokemisk scope: 24 filer, 29 arrays, 9.475 numeriske celler, 9.115 indenfor og 360 udenfor den officielle MITECO-vandpolygon ES070MSPF010300050. Ingen numeriske negative flag-1-celler, 15 kildenuller (ikke manglende), 4.675 manglende celler, heraf 42 med flag 1; alle 42 i DECOMAR-filerne. Manglende celler udelukkes trods godt flag; afstemmes ikke til nul. 240 yderligere numeriske celler efter oxidation holdes adskilt fra direkte analysekategorier; 522 fra to afledte produkter (DIN og NPR) er ikke selvstændige koncentrationsmålinger. Enhed for direkte koncentrationsdata: umol L-1. Hydrologiseriernes konvertering fra mg ion/L er udført af udgiver; mg ion/L og mg grundstof (N eller P)/L er ikke indbyrdes identiske.

Geografi: EPSG:4326-tolkning af lat/lon i kildefil, projekteret til EPSG:25830 til skæringskontrol. Eksakte station-datum og vandkantsusikkerhed stadig uafklaret. EUROGEL omfatter både lagune og omtrentlige tilløbspositioner og separate nærbundsfelter; COMUHIST har kategorisk overflade/bund, DECOMAR ikke numerisk prøvedybde. Bland ikke disse med DMMEM/BELICH-diskrete prøver. [Scientific Data, DOI 10.1038/s41597-026-09151-6](https://doi.org/10.1038/s41597-026-09151-6) og arkivets metodeworkbook er baggrund for prøve- og laboratorieklassifikation; kildens kvalitetsflag er ikke vores uafhængige videnskabelige godkendelse.

## 2. Fem private forsøgsprodukter

Kilde: DMMEM_BELICH-filer, direkte felt, nominelt 4 m i filens dybdeetiket, eksakte positioner og tid, indenfor polygon, flag 1 og ikke-manglende/ikke-negative numeriske værdier. Kildens faktiske prøvedybder er ikke særskilt dokumenteret for hvert kast. Perioden for de fem produkter er 2016-06-15 til 2023-10-25.

| Produkt | Inputceller | Stations-slot/måneds-poster |
|---|---:|---:|
| NO3 | 270 | 232 |
| NO2 | 270 | 232 |
| NH4 | 261 | 223 |
| PO4 | 270 | 232 |
| SiO4 | 270 | 232 |
| I alt | 1.341 | 1.151 |

Aritmetiske gennemsnit af observerede prøver per måned og eksakt koordinat-slot. Slot er en filspecifik teknisk etikette, ikke en uafhængigt verificeret stationskode. Ingen fælles slot-id antaget mellem filer, intet udfyldt tidsinterval, ingen tidsvægtning, ingen repræsentation af hele lagunen. Seneste måledato er 2023, ikke arkivets overordnede 2025-slutdato. Lokalt privat output genberegnet med byte-identisk resultat; ingen feltværdier i repo.

261 eksakte tid/dybde/lat/lon-nøgler med alle tre opløste uorganiske kvælstofformer. Alle 261 source-DIN matchede summen NO3 + NO2 + NH4 ved math.isclose(rel_tol=1e-6, abs_tol=1e-6). Kun 16 af 261 NPR matchede DIN/PO4 ved samme screening, 245 udenfor; ingen nul eller negativ fosfatnævner i disse par. Følsomhed med relativ tolerance 0,1%, 1%, 5% og 10% gav henholdsvis 110, 197, 240 og 249 matches (samme absolutte tolerance). Det er **ikke videnskabelige godkendelsesgrænser eller bevis på 245 forkerte forhold**: oprindelig urundet input, afrunding og beregningsmetode skal afklares. Ingen rekonstruktion, korrektion eller NPR-gennemsnit.

## 3. Rambla del Albujón er et separat tilløb

7 filer, 9 arrays, 93.376 numeriske celler, 549 manglende; 91.352 flag-1-celler udenfor polygon, 2.024 uden eksakte koordinater, ingen indenfor. 91.115 af de numeriske celler er vandføring eller vandvolumen; time- og dagsserier overlapper og er ikke uafhængige prøver. Kildens CARM-tekst beskriver sidste ca. 200 m men ingen præcis individuel position; anvend ikke CHS-stationskoordinat. CHS-målestationens koordinat er udenfor lagunen; kildekommentar beskriver målestationen ca. 200 m opstrøms, afledning til pumpestation og D7-udløb der ikke dækkes af målingen. Timemærkning er lokal civil tid; DST-regler ikke verificeret. CARM-kampagnedato kan være begyndelsen på en prøvekampagne, ikke nøjagtig prøvetid; time ukendt.

| Kildeserie | Numeriske koncentrationsceller | Måledatoetiketter fra–til |
|---|---:|---|
| CARM NO3 | 710 | 2019-09-20–2025-12-31 |
| CARM PO4 | 614 | 2021-08-23–2025-12-31 |
| CHS NO3 | 475 | 2006-01-31–2025-11-24 |
| CHS PO4 | 462 | 2006-01-31–2025-11-24 |

CARM fosfat: kildens metodekommentar angiver, at under detektionsgrænsen recodes til 0, og grænsen skifter 17. april 2024 fra 0,061 mg PO4/L til 0,2 mg PO4/L. Af 614 numeriske celler er 9 kildenuller: 2/364 før, 0/1 på og 7/249 efter skiftedatoen. De kan ikke fortolkes som verificeret fravær af fosfat. Bevar kildens metadata om detektionsgrænser, og afklar overgangsdag; ingen automatisk erstatning med halvdelen af detektionsgrænsen eller anden imputation. CHS PO4 har 189 nulceller af 462; samme censoring-princip er ikke dokumenteret for CHS, og de må ikke automatisk behandles som enten sandt nul eller ikke-detektion.

CARM flow 700 celler i L/s; CHS daglig gennemsnitsflow og akkumuleret volumen 1.847 celler hver, timeserier henholdsvis 43.350 flow og 43.371 volumen. CHS måler m³/s og m³ i separate arrays. Datoetiket-overlap (ikke bevis på samtidighed): CARM egen NO3/flow 693, PO4/flow 614; CHS NO3/dagsflow-slutetiket 288, PO4 276; CARM vs CHS NO3 171, PO4 154. Ingen koncentration × flow, daglig eller årlig næringsstofmasse beregnet; kræver identiske stationer og tid, valideret prøverepræsentativitet, integration og kendt aflednings-/bypass-scope. Tilløb er presindikator, ikke lagunens koncentration og ikke hele oplandets input.

## 4. Nyere kilder og næste validering

- [IMIDA – Datos de nutrientes del Mar Menor](https://canalmarmenor.carm.es/laguna/informe-de-monitorizacion-del-imida-2/): den officielle side beskriver ugentlig prøvetagning på 12 punkter og fire næringsstoffer: ammonium, nitrat, nitrit, orthofosfat. Indekseret rapportindgang 14-12-2026. **Rapportdato, ikke verificeret måledato.** Direkte portaladgang var blokeret i tidligere kontrol; ingen bypass eller ny værdihentning. Bed om struktureret fil/API, stationsmetadata, prøvetider/dybder, analyseenheder, LOD, QC og særskilt genbrugstilladelse. Link-only.
- [CHS årsrapport 2025](https://www.chsegura.es/export/sites/chs/descargas/informaciongeneral/elorganismo/memoriaanual/docsdescarga/MEMORIA_CHS_2025.pdf#page=152) dokumenterer ALB1-vandkvalitet ved Albujóns udløb og angiver portalens vej gennem overfladevandets kvalitetskontrol til dataadgang. [Officiel SUP01-guide](https://www.chsegura.es/export/sites/chs/descargas/cuenca/redesdecontrol/calidadenaguassuperficiales/docsdescarga/Guia_acceso_datos_SUP01.pdf#page=3) er næste dokumentation til gennemgang; ingen verificeret ny råmåling eller API her. ALB1 og hydrometrisk flowstation antages ikke at være samme station. Den allerede registrerede oktober 2025 PDF forbliver link-only.
- [Zenodo 14865102](https://zenodo.org/records/14865102) er et interpoleret 2021-kort for grundvand, ikke tidsserie eller lagunevand. Titel og beskrivelsens Ebro-reference modsiger hinanden. README, rastergeografi, måleenheder, interpolations- og licensscope kontrolleres før anvendelse. Fortsat pending.

Næste arbejdsrunde: kontrol af øvrige hydrologiske og meteorologiske parametre, geografi for oplandsstationer, nedbør (sum kontra ekstremindeks), grundvand og oplandstilførsel – uden at blande dem med lagunens egne observationer.

## 5. Reproduktion og status

`python -m scripts.validators.audit_nutrients /sti/til/zenodo-filer /sti/til/masas-agua-supp2022-27.zip` (system-Python med GDAL, NumPy og libnetcdf). Tilføj kun valgfri `--private-preview` uden for repo, hvis privat lokal produktprøve ønskes. Manifest `metadata/nutrient-audit.json` er diagnostik, optællinger, kildehashes og kildeperiode; ingen måleværdier. 119 lokale softwaretests normalt og med -O; 106 kilderegistreringer strukturelt valideret. 3 manuelle referencegodkendelser, 31 betingede, 35 pending, 37 link-only, 0 miljømåle- eller produktionsgodkendelser. Ingen ændring i automatisering, hjemmeside eller produktionsadgang; GitHub Actions-runner ikke verificeret.


## DECOMAR upstream review — 2026-12-31

2026-12-31 DECOMAR: all eight pinned members re-read, 998 finite/238 missing cells. All 42 missing flagged good equal declared fill/missing markers; 34 distinct station/time keys across parameters. No repair or zero substitution. 12/28 member pairs differ in at least one same-code coordinate; oxygen/pH lists compared to six other products show 12 different-code spatial matches in full 31-code lists. 36 finite parameter cells dated 2015 in oxygen, salinity and temperature despite DECOMAR grant described as 2009–2010; attribution pending. Salinity has midnight source labels; exact time overlap not implied by shared calendar dates. No numeric sampling depth or independent original payload. Reference 41 identified through Crossref; NODC and DataCite exact searches returned no records; thesis and reports link-only. Keep hold and require original station/time/campaign/flags/methods and rights. See metadata/decomar-upstream-review.md. [Full review](decomar-upstream-review.md) and [discovery evidence](decomar-upstream-discovery.json). No external requests sent. No data approval or website publication.


## EUROGEL upstream review — 2026-12-31

2026-12-31 EUROGEL: all 12 pinned members/23 arrays re-read, 61,966 finite and 30,319 missing cells, zero flag/missing contradictions. 66/66 member pairs agree on shared code coordinates and common nominal bottom metadata; not independent verification. 1,750 finite cells outside later MITECO water polygon (E16 1,670; RAMBLA 80); retain separately pending original spatial scope. 1,192 common numeric bottom/profile nominal day-station-depth pairs match strict tolerance; do not pool or deduplicate without original sample identifiers. 6 negative turbidity cells, 402 zeros, unresolved turbidity unit, CHL sample depth and actual observation time. No repair, no values published. CORDIS grant and archived public project pages identified, NODC/DataCite/OpenAIRE v4 bounded searches zero; exact original payload/rights unverified. See metadata/eurogel-upstream-review.md. No new approval. [Full review](eurogel-upstream-review.md) and [discovery evidence](eurogel-upstream-discovery.json). No external correspondence.


## IEO COMUHIST upstream review — 2026-12-31

2026-12-31 IEO COMUHIST: 23 pinned members/23 arrays across three discontinuous groups (1981–82, 1986–87, 1988–92), 5,980 finite and 609 missing cells; zero flag/missing contradictions or negative finite cells. All finite inside later MITECO polygon; same-code A/B/C coordinates internally agree but differ from DMMEM/BELICH by approx. 913–1,065 m; group 3 E1–E4 separate. 4,695 finite cells use depth placeholders, 487 category-only, 798 source-reported depths; 2,319/2,331 group-2 common finite pairwise depth comparisons match, 12 mismatches at 2 distinct SPM keys. Kd 39 complete triplets repeated across levels; 19 zeros and 76 oxygen saturation values above 100%, unresolved instrument/LOD/semantics. Four direct and post-oxidation fractions distinct; no subtraction/substitution (6 NO2 and 4 SiO4 post-oxidation below direct beyond tolerance). 1981–82 oxygen and 1988–92 salinity not included; no gap filling. UAM restricted 1994 thesis metadata located; original cited 1995 Iberus paper read privately (single station method, not raw files); Crossref verifies 1997 paper. NODC/DataCite bounded checks no identified exact original export. Independent matches 0/23; original reuse, station/time/depth and campaign provenance pending. See metadata/comuhist-upstream-review.md. No values published or approval change. [Full review](comuhist-upstream-review.md) and [discovery evidence](comuhist-upstream-discovery.json). No external correspondence.
