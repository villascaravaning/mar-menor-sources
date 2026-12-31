# IEO SAT CORR — public methodology and provenance review

Review date: 2026-12-31. This public note documents source metadata and literature only. Detailed local audit results are intentionally excluded; no raw or derived measurement values, paired comparison results or measurements by period are released. No approval change, external correspondence, new automation or website publication.

## Source and controls

- Historical integrated dataset: [Zenodo 25014052](https://doi.org/10.5281/zenodo.25014052), member Biogeochemical/CHL/IEO_SAT_CORR_CHL.nc.
- Treat this as a derived satellite chlorophyll product, not direct water samples or an independently verified whole-lagoon average. Keep separately from laboratory chlorophyll, optical fluorescence, satellite station products and maps.
- The publicly supplied methodological workbook names Copernicus Marine L4 product OCEANCOLOUR_MED_BGC_L4_MY_009_144 and does not specify the exact calibration/validation procedure or accuracy. The source correction label alone does not establish algorithm version.
- [IEO 2020 report, section 2.5.1 and figure 2.21](https://www.miteco.gob.es/content/dam/miteco/es/prensa/informemarmenorjulio2020_tcm30-510566.pdf#page=42) describes a corrected monthly satellite series for 1998–2018 and warns of bottom reflectance; retrieved indexed text, not a fully downloaded PDF. Exact file identity unverified.
- [2023 BELICH report, Annex II p.49](https://www.miteco.gob.es/content/dam/miteco/es/ministerio/planes-estrategias/mar-menor/informe%20IEO_agosto_2023.pdf) describes a 300m product and field calibration; different scope, not established as the exact historical correction.
- [Jiménez-Casero 2024 thesis, pp.71–72](https://hdl.handle.net/10045/159296) describes a combined series using a 1km Copernicus product and field-based linear regression. Exact pinned processing input/version remains unidentified.
- [Gómez-Jakobsen et al. 2025](https://doi.org/10.1016/j.rsase.2025.101531) describes two BELA algorithms derived from six sensors and field observations 2016–23. The publisher abstract describes accurate estimates above 2 mg m-3. This is a published methodological range, not a measured value from the pinned series or an automatic exclusion rule. Neither a retrospective application nor the exact variant is established. Full article data availability was not verified.
- Official [Copernicus product catalogue](https://data.marine.copernicus.eu/product/OCEANCOLOUR_MED_BGC_L4_MY_009_144/description) and [product DOI](https://doi.org/10.48670/moi-00300) identified. Monthly multi-sensor 1km and OLCI 300m product versions have distinct coverage dates and processing versions. Public metadata only; no native satellite payload retrieved. [Provider license](https://marine.copernicus.eu/user-corner/service-commitments-and-licence) and [credit instructions](https://help.marine.copernicus.eu/en/articles/4444611-citing-copernicus-marine-products-and-services) must be assessed separately from Zenodo CC BY 4.0.
- Bounded NODC and DataCite catalogue searches did not identify an exact corrected original file. This is not proof of unavailability. See [public metadata discovery](sat-corr-upstream-discovery.json).

## Private validation procedure

The validator checks pinned checksums, time axes, units, missing/flag alignment, nominal depth and known geometry. Comparison uses available station readings per month, equally weighted across selected stations only when all selected stations have finite data. This is not a matched-time/depth/area validation or independent model fit. Any sensitivity excluding negative source cells is solely a private diagnostic and does not modify or approve the original source. No plotting, replacement or imputation.

Use an output path outside the repository. Do not copy private output to GitHub.
```bash
/usr/bin/python3 -m scripts.validators.audit_sat_corr_upstream --archive-dir /private/zenodo --geometry /private/masas-agua-supp2022-27.zip --output /private/sat-corr-private-audit.json
```

## Remaining requirements

Exact original authorized corrected export, time aggregation, Copernicus version, footprint/pixel mask, weighting, correction variant, coefficients and calibration/independent validation data, uncertainty and applicable upstream permissions. Public production approval remains withheld. The public source registry and previous approval states are unchanged.
