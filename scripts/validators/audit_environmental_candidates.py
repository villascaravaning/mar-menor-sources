"""Offline diagnostic audit of pinned environmental candidates; emits no raw measurements."""
import argparse
from collections import Counter
from datetime import datetime, date, time
import hashlib
import io
import json
import math
from pathlib import Path
import subprocess
import zipfile

from scripts.validators.audit_conditional_sources import CSIC_SHA, zenodo_inventory
from scripts.validators.audit_csic_workbook import finite
from scripts.validators.validate_sources import require

CSIC_MEMBERS = {
    "Mar_Menor_SGD_general_database.xlsx": (239401, "0ee21e57b72757f948d173b7f0c5265a"),
    "README_MarMenor_SGD": (2936, "ad495e863723778da7fc9af75900b756"),
}
SEDIMENT_NAME = "Dataset_CN_Alorda-Montiel.xlsx"
SEDIMENT_SIZE = 63634
SEDIMENT_MD5 = "3f1b305cecf210ada2759caf8307d378"
VARIABLE_UNITS = {"TEMP":"ºC", "DO":"%", "DO_mgL":"mg/L", "SAL":"PSU", "pH":"pH",
                  "COND":"Conductivity (mS/cm)", "Turbidity":"NTU",
                  "NO3":"µM", "NO2":"µM", "NH4":"µM", "PO4":"µM"}
GROUPS = {"Lagoon", "Lagoon_shore", "Piezometer", "Well", "Soil", "Rambla", "Sea"}

def sha(b): return hashlib.sha256(b).hexdigest()

def inventory(raw, rid, expected):
    d=json.loads(raw)
    zenodo_inventory(raw,rid)
    require(d.get("pids",{}).get("doi",{}).get("identifier")==f"10.5281/zenodo.{rid}",
            "unexpected version DOI")
    files=d["files"]["entries"]
    require(set(files)==set(expected),"unexpected file names")
    for name,(size,md5) in expected.items():
        f=files[name]
        require(f["size"]==size and f["checksum"]=="md5:"+md5,"publisher inventory changed")
        require(f.get("access",{}).get("hidden") is False,"file access status unknown")
    return {"record_id":rid,"version_doi":f"10.5281/zenodo.{rid}","metadata_sha256":sha(raw),
            "rights_identifier":"cc-by-4.0","public_record_and_files":True,
            "source_url":f"https://zenodo.org/records/{rid}","license_url":"https://creativecommons.org/licenses/by/4.0/",
            "publisher_files":[{"name":k,"size":size,"publisher_md5":md5} for k,(size,md5) in expected.items()]}

def check_file(raw,size,md5):
    require(len(raw)==size and hashlib.md5(raw).hexdigest()==md5,"publisher MD5/size mismatch")
    return {"bytes":len(raw),"md5_verified":True,"sha256":sha(raw)}

def open_workbook(raw):
    from openpyxl import load_workbook
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(len(z.infolist())<=500 and sum(i.file_size for i in z.infolist())<=30*1024*1024,
                "workbook decompression bound")
        require(z.testzip() is None,"workbook CRC mismatch")
    return load_workbook(io.BytesIO(raw),read_only=True,data_only=False,keep_links=False)

def group(row):
    x=row["System_1"];require(isinstance(x,str) and x.strip() in GROUPS,"unreviewed water system")
    return x.strip()

def kind(value):
    if value is None or value=="":return "missing"
    if finite(value):return "numeric"
    return "non_numeric"

def coordinate(row):
    lat,lon=row["Lat"],row["Lon"]
    if not finite(lat) or not finite(lon) or abs(lat)>90 or abs(lon)>180:return None
    return (lon,lat)

def spatial_classes(rows,geometry):
    # Source dictionary specifies decimal degrees but not datum; provisional EPSG:4326.
    script="""import json,sys
from pathlib import Path
from scripts.validators.audit_historical_geography import load_geometry,classify,srs,osr
g,m=load_geometry(Path(sys.argv[1]))
trans=osr.CoordinateTransformation(srs(4326),srs(25830))
points=json.load(sys.stdin)
print(json.dumps({"water_body_id":m["water_body_id"],"geometry_sha256":m["archive_sha256"],
"classes":[classify(g,trans,*p) if p is not None else "invalid" for p in points]}))
"""
    p=subprocess.run(["/usr/bin/python3","-c",script,str(geometry)],input=json.dumps([coordinate(r) for r in rows]),
                     text=True,capture_output=True,check=True,timeout=60)
    d=json.loads(p.stdout);require(len(d["classes"])==len(rows),"spatial classification count mismatch")
    return d

def date_value(v):
    return v.date() if isinstance(v,datetime) else v if type(v) is date else None

def exact_lagoon(row,classification,require_depth=False):
    if not (row["System"]=="Lagoon" and row["System_1"]=="Lagoon" and row["Porewater_type"]=="Lagoon"
            and classification=="inside" and date_value(row["Day"]) is not None):
        return False
    return not require_depth or (finite(row["Sampling_depth"]) and row["Sampling_depth"]>=0)

def summarize(rows):
    dates=[d for r in rows if (d:=date_value(r["Day"])) is not None]
    keys=Counter((r["Station"],r["Day"],r["Time"],r["Sampling_depth"]) for r in rows)
    d={"rows":len(rows),"distinct_days":len(set(dates)),"distinct_station_labels":len({r["Station"] for r in rows}),
       "date_start":str(min(dates)) if dates else None,"date_end":str(max(dates)) if dates else None,
       "repeated_station_day_time_depth_rows":sum(n-1 for n in keys.values()),
       "typed_sampling_depth":sum(finite(r["Sampling_depth"]) and r["Sampling_depth"]>=0 for r in rows),
       "variables":{}}
    for v,u in VARIABLE_UNITS.items():
        c=Counter(kind(r[v]) for r in rows)
        numeric=[r for r in rows if finite(r[v])]
        dates_v=[date_value(r["Day"]) for r in numeric if date_value(r["Day"]) is not None]
        d["variables"][v]={"source_unit":u, "numeric":c["numeric"],"missing":c["missing"],
                           "non_numeric":c["non_numeric"], "negative":sum(r[v]<0 for r in numeric),
                           "zero":sum(r[v]==0 for r in numeric),
                           "date_start":str(min(dates_v)) if dates_v else None,
                           "date_end":str(max(dates_v)) if dates_v else None}
    return d

def csic_audit(raw,meta,geometry):
    require(sha(raw)==CSIC_SHA,"pinned CSIC ZIP differs")
    published=inventory(meta,17045205,CSIC_MEMBERS)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(set(z.namelist())==set(CSIC_MEMBERS) and z.testzip() is None,"unexpected ZIP layout/CRC")
        members={n:z.read(n) for n in CSIC_MEMBERS}
    checks={n:check_file(members[n],*s) for n,s in CSIC_MEMBERS.items()}
    w=open_workbook(members["Mar_Menor_SGD_general_database.xlsx"])
    try:
        require(set(w.sheetnames)=={"How to cite","Data","Variables definition"},"unexpected worksheet names")
        sheet=w["Data"];require(sheet.max_row*sheet.max_column<=1_000_000,"sheet extent beyond cap")
        it=iter(sheet.values);header=[s.strip() for s in next(it)]
        require(len(header)==len(set(header)) and len(header)==57,"unexpected data columns")
        rows=[dict(zip(header,r)) for r in it if any(v is not None for v in r)]
        require(len(rows)==272,"unexpected row count")
        ds=w["Variables definition"];require(ds.max_row*ds.max_column<=1_000_000,"definition extent beyond cap")
        definitions={a.strip():b.strip() if isinstance(b,str) else b for a,b,*_ in ds.values if isinstance(a,str)}
        require(all(definitions.get(v)==u for v,u in VARIABLE_UNITS.items()),"unit definition differs")
        classes=spatial_classes(rows,geometry)
        geo=classes.pop("classes")
        by_group={}
        for g in sorted(GROUPS):
            by_group[g]=dict(Counter(c for r,c in zip(rows,geo) if group(r)==g))
        strict=[r for r,c in zip(rows,geo) if exact_lagoon(r,c)]
        depth=[r for r,c in zip(rows,geo) if exact_lagoon(r,c,require_depth=True)]
        result={"all_rows":len(rows),"sample_group_by_polygon":by_group,
                "strict_inner_lagoon":summarize(strict),"strict_inner_lagoon_known_depth":summarize(depth),
                "source_lagoon_rows":sum(group(r)=="Lagoon" for r in rows),
                "scope":"Strict intersection of three source water-system labels, valid typed day and polygon interior; known-depth subset additionally requires numeric nonnegative depth. No coordinate repair, interpolation, unit conversion or duplicate collapse. Counts are rows/station labels, not independently verified sites.",
                "coordinate_datum":"unspecified in workbook; provisionally interpreted as EPSG:4326, current 2022–27 MITECO polygon",
                "quality_limit":"Numeric counts and sign/zero screens do not establish instrument calibration, detection limits, flags, sampling representativeness, or scientific approval."}
    finally:w.close()
    return {"source_id":"csic-sgd-general","archive_sha256":sha(raw),"publisher_mirror":published,"matched_file_checksums":checks,
            "geometry":classes,"result":result,"production_approved":False}

def sediment_audit(meta,raw=None):
    matched=inventory(meta,23170105,{SEDIMENT_NAME:(SEDIMENT_SIZE,SEDIMENT_MD5)})
    result={"source_id":"zenodo-sediment-carbon-23170105","publisher_inventory":matched,
            "file_endpoint":f"https://zenodo.org/api/records/23170105/files/{SEDIMENT_NAME}/content",
            "production_approved":False}
    if raw is None:
        result.update(payload_status="not_supplied",content_review="blocked; no workbook opened")
        return result
    result["file_integrity"]=check_file(raw,SEDIMENT_SIZE,SEDIMENT_MD5)
    w=open_workbook(raw)
    try:
        require(len(w.worksheets)<=30,"too many workbook tabs")
        sheets=[]
        for sh in w.worksheets:
            require(sh.max_row*sh.max_column<=1_000_000,"sheet extent beyond cap")
            counts=Counter()
            for row in sh.iter_rows():
                for c in row:
                    if c.value is not None:
                        counts["formula" if c.data_type=="f" else "date" if isinstance(c.value,(date,datetime)) else kind(c.value)]+=1
            sheets.append({"sheet_index":len(sheets)+1,"rows":sh.max_row,"columns":sh.max_column,"cell_types":dict(counts)})
        result.update(payload_status="structural_review",sheets=sheets,content_review="units, sampling dates, core ages and location still require scientific review")
    finally:w.close()
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--csic-zip",type=Path,required=True)
    p.add_argument("--csic-metadata",type=Path,required=True)
    p.add_argument("--geometry",type=Path,required=True)
    p.add_argument("--sediment-metadata",type=Path,required=True)
    p.add_argument("--sediment-xlsx",type=Path)
    a=p.parse_args()
    print(json.dumps({"csic":csic_audit(a.csic_zip.read_bytes(),a.csic_metadata.read_bytes(),a.geometry),
                      "sediment":sediment_audit(a.sediment_metadata.read_bytes(),a.sediment_xlsx.read_bytes() if a.sediment_xlsx else None)},
                     indent=2,ensure_ascii=False,allow_nan=False))
if __name__=="__main__":main()
