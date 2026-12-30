"""Offline screening of pinned rainfall, meteorology and Albujon intervals.
Output: metadata, flags and counts; optional local-only station monthly rainfall.
"""
import argparse
from collections import defaultdict
from datetime import date, datetime, timedelta
import io
import json
from pathlib import Path
import subprocess
import tempfile
import zipfile

import numpy as np
from scripts.validators.audit_nutrients import file_integrity, flag_masks
from scripts.validators.audit_temperature_salinity import ROOT, EPOCH, digest, days_range, write_private_preview
from scripts.validators.audit_historical_geography import siam
from scripts.validators.netcdf_read import read
from scripts.validators.validate_sources import require

TIME_TOL=1e-8  # days: numerical roundoff screen, not clock accuracy
FLOW="water_volume_transport_in_river_channel"
VOL="accumulated_water_volume_transport"
SCOPES={
    "Hydrology/COND/CARM_Albujon_COND.nc":("conductivity","uS cm-1","external_input_unknown_temperature_compensation"),
    "Hydrology/COND/CHS_Albujon_COND.nc":("conductivity","uS cm-1","external_input_20degC_daily_sample_mean"),
    "Hydrology/PR/IEO_PR_ANNUAL.nc":("precipitation","mm","annual_p99_not_precipitation_sum"),
    "Hydrology/PR/SIAM_PR.nc":("precipitation","mm","hourly_accumulation_station_only"),
    "Meteorology/ATM_TEMP/SMLG_ATM_TEMP.nc":("air_temperature","degree_Celsius","buoy_air_temperature_not_water"),
    "Meteorology/ATM_TEMP/VENOM_ATM_TEMP.nc":("air_temperature","degree_Celsius","harbour_air_temperature_not_water"),
    "Meteorology/RH/SMLG_RH.nc":("relative_humidity","%","buoy_air_relative_humidity"),
    "Meteorology/SLP/VENOM_SLP.nc":("air_pressure_at_sea_level","hPa","harbour_air_pressure"),
    "Meteorology/VP/SMLG_VP.nc":("water_vapor_partial_pressure","kPa","buoy_air_vapor_partial_pressure"),
    "Meteorology/WS/SMLG_WS.nc":("wind_speed","m s-1","buoy_mean_wind_speed"),
    "Meteorology/WS_MAX/SMLG_WS_MAX.nc":("max_wind_speed","m s-1","time_of_maximum_not_mean_interval_end")
}
FLOW_FILES={p:f"Hydrology/FLOW/CHS_Albujon_FLOW_{p}.nc" for p in ("DAILY","HOURLY")}

def c(a): return int(np.count_nonzero(a))
def strings(var):
    w=var["shape"][-1];raw=var["text_bytes"]
    return [raw[i:i+w].decode().strip("\x00 ") for i in range(0,len(raw),w)]
def axis(v):
    t=v["time"]["data"]; a=v["time"]["attrs"]
    require(t.ndim==1 and a.get("units")=="days since 1970-01-01 00:00:00" and
            a.get("calendar","standard") in ("standard","gregorian") and np.isfinite(t).all(),"unexpected source time axis")
    d=np.diff(t)
    require(np.all(d>0),"nonunique/unordered source time")
    r={"time_labels":len(t),"range":days_range(t,np.isfinite(t)),
       "one_hour_steps":c(np.isclose(d,1/24,atol=TIME_TOL,rtol=0)),
       "one_minute_steps":c(np.isclose(d,1/1440,atol=TIME_TOL,rtol=0)),
       "exact_hour_lattice_labels":c(np.isclose(t*24,np.rint(t*24),atol=1e-7,rtol=0))}
    b=None
    if "time_bounds" in v:
        q=v["time_bounds"];b=q["data"]
        require(a.get("bounds")=="time_bounds" and q["dimensions"]==["time","bounds"] and b.shape==(len(t),2) and
                np.isfinite(b).all() and np.all(b[:,1]>b[:,0]),"unexpected interval bounds")
        r["bounds"]={"intervals":len(b),"one_hour":c(np.isclose(b[:,1]-b[:,0],1/24,atol=TIME_TOL,rtol=0)),
                     "one_day":c(np.isclose(b[:,1]-b[:,0],1,atol=TIME_TOL,rtol=0)),
                     "end_labels":c(np.isclose(t,b[:,1],atol=TIME_TOL,rtol=0)),
                     "labels_inside_closed_bounds":c((t>=b[:,0]-TIME_TOL)&(t<=b[:,1]+TIME_TOL)),
                     "adjacent_gaps":c(b[1:,0]>b[:-1,1]+TIME_TOL),
                     "adjacent_overlaps":c(b[1:,0]<b[:-1,1]-TIME_TOL)}
    return t,b,r

def exact_hour_bounds(b,span):
    require(b is not None and np.isfinite(b).all(),"missing time bounds")
    h=np.rint(b*24).astype(np.int64)
    require(np.allclose(b*24,h,atol=1e-7,rtol=0) and np.all(h[:,1]-h[:,0]==span)
            and np.all(np.diff(h[:,0])>0),"not exact ordered hour-lattice intervals")
    return h

def field(v,name,unit):
    f=v[name];require(f["attrs"].get("units")==unit,"unit mismatch")
    good,flags=flag_masks(f,v); require(not any(flags.values()),"unexpected QC conflict")
    d=f["data"];x=d[good]
    return d,good,{"variable":name,"units":unit,"numeric":len(x),"missing":c(f["mask"]),
                   "flag_consistency":flags,"negative":c(x<0),"zero":c(x==0),
                   "humidity_outside_0_100":c((x<0)|(x>100)) if name=="relative_humidity" else None,
                   "scientific_quality_verified":False}

def month_start_hour(d):return (d-EPOCH).days*24
def next_month(d):return date(d.year+(d.month==12),1 if d.month==12 else d.month+1,1)

def monthly_rain(h,values,good,installation):
    """Only complete source-calendar months at a single station, bounds START assignment.
    No timezone conversion, no extrapolation; no station spatial averaging.
    """
    require(h.shape==(len(values),2) and good.shape==values.shape and
            np.all(h[:,1]-h[:,0]==1) and np.all(np.diff(h[:,0])>0),"invalid hourly intervals")
    if len(h)==0:return [],{"complete":0,"incomplete":0,"partial_boundary":0}
    d=(EPOCH+timedelta(days=int(h[0,0]//24))).replace(day=1)
    records=[];stat={"complete":0,"incomplete":0,"partial_boundary":0}
    while month_start_hour(d)<int(h[-1,1]):
        nxt=next_month(d); start,end=month_start_hour(d),month_start_hour(nxt)
        if end<=month_start_hour(installation):d=nxt;continue
        if start<month_start_hour(installation) or start<h[0,0] or end>h[-1,1]:
            stat["partial_boundary"]+=1;d=nxt;continue
        a,b=np.searchsorted(h[:,0],[start,end])
        expected=end-start
        if b-a!=expected or not np.array_equal(h[a:b,0],np.arange(start,end)) or not np.all(good[a:b]) or np.any(values[a:b]<0):
            stat["incomplete"]+=1
        else:
            stat["complete"]+=1
            records.append({"month":d.isoformat()[:7],"hour_count":expected,"precipitation_sum_mm":float(np.sum(values[a:b],dtype=np.float64))})
        d=nxt
    return records,stat

def rain_screen(v,h,values,good):
    codes=strings(v["station_code"]);install=[datetime.strptime(s,"%d/%m/%Y").date() for s in strings(v["installation_date"])]
    flags=v["catchment"]["data"]
    require(values.shape==(len(codes),len(h)) and len(codes)==len(install)==len(flags)==17 and
            np.all(np.isin(flags,[0,1])),"station dimensions changed")
    result=[];products=[]
    for i,code in enumerate(codes):
        pre=c(good[i]&(h[:,0]<month_start_hour(install[i])))
        require(pre==0,"numeric rainfall before documented installation")
        # No negative cell replaced by zero; fail any whole-month screen containing it.
        rec,counts=monthly_rain(h,values[i],good[i],install[i])
        result.append({"station_code":code,"source_catchment_flag":int(flags[i]),"installation":install[i].isoformat(),
                       "numeric_hours":c(good[i]),"missing_hours":c(~good[i]),"zero_hours":c(good[i]&(values[i]==0)),
                       "numeric_before_installation":pre,"month_coverage":counts,
                       "candidate_months":len(rec) if flags[i] else 0,
                       "candidate_first_month":rec[0]["month"] if rec and flags[i] else None,
                       "candidate_last_month":rec[-1]["month"] if rec and flags[i] else None})
        if flags[i]:products.append({"station_code":code,"records":rec})
    return result,products

def matches(expected,observed):
    return {"pairs":len(expected),"matches_by_relative_tolerance":{str(x):c(np.isclose(expected,observed,rtol=x,atol=1e-6))
               for x in (1e-6,0.001,0.01,0.05,0.1)},"absolute_tolerance":1e-6,"not_scientific_validation":True}

def flow_scope(v,span):
    t,b,ar=axis(v);h=exact_hour_bounds(b,span)
    require(np.allclose(t*24,h[:,1],atol=1e-7,rtol=0),"not end labelled")
    f,fg,fr=field(v,FLOW,"m3 s-1");w,wg,wr=field(v,VOL,"m3")
    require(v[FLOW]["attrs"].get("cell_methods")=="time: mean" and v[VOL]["attrs"].get("cell_methods")=="time: sum","methods changed")
    both=fg&wg
    return {"axis":ar,"fields":[fr,wr],"within_resolution_arithmetic":matches(f[both]*span*3600,w[both]),
            "only_flow":c(fg&~wg),"only_volume":c(wg&~fg)},(h,f,w,fg,wg)

def cross_flow(daily,hourly):
    bd,fd,vd,fgd,vgd=daily;bh,fh,vh,fgh,vgh=hourly
    lookup={int(end):i for i,end in enumerate(bh[:,1])}
    out={}
    for mode,d,hr,dgood,hgood in (("mean_flow",fd,fh,fgd,fgh),("sum_volume",vd,vh,vgd,vgh)):
        e=[];o=[]
        for i,(start,end) in enumerate(bd):
            require(end-start==24,"non-daily interval")
            ix=[lookup.get(a) for a in range(int(start)+1,int(end)+1)]
            if dgood[i] and None not in ix and np.all(hgood[ix]):
                require(np.array_equal(bh[ix,0],np.arange(start,end)),"hour bounds mismatch")
                e.append(np.mean(hr[ix]) if mode=="mean_flow" else np.sum(hr[ix]));o.append(d[i])
        out[mode]=matches(np.array(e),np.array(o))
    return out

def run(directory,preview=None):
    reg=json.loads((ROOT/"data/kilderegister.json").read_text())
    src=next(s for s in reg["sources"] if s["source_id"]=="historical-integrated-24086446")
    inv={x["name"]:x for x in src["source_file_inventory"]}
    prior=json.loads((ROOT/"metadata/zenodo-25014052-validation.json").read_text())
    index={x["file"]:x for x in prior["file_index"]}
    loc=file_integrity(directory,inv,"sampling_and_monitoring_locations.pdf")
    methods=file_integrity(directory,inv,"measurement_and_analytical_methods.xlsx")
    pdf=subprocess.check_output(["pdftotext","-layout",str(directory/"sampling_and_monitoring_locations.pdf"),"-"],text=True)
    results=[];products=None;stations=None;geo=None;flows={};axes={};archives={}
    expected=set(SCOPES)|set(FLOW_FILES.values())
    for archive in ("Hydrology.zip","Meteorology.zip"):
        raw=file_integrity(directory,inv,archive);archives[archive]=digest(raw)
        with zipfile.ZipFile(io.BytesIO(raw)) as z,tempfile.TemporaryDirectory() as td:
            require(z.testzip() is None,"archive CRC problem")
            for n in sorted(set(z.namelist())&expected):
                b=z.read(n);require(digest(b)==index[n]["sha256"],"member changed")
                p=Path(td)/"candidate.nc";p.write_bytes(b);f=read(p);v=f["variables"]
                if n in FLOW_FILES.values():
                    label=next(k for k,a in FLOW_FILES.items() if a==n)
                    r,flows[label]=flow_scope(v,24 if label=="DAILY" else 1)
                    results.append({"file":n,"sha256":digest(b),"scope":"external_albujon_gauge_rechecked_not_lagoon_input",**r});continue
                name,unit,scope=SCOPES[n];t,bounds,ar=axis(v);values,good,fr=field(v,name,unit)
                results.append({"file":n,"sha256":digest(b),"scope":scope,"axis":ar,"fields":[fr]})
                if n.startswith("Meteorology/"):axes[n.split("/")[-1]]=(t,good.flatten())
                if "SIAM_PR" in n:
                    geo=siam(f,pdf);h=exact_hour_bounds(bounds,1)
                    require(np.allclose(t*24,h[:,1],atol=1e-7,rtol=0) and np.all(h[1:,0]==h[:-1,1]),"rain time grid not continuous")
                    require(v[name]["attrs"].get("cell_methods")=="time: sum","rain not accumulation")
                    stations,products=rain_screen(v,h,values,good)
    require(len(results)==len(expected) and set(flows)==set(FLOW_FILES) and products is not None and len(axes)==7,"incomplete audit")
    if preview:
        write_private_preview(preview,{"status":"private_candidate_not_approved","source_doi":"10.5281/zenodo.25014052",
         "product":"SIAM station calendar-month precipitation totals from complete source-hour intervals; timezone unconfirmed, source catchment flags provisional","stations":products})
    a=axes["SMLG_ATM_TEMP.nc"][0];ven1,ven2=axes["VENOM_ATM_TEMP.nc"],axes["VENOM_SLP.nc"]
    return {"source_doi":"10.5281/zenodo.25014052","archive_sha256":archives,"location_pdf_sha256":digest(loc),"methods_sha256":digest(methods),
            "files":results,"rain_station_documentation":geo,"rain_stations":stations,
            "private_candidate_summary":{"stations":len(products),"complete_station_months":sum(len(p["records"]) for p in products),
                                         "hourly_inputs":sum(r["hour_count"] for p in products for r in p["records"]),"private_preview_written":preview is not None},
            "daily_hourly_flow_comparison":cross_flow(flows["DAILY"],flows["HOURLY"]),
            "meteorological_time_comparison":{"SMLG_exact_labels_with_air_temperature":{n:len(np.intersect1d(a,axes[n][0]))
                 for n in ("SMLG_RH.nc","SMLG_VP.nc","SMLG_WS.nc","SMLG_WS_MAX.nc")},
                 "VENOM_exact_common_time_axis":bool(np.array_equal(ven1[0],ven2[0])),
                 "VENOM_exact_common_numeric_mask":bool(np.array_equal(ven1[1],ven2[1]))},
            "scope_notes":"Source time grid, not verified UTC or physical duration on DST boundaries. Complete encoded calendar months only; no catchment spatial average. No automatic flow substitution, no discharge load. No measurement values retained in public diagnostics.","production_approved":False}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("directory",type=Path);p.add_argument("--private-preview",type=Path);a=p.parse_args()
    print(json.dumps(run(a.directory,a.private_preview),ensure_ascii=False,indent=2,allow_nan=False))
if __name__=="__main__":main()
