"""Read-only, version-pinned audit of Zenodo NetCDF files.
Requires NumPy and a system libnetcdf. No raw observations are emitted.
This is a screening audit, not a CF conformance or scientific approval.
"""
import argparse
import collections
import csv
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import zipfile

import numpy as np
from scripts.validators.netcdf_read import read
from scripts.validators.validate_historical_archive import inspect_file

COORDS = {"time", "time_bounds", "latitude", "longitude", "crs", "depth", "station",
          "station_name", "trajectory", "depth_profile", "station_bottom_depth",
          "station_code", "vertical_position", "vertical_position_label", "level",
          "height_above_sea_floor", "station_municipality", "installation_date",
          "altitude", "catchment"}
EXPECTED_FORMATS = {1: "NetCDF classic", 2: "NetCDF 64-bit offset", 3: "NetCDF4", 4: "NetCDF4 classic model", 5: "NetCDF CDF5"}

def finite_minmax(data):
    good = data[np.isfinite(data)]
    return [float(good.min()), float(good.max())] if good.size else None

def time_range(v, mask=None):
    a = v["attrs"]
    if a.get("units") != "days since 1970-01-01 00:00:00" or a.get("calendar","standard") not in {"standard","gregorian"}:
        return None
    data = v["data"]
    if mask is not None:
        data = np.where(mask, np.nan, data)
    r = finite_minmax(data)
    if r is None: return None
    return [(datetime(1970,1,1,tzinfo=timezone.utc)+timedelta(days=x)).isoformat() for x in r]

def broadcast_coord(coord, field):
    """Align by named dimensions, including multidimensional auxiliary coordinates."""
    cd, fd = coord["dimensions"], field["dimensions"]
    if len(set(cd)) != len(cd) or any(x not in fd for x in cd):return None
    order = sorted(range(len(cd)),key=lambda i:fd.index(cd[i]))
    data = coord["data"].transpose(order) if order else coord["data"]
    shape=[1]*len(fd)
    for i,d in enumerate(sorted(cd,key=fd.index)):
        shape[fd.index(d)] = data.shape[i]
    try:return np.broadcast_to(data.reshape(shape),field["shape"])
    except ValueError:return None

def count_units(field, expected):
    unit=field["attrs"].get("units")
    return "exact" if unit==expected else ("missing" if not unit else "different_label")

def audit_member(name, f, expected_units):
    variables=f["variables"];a=f["attrs"];t=variables.get("time")
    r=dict(file=name,format=EXPECTED_FORMATS.get(f["format"],str(f["format"])),
           dimensions=f["dims"],conventions=a.get("Conventions"),dataset_id=a.get("dataset_id"),
           source_description=a.get("source"),time_axis=None,coordinates={},measurements=[])
    if t:
        vals=t["data"]; masked=int(np.count_nonzero(t["mask"])); 
        r["time_axis"]=dict(shape=t["shape"],units=t["attrs"].get("units"),calendar=t["attrs"].get("calendar","standard (CF default)"),
                           missing_cells=masked,range=time_range(t),nonincreasing_steps=None,duplicate_timestamp_cells=None)
        if vals.ndim==1:
            good=vals[np.isfinite(vals)]
            r["time_axis"]["nonincreasing_steps"]=int(np.count_nonzero(np.diff(good)<=0))
            r["time_axis"]["duplicate_timestamp_cells"]=int(good.size-np.unique(good).size)
    for cname,lower,upper in [("latitude",-90,90),("longitude",-180,180),("depth",None,None)]:
        c=variables.get(cname)
        if c and "data" in c:
            val=c["data"];r["coordinates"][cname]=dict(shape=c["shape"],units=c["attrs"].get("units"),positive=c["attrs"].get("positive"),range=finite_minmax(val),missing_cells=int(np.count_nonzero(c["mask"])),
                 outside_normal_coordinate_bounds=int(np.count_nonzero((val<lower)|(val>upper))) if lower is not None else None)
        else:r["coordinates"][cname]=None
    for vname,v in variables.items():
        attr=v["attrs"]; val=v.get("data")
        if vname in COORDS or vname.endswith("_qc") or attr.get("standard_name")=="status_flag" or val is None:continue
        quality_names=[x for x in str(attr.get("ancillary_variables","")).split() if x in variables and variables[x]["attrs"].get("standard_name")=="status_flag"]
        if not quality_names and vname+"_qc" in variables:quality_names=[vname+"_qc"]
        valid=~v["mask"]
        field=dict(name=vname,dimensions=v["dimensions"],shape=v["shape"],units=attr.get("units"),
                   expected_catalogue_units=expected_units,unit_label_comparison=count_units(v,expected_units),
                   long_name=attr.get("long_name"),standard_name=attr.get("standard_name"),cell_methods=attr.get("cell_methods"),
                   total_cells=int(val.size),valid_numeric_cells=int(valid.sum()),missing_cells=int(v["mask"].sum()),
                   negative_numeric_cells=int(np.count_nonzero(val<0)),qc=[])
        if t:
            aligned=broadcast_coord(t,v)
            if aligned is not None:
                field["valid_cells_without_time"]=int(np.count_nonzero(valid&~np.isfinite(aligned)))
                timed=np.where(valid,aligned,np.nan)
                field["valid_cell_time_range"]=time_range({**t,"data":timed})
            else:
                field["valid_cells_without_time"]=None;field["valid_cell_time_range"]=None
        for cname in ("latitude","longitude"):
            c=variables.get(cname);aligned=broadcast_coord(c,v) if c and "data" in c else None
            field["valid_cells_without_"+cname]=int(np.count_nonzero(valid&~np.isfinite(aligned))) if aligned is not None else None
        for qname in quality_names:
            q=variables[qname];qa=q["attrs"];qval=broadcast_coord(q,v)
            flag=dict(name=qname,flag_values=qa.get("flag_values"),flag_meanings=qa.get("flag_meanings"),comment=qa.get("comment"))
            if qval is None:flag["aligned"]=False
            else:
                flag.update(aligned=True,good_flag_count=int(np.count_nonzero(qval==1)),
                            missing_flag_count=int(np.count_nonzero(qval==9)),
                            unknown_or_missing_flag_count=int(np.count_nonzero((qval!=1)&(qval!=9))),
                            valid_cells_flagged_missing=int(np.count_nonzero(valid&(qval==9))),
                            missing_cells_flagged_good=int(np.count_nonzero(~valid&(qval==1))))
            field["qc"].append(flag)
        r["measurements"].append(field)
    return r

def catalogue_units(csv_path):
    with open(csv_path,encoding="utf-8-sig",newline="") as stream:
        return {(r["Thematic_category"].lower(),r["Acronym"].lower()):r["Units"] for r in csv.DictReader(stream,delimiter=";")}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("variables",type=Path)
    parser.add_argument("metadata",type=Path,help="Version-specific Zenodo JSON export")
    args=parser.parse_args()
    metadata=json.loads(args.metadata.read_text(encoding="utf-8"))
    if str(metadata["id"])!="25014052":raise SystemExit("Incorrect Zenodo version")
    inventory=metadata["files"]["entries"]
    # Cross-check the supplied metadata against the independently verified,
    # version-pinned inventory in this repository; do not trust arbitrary input.
    root=Path(__file__).resolve().parents[2]
    register=json.loads((root/"data/kilderegister.json").read_text(encoding="utf-8"))
    source=next(s for s in register["sources"] if s["source_id"]=="historical-integrated-24086446")
    pinned={f["name"]:f for f in source["source_file_inventory"]}
    if set(pinned)!=set(inventory) or any(
        item["size"]!=inventory[name]["size"] or "md5:"+item["md5"]!=inventory[name]["checksum"]
        for name,item in pinned.items()
    ):raise SystemExit("Metadata inventory differs from the verified version")
    inspect_file(args.variables,pinned["variables_description.csv"])
    units=catalogue_units(args.variables);units[("particles and optics","io_percentage")]=units[("particles and optics","%io")]
    results=[];archive_results=[];failures=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)/"candidate.nc"
        for name,expected in sorted(inventory.items()):
            if not name.endswith(".zip"):continue
            p=args.directory/name
            if not p.is_file():failures.append({"archive":name,"error":"missing archive"});continue
            try:
                inspect_file(p,pinned[name])
            except (ValueError,OSError,zipfile.BadZipFile,RuntimeError) as err:
                failures.append({"archive":name,"error":str(err)});continue
            with zipfile.ZipFile(p) as z:
                members=z.infolist()
                if len(members)>10000 or sum(m.file_size for m in members)>500*1024*1024 or len(set(m.filename for m in members))!=len(members) or z.testzip() is not None:
                    failures.append({"archive":name,"error":"ZIP preflight failed"});continue
                ar=dict(name=name,publisher_md5_match=True,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
                        crc_passed=True,netcdf_files=0)
                for m in members:
                    if not m.filename.endswith(".nc"):continue
                    try:
                        # Write to one fixed temporary path, never extract archive paths.
                        tmp.write_bytes(z.read(m));f=read(tmp)
                        parts=m.filename.split("/");key=(parts[0].lower(),parts[1].lower())
                        if parts[1]=="COND" and "COND_25C" in parts[-1]:key=(parts[0].lower(),"cond_25c")
                        r=audit_member(m.filename,f,units.get(key));r["sha256"]=hashlib.sha256(tmp.read_bytes()).hexdigest();results.append(r);ar["netcdf_files"]+=1
                    except Exception as e:failures.append({"file":m.filename,"error":str(e)})
                archive_results.append(ar)
    print(json.dumps({"version_doi":"10.5281/zenodo.25014052","scope":"Read-only screening of actual arrays; no raw values; not formal CF conformity or ingestion approval",
                      "archives":archive_results,"files":results,"failures":failures},indent=2,ensure_ascii=False,allow_nan=False))
    return bool(failures)

if __name__=="__main__":raise SystemExit(main())
