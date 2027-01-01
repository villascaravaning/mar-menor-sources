# First environmental product gate — 2027-01-01
Status: NOT RELEASED. No change to source approvals or automation.

The highest-priority historical candidate remains the SMARTLAGOON direct
dissolved oxygen concentration (mg/L), as distinct from the quarantined
oxygen saturation and conductivity harmonized exports. The exact upstream
QC workbook v1.0.1 and the harmonized member have been compared previously;
see smlg-upstream-audit.json and priority-four-audit.json. The project paper
describes sensors at nominal 1, 3 and 6.5 m, and the original deployment
announcement confirms the central basin, not a lagoon-wide spatial mean.

- Method source: https://www.smartlagoon.eu/wp-content/uploads/2025/01/engproc-68-00065.pdf
- Original project deployment: https://www.smartlagoon.eu/2022/11/24/16853/
- Original version: https://doi.org/10.5281/zenodo.14959846
- Integrated archive: https://doi.org/10.5281/zenodo.25014052

Still require: exact original timestamp timezone/window convention, deployed
optode calibration/configuration and treatment of salinity/pressure, documented
handling of values above the default manufacturer guide screen, sample coverage
and appropriate summary method, precise station/depth metadata and rights and
attribution applicable to the intended derivative. Source presence flags are
not independent scientific quality certification. No values are to be displayed,
time shifted, averaged across depths, substituted with saturation, extrapolated,
or characterized as a current lagoon-wide condition. On receipt of publisher
evidence, review the exact product, not the entire repository or archive.

This step instead releases the already approved three factual reference extracts
in data/portal/manual_references.json. They are metadata only, not measurement
data, and the source register approval statuses are unchanged. No external
correspondence was sent.

### Follow-up, 2027-01-01
The official IEO June 2024 report, section 7.2.4, documents calibration against field probes. That is useful corroboration of methodology, but does not establish exact calibration coefficients/configuration for the deployed SMARTLAGOON sensor, pressure/salinity correction, time reference, valid operating ranges, QC flags and exclusions, or derivative reuse terms for the exact release. Exact-key matching is not a measurement-accuracy test. Product approval remains blocked; no producer contact was sent and no observation values were released. The separate MITECO plan map is a cartographic reference, not a measurement-series approval.

### Further documentary check, 2027-01-01
[IEO June 2023 report, Annex I](https://www.miteco.gob.es/content/dam/miteco/es/ministerio/planes-estrategias/mar-menor/230717_informe%20IEO_junio_2023_web.pdf#page=33) documents CTD-based temperature calibration, split around the May 2023 maintenance. The Aanderaa oxygen sensors' **temperature** calibration is not their dissolved-oxygen concentration calibration. This partially narrows the temperature method question, but does not establish how the exact v1.0.1 workbook applied these coefficients or establish oxygen correction, QC, timezone/window, or complete derivative release rights. No coefficients or report values copied. Both product gates remain closed.

### Original daily-source check, 2027-01-01
New [daily and hourly lineage review](smlg-daily-review.md) confirms exact-key agreement for all 111,159 comparable hourly thermistor and dissolved-oxygen cells relative to original logger tables; this does not establish applied calibration. The original daily QC file also has pre-deployment date labels, a triplicated timestamp and two distinct daily time labels. Do not use daily QC as a shortcut around the time/deployment/method gates or copy its values into the public projection. The distinct daily product remains blocked.
