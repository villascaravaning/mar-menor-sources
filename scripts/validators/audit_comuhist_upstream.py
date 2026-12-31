"""Audit pinned historical IEO COMUHIST records; output only aggregate metadata.

Keep campaign, geographic identity, sampling categories and analytical fractions
distinct. No interpolation, reconstruction, measurement export, or approval.
"""
import argparse
from collections import Counter
from datetime import datetime, timedelta
from itertools import combinations
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile

import numpy as np
from .audit_decomar_upstream import station_coordinates, mask_counts, compare_coordinates
from .audit_historical_geography import load_geometry, srs, classify, osr
from .netcdf_read import read
from .validate_sources import require

ROOT = Path(__file__).resolve().parents[2]
EPOCH = datetime(1970, 1, 1)
MODERN = "Oceanography/TEMP_SW/DMMEM_BELICH_TEMP_SW.nc"

def coordinates(v):
    if "station_code" not in v:
        return station_coordinates(v)
    st = v["station_code"]
    require(st["dimensions"] == ["station","station_strlen"], "unexpected station axis")
    n,w=st["shape"]
    raw=st["text_bytes"]
    require(len(raw)==n*w, "station label length mismatch")
    codes=tuple(raw[i*w:(i+1)*w].decode("ascii").strip(" \0") for i in range(n))
    require(len(set(codes))==n and all(codes),"duplicate or empty station code")
    require(v["crs"]["attrs"].get("epsg_code")=="EPSG:4326","CRS changed")
    for k,u in (("latitude","degrees_north"),("longitude","degrees_east")):
        require(v[k]["dimensions"]==["station"] and v[k]["shape"]==(n,)
                and v[k]["attrs"]["units"]==u and np.isfinite(v[k]["data"]).all(),"coordinate axis")
    return codes, {c:(float(la),float(lo)) for c,la,lo in zip(codes,v["latitude"]["data"],v["longitude"]["data"])}

def times(v):
    t=v["time"]
    require(t["dimensions"]==["time"] and t["attrs"].get("units")=="days since 1970-01-01 00:00:00"
            and t["attrs"].get("calendar")=="standard","time metadata")
    s=t["data"]*86400
    require(np.isfinite(s).all() and np.all(np.abs(s-np.rint(s))<=1e-4)
            and np.all(np.diff(s)>0),"duplicate, unordered or invalid time")
    return np.rint(s).astype(np.int64)

def vertical(v,m,group,nt,nst):
    if group==2:
        l,d=v["level"],v["depth"]
        require(m["dimensions"]==["time","station_name","level"] and m["shape"]==(nt,nst,3)
                and l["dimensions"]==["level"] and np.array_equal(l["data"],[0,1,2])
                and l["attrs"].get("units")=="1" and d["attrs"].get("units")=="m"
                and d["attrs"].get("positive")=="down"
                and d["dimensions"]==m["dimensions"] and d["shape"]==m["shape"],"relative-level axis")
        levels=("surface","mid-water","bottom");depth=d["data"]
        result={"vertical_kind":"source_reported_sample_depth_by_date_station_level",
                "missing_depth_cells":int((~np.isfinite(depth)).sum()),
                "negative_depth_cells":int((depth<0).sum()),
                "nonzero_finite_surface_depths":int((np.isfinite(depth[:,:,0])&(depth[:,:,0]!=0)).sum()),
                "nonincreasing_finite_adjacent_depth_pairs":int((np.isfinite(depth[:,:,:-1])&np.isfinite(depth[:,:,1:])&(np.diff(depth,axis=2)<=0)).sum())}
        return levels,depth,result
    if "vertical_position" in v:
        l=v["vertical_position"]
        require(group==1 and m["dimensions"]==["time","station","vertical_position"]
                and l["attrs"].get("units")=="1" and np.array_equal(l["data"],[0,1])
                and m["shape"]==(nt,nst,2),"categorical vertical axis")
        lab=v["vertical_position_label"]
        require(lab["dimensions"]==["vertical_position","vertical_position_strlen"] and lab["shape"]==(2,10)
                and tuple(lab["text_bytes"][i*10:(i+1)*10].decode().strip() for i in range(2))==("superficie","fondo"),"category labels")
        kind="categorical_surface_bottom_no_physical_depth"
    else:
        d=v["depth"]
        require(m["dimensions"]==["time","station_name","depth"] and m["shape"]==(nt,nst,2)
                and d["dimensions"]==["depth"] and d["attrs"].get("units")=="meters"
                and d["attrs"].get("positive")=="down" and np.array_equal(d["data"],[0,5.25])
                and "not measured depths" in d["attrs"].get("comment",""),"placeholder depth metadata")
        kind="source_placeholder_surface_bottom_not_measured_0_5.25"
    return ("surface","bottom"),None,{"vertical_kind":kind}

def keyed(arr,ts,codes,levels):
    require(arr.shape==(len(ts),len(codes),len(levels)),"key shape")
    return {(int(t),c,z):float(arr[i,j,k]) for i,t in enumerate(ts)
            for j,c in enumerate(codes) for k,z in enumerate(levels)}

def pair_counts(a,b):
    common=set(a)&set(b)
    both={k for k in common if np.isfinite(a[k]) and np.isfinite(b[k])}
    return {"shared_keys":len(common),"common_finite":len(both),
        "strict_matches":sum(bool(np.isclose(a[k],b[k],rtol=1e-6,atol=1e-6)) for k in both),
        "first_finite_second_missing":sum(bool(np.isfinite(a[k]) and not np.isfinite(b[k])) for k in common),
        "second_finite_first_missing":sum(bool(np.isfinite(b[k]) and not np.isfinite(a[k])) for k in common),
        "first_finite_keys_absent_second":sum(bool(np.isfinite(a[k])) for k in set(a)-set(b)),
        "second_finite_keys_absent_first":sum(bool(np.isfinite(b[k])) for k in set(b)-set(a))}

def date(t):
    return (EPOCH+timedelta(seconds=int(t))).date().isoformat()

def metric_distance(trans,a,b):
    x,y,*_=trans.TransformPoint(a[1],a[0]);xx,yy,*_=trans.TransformPoint(b[1],b[0])
    return round(float(np.hypot(x-xx,y-yy)),2)

def audit(directory,geometry):
    manifest=json.loads((ROOT/"metadata/zenodo-25014052-validation.json").read_text())
    selected={x["file"]:x for x in manifest["file_index"] if Path(x["file"]).name.startswith("IEO_COMUHIST_")}
    require(len(selected)==23,"inventory changed")
    modern=next(x for x in manifest["file_index"] if x["file"]==MODERN)
    archives={x["name"]:x for x in manifest["archives"]}
    g,meta=load_geometry(Path(geometry));trans=osr.CoordinateTransformation(srs(4326),srs(25830))
    records,internal=[],{}
    modern_coord=None
    for archive in sorted({p.split("/")[0]+".zip" for p in selected}):
        f=Path(directory)/archive
        require(hashlib.sha256(f.read_bytes()).hexdigest()==archives[archive]["sha256"],"archive changed")
        with zipfile.ZipFile(f) as z,tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"m.nc"
            if MODERN.startswith(archive[:-4]+"/"):
                b=z.read(MODERN);require(hashlib.sha256(b).hexdigest()==modern["sha256"],"modern member changed")
                p.write_bytes(b);_,modern_coord=station_coordinates(read(p)["variables"])
            for path,prior in sorted(selected.items()):
                if not path.startswith(archive[:-4]+"/"):continue
                b=z.read(path);require(hashlib.sha256(b).hexdigest()==prior["sha256"],"member changed")
                p.write_bytes(b);r=read(p);v=r["variables"]
                group=int(prior["dataset_id"][-1]); require(r["attrs"]["dataset_id"]==prior["dataset_id"],"dataset ID")
                pm,=prior["measurements"];name=pm["name"];m=v[name];q=v[name+"_qc"]
                require(pm["units"]==m["attrs"]["units"],"unit changed")
                codes,geo=coordinates(v);ts=times(v);level,depth,vr=vertical(v,m,group,len(ts),len(codes))
                finite,_,counts=mask_counts(m,q)
                require(counts["finite_cells"]==pm["nonmissing_finite_cells"] and counts["missing_cells"]==pm["missing_cells"],"prior mask count changed")
                geo_class={c:classify(g,trans,geo[c][1],geo[c][0]) for c in codes}
                by_geo={k:{"finite":sum(int(finite[:,j,:].sum()) for j,c in enumerate(codes) if geo_class[c]==k),
                           "missing":sum(int((~finite[:,j,:]).sum()) for j,c in enumerate(codes) if geo_class[c]==k)} for k in ("inside","outside","boundary")}
                active=ts[finite.reshape(len(ts),-1).any(axis=1)]
                require(len(active)>0,"no finite samples")
                days=[date(t) for t in active]
                record={"member":path,"sha256":prior["sha256"],"group":group,"parameter":name,"units":pm["units"],
                        "source_project_label":r["attrs"].get("project"),"shape":list(m["shape"]),
                        "station_codes":list(codes),"station_polygon_classes":geo_class,
                        **vr,**counts,"by_polygon":by_geo,"finite_date_span":[min(days),max(days)],"distinct_finite_dates":len(days),
                        "time_labels":len(ts),"source_midnight_time_labels":int((ts%86400==0).sum()),
                        "largest_label_gap_days":float(np.max(np.diff(ts))/86400),
                        "finite_by_year":dict(sorted(Counter(date(ts[i])[:4] for i in np.where(finite)[0]).items())),
                        "finite_by_vertical_category":{l:int(finite[:,:,k].sum()) for k,l in enumerate(level)},
                        "negative_finite_cells":int((finite&(m["data"]<0)).sum()),"zero_finite_cells":int((finite&(m["data"]==0)).sum()),
                        "independent_original_match":False,"production_approved":False}
                if depth is not None:
                    record["finite_measurement_missing_depth"]=int((finite&~np.isfinite(depth)).sum())
                    record["finite_depth_missing_measurement"]=int((~finite&np.isfinite(depth)).sum())
                if name=="oxygen_saturation":
                    record["finite_above_100_percent"]=int((finite&(m["data"]>100)).sum())
                if name=="diffuse_attenuation_coefficient":
                    record["complete_level_triplets"]=int(finite.all(axis=2).sum())
                    record["all_three_levels_strictly_equal"]=int((finite.all(axis=2)&np.isclose(m["data"][:,:,0],m["data"][:,:,1],rtol=1e-6,atol=1e-6)&np.isclose(m["data"][:,:,0],m["data"][:,:,2],rtol=1e-6,atol=1e-6)).sum())
                stem=Path(path).stem
                internal[stem]=(group,geo,set(ts.tolist()),keyed(m["data"],ts,codes,level),keyed(depth,ts,codes,level) if depth is not None else None)
                records.append(record)
    require(len(records)==23 and modern_coord is not None,"incomplete inventory")
    pairs=[];depth_pairs=[];depth_disagreement_keys=set()
    for a,b in combinations(sorted(internal),2):
        ga,ca,ta,_,da=internal[a];gb,cb,tb,_,db=internal[b]
        _,comp=compare_coordinates(ca,cb)
        pairs.append({"first":a,"second":b,"same_group":ga==gb,**comp,"common_time_labels":len(ta&tb)})
        if da is not None and db is not None:
            require(comp["same_code_coordinate_disagreements"]==0,"depth coordinate mismatch")
            depth_pairs.append({"first":a,"second":b,**pair_counts(da,db)})
            depth_disagreement_keys.update(k for k in set(da)&set(db) if np.isfinite(da[k]) and np.isfinite(db[k])
                                           and not np.isclose(da[k],db[k],rtol=1e-6,atol=1e-6))
    fractions=[]
    for p in ("NO2","NO3","PO4","SiO4"):
        a=internal["IEO_COMUHIST_1_"+p];b=internal["IEO_COMUHIST_1_"+p+"_OX"]
        require(compare_coordinates(a[1],b[1])[1]["same_code_coordinate_disagreements"]==0,"fraction geometry mismatch")
        x,y=a[3],b[3];both={k for k in set(x)&set(y) if np.isfinite(x[k]) and np.isfinite(y[k])}
        fractions.append({"parameter":p,**pair_counts(x,y),"post_oxidation_below_unoxidized":sum(y[k]<x[k] and not np.isclose(y[k],x[k],rtol=1e-6,atol=1e-6) for k in both)})
    representatives={group:next((c for g,c,*_ in internal.values() if g==group),{}) for group in (1,2,3)}
    modern_screen=[]
    for group,coords in representatives.items():
        _,comp=compare_coordinates(coords,modern_coord)
        modern_screen.append({"group":group,**comp,"same_code_distance_m":{c:metric_distance(trans,coords[c],modern_coord[c]) for c in sorted(set(coords)&set(modern_coord))}})
    summary={}
    for group in (1,2,3):
        rr=[r for r in records if r["group"]==group]
        summary[str(group)]={"members":len(rr),"finite_cells":sum(r["finite_cells"] for r in rr),"missing_cells":sum(r["missing_cells"] for r in rr),
                            "finite_date_span":[min(r["finite_date_span"][0] for r in rr),max(r["finite_date_span"][1] for r in rr)],
                            "finite_cells_by_year":dict(sorted(Counter({y:sum(r["finite_by_year"].get(y,0) for r in rr) for y in {y for r in rr for y in r["finite_by_year"]}}).items()))}
    totals={"members":len(records),**{k:sum(r.get(k,0) for r in records) for k in ("finite_cells","missing_cells","missing_flagged_good","finite_flagged_missing","negative_finite_cells","zero_finite_cells","finite_measurement_missing_depth","finite_depth_missing_measurement")},
            "finite_cells_by_polygon":{k:sum(r["by_polygon"][k]["finite"] for r in records) for k in ("inside","outside","boundary")},
            "member_pairs":len(pairs),"pairs_with_same_code_coordinate_disagreement":sum(p["same_code_coordinate_disagreements"]>0 for p in pairs),
            "group2_depth_pairs":len(depth_pairs),"group2_common_finite_depth_keys":sum(p["common_finite"] for p in depth_pairs),
            "group2_strict_depth_matches":sum(p["strict_matches"] for p in depth_pairs),
            "group2_distinct_depth_disagreement_keys":len(depth_disagreement_keys), "independent_original_matches":0}
    require(sum(totals["finite_cells_by_polygon"].values())==totals["finite_cells"],"geographic accounting")
    return {"reviewed_on":"2026-12-31","doi":manifest["version_doi"],"scope":"Aggregate pinned internal checks only; nominal historical categories are not physical depths. No observations, inferred alignment or approval.",
            "polygon":{"water_body_id":meta["water_body_id"],"version":meta["version"],"archive_sha256":meta["archive_sha256"],"scale":meta["scale"],"calculation_crs":"EPSG:25830"},
            "summary":totals,"groups":summary,"members":records,"station_time_pair_screens":pairs,"group2_depth_pair_screens":depth_pairs,
            "analytical_fraction_screens":fractions,"modern_coordinate_comparison":{"reference":MODERN,"sha256":modern["sha256"],"groups":modern_screen},
            "original_payload_obtained":False,"production_approved":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive-dir",required=True,type=Path)
    p.add_argument("--geometry",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    a.output.write_text(json.dumps(audit(a.archive_dir,a.geometry),ensure_ascii=False,indent=2)+"\n")

if __name__=="__main__":
    main()
