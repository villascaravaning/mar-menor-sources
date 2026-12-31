"""Diagnose exact labelled V2 overlap against pinned original public exports.
No raw values are emitted. No time shift, aggregation, conversion or repair.
"""
import argparse
from collections import Counter
import csv
from datetime import datetime, date
import json
import math
from pathlib import Path
import tempfile
import zipfile

import numpy as np
from .audit_priority_four import ROOT, DOI, UPSTREAM_DOI, sha, git_blob, time_seconds, labels, compare
from .audit_smlg_upstream import normalize, V2, SPECS
from .netcdf_read import read
from .validate_sources import require

BOUNDARY = date(2024,6,15)
# Candidate label mappings for diagnostics only. SAL V2 uses distinct SeaBird
# CTD; no conversion from its conductivity/temperature/pressure is assumed.
COLUMNS = {"THM_TEMP_SW_V2": SPECS["THM_TEMP_SW"][0],
           "CND_TEMP_SW_V2": SPECS["CND_TEMP_SW"][0], "SAL_V2": ()}

def rows_by_time(header, rows):
    """Exclude entire malformed rows and every occurrence of ambiguous labels."""
    require(header[0]=="TIMESTAMP" and len(set(x for x in header if x))==len([x for x in header if x]),"unexpected original columns")
    seen={}; duplicates=set(); counts=Counter()
    for row in rows:
        counts["physical_rows"]+=1
        if not any(c is not None and c!="" for c in row):
            counts["blank_rows"]+=1;continue
        if len(row)!=len(header) or any(isinstance(c,str) and "\x00" in c for c in row):
            counts["malformed_rows"]+=1;continue
        try:
            t=row[0] if isinstance(row[0],datetime) else datetime.fromisoformat(row[0])
            if t.tzinfo is not None or t.microsecond:raise ValueError("unexpected time form")
        except (ValueError,TypeError):
            counts["malformed_rows"]+=1;continue
        if t in seen:duplicates.add(t);counts["extra_duplicate_rows"]+=1
        else:seen[t]=row
    for t in duplicates:del seen[t]
    require(seen,"no unique source timestamps")
    details={k:counts[k] for k in ("physical_rows","blank_rows","malformed_rows","extra_duplicate_rows")}
    details.update(ambiguous_time_labels=len(duplicates),rows_excluded_for_duplicate_labels=len(duplicates)+counts["extra_duplicate_rows"],
                   unique_usable_time_labels=len(seen),first_unique_source_label=min(seen).isoformat(),last_unique_source_label=max(seen).isoformat())
    require(details["physical_rows"]==details["blank_rows"]+details["malformed_rows"]+details["rows_excluded_for_duplicate_labels"]+len(seen),"row accounting mismatch")
    return seen,details

def val(c):
    if c is None or c in ("","NAN","NaN"):return np.nan
    require(type(c) in (str,int,float),"unexpected original numeric cell type")
    try:v=float(c)
    except ValueError:require(False,"unexpected nonnumeric measurement cell")
    require(math.isfinite(v),"unexpected nonfinite numeric value")
    return v

def overlap(ts,x,header,rows,cols):
    require(len(ts)==x.shape[0],"shape mismatch")
    ids=[i for i,t in enumerate(ts) if t in rows]
    selected=x[ids]
    out={"exact_common_time_labels":len(ids),"v2_numeric_cells_on_common_labels":int(np.isfinite(selected).sum()),
         "v2_numeric_cells_outside_common_labels":int(np.isfinite(x).sum()-np.isfinite(selected).sum()),
         "solar_or_clock_conversion_applied":False}
    if not cols or not set(cols)<=set(header):
        out["value_comparison"]="not_possible_missing_comparable_sensor_columns"
    elif not ids:
        out["value_comparison"]="not_possible_no_exact_common_labels"
    else:
        indexes=[header.index(c) for c in cols]
        y=np.array([[val(rows[ts[i]][j]) for j in indexes] for i in ids])
        out["value_comparison"]="diagnostic_different_sampling_intervals_not_equivalent"
        out["numerical_screen"]=compare(selected,y)
    return out,ids

def audit(archives,originals):
    inv=json.loads((ROOT/"metadata/smlg-v2-upstream-inventory.json").read_text())
    require(inv["version"]=="v1.0.1" and inv["source_doi"]==UPSTREAM_DOI and len(inv["files"])==9,"upstream inventory changed")
    register=json.loads((ROOT/"data/kilderegister.json").read_text())
    source=next(s for s in register["sources"] if s["source_id"]=="historical-integrated-24086446")
    archive_digest=next(r["sha256"] for r in source["source_file_inventory"] if r["name"]=="Oceanography.zip")
    ap=archives/"Oceanography.zip";require(sha(ap.read_bytes())==archive_digest,"archive hash changed")
    prior=json.loads((ROOT/"metadata/smlg-upstream-audit.json").read_text())["members"]
    data={};products={};label_sets={k:set() for k in V2}
    with zipfile.ZipFile(ap) as z:
        for k,(dep,unit) in V2.items():
            previous=prior[k];member=previous["member"];raw=z.read(member)
            require(sha(raw)==previous["sha256"],"V2 member changed")
            with tempfile.TemporaryDirectory() as td:
                p=Path(td)/"candidate.nc";p.write_bytes(raw);v=read(p)["variables"]
            f,=[x for x in v.values() if x["attrs"].get("ancillary_variables")]
            require(v["station_name"]["text_bytes"]==b"Buoy" and tuple(v["depth"]["data"])==dep and f["attrs"]["units"]==unit,"V2 axis changed")
            require(v["time"]["attrs"]["units"]=="days since 1970-01-01 00:00:00" and v["time"]["attrs"]["calendar"]=="standard" and v["time"]["attrs"].get("comment")=="Source timestamps are reported in UTC+1.","V2 time metadata changed")
            q=v[f["attrs"]["ancillary_variables"]]
            require(q["attrs"]["flag_values"]==[1.0,9.0] and np.all(np.isin(q["data"],[1,9])) and np.array_equal(q["data"]==1,~f["mask"]),"V2 source QC mask changed")
            sec,_=time_seconds(v["time"]["data"]);ts=labels(sec);x=normalize(f["data"],f["dimensions"],dep)
            numeric=np.isfinite(x);after=np.array([t.date()>BOUNDARY for t in ts]);observed=[t for t,m in zip(ts,numeric.any(axis=1)) if m]
            data[k]=(ts,x)
            products[k]={"member":member,"sha256":previous["sha256"],"unit":unit,"depth_labels_m":dep,"source_time_count":len(ts),"numeric_cells":int(numeric.sum()),
                         "first_numeric_label":min(observed).isoformat(),"last_numeric_label":max(observed).isoformat(),
                         "time_labels_after_article_end_date":int(after.sum()),"numeric_cells_after_article_end_date":int(numeric[after].sum()),
                         "source_time_comment":v["time"]["attrs"]["comment"],"previous_qc_workbook_common_labels":previous["common_qc_workbook_timestamp_labels"],
                         "decision":"unresolved_original_export_and_processing_required"}
    sources=[];meanings={}
    for info in inv["files"]:
        path=originals/(info["directory"]+"--"+info["name"]);raw=path.read_bytes()
        require(len(raw)==info["bytes"] and sha(raw)==info["sha256"] and git_blob(raw)==info["git_blob_sha1"],"original file hash changed")
        if path.suffix==".csv":
            with path.open(encoding="utf-8-sig",newline="") as fp:
                mapping={r[0]:r[1].strip() for r in csv.reader(fp) if len(r)==2}
            require(all(c in mapping for c in COLUMNS["THM_TEMP_SW_V2"]),"thermistor descriptions missing")
            meanings[info["name"]]={"file":info["name"],"thermistor_depth_description_available":True,
                                   "conductivity_temperature_6m_description_calls_6_5m":("6.5m" in mapping.get("SDI_Temp_6m",""))}
            continue
        if path.suffix==".dat":
            with path.open(encoding="utf-8-sig",newline="") as fp:
                r=csv.reader(fp);logger=next(r);header=next(r);units=next(r);methods=next(r)
                require(logger[0]=="TOA5" and len(header)==len(units)==len(methods),"unexpected logger file")
                rows,stats=rows_by_time(header,r)
        else:
            import openpyxl
            with zipfile.ZipFile(path) as z:require(z.testzip() is None,"workbook CRC failure")
            w=openpyxl.load_workbook(path,read_only=True,data_only=True)
            require(len(w.sheetnames)==1,"unexpected sheets");r=w.active.iter_rows(values_only=True)
            next(r);header=next(r);units=next(r);depths=next(r);rows,stats=rows_by_time(header,r);w.close()
            methods=[]
        info2={"directory":info["directory"],"name":info["name"],**stats,
               "contains_thermistor_columns":set(COLUMNS["THM_TEMP_SW_V2"])<=set(header),
               "contains_conductivity_temperature_columns":set(COLUMNS["CND_TEMP_SW_V2"])<=set(header),
               "sea_bird_6m_conductivity_temperature_pressure_columns":all(c in header for c in ("SB_Cond_6m","SB_Temp_6m","SB_Press_6m")),
               "sea_bird_salinity_column_found":any(isinstance(c,str) and c.startswith("SB_") and "sal" in c.lower() for c in header),
               "source_sensor_depth_header_conflict":bool(path.suffix==".xlsx" and "SB_Temp_6m" in header and depths[header.index("SB_Temp_6m")]=="3.0 m"),
               "time_zone_documented_in_timestamp_header":False,"products":{}}
        for k,(ts,x) in data.items():
            cols=COLUMNS[k]
            if cols and set(cols)<=set(header):require(all(units[header.index(c)]=="Deg C" for c in cols),"temperature unit changed")
            diag,ids=overlap(ts,x,header,rows,cols)
            info2["products"][k]=diag
            label_sets[k].update(ids)
        sources.append(info2)
    require(len(sources)==7 and len(meanings)==2,"wrong source file count")
    for k,(ts,x) in data.items():
        ids=sorted(label_sets[k]);cells=int(np.isfinite(x[ids]).sum())
        products[k].update(union_of_exact_labels_across_seven_sources=len(ids),
                           v2_numeric_cells_on_union_of_exact_labels=cells,
                           v2_numeric_cells_without_any_exact_source_label=int(np.isfinite(x).sum())-cells)
    return {"source_doi":DOI,"upstream_doi":UPSTREAM_DOI,"inventory":"metadata/smlg-v2-upstream-inventory.json",
            "source_files_hash_verified":9,"total_bytes":sum(i["bytes"] for i in inv["files"]),"article_reported_end_date":BOUNDARY.isoformat(),
            "upstream_exports":sources,"column_documentation":meanings,"products":products,
            "note":"Label-only comparisons; timezone and sampling interval equivalence unproven. A numerical mismatch with five-minute raw values is not proof of corrupted V2 values. No time shifts, quality reconstruction, aggregation or derived salinity. No measurement values retained in report.",
            "production_approved":False,"public_measurement_products_approved":0}

def main():
    p=argparse.ArgumentParser();p.add_argument("archive_directory",type=Path);p.add_argument("upstream_directory",type=Path)
    a=p.parse_args();print(json.dumps(audit(a.archive_directory,a.upstream_directory),indent=2,allow_nan=False))
if __name__=="__main__":main()
