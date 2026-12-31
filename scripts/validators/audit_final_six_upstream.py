"""Private-only provenance screening of IMIDA, OSMOGRASS, VENOM, CARM, CHS, SIAM.

Reads pinned local source archives; no fetching, imputation, data export, load
calculation, or production approval. Output must lie outside the repository.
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
import subprocess

import numpy as np
from .audit_comuhist_upstream import metric_distance
from .audit_decomar_upstream import mask_counts
from .audit_historical_geography import load_geometry, srs, classify, osr, siam
from .audit_hydrometeorology import axis, exact_hour_bounds, flow_scope, cross_flow, rain_screen, strings
from .audit_sat_corr_upstream import private_output
from .netcdf_read import read
from .validate_sources import require

ROOT=Path(__file__).resolve().parents[2]
EPOCH=datetime(1970,1,1)
GROUPS=("IMIDA","OSMOGRASS","VENOM","CARM","CHS","SIAM")
VENOM_PUBLISHED_FROM="2024-01-11"
VENOM_PUBLISHED_THROUGH="2025-05-15"
FLOW="water_volume_transport_in_river_channel"


def day_label(t):
    return (EPOCH+timedelta(days=float(t))).date().isoformat()


def count(mask):
    return int(np.count_nonzero(mask))


def decode_imida(q):
    require(q["dimensions"]==["name_strlen","station"],"unexpected IMIDA station axis")
    w,n=q["shape"]
    raw=np.frombuffer(q["text_bytes"],dtype=np.uint8)
    require(raw.size==w*n,"station text size")
    codes=tuple(bytes(row).decode("ascii").strip(" \0") for row in raw.reshape(w,n).T)
    require(all(codes) and len(set(codes))==n,"duplicate or empty station labels")
    return codes


def canonical_profile(m):
    """Align by named dimensions, never by flattened position."""
    dims=m["dimensions"]
    require(len(dims)==3 and set(dims)=={"time","depth","station"},"unknown IMIDA profile dimensions")
    return np.transpose(m["data"],[dims.index(d) for d in ("station","time","depth")])


def checked_coordinates(v, dim):
    for k,u in (("latitude","degrees_north"),("longitude","degrees_east")):
        require(v[k]["dimensions"]==dim and v[k]["attrs"].get("units")==u and np.isfinite(v[k]["data"]).all(),"coordinate metadata")
    la=v["latitude"]["data"];lo=v["longitude"]["data"]
    require(la.shape==lo.shape and (np.abs(la)<=90).all() and (np.abs(lo)<=180).all(),"coordinate range")
    return la,lo


def imida_screen(v,m,t,g,trans):
    codes=decode_imida(v["station_name"])
    la,lo=checked_coordinates(v,["station"])
    d=v["depth"];depth=d["data"]
    require(d["dimensions"]==["depth"] and d["attrs"].get("units")=="m" and d["attrs"].get("positive")=="down"
            and np.isfinite(depth).all() and (depth>=0).all() and (np.diff(depth)>0).all(),"unexpected depth axis")
    a=canonical_profile(m)
    require(a.shape==(len(codes),len(t),len(depth)) and la.shape==(len(codes),),"profile coordinate shape")
    f=np.isfinite(a);classes=[classify(g,trans,x,y) for x,y in zip(lo,la)]
    rec={"station_coordinates":len(codes),"station_class_counts":dict(Counter(classes)),
         "numeric_cells_by_polygon_class":{k:count(f[np.asarray(classes)==k]) for k in ("inside","boundary","outside")},
         "date_labels":len(t),"midnight_date_labels":count(t==np.floor(t)),
         "nominal_depth_levels":len(depth),"numeric_cells_at_nominal_depth_above_7m":count(f[:,:,depth>7]),
         "nominal_depth_bins_with_any_value":count(f.any(axis=(0,1))),
         "station_date_profiles_with_at_least_one_value":count(f.any(axis=2)),
         "profiles_with_depth_gaps":sum(bool(len(ix)>1 and np.any(np.diff(ix)>1)) for row in f.reshape(-1,len(depth)) for ix in [np.flatnonzero(row)]),
         "original_profile_downcast_sample_identity_verified":False}
    return rec,(codes,la.copy(),lo.copy(),t.copy(),depth.copy(),f)


def compare_profiles(a,b):
    ca,la,loa,ta,da,fa=a;cb,lb,lob,tb,db,fb=b
    axes=ca==cb and np.array_equal(la,lb) and np.array_equal(loa,lob) and np.array_equal(ta,tb) and np.array_equal(da,db)
    result={"all_named_axes_exactly_equal":bool(axes),"same_observation_identity_verified":False}
    if axes:
        result.update(common_numeric_key_cells=count(fa&fb),first_only=count(fa&~fb),second_only=count(fb&~fa),identical_numeric_masks=bool(np.array_equal(fa,fb)))
    return result


def shared_daily_labels(ta,fa,tb,fb):
    require(ta.ndim==tb.ndim==fa.ndim==fb.ndim==1 and ta.shape==fa.shape and tb.shape==fb.shape,"daily shape")
    require((ta==np.floor(ta)).all() and (tb==np.floor(tb)).all(),"expected date/end-midnight labels")
    common,ia,ib=np.intersect1d(ta,tb,return_indices=True)
    return {"shared_date_labels":len(common),"both_finite_on_label":count(fa[ia]&fb[ib]),"only_first_finite":count(fa[ia]&~fb[ib]),"only_second_finite":count(~fa[ia]&fb[ib]),"same_sampling_event_verified":False}


def period_screen(t,finite,start,end):
    begin=(datetime.fromisoformat(start)-EPOCH).days;stop=(datetime.fromisoformat(end)-EPOCH).days+1
    return {"numeric_before_documented_start":count(finite&(t<begin)),
            "numeric_within_documented_dates":count(finite&(t>=begin)&(t<stop)),
            "numeric_after_documented_end":count(finite&(t>=stop)),
            "document_date_screen_not_automatic_error":True}


def daily_rain_screen(h,values,good,daily_records,year,station):
    """Compare complete source-calendar day intervals with separate daily export.
    No clock conversion or imputation; source dictionary/timezone remain uncertain.
    """
    require(h.shape==(len(values),2) and values.shape==good.shape and np.all(h[:,1]-h[:,0]==1) and np.all(np.diff(h[:,0])>0),"invalid rainfall grid")
    rows={}
    for r in daily_records:
        require(r["EST"].strip()==station,"nonmatching station")
        d=datetime.strptime(r["FECHA"].strip(),"%d/%m/%y")
        require(d.year==year and d.date() not in rows,"duplicate/out-of-year daily label")
        x=float(r["PREC"].strip())
        require(np.isfinite(x) and x>=0,"unexpected daily precipitation encoding")
        rows[d.date()]=x
    pairs=[]
    for d,reported in sorted(rows.items()):
        start=(datetime.combine(d,datetime.min.time())-EPOCH).days*24
        a,b=np.searchsorted(h[:,0],[start,start+24])
        if b-a==24 and np.array_equal(h[a:b,0],np.arange(start,start+24)) and good[a:b].all() and (values[a:b]>=0).all():
            pairs.append((float(values[a:b].sum(dtype=np.float64)),reported))
    out={"station":station,"year":year,"daily_rows":len(rows),"complete_source_calendar_days_compared":len(pairs),
         "uncompared_days":len(rows)-len(pairs),"independent_measurement_verified":False,
         "source_dictionary_daily_unit_and_interval_semantics_unresolved":True}
    if pairs:
        x,y=np.asarray(pairs).T
        out.update(strict_matches=count(np.isclose(x,y,atol=1e-6,rtol=1e-6)),
                   matches_within_0_01_mm=count(np.abs(x-y)<=0.01+1e-9),
                   mean_absolute_difference_if_both_mm=round(float(np.abs(x-y).mean()),6))
    return out


def audit(directory,geometry,siam_daily=None,siam_daily_sha256=None):
    directory=Path(directory)
    prior=json.loads((ROOT/"metadata/zenodo-25014052-validation.json").read_text())
    selected={r["file"]:r for r in prior["file_index"] if Path(r["file"]).stem.split("_")[0] in GROUPS}
    require(Counter(Path(f).stem.split("_")[0] for f in selected)=={"IMIDA":7,"OSMOGRASS":1,"VENOM":3,"CARM":4,"CHS":5,"SIAM":1},"source inventory changed")
    archives={a["name"]:a for a in prior["archives"]}
    docs={}
    for name in ("sampling_and_monitoring_locations.pdf","measurement_and_analytical_methods.xlsx"):
        e=next(x for x in prior["documentation"] if x["name"]==name)
        sha=hashlib.sha256((directory/name).read_bytes()).hexdigest()
        require(sha==e["sha256"],"source document changed");docs[name]=sha
    pdf=subprocess.check_output(["pdftotext","-layout",str(directory/"sampling_and_monitoring_locations.pdf"),"-"],text=True)
    g,meta=load_geometry(Path(geometry));trans=osr.CoordinateTransformation(srs(4326),srs(25830))
    records={};profiles={};series={};flows={};archived={};daily_check=None
    require(bool(siam_daily)==bool(siam_daily_sha256),"provide both daily export and expected hash")
    for name in sorted({f.split("/")[0]+".zip" for f in selected}):
        f=directory/name;sha=hashlib.sha256(f.read_bytes()).hexdigest();require(sha==archives[name]["sha256"],"archive changed");archived[name]=sha
        with zipfile.ZipFile(f) as z,tempfile.TemporaryDirectory() as td:
            require(z.testzip() is None,"archive CRC failed")
            for path,pinned in sorted(selected.items()):
                if not path.startswith(name[:-4]+"/"):continue
                data=z.read(path);require(hashlib.sha256(data).hexdigest()==pinned["sha256"],"member changed")
                p=Path(td)/"member.nc";p.write_bytes(data);r=read(p);v=r["variables"]
                stem=Path(path).stem;t,b,ar=axis(v)
                rec={"member":path,"sha256":pinned["sha256"],"axis":ar,"fields":{},"original_export_verified":False}
                for pm in pinned["measurements"]:
                    k=pm["name"];m=v[k];q=v[k+"_qc"]
                    require(m["attrs"].get("units")==pm["units"],"source unit changed")
                    finite,_,co=mask_counts(m,q)
                    require(co["finite_cells"]==pm["nonmissing_finite_cells"] and co["missing_cells"]==pm["missing_cells"],"prior mask count changed")
                    require(np.array_equal(finite,np.isfinite(m["data"])),"numeric mask mismatch")
                    rec["fields"][k]={"unit":pm["units"],"dimensions":m["dimensions"],**co,"negative_cells":count(finite&(m["data"]<0)),"zero_cells":count(finite&(m["data"]==0))}
                    if stem.startswith("IMIDA"):
                        rec["profile"],profiles[stem]=imida_screen(v,m,t,g,trans)
                    if m["dimensions"]==["time"]:
                        series[(stem,k)]=(t.copy(),finite.copy())
                        if stem.startswith("VENOM"):
                            rec["descriptor_period_screen"]=period_screen(t,finite,VENOM_PUBLISHED_FROM,VENOM_PUBLISHED_THROUGH)
                        if stem.startswith("OSMOGRASS"):
                            rec["source_label_dates"]=[day_label(x) for x in t]
                            rec["finite_after_2010"]=count(finite&(t>=(datetime(2011,1,1)-EPOCH).days))
                if "latitude" in v and v["latitude"]["dimensions"]==[]:
                    la,lo=checked_coordinates(v,[])
                    rec["water_polygon_class"]=classify(g,trans,float(lo),float(la))
                    if stem.startswith("VENOM"):rec["_private_coordinate"]=(float(la),float(lo))
                if stem.startswith("CHS_Albujon_FLOW"):
                    lab=stem.rsplit("_",1)[1]
                    rec["flow_arithmetic"],flows[lab]=flow_scope(v,24 if lab=="DAILY" else 1)
                if stem=="SIAM_PR":
                    rec["pdf_station_metadata_consistency"]=siam(r,pdf)
                    h=exact_hour_bounds(b,1)
                    m=v["precipitation"];good=~m["mask"]&(v["precipitation_qc"]["data"]==1)
                    rec["station_month_screens"],_=rain_screen(v,h,m["data"],good)
                    if siam_daily:
                        raw=Path(siam_daily).read_bytes()
                        require(hashlib.sha256(raw).hexdigest()==siam_daily_sha256,"daily response changed")
                        j=json.loads(raw);data=j["result"]["records"]
                        require(j.get("success") is True and j["result"]["total"]==len(data),"incomplete daily response")
                        i=strings(v["station_code"]).index("TP22")
                        daily_check=daily_rain_screen(h,m["data"][i],good[i],data,2012,"TP22")
                        daily_check["response_sha256"]=siam_daily_sha256
                records[stem]=rec
    require(len(records)==21,"missing member")
    pairs={a+" / "+b:compare_profiles(profiles[a],profiles[b]) for a,b in combinations(sorted(profiles),2)}
    cross={}
    for k,name in (("COND","conductivity"),("NO3","nitrate"),("PO4","phosphate"),("FLOW",FLOW)):
        a=series[("CARM_Albujon_"+k,name)];b=series[("CHS_Albujon_"+k+("_DAILY" if k=="FLOW" else ""),name)]
        cross[k]=shared_daily_labels(*a,*b)
    venom=[k for k in records if k.startswith("VENOM")]
    coords={k:records[k].pop("_private_coordinate") for k in venom}
    vp={}
    for a,b in combinations(venom,2):
        va=next(iter(records[a]["fields"]));vb=next(iter(records[b]["fields"]))
        ta,fa=series[(a,va)];tb,fb=series[(b,vb)]
        common,ia,ib=np.intersect1d(ta,tb,return_indices=True)
        vp[a+" / "+b]={"exact_common_time_labels":len(common),"both_finite":count(fa[ia]&fb[ib]),"coordinate_distance_m":metric_distance(trans,coords[a],coords[b]),"same_deployment_verified":False}
    summary={g:{"members":sum(k.startswith(g+"_") for k in records),
                "arrays":sum(len(r["fields"]) for k,r in records.items() if k.startswith(g+"_")),
                "finite_cells":sum(f["finite_cells"] for k,r in records.items() if k.startswith(g+"_") for f in r["fields"].values()),
                "missing_cells":sum(f["missing_cells"] for k,r in records.items() if k.startswith(g+"_") for f in r["fields"].values())} for g in GROUPS}
    return {"reviewed_on":"2026-12-31","private_diagnostic_only":True,"public_release_authorized":False,"doi":prior["version_doi"],
            "scope":"Private source-label, metadata and source-flag diagnostics; not independent sample validation or approval. No new measurement series.",
            "document_hashes":docs,"archives":archived,"water_geometry":{"water_body_id":meta["water_body_id"],"version":meta["version"],"archive_sha256":meta["archive_sha256"]},
            "summary":summary,"members":records,"imida_profile_pairs":pairs,
            "venom_label_pairs":vp,"carm_chs_same_date_only":cross,"chs_daily_hourly":cross_flow(flows["DAILY"],flows["HOURLY"]),
            "siam_2012_daily_product_comparison":daily_check,
            "independent_original_matches_verified":False,"production_approved":False}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--archive-dir",required=True,type=Path);p.add_argument("--geometry",required=True,type=Path);p.add_argument("--output",required=True,type=Path);p.add_argument("--siam-daily",type=Path);p.add_argument("--siam-daily-sha256");a=p.parse_args()
    output=private_output(a.output)
    output.write_text(json.dumps(audit(a.archive_dir,a.geometry,a.siam_daily,a.siam_daily_sha256),ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__":main()
