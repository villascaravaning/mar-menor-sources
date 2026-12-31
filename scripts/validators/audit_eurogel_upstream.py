"""Audit all pinned EUROGEL members, source depth and the official water polygon.

Outputs aggregate checks only; keep water-body, inlet, nominal depth and bottom
products separate. No thresholds applied as scientific approval, no correction.
"""
import argparse
from datetime import datetime, timedelta
from itertools import combinations
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile
import numpy as np
from .audit_decomar_upstream import station_coordinates, mask_counts, compare_coordinates
from .audit_historical_geography import load_geometry, srs, classify, osr, ogr
from .netcdf_read import read
from .validate_sources import require

ROOT = Path(__file__).resolve().parents[2]
EPOCH = datetime(1970,1,1)
MANIFEST = ROOT / "metadata/zenodo-25014052-validation.json"


def times_and_depth(v,codes):
    t=v["time"]
    require(t["dimensions"]==["time"] and t["attrs"].get("units")=="days since 1970-01-01 00:00:00"
            and t["attrs"].get("calendar")=="standard","unexpected time metadata")
    seconds=t["data"]*86400
    require(np.isfinite(seconds).all() and np.all(np.abs(seconds-np.rint(seconds))<=1e-4)
            and np.all(np.diff(seconds)>0),"invalid or duplicate time labels")
    ts=np.rint(seconds).astype(np.int64)
    depth=v.get("depth");bottom=v.get("station_bottom_depth")
    if depth is None:
        require(bottom is None,"unexpected bottom metadata without depth axis")
        return ts,None,None
    require(depth["dimensions"]==["depth"] and depth["attrs"].get("units") in ("m","meters")
            and depth["attrs"].get("positive")=="down","unexpected nominal depth metadata")
    ds=depth["data"]
    require(np.isfinite(ds).all() and np.all(ds>=0) and np.all(np.diff(ds)>0),"invalid depth axis")
    require(bottom is not None and bottom["dimensions"]==["station_name"] and bottom["shape"]==(len(codes),)
            and bottom["attrs"].get("units") in ("m","meters"),"invalid station-bottom metadata")
    bs=bottom["data"]
    require(np.isfinite(bs).all() and np.all(bs>0),"nonpositive/unknown bottom metadata")
    return ts,ds,bs


def spatial_mask(status,shape):
    require(len(shape) in (2,3) and len(status)==shape[1],"geographic axis mismatch")
    require(set(status)<= {"inside","outside","boundary"},"unknown polygon class")
    return np.broadcast_to(np.array(status).reshape((1,len(status))+(1,)*(len(shape)-2)),shape)


def bottom_overlap(profile,bottom,ds,bs):
    """Count potential overlapping records at identical nominal depths; never merge."""
    require(profile.ndim==3 and bottom.shape==profile.shape[:2] and
            len(ds)==profile.shape[2] and len(bs)==profile.shape[1],"bottom/profile shape mismatch")
    valid=np.isfinite(profile);bv=np.isfinite(bottom)
    same=np.isclose(ds[None,:],bs[:,None],rtol=0,atol=1e-6)
    require(np.all(same.sum(axis=1)<=1),"ambiguous nominal bottom")
    common=valid & bv[:,:,None] & same[None,:,:]
    match=common & np.isclose(profile,bottom[:,:,None],rtol=1e-6,atol=1e-6)
    deepest=np.where(valid,np.arange(len(ds)),-1).max(axis=2)
    deepest_val=np.take_along_axis(profile,np.maximum(deepest,0)[:,:,None],axis=2)[:,:,0]
    has_profile=deepest>=0
    both=bv&has_profile
    deepest_equals=both & np.isclose(deepest_val,bottom,rtol=1e-6,atol=1e-6)
    return {"stations_with_exact_nominal_bottom_on_profile_axis":int(same.any(axis=1).sum()),
            "finite_bottom_with_any_finite_profile":int(both.sum()),
            "finite_bottom_without_finite_profile":int((bv&~has_profile).sum()),
            "missing_bottom_with_finite_profile":int((~bv&has_profile).sum()),
            "same_nominal_time_station_depth_common_finite":int(common.sum()),
            "same_nominal_time_station_depth_strict_numeric_match":int(match.sum()),
            "bottom_matches_deepest_finite_profile_numeric_only":int(deepest_equals.sum()),
            "bottom_matches_deepest_profile_with_different_nominal_depth":int((deepest_equals &
                ~np.isclose(ds[np.maximum(deepest,0)],bs[None,:],rtol=0,atol=1e-6)).sum())}


def array_summary(m,q,ts,codes,geo,ds,bs):
    dims=m["dimensions"]
    if dims==["time","station_name","depth"]:
        require(ds is not None and m["shape"]==(len(ts),len(codes),len(ds)),"profile shape mismatch")
        kind="nominal_depth_profile"
    else:
        require(dims==["time","station_name"] and m["shape"]==(len(ts),len(codes)),"station/time shape mismatch")
        kind="bottom_field" if ds is not None else "discrete_sample_depth_unspecified"
    finite,bad,counts=mask_counts(m,q)
    require(counts["missing_flagged_good"]==0 and counts["finite_flagged_missing"]==0,"unexpected QC mismatch")
    gm=spatial_mask(geo,m["shape"])
    dates=[(EPOCH+timedelta(seconds=int(t))).date().isoformat()
           for t in ts[finite.reshape(len(ts),-1).any(axis=1)]]
    require(dates,"no finite samples")
    by_geo={k:{"finite":int((finite&(gm==k)).sum()),"missing":int((~finite&(gm==k)).sum())}
            for k in ("inside","outside","boundary")}
    outside_by_code={c:int(finite[:,i,...].sum()) for i,c in enumerate(codes) if geo[i]!="inside"}
    r={"kind":kind,"dimensions":dims,"shape":list(m["shape"]),"unit":m["attrs"]["units"],
       **counts,"finite_date_span":[min(dates),max(dates)],"distinct_finite_date_labels":len(set(dates)),
       "by_polygon":by_geo,"noninside_finite_counts_by_station_code":outside_by_code,
       "negative_finite_cells":int((finite&(m["data"]<0)).sum()),
       "negative_finite_inside":int((finite&(m["data"]<0)&(gm=="inside")).sum()),
       "zero_finite_cells":int((finite&(m["data"]==0)).sum()),
       "independent_original_match":False,"production_approved":False}
    if kind=="nominal_depth_profile":
        r["finite_cells_deeper_than_declared_station_bottom"]=int((finite&
            (ds[None,None,:]>bs[None,:,None]+1e-6)).sum())
        r["profile_depth_axis_m"]=ds.tolist()
    return r


def audit(directory,geometry):
    manifest=json.loads(MANIFEST.read_text())
    selected={x["file"]:x for x in manifest["file_index"] if Path(x["file"]).name.startswith("EUROGEL_")}
    require(len(selected)==12,"EUROGEL inventory changed")
    archives={x["name"]:x for x in manifest["archives"]}
    g,meta=load_geometry(Path(geometry));trans=osr.CoordinateTransformation(srs(4326),srs(25830))
    records,internal=[],{}
    for archive in sorted({p.split("/")[0]+".zip" for p in selected}):
        f=Path(directory)/archive
        require(hashlib.sha256(f.read_bytes()).hexdigest()==archives[archive]["sha256"],"archive changed")
        with zipfile.ZipFile(f) as z,tempfile.TemporaryDirectory() as tmp:
            for path,prior in sorted(selected.items()):
                if not path.startswith(archive[:-4]+"/"):continue
                b=z.read(path);require(hashlib.sha256(b).hexdigest()==prior["sha256"],"member changed")
                p=Path(tmp)/"m.nc";p.write_bytes(b);v=read(p)["variables"]
                codes,coord=station_coordinates(v);ts,ds,bs=times_and_depth(v,codes)
                geo=[classify(g,trans,coord[c][1],coord[c][0]) for c in codes]
                noninside={}
                for c,k in zip(codes,geo):
                    if k=="inside":continue
                    la,lo=coord[c];x,y,*_=trans.TransformPoint(lo,la)
                    pt=ogr.Geometry(ogr.wkbPoint);pt.AddPoint_2D(x,y)
                    noninside[c]={"class":k,"distance_to_polygon_m_rounded":round(g.Distance(pt),2)}
                record={"member":path,"sha256":prior["sha256"],"station_count":len(codes),
                        "inside_station_count":geo.count("inside"),"outside_station_count":geo.count("outside"),
                        "boundary_station_count":geo.count("boundary"),"noninside_station_screen":noninside,
                        "time_labels":len(ts),"source_midnight_time_labels":int((ts%86400==0).sum()),
                        "largest_gap_days_between_axis_labels":float(np.max(np.diff(ts))/86400),"arrays":[]}
                arr={}
                for pr in prior["measurements"]:
                    name=pr["name"];m=v[name];q=v[name+"_qc"]
                    require(m["attrs"].get("units")==pr["units"],"unit changed")
                    r=array_summary(m,q,ts,codes,geo,ds,bs)
                    require(r["finite_cells"]==pr["nonmissing_finite_cells"] and
                            r["missing_cells"]==pr["missing_cells"],"prior mask count changed")
                    record["arrays"].append({"name":name,**r});arr[name]=m
                if ds is not None:
                    main,= [n for n in arr if not n.endswith("_at_bottom")]
                    require(len(arr)==2 and main+"_at_bottom" in arr,"bottom array missing")
                    a,bv=arr[main],arr[main+"_at_bottom"]
                    # Units differ only as equivalent oxygen mass-concentration notation.
                    require(a["attrs"]["units"]==bv["attrs"]["units"] or
                           (main=="oxygen" and a["attrs"]["units"]=="mg L-1" and bv["attrs"]["units"]=="mg/l"),
                           "bottom/profile units differ")
                    record["bottom_overlap_screen"]=bottom_overlap(a["data"],bv["data"],ds,bs)
                internal[Path(path).stem]=(coord,dict(zip(codes,bs.tolist())) if bs is not None else {},set(ts.tolist()))
                records.append(record)
    require(len(records)==12,"incomplete inventory")
    pairs=[]
    for a,b in combinations(sorted(internal),2):
        ca,ba,ta=internal[a];cb,bb,tb=internal[b]
        _,comp=compare_coordinates(ca,cb)
        common=set(ba)&set(bb)
        pairs.append({"a":a,"b":b,**comp,"common_bottom_depth_metadata_codes":len(common),
                      "bottom_depth_metadata_disagreements":sum(not np.isclose(ba[c],bb[c],atol=1e-6,rtol=0) for c in common),
                      "exact_shared_time_labels":len(ta&tb)})
    arrays=[x for r in records for x in r["arrays"]];overlaps=[r["bottom_overlap_screen"] for r in records if "bottom_overlap_screen" in r]
    require(len(arrays)==23 and len(overlaps)==11,"unexpected array inventory")
    summary={"members":len(records),"measurement_arrays":len(arrays),"profile_bottom_member_pairs":len(overlaps),
             "station_member_pairs":len(pairs),
             "station_member_pairs_with_coordinate_disagreement":sum(x["same_code_coordinate_disagreements"]>0 for x in pairs),
             "station_member_pairs_with_bottom_depth_disagreement":sum(x["bottom_depth_metadata_disagreements"]>0 for x in pairs),
             "finite_cells":sum(x["finite_cells"] for x in arrays),"missing_cells":sum(x["missing_cells"] for x in arrays),
             "finite_inside":sum(x["by_polygon"]["inside"]["finite"] for x in arrays),
             "finite_outside":sum(x["by_polygon"]["outside"]["finite"] for x in arrays),
             "finite_boundary":sum(x["by_polygon"]["boundary"]["finite"] for x in arrays),
             "outside_finite_by_station_code":{c:sum(x["noninside_finite_counts_by_station_code"].get(c,0) for x in arrays)
                                             for c in sorted({c for x in arrays for c in x["noninside_finite_counts_by_station_code"]})},
             "missing_flagged_good":sum(x["missing_flagged_good"] for x in arrays),"finite_flagged_missing":sum(x["finite_flagged_missing"] for x in arrays),
             "negative_finite_cells":sum(x["negative_finite_cells"] for x in arrays),"zero_finite_cells":sum(x["zero_finite_cells"] for x in arrays),
             "finite_profile_cells_deeper_than_declared_bottom":sum(x.get("finite_cells_deeper_than_declared_station_bottom",0) for x in arrays),
             "nominal_bottom_profile_common_numeric":sum(x["same_nominal_time_station_depth_common_finite"] for x in overlaps),
             "nominal_bottom_profile_strict_matches":sum(x["same_nominal_time_station_depth_strict_numeric_match"] for x in overlaps),
             "finite_bottom_with_any_profile":sum(x["finite_bottom_with_any_finite_profile"] for x in overlaps),
             "finite_bottom_without_profile":sum(x["finite_bottom_without_finite_profile"] for x in overlaps),
             "independently_matched_members":0}
    require(summary["finite_inside"]+summary["finite_outside"]+summary["finite_boundary"]==summary["finite_cells"],"geographic accounting mismatch")
    return {"reviewed_on":"2026-12-31","doi":manifest["version_doi"],
            "scope":"Pinned internal diagnostics and 2022–27 water-polygon screening only. No raw or derived measurement values; not actual historical shoreline or sampling-depth validation.",
            "geometry":{"water_body_id":meta["water_body_id"],"version":meta["version"],"archive_sha256":meta["archive_sha256"],"scale":meta["scale"],"calculation_crs":meta["calculation_crs"]},
            "summary":summary,"members":records,"pair_screens":pairs,"original_payload_obtained":False,"production_approved":False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-dir",required=True,type=Path)
    parser.add_argument("--geometry",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    args.output.write_text(json.dumps(audit(args.archive_dir,args.geometry),indent=2,ensure_ascii=False)+"\n")

if __name__=="__main__":main()
