# Exact original archive audit — s-Nautilus (2027-01-02)

**Disposition: conditional source; environmental product blocked.** This is a read-only archive audit, not a released measurement series or a validation of the instrument. No source entry or public projection changed.

## Provenance and reuse

- Source ID: `zenodo-nautilus-11359174`; [Zenodo v1](https://zenodo.org/records/11359174); version DOI [10.5281/zenodo.11359174](https://doi.org/10.5281/zenodo.11359174).
- Attribution: Isabel P. Morales-Aragón, Roque Torres-Sánchez, Javier Gilabert and Pencho Soto-Valles, Universidad Politécnica de Cartagena (2024). [UPCT dataset catalogue](https://portalinvestigacion.upct.es/documentos/668fc49cb9e7c03b01be2612) confirms the version and [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Reuse of that exact dataset would require attribution, licence reference and indication of modifications; other materials do not inherit this licence automatically.
- Original file s-Nautilus_Dataset.txt: 59,233 bytes, publisher MD5 verified against the exact recovered original file. Locally calculated SHA-256 is independently pinned in the audit. Full original was recovered from the public file rendition and the bytes verified; no raw payload is committed.
- Publisher lists README.txt separately, but its contents were not retrievable in this review. A verified data download does not verify that README or resolve missing metadata.
- Associated paper: Morales-Aragón et al., *Design and development of a new stand-alone profiler for marine monitoring purposes*, Applied Ocean Research 152 (2024), 104199, [DOI](https://doi.org/10.1016/j.apor.2024.104199). The paper describes the same La Isleta field trial, a short-mode six-hour profile cadence and transmitted variables (Table 3), including depth in m, dissolved oxygen in mg/L, electrical conductivity in dS/cm and water temperature in °C. These are intended reporting units, not evidence that the deposited raw numbers use that scale. The oxygen comparison (section 4.3) involved different sensors, nearby but not identical locations, and interpolated values in the paper. The authors identify a future calibration requirement; this audit does not apply the paper's interpolation or regression to the original dataset.

## Complete original-file screening

See the [machine-readable audit](nautilus-original-audit.json). Every row was parsed without dropping data, imputation, unit guesses or repair; results refer to records, not independent samples.

- 1,281 data rows with seven columns (including TBox and battery voltage); all numeric tokens finite. 1,278 distinct time labels and three exact duplicate rows in excess of their first occurrence. Three backward and two equal adjacent time-label transitions in file order.
- Observed labels use day/month/year rather than the catalogue's year-month-day description. Values cover 2022-06-07 through 2022-08-19 (66 represented dates in a 74-day inclusive span). The largest chronological gap between distinct labels is 9 days, 2 hours and 40 seconds. No cause or timezone inferred; the six-hour nominal profiling cadence is not a continuous guaranteed sampling interval.
- 499 raw Depth values exceed 7, despite metre units stated by the catalogue and the research paper describing a lagoon no deeper than seven metres. This is a consistency screen only; do not assume centimetres or divide any values by 100. The deposited representation and depth reference must be confirmed.
- 347 coincident zero pairs for EC and water temperature. Zero meaning and quality flags not verified; no recoding as missing or valid readings. DO and Depth each have one zero. TBox and Batt3 are not candidate environmental products. No scalar observation, spatial coordinates or environmental series are emitted in this audit.

## Release blockers and next check

The exact file identity and licence are established, not the scientific fitness of a product. Require publisher documentation for raw depth scale/reference, calibration and validity of each intended sensor, oxygen reporting and correction basis, zero/no-data/quality conventions, timestamp timezone, profile/sensor/station mapping, and permitted automated access. Do not represent a single prototype trial as lagoon-wide status. The article itself compares oxygen readings rather than independently validating each channel. README availability is a remaining retrieval issue; no external correspondence is planned.

Reproduce offline with the verified original file stored privately:

```sh
python -m scripts.validators.audit_nautilus_original /path/to/s-Nautilus_Dataset.txt
python -m unittest discover -s tests -p test_nautilus_original.py
```

The audit checks byte length, MD5 and SHA-256 before parsing and returns only structural and screening counts. It cannot grant an approval or generate a public product. The source remains conditional, release ledger unchanged, no site publication.
