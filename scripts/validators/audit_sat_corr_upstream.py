"""Audit pinned monthly satellite chlorophyll; private aggregate QA only.

Monthly coincidences with station means are not spatial, depth, time, or
independent model validation. Missing cells are never imputed.
"""
import argparse
from collections import Counter
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile

import numpy as np
from .audit_comuhist_upstream import times
from .audit_decomar_upstream import station_coordinates, mask_counts
from .audit_historical_geography import load_geometry, srs, classify, osr
from .netcdf_read import read
from .validate_sources import require

ROOT = Path(__file__).resolve().parents[2]
EPOCH = datetime(1970, 1, 1)
TARGET = "IEO_SAT_CORR_CHL"
COHORTS = ("EUROGEL_CHL", "DMMEM_BELICH_CHL", "BELICH_SAT_BELA_TS_CHL")


def labels(ts):
    return [(EPOCH + timedelta(seconds=int(t))).isoformat() for t in ts]


def monthly_axis(ts):
    ds = labels(ts)
    require(bool(ds) and all(d[8:] == "01T00:00:00" for d in ds), "expected first-day midnight month labels")
    ix = [int(d[:4])*12 + int(d[5:7]) for d in ds]
    require(all(b-a == 1 for a,b in zip(ix,ix[1:])), "month axis gap or duplicate")
    return [d[:7] for d in ds]


def monthly_station_means(months, values):
    """Private intermediates only; complete means require every chosen station."""
    require(values.ndim == 2 and values.shape[0] == len(months) and values.shape[1] > 0, "station grid shape")
    require(not np.isinf(values).any(), "infinite value")
    result = {}
    for mo in sorted(set(months)):
        a = values[np.asarray(months) == mo]
        count = np.isfinite(a).sum(axis=0)
        if count.sum() == 0:
            result[mo] = (0, None)
        elif np.all(count > 0):
            result[mo] = (len(count), float((np.nansum(a, axis=0)/count).mean()))
        else:
            result[mo] = (int((count > 0).sum()), None)
    return result


def compare(sat_months, satellite, station_months, values):
    require(len(sat_months) == len(satellite) and len(set(sat_months)) == len(sat_months), "satellite months")
    ref = monthly_station_means(station_months, values)
    shared_rows=np.isin(station_months,sat_months)
    shared_values=values[shared_rows]
    co = [(mo, float(v), *ref[mo]) for mo,v in zip(sat_months,satellite) if mo in ref]
    pairs = [(v,w) for _,v,_,w in co if np.isfinite(v) and w is not None]
    result = {
        "selected_stations": values.shape[1], "shared_month_labels": len(co),
        "negative_source_cells_in_shared_months": int((shared_values<0).sum()),
        "zero_source_cells_in_shared_months": int((shared_values==0).sum()),
        "shared_months_no_finite_station_cells": sum(n==0 for _,_,n,_ in co),
        "shared_months_partial_station_presence": sum(0<n<values.shape[1] for _,_,n,_ in co),
        "shared_months_all_stations_present": sum(n==values.shape[1] for _,_,n,_ in co),
        "complete_station_months_satellite_missing": sum(w is not None and not np.isfinite(v) for _,v,_,w in co),
        "numeric_pairs": len(pairs),
        "comparison_is_not_independent_validation": True,
    }
    if pairs:
        x,y = np.asarray(pairs).T
        delta = x-y
        result.update(
            satellite_minus_station_mean_difference_mg_m3=round(float(delta.mean()),6),
            mean_absolute_difference_mg_m3=round(float(np.abs(delta).mean()),6),
            root_mean_square_difference_mg_m3=round(float(np.sqrt(np.mean(delta**2))),6),
            pearson_r=round(float(np.corrcoef(x,y)[0,1]),6) if len(x)>1 and np.std(x)>0 and np.std(y)>0 else None,
        )
    return result


def bela_coordinates(v):
    st = v["station_name"]
    require(st["dimensions"] == ["station","unit_char_len"], "BELA station axis changed")
    n,w=st["shape"]
    raw=st["text_bytes"]
    require(len(raw)==n*w, "station label length mismatch")
    codes=tuple(raw[i*w:(i+1)*w].decode("ascii").strip(" \0") for i in range(n))
    require(len(set(codes))==n and all(codes), "duplicate or blank station codes")
    require(v["crs"]["attrs"].get("epsg_code")=="EPSG:4326", "BELA CRS changed")
    for k,u in (("latitude","degrees_north"),("longitude","degrees_east")):
        require(v[k]["dimensions"]==["station"] and v[k]["shape"]==(n,) and v[k]["attrs"].get("units")==u and np.isfinite(v[k]["data"]).all(), "invalid BELA coordinates")
    return codes, {c:(float(la),float(lo)) for c,la,lo in zip(codes,v["latitude"]["data"],v["longitude"]["data"])}


def audit(directory, geometry):
    manifest=json.loads((ROOT/"metadata/zenodo-25014052-validation.json").read_text())
    selected={Path(x["file"]).stem:x for x in manifest["file_index"] if Path(x["file"]).stem in (TARGET,*COHORTS)}
    require(set(selected)=={TARGET,*COHORTS}, "members changed")
    archive=Path(directory)/"Biogeochemical.zip"
    pinfo=next(x for x in manifest["archives"] if x["name"]==archive.name)
    require(hashlib.sha256(archive.read_bytes()).hexdigest()==pinfo["sha256"],"archive changed")
    doc=next(x for x in manifest["documentation"] if x["name"]=="measurement_and_analytical_methods.xlsx")
    require(hashlib.sha256((Path(directory)/doc["name"]).read_bytes()).hexdigest()==doc["sha256"],"method workbook changed")
    g,meta=load_geometry(Path(geometry));trans=osr.CoordinateTransformation(srs(4326),srs(25830))
    records={};internal={}
    with zipfile.ZipFile(archive) as z,tempfile.TemporaryDirectory() as tmp:
        for stem,prior in sorted(selected.items()):
            b=z.read(prior["file"])
            require(hashlib.sha256(b).hexdigest()==prior["sha256"],"member changed")
            p=Path(tmp)/"m.nc";p.write_bytes(b);r=read(p);v=r["variables"]
            m=v["chlorophyll"];q=v["chlorophyll_qc"];pm,=prior["measurements"]
            ts=times(v);ds=labels(ts);finite,_,counts=mask_counts(m,q)
            require(m["attrs"].get("units")==pm["units"]=="mg m-3","unit changed")
            require(counts["finite_cells"]==pm["nonmissing_finite_cells"] and counts["missing_cells"]==pm["missing_cells"],"prior mask count changed")
            require(counts["missing_flagged_good"]==counts["finite_flagged_missing"]==0,"flag conflict")
            vals=m["data"]
            require(np.array_equal(finite,np.isfinite(vals)),"numeric mask mismatch")
            rec={"member":prior["file"],"sha256":prior["sha256"],"unit":"mg m-3",
                 "time_axis_from":ds[0],"time_axis_through":ds[-1],"time_labels":len(ds),
                 **counts,"zero_finite_cells":int((finite&(vals==0)).sum()),
                 "negative_finite_cells":int((finite&(vals<0)).sum()),
                 "original_export_verified":False,"production_approved":False}
            if stem==TARGET:
                mm=monthly_axis(ts)
                require(m["dimensions"]==["time"] and not any(k in v for k in ("latitude","longitude","depth")) and "cell_methods" not in m["attrs"],"target scope changed")
                require("BELA" in m["attrs"].get("comment",""),"target correction metadata changed")
                low=finite&(vals<2)
                rec.update(monthly_source_labels=len(mm),missing_month_labels=[mo for mo,f in zip(mm,finite) if not f],
                           finite_cells_below_2_mg_m3=int(low.sum()),
                           below_2_before_2015=int(sum(f and mo<"2015-01" for f,mo in zip(low,mm))),
                           below_2_from_2015=int(sum(f and mo>="2015-01" for f,mo in zip(low,mm))),
                           finite_before_2015=int(sum(f and mo<"2015-01" for f,mo in zip(finite,mm))),
                           finite_from_2015=int(sum(f and mo>="2015-01" for f,mo in zip(finite,mm))),
                           source_correction_label="BELA",spatial_footprint_verified=False,spatial_weights_verified=False,
                           cell_methods_declared=False,calibration_reproduced=False)
                internal[stem]=(mm,vals)
            else:
                sat=stem.startswith("BELICH_SAT")
                codes,geo=(bela_coordinates if sat else station_coordinates)(v)
                require(m["dimensions"]==["time","station" if sat else "station_name"] and vals.shape==(len(ds),len(codes)),"station measurement axes")
                classes={c:classify(g,trans,geo[c][1],geo[c][0]) for c in codes}
                inside=[i for i,c in enumerate(codes) if classes[c]=="inside"]
                require(bool(inside),"no inside stations available")
                depth=None
                if "depth" in v:
                    d=v["depth"]
                    require(d["dimensions"]==[] and d["attrs"].get("units")=="meters" and d["attrs"].get("positive")=="down","unexpected source depth")
                    depth=float(d["data"])
                rec.update(station_count=len(codes),station_polygon_counts=dict(Counter(classes.values())),
                           finite_cells_at_inside_stations=int(finite[:,inside].sum()),nominal_depth_m=depth,
                           source_kind="derived_satellite_station_product" if sat else "in_situ_sampling",
                           actual_sample_depth_verified=False)
                internal[stem]=([d[:7] for d in ds],vals,codes,inside)
            records[stem]=rec
    mm,sat=internal[TARGET]
    comparisons={}
    for stem in COHORTS:
        months,vals,codes,inside=internal[stem]
        comparisons[stem+"_inside"]=compare(mm,sat,months,vals[:,inside])
        if stem=="DMMEM_BELICH_CHL":
            indices=[codes.index(c) for c in ("A","B","C")]
            require(set(indices)<=set(inside),"A/B/C not inside")
            comparisons[stem+"_ABC"]=compare(mm,sat,months,vals[:,indices])
            abc=vals[:,indices]
            # Sensitivity only, not source alteration or an approved quality rule.
            comparisons[stem+"_ABC_nonnegative_sensitivity"]=compare(mm,sat,months,np.where(abc<0,np.nan,abc))
    return {"reviewed_on":"2026-12-31","doi":manifest["version_doi"],
            "private_diagnostic_only":True,"public_release_authorized":False,
            "scope":"Pinned chlorophyll audit only. Monthly comparison uses an unweighted mean of each station's available readings, then an unweighted mean across chosen inside stations; only months with all chosen stations present. No area/time weighting, matched samples, fitted model, or measurement series published.",
            "geometry":{"water_body_id":meta["water_body_id"],"version":meta["version"],"archive_sha256":meta["archive_sha256"],"scale":meta["scale"],"calculation_crs":"EPSG:25830"},
            "method_workbook_sha256":doc["sha256"],"members":records,"monthly_coincidence_screens":comparisons,
            "nonnegative_sensitivity_is_not_source_repair_or_approval":True,
            "below_2_screen_is_not_rejection":True,"independent_original_matches":0,
            "original_payload_obtained":False,"production_approved":False}


def private_output(path):
    path=Path(path).resolve()
    require(path != ROOT and ROOT not in path.parents, "private audit must not be written within repository")
    require(not path.exists(), "refusing to overwrite an existing diagnostic")
    return path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive-dir",required=True,type=Path);p.add_argument("--geometry",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path);a=p.parse_args()
    output=private_output(a.output)
    output.write_text(json.dumps(audit(a.archive_dir,a.geometry),ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__":main()
