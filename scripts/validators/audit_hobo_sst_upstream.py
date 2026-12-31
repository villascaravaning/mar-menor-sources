"""Audit pinned HOBO and calibrated satellite SST metadata and same-date differences.

No new temperature series, fitted calibration, imputation, or approval. Daily
labels are not proof of equivalent observing hours, depth or spatial scope.
"""
import argparse
from collections import Counter
from datetime import datetime, timedelta
from itertools import groupby
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile

import numpy as np
from .audit_comuhist_upstream import times, metric_distance
from .audit_decomar_upstream import mask_counts, station_coordinates
from .audit_historical_geography import load_geometry, srs, classify, osr
from .netcdf_read import read
from .validate_sources import require

ROOT=Path(__file__).resolve().parents[2]
EPOCH=datetime(1970,1,1)
REFERENCE_COORD=(37.8136,-0.7844)  # Published descriptor's reference logger; not an inferred match.
MODERN="Oceanography/TEMP_SW/DMMEM_BELICH_TEMP_SW.nc"

def dates(ts):
    require(np.all(ts%86400==0) and np.all(np.diff(ts)==86400),"not contiguous source day labels")
    return [(EPOCH+timedelta(seconds=int(t))).date().isoformat() for t in ts]

def coverage(day_labels,finite):
    require(len(day_labels)==len(finite),"coverage shape")
    all_months=Counter(d[:7] for d in day_labels)
    observed=Counter(d[:7] for d,f in zip(day_labels,finite) if f)
    runs=[]
    for present,g in groupby(zip(day_labels,finite),key=lambda d:bool(d[1])):
        seq=list(g)
        if not present:runs.append({"from":seq[0][0],"through":seq[-1][0],"days":len(seq)})
    import calendar
    complete=0;incomplete=0;partial=0;no_finite_complete_months=0
    for m,count in all_months.items():
        y,mo=map(int,m.split("-"))
        if count!=calendar.monthrange(y,mo)[1]:partial+=1
        elif observed[m]==count:complete+=1
        else:
            incomplete+=1
            if not observed[m]:no_finite_complete_months+=1
    return {"days_with_finite_values":int(np.count_nonzero(finite)),
            "full_months_with_all_finite_days":complete,"full_months_with_missing_days":incomplete,
            "full_months_without_any_values":no_finite_complete_months,"partial_axis_boundary_months":partial,
            "missing_runs":runs,"longest_missing_run_days":max((r["days"] for r in runs),default=0),
            "finite_days_by_year":dict(sorted(Counter(d[:4] for d,f in zip(day_labels,finite) if f).items())),
            "axis_days_by_year":dict(sorted(Counter(d[:4] for d in day_labels).items()))}

def diagnostics(x,y):
    require(x.shape==y.shape and x.ndim==1,"paired shape")
    require(np.isfinite(x).all() and np.isfinite(y).all(),"paired data must be finite")
    if len(x)==0:return {"numeric_pairs":0}
    delta=y-x
    return {"numeric_pairs":len(x),"strict_numeric_matches":int(np.isclose(x,y,rtol=1e-6,atol=1e-6).sum()),
            "sst_minus_logger_mean_difference_degC":round(float(delta.mean()),6),
            "mean_absolute_difference_degC":round(float(np.abs(delta).mean()),6),
            "root_mean_square_difference_degC":round(float(np.sqrt(np.mean(delta**2))),6),
            "pearson_r":round(float(np.corrcoef(x,y)[0,1]),6) if len(x)>1 and np.std(x)>0 and np.std(y)>0 else None,
            "absolute_differences_above_0.5_degC":int((np.abs(delta)>0.5).sum()),
            "absolute_differences_above_1_degC":int((np.abs(delta)>1).sum()),
            "absolute_differences_above_2_degC":int((np.abs(delta)>2).sum())}

def compare_by_label(ht,h,st,s):
    require(len(ht)==len(h) and len(st)==len(s) and np.all(np.diff(ht)>0) and np.all(np.diff(st)>0),"duplicate or unordered dates")
    common,hi,si=np.intersect1d(ht,st,return_indices=True)
    hf=np.isfinite(h[hi]);sf=np.isfinite(s[si]);both=hf&sf
    labels=[(EPOCH+timedelta(seconds=int(t))).date().isoformat() for t in common[both]]
    x=h[hi][both];y=s[si][both]
    yy=np.asarray([d[:4] for d in labels]);mm=np.asarray([d[5:7] for d in labels])
    return {"shared_date_labels":len(common),"logger_missing_satellite_finite":int((~hf&sf).sum()),
            "satellite_missing_logger_finite":int((hf&~sf).sum()),"both_missing":int((~hf&~sf).sum()),
            "logger_finite_labels_outside_satellite_axis":int(np.sum(np.isfinite(h)&~np.isin(ht,st))),
            "satellite_finite_labels_outside_logger_axis":int(np.sum(np.isfinite(s)&~np.isin(st,ht))),
            **diagnostics(x,y),"by_year":{year:diagnostics(x[yy==year],y[yy==year]) for year in sorted(set(yy))},
            "by_calendar_month":{month:diagnostics(x[mm==month],y[mm==month]) for month in sorted(set(mm))},
            "distinct_month_day_labels":len(set(d[5:] for d in labels)),"leap_day_pairs":sum(d[5:]=="02-29" for d in labels),
            "independent_validation":False,"calibration_reproduced":False}

def read_scalar(v,k,units):
    a=v[k]
    require(a["dimensions"]==[] and a["shape"]==() and a["attrs"].get("units")==units and np.isfinite(a["data"]).all(),"scalar metadata")
    return float(a["data"])

def audit(directory,geometry):
    manifest=json.loads((ROOT/"metadata/zenodo-25014052-validation.json").read_text())
    selected={x["file"]:x for x in manifest["file_index"] if "IEO_HOBO_TEMP_SW_" in x["file"] or "IEO_SAT_TEMP_SW.nc" in x["file"]}
    require(len(selected)==3,"inventory changed")
    archive=Path(directory)/"Oceanography.zip";ar=next(x for x in manifest["archives"] if x["name"]==archive.name)
    require(hashlib.sha256(archive.read_bytes()).hexdigest()==ar["sha256"],"archive changed")
    g,meta=load_geometry(Path(geometry));trans=osr.CoordinateTransformation(srs(4326),srs(25830))
    records={};internal={}
    with zipfile.ZipFile(archive) as z,tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/"m.nc"
        modern=next(x for x in manifest["file_index"] if x["file"]==MODERN)
        b=z.read(MODERN);require(hashlib.sha256(b).hexdigest()==modern["sha256"],"modern member changed");p.write_bytes(b)
        mv=read(p)["variables"];_,mc=station_coordinates(mv);mt=mv["time"]
        require(mt["dimensions"]==["time"] and mt["attrs"].get("units")=="days since 1970-01-01 00:00:00","modern time metadata")
        require(np.isfinite(mt["data"]).all(),"modern missing time")
        # Date-axis comparisons only, not observation or sample-level matches.
        mdays=np.unique(np.floor(mt["data"]).astype(np.int64))
        for path,prior in sorted(selected.items()):
            b=z.read(path);require(hashlib.sha256(b).hexdigest()==prior["sha256"],"member changed");p.write_bytes(b);r=read(p);v=r["variables"]
            pm,=prior["measurements"];m=v[pm["name"]];q=v[pm["name"]+"_qc"]
            require(m["dimensions"]==["time"] and m["attrs"].get("units")=="degree_Celsius" and "cell_methods" not in m["attrs"],"unexpected source aggregation or unit")
            ts=times(v);day=dates(ts);finite,_,counts=mask_counts(m,q)
            require(counts["finite_cells"]==pm["nonmissing_finite_cells"] and counts["missing_cells"]==pm["missing_cells"],"prior mask count changed")
            rec={"member":path,"sha256":prior["sha256"],"name":pm["name"],"unit":pm["units"],"axis_from":day[0],"axis_through":day[-1],
                 "finite_from":next(d for d,f in zip(day,finite) if f),"finite_through":next(d for d,f in zip(reversed(day),reversed(finite)) if f),
                 "daily_source_labels":len(ts),"source_midnight_labels":int((ts%86400==0).sum()),"cell_methods_declared":False,
                 **counts,**coverage(day,finite),"zero_finite_cells":int((finite&(m["data"]==0)).sum()),
                 "negative_finite_cells":int((finite&(m["data"]<0)).sum()),"original_export_verified":False,"production_approved":False}
            stem=Path(path).stem;geo=None
            if "HOBO" in stem:
                require(v["crs"]["attrs"].get("epsg_code")=="EPSG:4326","CRS changed")
                geo=(read_scalar(v,"latitude","degrees_north"),read_scalar(v,"longitude","degrees_east"))
                d=read_scalar(v,"depth","meters")
                require(v["depth"]["attrs"].get("positive")=="down" and "averaged" in v["depth"]["attrs"].get("comment",""),"representative depth metadata")
                bounds=[1.5,3.] if stem.endswith("V1") else [3.,4.]
                require(d==sum(bounds)/2,"representative depth mismatch")
                rec.update(kind="in_situ_source_day_label_aggregation_unspecified",coordinate_scope="fixed_deployment_label",
                           polygon_class=classify(g,trans,geo[1],geo[0]),representative_depth_m=d,reported_depth_interval_m=bounds,
                           exact_sample_depth_known=False,
                           finite_outside_manufacturer_accuracy_range_0_to_50_degC=int((finite&((m["data"]<0)|(m["data"]>50))).sum()))
            else:
                require(not any(k in v for k in ("latitude","longitude","depth")),"unexpected satellite spatial coordinates")
                rec.update(kind="calibrated_satellite_derived_daily_sst_product",coordinate_scope="spatially_aggregated_exact_footprint_unknown",
                           spatial_mask_verified=False,calibration_reproduced=False)
            records[stem]=rec;internal[stem]=(ts,m["data"],geo)
    v1=internal["IEO_HOBO_TEMP_SW_V1"];v2=internal["IEO_HOBO_TEMP_SW_V2"];sat=internal["IEO_SAT_TEMP_SW"]
    require(v2[0][0]-v1[0][-1]==86400,"deployment axis boundary changed")
    comparison=compare_by_label(v1[0],v1[1],sat[0],sat[1])
    v2_compare=compare_by_label(v2[0],v2[1],sat[0],sat[1])
    require(v2_compare["shared_date_labels"]==0,"unexpected V2/satellite overlap")
    summary={k:sum(r[k] for r in records.values()) for k in ("daily_source_labels","finite_cells","missing_cells","missing_flagged_good","finite_flagged_missing","zero_finite_cells","negative_finite_cells")}
    summary.update(members=len(records),direct_logger_finite_cells=records["IEO_HOBO_TEMP_SW_V1"]["finite_cells"]+records["IEO_HOBO_TEMP_SW_V2"]["finite_cells"],
                   satellite_finite_cells=records["IEO_SAT_TEMP_SW"]["finite_cells"],independent_original_matches=0)
    return {"reviewed_on":"2026-12-31","doi":manifest["version_doi"],"scope":"Aggregate pinned daily-label diagnostics only; no new observation data or recalibration. Satellite is an already calibrated/derived product; overlap with calibration period is not independent skill validation.",
            "geometry":{"water_body_id":meta["water_body_id"],"version":meta["version"],"archive_sha256":meta["archive_sha256"],"scale":meta["scale"],"calculation_crs":"EPSG:25830"},
            "summary":summary,"members":records,
            "deployment_transition":{"distance_m":metric_distance(trans,v1[2],v2[2]),"last_v1_axis_label":records["IEO_HOBO_TEMP_SW_V1"]["axis_through"],"first_v2_axis_label":records["IEO_HOBO_TEMP_SW_V2"]["axis_from"],"shared_date_labels":len(np.intersect1d(v1[0],v2[0])),
                "days_without_finite_logger_value_between_last_v1_and_first_v2":int((np.min(v2[0][np.isfinite(v2[1])])-np.max(v1[0][np.isfinite(v1[1])]))//86400-1)},
            "published_reference_v1_coordinate_distance_m":metric_distance(trans,REFERENCE_COORD,v1[2]),
            "published_reference_depth_m":1.5,"published_reference_exact_export_verified":False,
            "modern_belich_comparison":{"reference":MODERN,"sha256":modern["sha256"],"v2_to_station_B_distance_m":metric_distance(trans,v2[2],mc["B"]),
                "v2_finite_date_labels_intersecting_any_modern_time_axis_day":int((np.isfinite(v2[1])&np.isin(v2[0]//86400,mdays)).sum()),
                "same_sample_identity_verified":False,"comparison_is_date_axis_only_not_station_B_measurement_match":True},
            "v1_satellite_date_label_screen":comparison,"v2_satellite_date_label_screen":v2_compare,
            "original_payload_obtained":False,"production_approved":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive-dir",required=True,type=Path);p.add_argument("--geometry",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path);a=p.parse_args()
    a.output.write_text(json.dumps(audit(a.archive_dir,a.geometry),ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__":main()
