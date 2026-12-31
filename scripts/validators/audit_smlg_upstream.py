"""Cross-check every SMARTLAGOON member against the pinned original QC workbook.
Only aggregate diagnostics are written publicly. No shifted timestamps or repairs.
"""
import argparse
from datetime import datetime
import json
import math
from pathlib import Path
import tempfile
import zipfile

import numpy as np
from .audit_priority_four import ROOT, EPOCH, DOI, UPSTREAM_DOI, WORKBOOK, BLOB, sha, git_blob, time_seconds, labels, compare, summarize
from .netcdf_read import read
from .validate_sources import require

# Filename suffix: (exact workbook columns, depth axis, source unit, file unit, numerical factor)
SPECS = {
    "CHL": (("Mean_Chl_ugl",), (3,), "ug/l", "mg m-3", 1),
    "OXY": (tuple(f"O2_conc{i}_Avg" for i in (1,2,3)), (1,3,6.5), "mg/l", "mg/l", 1),
    "OXY_SAT": (tuple(f"O2_sat{i}_Avg" for i in (1,2,3)), (1,3,6.5), "Percent", "%", 1),
    "ATM_TEMP": (("Air_Temp_HS_Avg",), (), "Deg C", "degree_Celsius", 1),
    "RH": (("RelHumidity_Avg",), (), "Percent", "%", 1),
    "VP": (("Vapor_Pressure_Avg",), (), "kPa", "kPa", 1),
    "WS": (("WS_ms_Avg",), (), "meters/second", "m s-1", 1),
    "WS_MAX": (("WS_ms_Max",), (), "meters/second", "m s-1", 1),
    "COND": (tuple(f"SDI_Cond_{i}m" for i in (1,3,6)), (1,3,6), "uS/cm", "S m-1", 1e-4),
    "COND_25C": (tuple(f"SDI_TempCorrCond_{i}m" for i in (1,3,6)), (1,3,6), "uS/cm 25C", "S m-1", 1e-4),
    "SAL": (tuple(f"SDI_Salinity_{i}m" for i in (1,3,6)), (1,3,6), None, "1", 1),
    "CND_TEMP_SW": (tuple(f"SDI_Temp_{i}m" for i in (1,3,6)), (1,3,6), "Deg C", "degree_Celsius", 1),
    "DOX_TEMP_SW": (tuple(f"WTemp_C{i}_Avg" for i in (1,2,3)), (1,3,6.5), "Deg C", "degree_Celsius", 1),
    "THM_TEMP_SW": (tuple(f"ThermTemp{i}_Avg" for i in range(1,7)), (.5,1.5,2,2.5,4,5), "Deg C", "degree_Celsius", 1),
    "TURB": (("Mean_Turb_NTU",), (3,), "NTU", "1", 1),
}
V2 = {"SAL_V2": ((6,), "1"), "CND_TEMP_SW_V2": ((1,3,6), "degree_Celsius"),
      "THM_TEMP_SW_V2": ((.5,1.5,2,2.5,4,5), "degree_Celsius")}
QUARANTINE = {"OXY_SAT", "COND", "COND_25C"}

def seconds(ts):
    require(all(isinstance(t,datetime) and t.tzinfo is None and not t.microsecond for t in ts),"unexpected timestamp")
    x=np.array([int((t-EPOCH).total_seconds()) for t in ts],dtype=np.int64)
    require(len(set(x))==len(x),"duplicate source times")
    return x

def workbook(path):
    import openpyxl
    data=path.read_bytes()
    require(len(data)==9425824 and git_blob(data)==BLOB,"upstream blob changed")
    with zipfile.ZipFile(path) as z: require(z.testzip() is None,"workbook CRC failed")
    w=openpyxl.load_workbook(path,read_only=True,data_only=True)
    require(w.sheetnames==["MarMenor_Output60min"],"sheet changed")
    s=w.active
    require((s.max_row,s.max_column)==(13970,45),"workbook shape changed")
    names,units,depths=s.iter_rows(min_row=2,max_row=4,values_only=True)
    require(names[0]=="TIMESTAMP" and names[8]=="WS_ms_TMx","time columns changed")
    rows=[r for r in s.iter_rows(min_row=5,values_only=True) if any(c is not None for c in r)]
    w.close()
    require(len(rows)==13965,"row count changed")
    ts=seconds([r[0] for r in rows]); event=seconds([r[8] for r in rows])
    require(np.all(np.diff(ts)>0),"workbook timestamp order changed")
    result={}
    for key,(cols,dep,unit,_,factor) in SPECS.items():
        idx=[names.index(c) for c in cols]
        require(all(units[i]==unit for i in idx),"source unit changed")
        if dep: require(tuple(float(depths[i].strip().split()[0]) for i in idx)==dep,"source depth changed")
        require(all(r[i] is None or type(r[i]) in (float,int) and math.isfinite(r[i]) for r in rows for i in idx),"invalid workbook measurement cell")
        result[key]=np.asarray([[np.nan if r[i] is None else float(r[i])*factor for i in idx] for r in rows])
    return ts,event,result,{"file":WORKBOOK,"sha256":sha(data),"git_blob_sha1":BLOB,"doi":UPSTREAM_DOI,"version":"v1.0.1","rows":len(rows)}

def normalize(data,dims,depth):
    expected=["time","depth"] if depth else ["time"]
    require(len(dims)==len(set(dims)) and set(dims) in (set(expected),set(expected+["station"])),"unexpected dimensions")
    if "station" in dims:
        i=dims.index("station");require(data.shape[i]==1,"not singleton buoy")
        data=np.squeeze(data,axis=i);dims=[d for d in dims if d!="station"]
    require(data.ndim==len(expected),"wrong shape")
    result=np.transpose(data,[dims.index(d) for d in expected])
    return result if depth else result[:,None]

def keyed(x,sec,y,origsec):
    require(x.shape[0]==len(sec) and y.shape[0]==len(origsec) and x.shape[1]==y.shape[1],"time/depth shape changed")
    require(len(set(sec))==len(sec) and len(set(origsec))==len(origsec),"duplicate labels")
    idx={t:i for i,t in enumerate(origsec)}
    require(all(t in idx for t in sec),"unexpected label without exact upstream key")
    matched=np.array([idx[t] for t in sec])
    z=y[matched]
    res=compare(x,z)
    omitted=int(np.isfinite(y).sum()-np.isfinite(z).sum())
    a,b=np.sort(x[np.isfinite(x)]),np.sort(z[np.isfinite(z)])
    res.update(exact_common_time_labels=len(sec),upstream_time_labels_omitted=len(origsec)-len(sec),
               upstream_numeric_cells_on_omitted_labels=omitted,
               sorted_numeric_multiset_matches=int(np.isclose(a,b,rtol=1e-6,atol=1e-6).sum()) if len(a)==len(b) else None,
               order_hypotheses={f"{one}_to_{two}":compare(x,z.ravel(order=one).reshape(x.shape,order=two))
                                 for one,two in (("F","C"),("C","F"))})
    res["keyed_match_pass"]=res["missing_masks_exact"] and res["strict_matches"]==res["numeric_upstream"] and omitted==0
    return res

def audit(directory, upstream):
    reg=json.loads((ROOT/"data/kilderegister.json").read_text())
    source=next(s for s in reg["sources"] if s["source_id"]=="historical-integrated-24086446")
    inv={r["name"]:r for r in source["source_file_inventory"]}
    original=json.loads((ROOT/"metadata/zenodo-25014052-validation.json").read_text())
    index={r["file"]:r["sha256"] for r in original["file_index"] if Path(r["file"]).name.startswith("SMLG_")}
    require(len(index)==18,"SMARTLAGOON inventory changed")
    ts,event,values,wb=workbook(upstream/WORKBOOK)
    result={};private={}
    for member,digest in sorted(index.items()):
        key=Path(member).stem.removeprefix("SMLG_")
        archive=member.split("/")[0]+".zip"
        require(sha((directory/archive).read_bytes())==inv[archive]["sha256"],"archive hash changed")
        with zipfile.ZipFile(directory/archive) as z,tempfile.TemporaryDirectory() as td:
            raw=z.read(member);require(sha(raw)==digest,"member hash changed")
            p=Path(td)/"candidate.nc";p.write_bytes(raw);v=read(p)["variables"]
        f,= [a for a in v.values() if a["attrs"].get("ancillary_variables")]
        q=v[f["attrs"]["ancillary_variables"]]
        require(q["attrs"]["flag_values"]==[1.0,9.0] and q["attrs"]["flag_meanings"]=="good_value missing_value"
                and np.array_equal(q["data"]==1,~f["mask"]) and np.all(np.isin(q["data"],[1,9])),"QC flag mismatch")
        require(v["station_name"]["text_bytes"]==b"Buoy","station mismatch")
        require(v["time"]["attrs"]["units"]=="days since 1970-01-01 00:00:00" and v["time"]["attrs"]["calendar"]=="standard","time metadata changed")
        sec,error=time_seconds(v["time"]["data"])
        dep,unit=V2[key] if key in V2 else (SPECS[key][1],SPECS[key][3])
        require(f["attrs"]["units"]==unit and tuple(v.get("depth",{}).get("data",[]))==dep,"file unit or depth changed")
        x=normalize(f["data"],f["dimensions"],dep)
        require(x.shape==(len(sec),len(dep) or 1),"normalized shape mismatch")
        info={"member":member,"sha256":digest,"file_unit":unit,"depth_labels_m":dep,"source_time_count":len(sec),
              "first_source_time_label":labels(sec[:1])[0].isoformat(),"last_source_time_label":labels(sec[-1:])[0].isoformat(),
              "max_second_roundoff":error,"numeric_cells":int(np.isfinite(x).sum()),"qc_flag_mask_consistent":True}
        if key in V2:
            info.update(common_qc_workbook_timestamp_labels=len(set(ts)&set(sec)),source_time_comment=v["time"]["attrs"].get("comment"),
                        decision="unresolved_distinct_source_timebase",note="No exact upstream measurement mapping established. No time shift or merge.")
        else:
            cols,_,sourceunit,_,factor=SPECS[key]
            source_sec=event if key=="WS_MAX" else ts
            info.update(workbook_columns=cols,workbook_unit=sourceunit,unit_factor=factor,
                        workbook_time_column="WS_ms_TMx" if key=="WS_MAX" else "TIMESTAMP",
                        **keyed(x,sec,values[key],source_sec))
            require(info["keyed_match_pass"]==(key not in QUARANTINE),"comparison outcome changed")
            info["decision"]="upstream_keyed_match_private_review_only" if info["keyed_match_pass"] else "quarantine_netcdf_and_derived_candidate"
            if key in QUARANTINE:
                rows,stats=summarize(labels(source_sec),[f"{i:g} m" for i in dep],values[key])
                info["original_private_summary_counts"]=stats
                private[key]={"source_doi":UPSTREAM_DOI,"source_workbook":WORKBOOK,"source_git_blob_sha1":BLOB,
                              "workbook_columns":cols,"unit":unit,"unit_factor":factor,"records":rows}
        result[key]=info
    require(set(result)==set(SPECS)|set(V2),"missing files")
    return {"source_doi":DOI,"upstream_workbook":wb,"members":result,"member_count":18,
            "keyed_pass_count":sum(r["decision"]=="upstream_keyed_match_private_review_only" for r in result.values()),
            "quarantined_count":3,"unresolved_count":3,
            "note":"Strict tolerance 1e-6 absolute and relative; numeric multiset agreement does not imply correct time/depth association. No repairs, imputation, time-zone assignment or scientific calibration. Turbidity units NTU per file comment, salinity original unit header blank. Distinct instruments and raw vs corrected conductivity preserved.",
            "production_approved":False,"public_measurement_products_approved":0}, {"status":"private_candidate_not_approved","production_approved":False,"products":private}

def main():
    p=argparse.ArgumentParser();p.add_argument("archive_directory",type=Path);p.add_argument("upstream_directory",type=Path);p.add_argument("--private-output",type=Path);a=p.parse_args()
    info,candidate=audit(a.archive_directory,a.upstream_directory)
    if a.private_output:
        out=a.private_output.resolve()
        require(not out.is_relative_to(ROOT.resolve()) and "private" in out.parent.name.lower(),"private output forbidden in repository")
        with out.open("x",encoding="utf-8") as f:json.dump(candidate,f,indent=2,allow_nan=False);f.write("\n")
    print(json.dumps(info,indent=2,allow_nan=False))

if __name__=="__main__":main()
