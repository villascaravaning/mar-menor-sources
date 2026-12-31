"""Audit pinned DMMEM/BELICH exports without releasing measurements.

Internal coordinate/date/formula consistency never establishes original lineage.
No interpolating, shifting, deduplicating, or repairing source observations.
"""
import argparse
from datetime import datetime
import hashlib
import math
import json
from pathlib import Path
import tempfile
import zipfile
from itertools import combinations
import numpy as np
from .audit_priority_four import time_seconds, labels
from .netcdf_read import read
from .validate_sources import require

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "metadata/zenodo-25014052-validation.json"
DOI = "10.5281/zenodo.25014052"


def keyed_station(v, measurement):
    """Use actual dimension names (not array position) and station/depth keys."""
    dims = measurement["dimensions"]
    station_dim, = set(dims) & {"station", "station_name"}
    require(set(dims) == {"time", station_dim} | ({"depth"} if "depth" in dims else set()),
            "unexpected axes")
    st = v["station" if station_dim == "station_name" else "station_name"]
    require(station_dim in st["dimensions"] and st["shape"][st["dimensions"].index(station_dim)] == 4
            and len(st["text_bytes"]) == 4, "unexpected station axis")
    codes = tuple(st["text_bytes"].decode("ascii"))
    require(set(codes) == set("ABCM"), "station labels not unique or changed")
    require(v["crs"]["attrs"]["epsg_code"] == "EPSG:4326", "unexpected CRS")
    coords = {}
    for key in ("latitude", "longitude"):
        require(v[key]["dimensions"] == [station_dim] and np.isfinite(v[key]["data"]).all(),
                "invalid station geography")
    for j,c in enumerate(codes):
        coords[c] = (float(v["latitude"]["data"][j]), float(v["longitude"]["data"][j]))
    require(v["time"]["attrs"]["units"] == "days since 1970-01-01 00:00:00"
            and v["time"]["attrs"].get("calendar") == "standard", "unexpected time units")
    ts, _ = time_seconds(v["time"]["data"])
    depth = v.get("depth")
    ds = tuple(float(x) for x in np.asarray(depth["data"]).reshape(-1)) if depth else (None,)
    if depth:
        require(depth["attrs"]["units"] in ("m","meters") and all(np.isfinite(ds))
                and len(set(ds)) == len(ds), "invalid depth labels")
        require(depth["dimensions"] == (["depth"] if "depth" in dims else []),
                "depth axis mismatch")
    axis = ["time",station_dim] + (["depth"] if "depth" in dims else [])
    ar = np.transpose(measurement["data"],[dims.index(a) for a in axis])
    if ar.ndim == 2: ar=ar[:,:,None]
    require(ar.shape == (len(ts),len(codes),len(ds)), "shape mismatch")
    cells = {(int(t),c,d):float(ar[i,j,k]) for i,t in enumerate(ts)
             for j,c in enumerate(codes) for k,d in enumerate(ds) if np.isfinite(ar[i,j,k])}
    return cells, coords, ts, ds


def compare_formula(target, components, function):
    """Compare only complete exact keys; report counts, never input/output values."""
    common = set(target).intersection(*(set(c) for c in components))
    expected = {}
    excluded = 0
    for key in common:
        value = function(*(c[key] for c in components))
        if value is None or not np.isfinite(value):
            excluded += 1
        else: expected[key] = value
    return {"target_finite_cells":len(target), "common_complete_keys":len(common),
            "undefined_formula_keys":excluded, "compared":len(expected),
            "strict_matches":sum(bool(math.isclose(target[k], x, rel_tol=1e-6, abs_tol=1e-6)) for k,x in expected.items()),
            "sensitivity_matches_by_relative_tolerance":{str(t):sum(bool(math.isclose(target[k],x,rel_tol=t,abs_tol=1e-6)) for k,x in expected.items()) for t in (0.001,0.01,0.05,0.1)},
            "target_without_all_components":len(target)-len(common),
            "component_complete_without_target":len(set.intersection(*(set(c) for c in components))-set(target))}


def audit(directory):
    manifest = json.loads(MANIFEST.read_text())
    selected = {x["file"]:x for x in manifest["file_index"]
                if "BELICH" in Path(x["file"]).name}
    require(len(selected)==20,"unexpected BELICH inventory")
    records, station_cells, station_coords = [], {}, {}
    archive_meta = {x["name"]:x for x in manifest["archives"]}
    for archive in sorted({p.split("/")[0]+".zip" for p in selected}):
        f = Path(directory)/archive
        require(hashlib.sha256(f.read_bytes()).hexdigest()==archive_meta[archive]["sha256"],"archive changed")
        with zipfile.ZipFile(f) as z, tempfile.TemporaryDirectory() as tmp:
            for path, prior in sorted(selected.items()):
                if not path.startswith(archive[:-4]+"/"): continue
                b=z.read(path)
                require(hashlib.sha256(b).hexdigest()==prior["sha256"],"member changed")
                p=Path(tmp)/"member.nc"; p.write_bytes(b); v=read(p)["variables"]
                m,=prior["measurements"]; name=m["name"]; var=v[name]
                q=v[name+"_qc"]
                require(q["dimensions"]==var["dimensions"] and q["shape"]==var["shape"],"QC axes differ")
                good=np.isfinite(var["data"]); flags=q["data"]
                require(int(good.sum())==m["nonmissing_finite_cells"],"finite count changed")
                require(np.isin(flags,[1,9]).all(),"unexpected source flag")
                require(q["attrs"].get("flag_values") == [1,9], "unexpected flag definition")
                record={"member":path,"sha256":prior["sha256"],"parameter":name,
                        "unit":m["units"],"dimensions":var["dimensions"],"shape":list(var["shape"]),
                        "numeric_cells":int(good.sum()),"missing_cells":int((~good).sum()),
                        "missing_flagged_good":int((~good&(flags==1)).sum()),
                        "finite_flagged_missing":int((good&(flags==9)).sum()),
                        "finite_observation_label_span":m["date_range"],
                        "independent_original_match":False,"production_approved":False}
                if "SAT_" in path:
                    record["kind"]="satellite_derived_separate"
                else:
                    record["kind"]="fixed_station_export"
                    cells, coords, ts, ds=keyed_station(v,var)
                    days={t.date() for t in labels(ts)}
                    require(len(cells)==int(good.sum()),"key collision")
                    name=Path(path).stem
                    record.update({"station_codes":sorted(coords),"depth_labels_m":list(ds),
                                   "unique_time_labels":len(ts),"distinct_calendar_dates":len(days),
                                   "largest_gap_days_between_axis_labels":float(np.max(np.diff(ts))/86400),
                                   "pre_2022_10_26_finite_cells":sum(t<int((datetime(2022,10,26)-datetime(1970,1,1)).total_seconds()) for t,_,_ in cells)})
                    station_cells[name]=cells; station_coords[name]=coords
                records.append(record)
    require(len(records)==20 and len(station_cells)==17,"incomplete inventory")
    station_pairs=[]
    for a,b in combinations(sorted(station_cells),2):
        ca,cb=station_coords[a],station_coords[b]
        if all(np.allclose(ca[c],cb[c],atol=1e-5,rtol=0) for c in ca):
            match=True
        else: match=False
        station_pairs.append({"a":a,"b":b,"coordinates_agree_within_1e_5_degrees":match,
                              "common_finite_exact_time_station_depth_keys":len(set(station_cells[a])&set(station_cells[b]))})
    def c(key):return station_cells["DMMEM_BELICH_"+key]
    nutrient_names=["DMMEM_BELICH_"+key for key in ("DIN","NO3","NO2","NH4","NPR","PO4")]
    require(all(np.allclose(station_coords[a][c],station_coords[b][c],atol=1e-5,rtol=0)
                for a,b in combinations(nutrient_names,2) for c in station_coords[a]),
            "nutrient station coordinates differ")
    # Pair screen counts matching labels only, not a permission to join products.
    formulas={
       "DIN_vs_NO3_NO2_NH4_sum_screen_not_confirmed_producer_formula":
          compare_formula(c("DIN"),[c("NO3"),c("NO2"),c("NH4")],lambda a,b,c:a+b+c),
       "NPR_vs_DIN_div_PO4_documented_definition_screen":
          compare_formula(c("NPR"),[c("DIN"),c("PO4")],lambda a,b:a/b if b!=0 else None),
    }
    return {"reviewed_on":"2026-12-31","doi":DOI,"scope":"Pinned archive internal screening only; not an independent upstream match or publication gate.",
            "summary":{"total_members":len(records),"fixed_station_members":len(station_cells),"satellite_members":len(records)-len(station_cells),
                       "station_pair_coordinate_agreements":sum(p["coordinates_agree_within_1e_5_degrees"] for p in station_pairs),
                       "station_pair_comparisons":len(station_pairs),
                       "independently_matched_members":0,"missing_flagged_good":sum(x["missing_flagged_good"] for x in records),
                       "finite_flagged_missing":sum(x["finite_flagged_missing"] for x in records)},
            "members":records,"station_pair_key_screen":station_pairs,"formula_screens":formulas,
            "original_payload_obtained":False,"production_approved":False}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-dir",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    args.output.write_text(json.dumps(audit(args.archive_dir),indent=2,ensure_ascii=False)+"\n")

if __name__=="__main__":
    main()
