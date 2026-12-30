"""Pinned historical temperature/salinity and UPCT candidate audit; aggregate diagnostics only."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import date, timedelta, datetime
import hashlib
import io
import json
import math
from pathlib import Path
import tempfile
import zipfile

import numpy as np
from scripts.validators.audit_historical_geography import load_geometry, classify, srs, osr
from scripts.validators.audit_historical_netcdf import broadcast_coord
from scripts.validators.netcdf_read import read
from scripts.validators.probe_priority_sources import csv_summary, dap_coordinates
from scripts.validators.validate_sources import require

ROOT=Path(__file__).resolve().parents[2]
EPOCH=date(1970,1,1)
TRANSITION=(date(2022,10,26)-EPOCH).days
PREFIXES=("Oceanography/TEMP_SW/","Oceanography/SAL/")
PAIR_FILES=("Oceanography/TEMP_SW/DMMEM_BELICH_TEMP_SW.nc","Oceanography/SAL/DMMEM_BELICH_SAL.nc")

def digest(b):return hashlib.sha256(b).hexdigest()
def count(mask):return int(np.count_nonzero(mask))
def days_range(a,mask):
    v=a[mask & np.isfinite(a)]
    return [str(EPOCH+timedelta(days=int(np.floor(x)))) for x in (v.min(),v.max())] if v.size else None

def align(v,name,field):
    c=v.get(name)
    return broadcast_coord(c,field) if c and "data" in c else None

def geographic_mask(lat,lon,g,trans):
    valid=np.isfinite(lat)&np.isfinite(lon)&(abs(lat)<=90)&(abs(lon)<=180)
    labels=np.full(lat.shape,0,dtype=np.uint8)
    if valid.any():
        pairs,inv=np.unique(np.column_stack((lon[valid],lat[valid])),axis=0,return_inverse=True)
        codes={"inside":1,"outside":2,"boundary":3}
        s=np.array([codes[classify(g,trans,*p)] for p in pairs],dtype=np.uint8)
        labels[valid]=s[inv]
    return labels

def key_values(time,depth,lat,lon,values,mask):
    out={}
    for t,d,y,x,v in zip(time[mask],depth[mask],lat[mask],lon[mask],values[mask]):
        k=tuple(map(float,(t,d,y,x)))
        require(k not in out,"duplicate exact position/time/depth key")
        out[k]=float(v)
    return out

def field_audit(name,member,f,v,g,trans):
    kind="temperature" if "/TEMP_SW/" in member else "salinity"
    u=f["attrs"].get("units")
    require(u==("degree_Celsius" if kind=="temperature" else "1"),"unexpected source unit")
    q=v.get(f["attrs"].get("ancillary_variables",""))
    require(q is not None and q["attrs"].get("flag_values")==[1.0,9.0] and q["attrs"].get("flag_meanings")=="good_value missing_value","unknown QC flags")
    qa=broadcast_coord(q,f);require(qa is not None,"unaligned QC")
    good=(~f["mask"])&(qa==1)
    t=align(v,"time",f);require(t is not None and v["time"]["attrs"]["units"]=="days since 1970-01-01 00:00:00","unverified time units")
    require(v["time"]["attrs"].get("calendar","standard") in ("standard","gregorian"),"unverified time calendar")
    lat,lon=align(v,"latitude",f),align(v,"longitude",f)
    geo=geographic_mask(lat,lon,g,trans) if lat is not None and lon is not None else np.zeros(f["shape"],dtype=np.uint8)
    depth=align(v,"depth",f)
    inside=good&(geo==1)&np.isfinite(t)
    valid_depth=np.isfinite(depth)&(depth>=0) if depth is not None else np.zeros(f["shape"],dtype=bool)
    r={"variable":name,"units":u,"numeric":count(~f["mask"]),"missing":count(f["mask"]),
       "source_flag_1_numeric":count(good),"numeric_with_other_flag":count((~f["mask"])&(qa!=1)),
       "missing_with_flag_1":count(f["mask"]&(qa==1)),"flag_unknown":count((qa!=1)&(qa!=9)),
       "source_flag_1_spatial_cell_counts":{"inside":count(good&(geo==1)),"outside":count(good&(geo==2)),
       "boundary":count(good&(geo==3)),"unknown":count(good&(geo==0))},
       "inside_with_time":count(inside),"inside_with_time_and_numeric_nonnegative_depth":count(inside&valid_depth),
       "inside_source_date_range":days_range(t,inside),"inside_distinct_source_dates":int(np.unique(np.floor(t[inside])).size),
       "time_comment_present":bool(v["time"]["attrs"].get("comment")),
       "depth_comment_present":bool(v.get("depth",{}).get("attrs",{}).get("comment")),
       "nominal_or_representative_depth_not_actual_measurement":("IEO_COMUHIST_1" in member or "IEO_COMUHIST_3" in member or "IEO_HOBO" in member or "DMMEM_BELICH" in member or "SMLG" in member),
       "scientific_quality_verified":False}
    keymap=None
    if member in PAIR_FILES:
        require(depth is not None and lat is not None and lon is not None,"BELICH coordinates absent")
        selected=inside&(t>=TRANSITION)&(depth==4)
        keymap=key_values(t,depth,lat,lon,f["data"],selected)
        r["belich_post_transition_nominal_4m"]={"numeric_flag_1":count(selected),
            "distinct_source_days":int(np.unique(np.floor(t[selected])).size),"exact_spatial_depth_keys":len(keymap),
            "distinct_coordinate_pairs":len(set((k[2],k[3]) for k in keymap)),
            "source_date_range":days_range(t,selected),
            "outside_documented_instrument_accuracy_range":count(selected&((f["data"]<(-3 if kind=="temperature" else 2))|(f["data"]>(45 if kind=="temperature" else 42)))),
            "instrument_accuracy_range_screen_only":True}
    return r,keymap

def local_preview(temperature,source_sha):
    """Private, non-production monthly summaries of observed point samples only."""
    # Anonymous slots are exact coordinate-pair sort positions, not provider labels.
    positions=sorted({(k[2],k[3]) for k in temperature})
    slots={p:i+1 for i,p in enumerate(positions)}
    bins=defaultdict(list)
    for (t,d,y,x),value in temperature.items():
        require(d==4 and t>=TRANSITION and math.isfinite(value),"invalid preview observation")
        month=(EPOCH+timedelta(days=int(math.floor(t)))).isoformat()[:7]
        bins[(slots[(y,x)],month)].append(value)
    records=[{"station_slot":slot,"month":month,"sample_count":len(values),
              "sample_mean_celsius":math.fsum(values)/len(values)}
             for (slot,month),values in sorted(bins.items())]
    require(sum(r["sample_count"] for r in records)==len(temperature),"sample count mismatch")
    return {"status":"private_candidate_not_approved","production_approved":False,
            "source_doi":"10.5281/zenodo.25014052","source_member":PAIR_FILES[0],"member_sha256":source_sha,
            "unit":"degree_Celsius","nominal_depth_m":4,"station_slots":len(positions),
            "coverage":"Source-date monthly arithmetic means of samples at each anonymous coordinate slot; no time weighting, no interpolation, no lagoon-wide mean, no empty-month imputation.",
            "station_slot_definition":"Sort exact latitude/longitude pairs; anonymous internal slot, not official source station name.",
            "records":records}

def write_private_preview(path,product):
    # Not a deployment or public-repository output path. Never overwrite a file.
    out=path.resolve()
    require(not out.is_relative_to(ROOT.resolve()),"preview is forbidden inside the GitHub project tree")
    require("private" in out.parent.name.lower(),"preview requires explicitly named private parent directory")
    with out.open("x",encoding="utf-8") as f:json.dump(product,f,ensure_ascii=False,indent=2,allow_nan=False);f.write("\n")

def audit(archive,geometry,preview_path=None):
    reg=json.loads((ROOT/"data/kilderegister.json").read_text())
    s=next(s for s in reg["sources"] if s["source_id"]=="historical-integrated-24086446")
    expected=next(i for i in s["source_file_inventory"] if i["name"]=="Oceanography.zip")
    raw=archive.read_bytes();require(len(raw)==expected["size"] and hashlib.md5(raw).hexdigest()==expected["md5"] and digest(raw)==expected["sha256"],"archive changed")
    old=json.loads((ROOT/"metadata/zenodo-25014052-validation.json").read_text())
    members={f["file"]:f for f in old["file_index"] if f["file"].startswith(PREFIXES)}
    require(len(members)==38,"historical member scope changed")
    g,meta=load_geometry(geometry);trans=osr.CoordinateTransformation(srs(4326),srs(25830))
    results=[];maps={}
    with zipfile.ZipFile(io.BytesIO(raw)) as z,tempfile.TemporaryDirectory() as td:
        require(z.testzip() is None and {n for n in z.namelist() if n.startswith(PREFIXES) and n.endswith(".nc")}==set(members),"archive member mismatch")
        for n,e in sorted(members.items()):
            b=z.read(n);require(digest(b)==e["sha256"],"member hash mismatch")
            p=Path(td)/"candidate.nc";p.write_bytes(b);f=read(p);v=f["variables"]
            crs=v.get("crs",{}).get("attrs",{})
            source_type="satellite" if "IEO_SAT" in n else "in_situ_source"
            use="exchange_channel_separate" if "ESTACIO" in n else "remote_sensing_separate" if source_type=="satellite" else "version_overlap_review" if "SMLG" in n else "historical_observation_candidate"
            if "IEO_HOBO" in n:use="separate_deployments_representative_depth"
            fields=[]
            for spec in e["measurements"]:
                name=spec["name"];r,k=field_audit(name,n,v[name],v,g,trans);fields.append(r)
                if k is not None:maps[n]=k
            results.append({"file":n,"sha256":e["sha256"],"source_kind":source_type,"display_scope":use,
                           "explicit_wgs84_metadata":any("WGS 84" in str(x) for x in crs.values()),
                           "fields":fields})
    t,s=(maps[n] for n in PAIR_FILES)
    overlap=set(t)&set(s)
    preview=local_preview(t,members[PAIR_FILES[0]]["sha256"])
    if preview_path is not None:write_private_preview(preview_path,preview)
    preview_summary={"status":preview["status"],"monthly_station_slot_records":len(preview["records"]),
                     "input_samples":sum(r["sample_count"] for r in preview["records"]),
                     "station_slots":preview["station_slots"],"source_member_sha256":preview["member_sha256"],
                     "written_locally":preview_path is not None}
    summary={}
    for prefix,label in zip(PREFIXES,("temperature","salinity")):
        subset=[r for r in results if r["file"].startswith(prefix)]
        fs=[f for r in subset for f in r["fields"]]
        summary[label]={"files":len(subset),"arrays":len(fs),"numeric_cells":sum(f["numeric"] for f in fs),
                        "flag_1_inside_cells":sum(f["source_flag_1_spatial_cell_counts"]["inside"] for f in fs),
                        "flag_1_outside_cells":sum(f["source_flag_1_spatial_cell_counts"]["outside"] for f in fs),
                        "flag_1_unknown_spatial_cells":sum(f["source_flag_1_spatial_cell_counts"]["unknown"] for f in fs)}
    return {"source_id":"historical-integrated-24086446","version_doi":"10.5281/zenodo.25014052","archive_sha256":digest(raw),
            "geometry_sha256":meta["archive_sha256"],"geometry_water_body":meta["water_body_id"],
            "scope":"Numeric cell counts, not unique observations; versions/depths/instruments not merged; WGS84 interpretation for coordinates without explicit datum provisional. No raw measurements exported.",
            "summary":summary,"files":results,
            "belich_exact_pairing":{"temperature_cells":len(t),"salinity_cells":len(s),"paired_cells":len(overlap),
                                    "temperature_only":len(set(t)-set(s)),"salinity_only":len(set(s)-set(t)),
                                    "basis":"Exact file time, coordinate pair and nominal 4 m depth after 2022-10-26; no tolerance, imputation or aggregation."},
            "local_temperature_preview_summary":preview_summary,"production_approved":False}

def dates_csv(raw):
    rows=csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""))
    require(next(rows)==["Fecha","Medias","Desviaciones"],"unexpected L4 header")
    return {datetime.strptime(r[0],"%Y/%m/%d").date() for r in rows}

def upct(dir):
    prior=json.loads((ROOT/"metadata/priority-api-test-results.json").read_text())
    by={r["source_id"]:r for r in prior["results"]}
    summary={};dates={}
    for name,l4,l2 in (("Temperatura","upct-l4-temperature","upct-l2-temperatura"),("Salinidad","upct-l4-salinity","upct-l2-salinidad")):
        csvb=(dir/(name+".csv")).read_bytes();das=(dir/(name+".das")).read_bytes();axes=(dir/(name+".axes")).read_bytes()
        require(digest(csvb)==by[l4]["transport"]["sha256"] and digest(das)==by[l2]["steps"]["das"]["sha256"] and digest(axes)==by[l2]["steps"]["coordinates"]["sha256"],"UPCT reviewed snapshot has changed")
        stats=csv_summary(csvb);require(not stats["invalid_rows"] and not stats["missing_value_rows"],"unexpected CSV invalid/missing values")
        ds=sorted(dates_csv(csvb));dates[name]=set(ds)
        axis=dap_coordinates(axes,by[l2]["schema"])
        lines=axes.decode().splitlines();time_line=next(i for i,l in enumerate(lines) if l.strip()=="time[388]")
        ts=[int(x.strip()) for x in lines[time_line+1].split(",")]
        distinct_l2={EPOCH+timedelta(days=i) for i in ts if i!=0}
        summary[name]={"l4_csv":stats,"sha256":digest(csvb),"l4_dates_by_year":dict(sorted(Counter(str(d.year) for d in ds).items())),
                       "largest_l4_gap_days":max((b-a).days for a,b in zip(ds,ds[1:])),
                       "l2_axes":axis,"l2_axis_sha256":digest(axes),"l2_das_sha256":digest(das),
                       "l2_units":by[l2]["schema"]["units"],
                       "l4_distinct_days_also_on_nonzero_l2_axis":len(set(ds)&distinct_l2),
                       "l4_only_days":len(set(ds)-distinct_l2),"l2_only_nonzero_days":len(distinct_l2-set(ds)),
                       "l4_aggregation_reproduced":False}
    return {"variables":summary,"l4_identical_date_sets":dates["Temperatura"]==dates["Salinidad"],
            "scope":"Pinned real CSV + metadata/axes, not interpolated arrays. L4 dates and L2 dates are not a proof of same data or aggregation. Unit documentation for parameters is not machine-readable unit metadata in L4 CSV."}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive",type=Path);p.add_argument("geometry",type=Path);p.add_argument("upct_directory",type=Path);p.add_argument("--private-preview",type=Path);a=p.parse_args()
    print(json.dumps({"historical":audit(a.archive,a.geometry,a.private_preview),"upct":upct(a.upct_directory)},indent=2,ensure_ascii=False,allow_nan=False))
if __name__=="__main__":main()
