"""Audit four priority historical products against pinned source files.
Only diagnostic counts in repository; optional private original-source products.
Run with Python, openpyxl, numpy and system libnetcdf.
"""
import argparse
import calendar
from collections import Counter, defaultdict
from datetime import datetime, timedelta
import hashlib
import json
import math
from pathlib import Path
import tempfile
import zipfile

import numpy as np
from .netcdf_read import read
from .validate_sources import require

ROOT=Path(__file__).resolve().parents[2]
EPOCH=datetime(1970,1,1)
START=datetime(2022,10,26)
DOI="10.5281/zenodo.25014052"
UPSTREAM_DOI="10.5281/zenodo.14959846"
WORKBOOK="MarMenor_60min_QC.xlsx"
BLOB="839120601add64d02b80b64ab861cbd8eaaae73d"
SPECS={
 "temperature":("Oceanography.zip","Oceanography/TEMP_SW/DMMEM_BELICH_TEMP_SW.nc","seawater_temperature","degree_Celsius"),
 "chlorophyll":("Biogeochemical.zip","Biogeochemical/CHL/DMMEM_BELICH_CHL.nc","chlorophyll","mg m-3"),
 "oxygen":("Biogeochemical.zip","Biogeochemical/OXY/SMLG_OXY.nc","oxygen","mg/l"),
 "oxygen_saturation":("Biogeochemical.zip","Biogeochemical/OXY_SAT/SMLG_OXY_SAT.nc","oxygen_saturation","%"),
}

def sha(data): return hashlib.sha256(data).hexdigest()
def git_blob(data): return hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()

def time_seconds(days):
    raw=np.asarray(days,dtype=float)*86400
    require(np.isfinite(raw).all(),"nonfinite time labels")
    rounded=np.rint(raw)
    require(np.max(np.abs(raw-rounded))<=1e-4,"source labels not second-aligned")
    require(np.all(np.diff(rounded)>0),"duplicate or unordered time labels")
    return rounded.astype(np.int64),float(np.max(np.abs(raw-rounded)))

def labels(sec):return [EPOCH+timedelta(seconds=int(t)) for t in sec]

def code_axis(v,n):
    require(v["station"]["dimensions"]==["station_name","unit_char_len"] and v["station"]["shape"]==(n,1),"unexpected station string shape")
    codes=list(v["station"]["text_bytes"].decode("ascii"))
    require(len(codes)==n and len(set(codes))==n and set(codes)==set("ABCM"),"station identifiers changed")
    require(v["crs"]["attrs"]["epsg_code"]=="EPSG:4326","no explicit WGS84")
    return codes

def summarize(ts,series,array,*,limit=None):
    """Compute actual source-label month summaries; preserve missing and no time weighting."""
    require(array.ndim==2 and array.shape==(len(ts),len(series)),"series shape mismatch")
    bins=defaultdict(list)
    for i, t in enumerate(ts):
        for j,k in enumerate(series):
            value=array[i,j]
            if np.isfinite(value):bins[(k,t.strftime("%Y-%m"))].append(float(value))
    rows=[]; affected=0
    for (k,month),values in sorted(bins.items()):
        rec={"series":k,"month":month,"sample_count":len(values),"sample_mean":math.fsum(values)/len(values)}
        if limit is not None:
            rec["above_screen_count"]=sum(v>limit for v in values)
            affected+=rec["above_screen_count"]>0
        rows.append(rec)
    return rows,{"monthly_records":len(rows),"input_samples":sum(r["sample_count"] for r in rows),
                 "single_sample_month_records":sum(r["sample_count"]==1 for r in rows),
                 "at_most_two_sample_month_records":sum(r["sample_count"]<=2 for r in rows),
                 "above_screen_affected_month_records":affected if limit is not None else None,
                 "first_month":min(r["month"] for r in rows),"last_month":max(r["month"] for r in rows)}

def compare(x,y):
    require(x.shape==y.shape,"shape mismatch")
    a,b=np.isfinite(x),np.isfinite(y); common=a&b
    return {"numeric_netcdf":int(a.sum()),"numeric_upstream":int(b.sum()),"common_numeric":int(common.sum()),
            "netcdf_only_numeric":int((a&~b).sum()),"upstream_only_numeric":int((~a&b).sum()),
            "missing_masks_exact":bool(np.array_equal(a,b)),
            "exact_numeric_matches":int((common&(x==y)).sum()),
            "strict_matches":int((common&np.isclose(x,y,rtol=1e-6,atol=1e-6)).sum())}

def parse_workbook(path):
    import openpyxl
    data=path.read_bytes()
    require(len(data)==9425824 and git_blob(data)==BLOB,"original QC workbook blob changed")
    with zipfile.ZipFile(path) as z:require(z.testzip() is None,"workbook CRC failed")
    w=openpyxl.load_workbook(path,read_only=True,data_only=True)
    require(w.sheetnames==["MarMenor_Output60min"],"sheet changed")
    s=w.active;require((s.max_row,s.max_column)==(13970,45),"workbook shape changed")
    headers=s.iter_rows(min_row=1,max_row=4,values_only=True)
    next(headers);cols=next(headers);units=next(headers);depths=next(headers)
    require(cols[0]=="TIMESTAMP" and tuple(cols[22:28])==tuple(f"O2_{typ}{n}_Avg" for typ in ("sat","conc") for n in (1,2,3)),"column labels changed")
    require(tuple(units[22:28])==("Percent",)*3+("mg/l",)*3 and tuple(depths[22:28])==("1.0 m","3.0 m","6.5 m")*2,"unit/depth headers changed")
    ts=[];values=[];blank=0
    for row in s.iter_rows(min_row=5,values_only=True):
        if row[0] is None:
            require(all(c is None for c in row),"nonempty row without timestamp")
            blank+=1;continue
        require(isinstance(row[0],datetime) and row[0].tzinfo is None,"unexpected source date type")
        require(all(c is None or type(c) in (float,int) and math.isfinite(c) for c in row[22:28]),"nonnumeric oxygen cell")
        ts.append(row[0]);values.append([float(c) if c is not None else np.nan for c in row[22:28]])
    w.close()
    require(len(ts)==13965 and blank==1 and all(a<b for a,b in zip(ts,ts[1:])),"upstream time labels changed")
    return ts,np.array(values),{"file":WORKBOOK,"bytes":len(data),"sha256":sha(data),"git_blob_sha1":BLOB,
                                "version":"v1.0.1","doi":UPSTREAM_DOI,"row_count":len(ts),"column_count":45,"blank_rows":blank,
                                "source_url":"https://github.com/SMARTLAGOON/SMLG_Buoy_Data/blob/v1.0.1/FinalBuoyData/MarMenor_60min_QC.xlsx"}

def audit(directory, private):
    register=json.loads((ROOT/"data/kilderegister.json").read_text())
    source=next(s for s in register["sources"] if s["source_id"]=="historical-integrated-24086446")
    inv={r["name"]:r for r in source["source_file_inventory"]}
    original=json.loads((ROOT/"metadata/zenodo-25014052-validation.json").read_text())
    file_sha={r["file"]:r["sha256"] for r in original["file_index"]}
    for name in ("Oceanography.zip","Biogeochemical.zip","measurement_and_analytical_methods.xlsx","sampling_and_monitoring_locations.pdf","README.txt"):
        raw=(directory/name).read_bytes();require(sha(raw)==inv[name]["sha256"],"source file hash changed")
    objects={}; results={}; draft={}
    for product,(archive,member,var,unit) in SPECS.items():
        with zipfile.ZipFile(directory/archive) as z,tempfile.TemporaryDirectory() as td:
            raw=z.read(member);require(sha(raw)==file_sha[member],"member hash changed")
            p=Path(td)/"candidate.nc";p.write_bytes(raw);v=read(p)["variables"]
        f=v[var];q=v[f["attrs"]["ancillary_variables"]]
        require(f["attrs"]["units"]==unit and q["attrs"]["flag_values"]==[1.0,9.0] and q["attrs"]["flag_meanings"]=="good_value missing_value","unit/QC semantics changed")
        require(np.array_equal(q["data"]==1,~f["mask"]) and np.all(np.isin(q["data"],[1,9])),"flag mismatch")
        require(v["time"]["attrs"]["units"]=="days since 1970-01-01 00:00:00" and v["time"]["attrs"]["calendar"]=="standard","time metadata changed")
        sec,error=time_seconds(v["time"]["data"])
        results[product]={"member":member,"member_sha256":file_sha[member],"unit":unit,"time_labels":len(sec),
                          "max_second_roundoff":error,"source_flag_consistent":True}
        objects[product]=(v,f["data"],sec)
    for product in ("temperature","chlorophyll"):
        v,arr,sec=objects[product];codes=code_axis(v,4);seq=labels(sec)
        ix=np.array([t>=START for t in seq])
        if product=="temperature":
            require(tuple(v["depth"]["data"])==(0.5,2.,4.),"temperature depths changed");arr=arr[:,:,2]
            require(not np.any(np.isfinite(arr[ix])&((arr[ix]<-3)|(arr[ix]>45))),"temperature instrument guide range failure")
        else:
            require(v["depth"]["data"].item()==4.,"chlorophyll depth changed")
            require(not np.any(np.isfinite(arr[ix])&(arr[ix]<0.05)),"chlorophyll approximate LOD check")
        rows,stats=summarize([t for i,t in enumerate(seq) if ix[i]],codes,arr[ix])
        expected=(200,99) if product=="temperature" else (198,106)
        require((stats["input_samples"],stats["monthly_records"])==expected,"previous candidate count changed")
        # Cross-check prior anonymous-slot candidate against this independently labelled recalculation.
        previous_root=private.parent
        if product=="temperature":
            old=json.loads((previous_root/"belich-temperature-candidate.json").read_text())["records"]
            value_key="sample_mean_celsius"
        else:
            old=next(x for x in json.loads((previous_root/"water-quality-candidate.json").read_text())["products"] if x["parameter"]=="chlorophyll")["records"]
            value_key="sample_mean"
        order=np.lexsort((v["longitude"]["data"],v["latitude"]["data"]))
        labels_for_slot={i+1:codes[j] for i,j in enumerate(order)}
        prior={(labels_for_slot[r["station_slot"]],r["month"]):(r["sample_count"],r[value_key]) for r in old}
        current={(r["series"],r["month"]):(r["sample_count"],r["sample_mean"]) for r in rows}
        require(prior==current,"previous BELICH private aggregate differs")
        results[product].update(stats,prior_monthly_aggregates_exact_match=len(current),station_codes=codes,explicit_wgs84=True,nominal_depth_m=4,
                                range_screen_issues=0,decision="private_historical_review_passed_publication_not_authorized",
                                caution="Source sample dates and nominal depth, no independently calibrated uncertainty, no lagoon-wide mean.")
        draft[product]={"source_doi":DOI,"member":SPECS[product][1],"member_sha256":file_sha[SPECS[product][1]],"unit":SPECS[product][3],"records":rows}
    v0,_,t0=objects["temperature"];v1,_,t1=objects["chlorophyll"]
    require(code_axis(v0,4)==code_axis(v1,4) and all(np.array_equal(v0[k]["data"],v1[k]["data"]) for k in ("latitude","longitude")),"BELICH station map differs")
    both_exact=set(t0)&set(t1);both_dates=set(t.date() for t in labels(t0))&set(t.date() for t in labels(t1))
    ts,orig,wb=parse_workbook(private/WORKBOOK)
    origsec=np.array([(t-EPOCH).total_seconds() for t in ts])
    coverage={}
    for product,cols,limit in (("oxygen",slice(3,6),16),("oxygen_saturation",slice(0,3),120)):
        v,x,sec=objects[product]
        require(np.array_equal(sec,origsec),"workbook time labels do not align")
        require(tuple(v["depth"]["data"])==(1,3,6.5) and v["station_name"]["text_bytes"]==b"Buoy","buoy/depth labels differ")
        y=orig[:,cols];c=compare(x,y)
        permutation=compare(x,y.ravel(order="F").reshape(x.shape,order="C"))
        rows,stats=summarize(ts,["1 m","3 m","6.5 m"],y,limit=limit)
        r=results[product];r.update(c,**stats,source_timestamp_alignment_count=len(ts),source_station="Buoy",
                     guide_upper_screen=limit,above_guide_screen_cells=int((y>limit).sum()),manufacturer_guide_screen_not_invalidity=True,
                     column_major_to_row_major_hypothesis=permutation,
                     decision=("upstream_verified_private_historical_review_only" if product=="oxygen" else "quarantine_netcdf_and_derived_candidate_use_original_only"),
                     caution="Unknown actual optode calibration configuration, timezone and pressure/salinity handling. Values above manufacturer default guide range are not automatically errors.")
        nominal=[]
        for row in rows:
            yr,mo=map(int,row["month"].split("-"));nominal.append(row["sample_count"]/(calendar.monthrange(yr,mo)[1]*24))
        coverage[product]={"records_under_90_percent_of_nominal_calendar_hour_count":sum(x<.9 for x in nominal),
                           "records_at_least_90_percent":sum(x>=.9 for x in nominal),
                           "coverage_is_diagnostic_not_verified_expected_intervals":True}
        draft[product]={"source_doi":UPSTREAM_DOI,"source_workbook":WORKBOOK,"source_git_blob_sha1":BLOB,"unit":SPECS[product][3],"records":rows}
    require(results["oxygen"]["strict_matches"]==39712 and results["oxygen"]["missing_masks_exact"],"oxygen no longer matches workbook")
    require(results["oxygen_saturation"]["strict_matches"]==3 and results["oxygen_saturation"]["column_major_to_row_major_hypothesis"]["strict_matches"]==39712,"saturation discrepancy changed")
    require(results["oxygen_saturation"]["column_major_to_row_major_hypothesis"]["missing_masks_exact"],"permutation hypothesis changed")
    # DO vs saturation masks match in the original; no calculated conversion or joint data repair.
    require(np.array_equal(np.isnan(orig[:,:3]),np.isnan(orig[:,3:6])),"upstream oxygen masks differ")
    info={"source_version":DOI,"upstream_workbook":wb,"results":results,
          "belich_station_codes_and_coordinate_pairs_exact_match":True,
          "belich_full_axes_common_exact_time_labels":len(both_exact),"belich_full_axes_common_source_days":len(both_dates),
          "belich_note":"Exact station identity in these two pinned files only; different times and no pairing as simultaneous samples.",
          "upstream_oxygen_and_saturation_missing_masks_match":True,"upstream_coverage_diagnostics":coverage,
          "saturation_warning":"Pinned harmonized file differs from upstream for time/depth assignment. A column-major flatten then row-major reshape reproduces the observed arrangement; cause not independently confirmed. Do not repair or use it; original QC workbook is independent source.",
          "method":"Numerical tolerance atol=rtol=1e-6, seconds compared after floating roundoff <=1e-4s. No timezone assignment, interpolation, raw values, coordinate or timeseries data in report.",
          "production_approved":False,"public_measurement_products_approved":0}
    return info,{"status":"private_candidate_not_approved","production_approved":False,"note":"Separate source-date monthly arithmetic sample means; original workbook for oxygen products; no imputation, current claims or lagoon mean. Supersedes only earlier private oxygen-saturation preview.","products":draft}

def main():
    ap=argparse.ArgumentParser();ap.add_argument("archive_directory",type=Path);ap.add_argument("upstream_directory",type=Path);ap.add_argument("--private-output",type=Path);a=ap.parse_args()
    info,draft=audit(a.archive_directory,a.upstream_directory)
    if a.private_output:
        p=a.private_output.resolve();require(not p.is_relative_to(ROOT.resolve()) and "private" in p.parent.name.lower(),"private output forbidden in repo")
        with p.open("x",encoding="utf-8") as f:json.dump(draft,f,ensure_ascii=False,indent=2,allow_nan=False);f.write("\n")
    print(json.dumps(info,ensure_ascii=False,indent=2,allow_nan=False))
if __name__=="__main__":main()
