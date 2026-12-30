"""Audit pinned historical water-quality arrays; only aggregate diagnostics enter the repository."""
import argparse
from collections import defaultdict
from datetime import timedelta
import hashlib
import io
import json
import math
from pathlib import Path
import tempfile
import zipfile

import numpy as np
from scripts.validators.audit_temperature_salinity import (
    ROOT, EPOCH, digest, count, days_range, align, geographic_mask,
    write_private_preview, key_values, TRANSITION,
)
from scripts.validators.audit_historical_geography import load_geometry, srs, osr
from scripts.validators.audit_historical_netcdf import broadcast_coord
from scripts.validators.netcdf_read import read
from scripts.validators.validate_sources import require

SCOPE = {
    "Biogeochemical.zip": {"Biogeochemical/OXY/": "oxygen",
                           "Biogeochemical/OXY_SAT/": "oxygen_saturation",
                           "Biogeochemical/CHL/": "chlorophyll"},
    "Particles and Optics.zip": {"Particles and Optics/TURB/": "turbidity",
                                 "Particles and Optics/KD/": "light_attenuation",
                                 "Particles and Optics/IO_PERCENTAGE/": "seabed_light"},
}
UNITS = {"oxygen": {"mg L-1", "mg/l"}, "oxygen_saturation": {"%"},
         "chlorophyll": {"mg m-3"}, "turbidity": {"1"},
         "light_attenuation": {"m-1"}, "seabed_light": {"%"}}
SMLG = ("Biogeochemical/OXY/SMLG_OXY.nc",
        "Biogeochemical/OXY_SAT/SMLG_OXY_SAT.nc")
LAB = "Biogeochemical/CHL/DMMEM_BELICH_CHL.nc"
BELICH_OXY = "Biogeochemical/OXY/DMMEM_BELICH_OXY.nc"

def kind_for(name, category):
    if "_SAT_" in name or "BELICH_SAT" in name:
        return "satellite_product_separate"
    if category in ("light_attenuation", "seabed_light"):
        return "derived_optical_indicator_not_secchi"
    if category == "chlorophyll":
        if any(x in name for x in ("DMMEM_BELICH", "IEO_COMUHIST", "EUROGEL")):
            return "discrete_lab_spectrophotometry"
        if "SMLG" in name:
            return "in_situ_fluorescence_calibration_review"
        return "in_situ_profile_method_specific"
    if category == "turbidity":
        return "in_situ_unit_label_unresolved"
    return "in_situ_source_method_specific"

def position_axes(member, field, variables):
    lat, lon = (align(variables, n, field) for n in ("latitude", "longitude"))
    if lat is not None and lon is not None:
        return lat, lon, "named_dimensions"
    # The source explicitly describes these as one fixed SMARTLAGOON buoy.
    # Do not make this assumption for any other unmatched coordinate dimensions.
    comment = str(field["attrs"].get("comment", "")).lower()
    if "SMLG_" in member and "fixed location" in comment:
        coords = [variables.get(k, {}) for k in ("latitude", "longitude")]
        if all(c.get("dimensions") == ["station"] and c.get("shape") == (1,)
               and "data" in c and np.isfinite(c["data"]).all() for c in coords):
            return (*(np.broadcast_to(c["data"][0], field["shape"]) for c in coords), "documented_fixed_single_station")
    return lat, lon, "unresolved"

def field_audit(member, category, name, f, v, g, trans):
    unit = f["attrs"].get("units")
    require(unit in UNITS[category], "unexpected unit")
    q = v.get(f["attrs"].get("ancillary_variables", ""))
    require(q is not None and q["attrs"].get("flag_values") == [1.0, 9.0]
            and q["attrs"].get("flag_meanings") == "good_value missing_value", "unknown QC semantics")
    qa = broadcast_coord(q, f)
    require(qa is not None, "unaligned QC")
    good = (~f["mask"]) & (qa == 1)
    t = align(v, "time", f)
    require(t is not None and v["time"]["attrs"]["units"] == "days since 1970-01-01 00:00:00"
            and v["time"]["attrs"].get("calendar", "standard") in ("standard", "gregorian"), "unverified time")
    lat, lon, coord_basis = position_axes(member, f, v)
    depth = align(v, "depth", f)
    geo = geographic_mask(lat, lon, g, trans) if lat is not None and lon is not None else np.zeros(f["shape"], dtype=np.uint8)
    inside = good & (geo == 1) & np.isfinite(t)
    dep = (np.isfinite(depth) & (depth >= 0)) if depth is not None else np.zeros(f["shape"], dtype=bool)
    data = f["data"]
    r = {"variable": name, "units": unit, "numeric": count(~f["mask"]), "missing": count(f["mask"]),
         "source_flag_1_numeric": count(good), "numeric_with_other_flag": count((~f["mask"]) & (qa != 1)),
         "missing_with_flag_1": count(f["mask"] & (qa == 1)), "flag_unknown": count((qa != 1) & (qa != 9)),
         "source_flag_1_spatial_cell_counts": {label: count(good & (geo == i))
            for i, label in enumerate(("unknown", "inside", "outside", "boundary"))},
         "inside_with_time": count(inside), "inside_with_time_and_numeric_nonnegative_depth": count(inside & dep),
         "inside_source_date_range": days_range(t, inside),
         "inside_negative_numeric": count(inside & (data < 0)),
         "inside_zero_numeric": count(inside & (data == 0)),
         "coordinate_alignment": coord_basis, "scientific_quality_verified": False}
    if category == "turbidity":
        r["unit_conflict"] = "Generic stored unit 1; provider field comment or instrument method may identify NTU or FTU, not automatically interchangeable."
        if "Nephelometric Turbidity Units (NTU)" in str(f["attrs"].get("comment", "")):
            r["field_comment_unit"] = "NTU"
    if category in ("oxygen_saturation", "seabed_light"):
        r["inside_above_100_percent"] = count(inside & (data > 100))
    if member == BELICH_OXY:
        require(depth is not None, "oxygen depth missing")
        r["file_depth_levels_m"] = sorted(float(x) for x in np.unique(depth[np.isfinite(depth)]))
        r["nominal_4m_cells"] = count(inside & (depth == 4))
        r["representative_depth_levels_not_actual_cast_depth"] = True
    pairs = None
    if member in SMLG or member == LAB:
        require(depth is not None and lat is not None and lon is not None, "candidate requires numeric time position and depth")
        require(v["depth"]["attrs"].get("units") in ("m", "meters") and v["depth"]["attrs"].get("positive") == "down", "depth metadata unverified")
        chosen = inside & dep
        if member == LAB:
            chosen &= (depth == 4) & (t >= TRANSITION)
        # No silent deduplication: duplicate complete keys block a private candidate.
        keys = np.column_stack((t[chosen], depth[chosen], lat[chosen], lon[chosen]))
        unique = np.unique(keys, axis=0).shape[0]
        r["private_candidate_screen"] = {"numeric_cells": count(chosen), "distinct_keys": unique,
            "duplicate_key_cells": count(chosen) - unique, "source_date_range": days_range(t, chosen),
            "negative_cells": count(chosen & (data < 0)), "file_depth_levels_m": sorted(float(x) for x in np.unique(depth[chosen]))}
        if unique == count(chosen) and not r["private_candidate_screen"]["negative_cells"]:
            pairs = key_values(t, depth, lat, lon, data, chosen)
    return r, pairs

def summarise_months(values, pair_kind, source_member, source_hash):
    positions = sorted({(k[2], k[3]) for k in values})
    slots = {p: i+1 for i, p in enumerate(positions)}
    bins = defaultdict(list)
    for (t, d, y, x), value in values.items():
        require(math.isfinite(value) and value >= 0, "invalid candidate number")
        month = (EPOCH + timedelta(days=int(math.floor(t)))).isoformat()[:7]
        bins[(slots[(y,x)], d, month)].append(value)
    records = [{"station_slot": slot, "file_depth_m": depth, "month": month,
                "sample_count": len(vals), "sample_mean": math.fsum(vals)/len(vals)}
               for (slot, depth, month), vals in sorted(bins.items())]
    require(sum(r["sample_count"] for r in records) == len(values), "sample count mismatch")
    return {"source_doi": "10.5281/zenodo.25014052", "source_member": source_member,
            "member_sha256": source_hash, "parameter": pair_kind,
            "unit": {"oxygen": "mg/l", "oxygen_saturation": "%", "chlorophyll": "mg m-3"}[pair_kind],
            "aggregation": "Arithmetic sample mean by calendar month, exact position slot and source depth label; not a time-weighted mean or a lagoon mean. No interpolation or empty-month imputation.",
            "station_slot_definition": "Exact coordinate-pair sort index within this member; not a provider label or cross-product station identifier.",
            "records": records}

def audit(directory, geometry, preview_path=None):
    reg = json.loads((ROOT/"data/kilderegister.json").read_text())
    src = next(s for s in reg["sources"] if s["source_id"] == "historical-integrated-24086446")
    old = json.loads((ROOT/"metadata/zenodo-25014052-validation.json").read_text())
    members = {e["file"]: e for e in old["file_index"]}
    g, meta = load_geometry(geometry)
    trans = osr.CoordinateTransformation(srs(4326), srs(25830))
    results, maps, archives = [], {}, {}
    for arch, prefixes in SCOPE.items():
        expected = next(x for x in src["source_file_inventory"] if x["name"] == arch)
        raw = (directory/arch).read_bytes()
        require(len(raw) == expected["size"] and hashlib.md5(raw).hexdigest() == expected["md5"]
                and digest(raw) == expected["sha256"], "archive changed")
        subset = {n: e for n,e in members.items() if n.startswith(tuple(prefixes))}
        archives[arch] = digest(raw)
        with zipfile.ZipFile(io.BytesIO(raw)) as z, tempfile.TemporaryDirectory() as td:
            require(z.testzip() is None and {n for n in z.namelist() if n.startswith(tuple(prefixes)) and n.endswith(".nc")} == set(subset), "member mismatch")
            for n,e in sorted(subset.items()):
                b = z.read(n)
                require(digest(b) == e["sha256"], "member hash mismatch")
                f = Path(td)/"candidate.nc"; f.write_bytes(b)
                v = read(f)["variables"]
                category = next(c for p,c in prefixes.items() if n.startswith(p))
                fields = []
                for spec in e["measurements"]:
                    name = spec["name"]
                    r, pairs = field_audit(n, category, name, v[name], v, g, trans)
                    fields.append(r)
                    if pairs is not None: maps[n] = pairs
                results.append({"file": n, "sha256": e["sha256"], "category": category,
                                "method_class": kind_for(n, category), "fields": fields})
    require(len(results) == 39, "scope changed")
    summary = {}
    for category in UNITS:
        subset = [r for r in results if r["category"] == category]
        fs = [f for r in subset for f in r["fields"]]
        summary[category] = {"files": len(subset), "arrays": len(fs),
                             "numeric_cells": sum(f["numeric"] for f in fs),
                             "flag_1_inside_cells": sum(f["source_flag_1_spatial_cell_counts"]["inside"] for f in fs),
                             "flag_1_outside_cells": sum(f["source_flag_1_spatial_cell_counts"]["outside"] for f in fs),
                             "flag_1_boundary_cells": sum(f["source_flag_1_spatial_cell_counts"]["boundary"] for f in fs),
                             "flag_1_unknown_spatial_cells": sum(f["source_flag_1_spatial_cell_counts"]["unknown"] for f in fs),
                             "flag_cell_inconsistencies": sum(f["numeric_with_other_flag"]+f["missing_with_flag_1"]+f["flag_unknown"] for f in fs)}
    products = [summarise_months(maps[n], k, n, members[n]["sha256"])
                for n,k in zip((*SMLG, LAB), ("oxygen", "oxygen_saturation", "chlorophyll")) if n in maps]
    paired = None
    if all(n in maps for n in SMLG):
        a,b = (set(maps[n]) for n in SMLG)
        paired = {"exact_common_keys": len(a & b), "oxygen_only": len(a-b), "saturation_only": len(b-a),
                  "basis": "Exact source time, depth label and numeric coordinate pair; no conversion between concentration and saturation."}
    preview = {"status": "private_candidate_not_approved", "production_approved": False, "products": products}
    if preview_path is not None: write_private_preview(preview_path, preview)
    return {"version_doi": "10.5281/zenodo.25014052", "archive_sha256": archives,
            "geometry_sha256": meta["archive_sha256"], "water_body_id": meta["water_body_id"],
            "scope": "Numeric cells, not independent samples; source flags only; WGS84 interpretation provisional when not explicitly stated. No raw or derived measurement values exported to the repository.",
            "summary": summary, "files": results, "smlg_pairing": paired,
            "private_candidate_summaries": [{"parameter": p["parameter"], "source_member": p["source_member"],
                "monthly_station_depth_records": len(p["records"]), "input_samples": sum(r["sample_count"] for r in p["records"])} for p in products],
            "private_preview_written_locally": preview_path is not None,
            "secchi_members_in_scope": 0, "production_approved": False}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive_directory", type=Path)
    p.add_argument("geometry", type=Path)
    p.add_argument("--private-preview", type=Path)
    a = p.parse_args()
    print(json.dumps(audit(a.archive_directory, a.geometry, a.private_preview), ensure_ascii=False, indent=2, allow_nan=False))

if __name__ == "__main__":
    main()
