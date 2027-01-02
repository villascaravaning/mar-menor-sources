# Combined release checklist — 2027-01-01

## Completed technical preparation
- The 106 numbered registry entries and existing approval statuses are preserved (3 manual-reference approvals, 31 conditional, 35 pending, 37 link-only).
- A separate MITECO cartographic product is approved for the specific dated derivative, with explicit attribution and source metadata. It adds no measurement series or registry entry.
- Product-level pipeline and explicit approval ledger gate historical observations. Empty approval ledger = zero products. Reject unapproved changed bytes, geography, date precision, incompatible units and invalid missing/count combinations. No interpolation or inferred observations.
- Browser contract: exact reviewed map and environmental-release pins, registry revision binding, historical-only period selection, no UI export. GitHub files remain openly accessible.

## Remaining evidence before *any* environmental measurement release
Verify from publicly available producer documentation the exact dataset/version and station/sensor mapping; calibration coefficients and dates, calibration traceability and validity window; dissolved-oxygen reporting basis, salinity/pressure corrections and valid range; timezone/aggregation and sampling cadence; quality flags, rejection rules and missing-value handling; explicit licence for the exact derivative, required attribution and permitted automated access. Establish any spatial/sensitive-location restrictions. Record public evidence and uncertainty without contacting producers; do not commit contact data, raw payloads or unapproved numeric series. Follow the product gate and archive-backed verification in automation/portal-feed.md. The June 2024 IEO methodology report is corroboration, not a substitute for these missing product-specific facts. No external correspondence has been sent.

## Before public launch
- Confirm privacy/hosting, retention, identification and applicable legal terms with the operator; review all translated terms.
- Final owner design sign-off, original logo confirmation and real mobile-device browser QA.
- For any future production collection, review API access, rate limits and data-specific reuse before enabling it; verify runner and fail-closed behaviour in GitHub Actions. No production schedule has been activated.
- Verify exact approved public release snapshots, desktop and mobile, and explicitly obtain owner publication approval. The site remains unpublished. Technical preparation does not establish that measurement data are legally or scientifically cleared.

## Follow-up — targeted methodology and technical verification
- CSIC 17045205: exact study-level link and method documented; 92 eligible surface rows under provisional datum, 90 finite temperature and salinity cells each, 22 oxygen concentration cells. On 19/21 station labels there are multiple coordinate pairs. Confirm coordinate convention/datum, quality/calibration and day convention before selecting fixed-station products; address salinity unit compatibility separately. See `csic-sgd-study-scope-review.md`.
- The independent read-only gate `scripts.validators.verify_public_release` verifies the four public projection files and stops on new environmental approvals until archive-backed review and CI policy revision. No live data ingestion or publish operation.
- Danish/EU legal review of public Sites hosting identified a dedicated platform DPA. The operator must confirm identity, actual hosting region, applicable sub-processors, log access/retention, email retention and data-subject procedure. See the project owner's private legal review; do not add personal contact or configuration details to this public repository.


## Follow-up — public evidence only (2027-01-01)
- Outstanding measurement gate criteria remain unchanged. No producer inquiries
  or correspondence are planned; absent public evidence, keep the product blocked.
- Nine dated official references have been verified against existing BOE and
  MITECO public pages. This makes the selected-period legal/action timeline
  useful without admitting measurements, live collection or current
  project-completion claims. Publication dates are not dates of legal effect.
  The 106 register entries and all source approval statuses are unchanged.
## Follow-up — exact s-Nautilus archive audit (2027-01-02)
- Zenodo version 11359174: all 1,281 original records parsed; file length and published MD5 match, with SHA-256 independently recorded. Audit found duplicate rows/time labels, unresolved raw depth scale and simultaneous EC/temperature zero values. The linked paper identifies a prototype comparison and a remaining calibration requirement. The README was not retrievable; timezone, flag/zero semantics, full calibration and depth units remain unresolved. Record stays conditional; no environmental products approved. See `nautilus-original-review.md` and `nautilus-original-audit.json`.
