"""Diagnostic audit of the pinned CSIC SGD general workbook; no raw values exported."""
import argparse
from collections import Counter
from datetime import date, datetime
import io
import json
import math
from pathlib import Path
import subprocess
import zipfile

from scripts.validators.audit_conditional_sources import CSIC,CSIC_SHA,fetch
from scripts.validators.validate_sources import require

# The source has both oxygen percentage and oxygen concentration; do not merge.
VARIABLES=("TEMP","DO","DO_mgL","SAL","pH","COND","Turbidity","NO3","NO2","NH4","PO4")
def finite(v):return type(v) in (int,float) and math.isfinite(v)
def screen(sheet):
    rows=sheet.iter_rows(values_only=True)
    names=[v.strip() if isinstance(v,str) else "" for v in next(rows)]
    require(len(names)==len(set(names)) and all(names),"missing/duplicate workbook columns")
    require(set(("Sample_ID","Day","Lat","Lon",*VARIABLES))<=set(names),"expected workbook columns absent")
    idx={v:i for i,v in enumerate(names)}
    n=0;dates=[];ids=Counter();coords=[];missing_dates=0;missing_coords=0;invalid_coords=0;measures={k:Counter() for k in VARIABLES}
    for r in rows:
        if all(x is None for x in r):continue
        n+=1;require(len(r)==len(names),"unexpected row length")
        sid=r[idx["Sample_ID"]]
        if sid is not None and str(sid).strip():ids[str(sid)]+=1
        day=r[idx["Day"]]
        if isinstance(day,(date,datetime)):dates.append(day.date() if isinstance(day,datetime) else day)
        else:missing_dates+=1
        lat,lon=r[idx["Lat"]],r[idx["Lon"]]
        if lat is None or lon is None:missing_coords+=1
        elif finite(lat) and finite(lon) and abs(lat)<=90 and abs(lon)<=180:coords.append([lon,lat])
        else:invalid_coords+=1
        for k in VARIABLES:
            v=r[idx[k]];c=measures[k]
            if v is None or (isinstance(v,str) and not v.strip()):c["empty"]+=1
            elif finite(v):
                c["numeric"]+=1
                if v<0:c["negative"]+=1
            else:c["other_nonempty"]+=1
    require(n>0 and dates,"no dated data rows")
    return {"nonempty_data_rows":n,"column_count":len(names),"date_start":str(min(dates)),"date_end":str(max(dates)),
            "rows_without_typed_date":missing_dates,"rows_with_valid_coordinate_pair":len(coords),
            "rows_with_missing_coordinate_pair":missing_coords,"rows_with_invalid_coordinate_pair":invalid_coords,
            "sample_id_present_rows":sum(ids.values()),"repeated_sample_id_rows":sum(v-1 for v in ids.values()),
            "variable_cell_counts":{k:dict(v) for k,v in measures.items()}},coords
def geometry_screen(coords,geometry):
    # The system Python has GDAL/NumPy, the project Python has openpyxl. Coordinates
    # pass through an in-memory pipe only, and the child emits aggregate counts.
    script="""import json,sys
from pathlib import Path
from collections import Counter
from scripts.validators.audit_historical_geography import load_geometry,classify,srs,osr
g,m=load_geometry(Path(sys.argv[1]))
trans=osr.CoordinateTransformation(srs(4326),srs(25830))
points=json.load(sys.stdin)
counts=Counter(classify(g,trans,lon,lat) for lon,lat in points)
print(json.dumps({"water_body_id":m["water_body_id"],"row_classifications":dict(counts),"polygon_sha256":m["archive_sha256"],"assumption":"Numeric latitude/longitude provisionally interpreted as WGS84; datum not independently established"}))
"""
    p=subprocess.run(["/usr/bin/python3","-c",script,str(geometry)],input=json.dumps(coords),text=True,
                     capture_output=True,check=True,timeout=60)
    d=json.loads(p.stdout)
    require(sum(d["row_classifications"].values())==len(coords),"spatial classification count mismatch")
    return d
def audit(geometry):
    b,e=fetch(CSIC,"application/octet-stream");require(e["sha256"]==CSIC_SHA,"CSIC archive changed")
    from openpyxl import load_workbook
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        require(z.testzip() is None,"archive CRC failed")
        files=[x for x in z.infolist() if x.filename.lower().endswith(".xlsx")]
        require(len(files)==1 and files[0].file_size<2*1024*1024,"unexpected workbook")
        x=z.read(files[0])
    with zipfile.ZipFile(io.BytesIO(x)) as zz:
        require(len(zz.infolist())<=500 and sum(i.file_size for i in zz.infolist())<=30*1024*1024,"workbook decompression bound")
    w=load_workbook(io.BytesIO(x),read_only=True,data_only=False,keep_links=False)
    try:
        require("Data" in w.sheetnames and "Variables definition" in w.sheetnames,"expected sheets missing")
        sh=w["Data"]
        require(sh.max_row*sh.max_column<=1_000_000,"sheet extent beyond cap")
        result,coords=screen(sh)
        # Review definition rows for parameter identity without copying definitions (text).
        defs=w["Variables definition"]
        require(defs.max_row*defs.max_column<=1_000_000,"definition extent beyond cap")
        matched=set()
        for row in defs.iter_rows(values_only=True):
            for v in row:
                if isinstance(v,str) and v.strip() in VARIABLES:matched.add(v.strip())
        result["variable_definition_exact_label_matches"]=sorted(matched)
    finally:w.close()
    result["geography"]=geometry_screen(coords,geometry) if geometry else {"status":"not_tested"}
    return {"source_id":"csic-sgd-general","archive_url":CSIC,"transport":e,"result":result,
            "scope":"No measurement values, sample IDs, coordinates, or worksheet text exported. Preliminary row-level geography and quality counts only; no ingestion approval."}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--geometry",type=Path);a=p.parse_args()
    print(json.dumps(audit(a.geometry),ensure_ascii=False,indent=2))
