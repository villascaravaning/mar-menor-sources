"""Audit the bounded, public UPCT model sample; no coordinate or model values exported."""
import argparse
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import numpy as np
from scripts.validators.audit_historical_geography import load_geometry,srs,osr
from scripts.validators.audit_temperature_salinity import geographic_mask,count
from scripts.validators.validate_sources import require

BASE="https://marmenor.upct.es/thredds"
MODEL="marmenor_202201200800.nc"
TEMP="temp_marmenor_202111031000.nc"
PINS={
 "catalog.xml":"a9da8fbc51da19a70462cb051f59c0aef153cf5585752bf95050505e5b03e19b",
 MODEL+".dds":"b462ac83d7eea277ae6177413d65102c14116d3b6afe4d2915d182848dd6c36a",
 MODEL+".das":"b7ac00e3179c9203e4efcd587c143258a96dc30055b0a843d354ecd795af5d52",
 TEMP+".dds":"b8fbcdbf6b99dabde81451ff5a580b7364565838f61bfb3d88c49fff801cb39f",
 TEMP+".das":"be5d21ebed66229a5fd856a2dda47821971e3a00a88aff76b54d8b8afbbc3505",
 "model-time.ascii":"dfe44d66b4c46632c21f5b42d5456bd4010a97383e80b849fb33b1370acce3e0",
 "temp-time.ascii":"0d26c51258d828f8584bca7981bd39d2b79b65b54c3e17e7f56bda438682c9db",
 "model-grid.ascii":"c5b9e9e916d31bac528f4c6eb9bf3e1f210ef08e23a1730e4c91b47855a6c9cc",
 "model-zeta.ascii":"0758524bfbe4b5a8d016d4cdf99fccf828d287ec27f6bbb27a605dfec225c4d3"
}
def read_pinned(directory,name):
    b=(directory/name).read_bytes();require(hashlib.sha256(b).hexdigest()==PINS[name],"UPCT response changed");return b.decode()

def body(text):
    parts=text.split("---------------------------------------------")
    require(len(parts)==2,"malformed DAP ASCII")
    return [s.strip() for s in parts[1].splitlines() if s.strip()]

def rows(text,name,leading=""):
    lines=body(text);header=name+("[1]" if leading else "")+"[11][11]"
    require(header in lines,"missing array header")
    i=lines.index(header);data=[]
    for j in range(11):
        cells=lines[i+j+1].split(",")
        require(cells[0].strip()==leading+f"[{j}]" and len(cells)==12,"unexpected row shape/index")
        data.append([float(x.strip()) for x in cells[1:]])
    a=np.asarray(data);require(a.shape==(11,11) and np.isfinite(a).all(),"array data invalid");return a

def decode_times(text,n):
    l=body(text);require(len(l)==2 and l[0]==f"ocean_time[{n}]","invalid time response")
    t=np.array([float(x) for x in l[1].split(",")])
    require(t.shape==(n,) and np.isfinite(t).all() and np.all(np.diff(t)>0),"time axis invalid")
    r=np.rint(t);require(np.all(np.abs(t-r)<0.001),"noninteger second label")
    return [(datetime(2020,1,1)+timedelta(seconds=int(v))).isoformat() for v in r],np.diff(r).astype(int).tolist()

def filename_label(n):
    m=re.search(r"(\d{12})\.nc$",n);require(m is not None,"filename time missing")
    return datetime.strptime(m.group(1),"%Y%m%d%H%M").isoformat()

def classify_grid(lat,lon,mask,wet,zeta,g,tr):
    require(lat.shape==lon.shape==mask.shape==wet.shape==zeta.shape,"model grid shape mismatch")
    require(np.all(np.isin(mask,[0,1])) and np.all(np.isin(wet,[0,1])),"invalid model masks")
    geo=geographic_mask(lat,lon,g,tr);water=(mask==1)&(wet==1)
    return {"sampled_rho_points":lat.size,"static_mask_water":count(mask==1),"dynamic_mask_water":count(wet==1),
            "mask_disagreement":count(mask!=wet),
            "both_masks_water_inside_polygon":count(water&(geo==1)),
            "both_masks_water_outside_polygon":count(water&(geo==2)),
            "both_masks_water_boundary":count(water&(geo==3)),
            "both_masks_water_unknown":count(water&(geo==0)),
            "inside_polygon_not_both_water":count((geo==1)&~water),
            "inside_wet_finite_zeta":count((geo==1)&water&np.isfinite(zeta)&(np.abs(zeta)<1e36)),
            "scope":"11x11 stride-32 RHO sample at model time index 0 only, not full grid resolution or coverage; no numeric model values retained."}

def run(directory,geometry):
    data={n:read_pinned(directory,n) for n in PINS}
    root=ET.fromstring(data["catalog.xml"])
    ds=[x.attrib["urlPath"] for x in root.iter() if x.tag.endswith("dataset") and "urlPath" in x.attrib]
    model=sorted(x for x in ds if re.fullmatch(r"modelo/marmenor_\d{12}\.nc",x))
    temp=sorted(x for x in ds if re.fullmatch(r"modelo/temp_marmenor_\d{12}\.nc",x))
    require(model[-1]=="modelo/"+MODEL and temp[-1]=="modelo/"+TEMP and len(ds)==2659,"catalog changed")
    g,meta=load_geometry(geometry);tr=osr.CoordinateTransformation(srs(4326),srs(25830))
    report={}
    for name,key,n in ((MODEL,"model-time.ascii",2),(TEMP,"temp-time.ascii",1)):
        dds=data[name+".dds"];das=data[name+".das"]
        require('String units "seconds since 2020-01-01 00:00:00";' in das and 'String calendar "proleptic_gregorian";' in das and 'ROMS/TOMS history file' in das,"time or provenance metadata changed")
        require("s_rho = 10" in dds and "eta_rho = 334" in dds and "xi_rho = 334" in dds and
                "xi_u = 333" in dds and "eta_v = 333" in dds and "ocean_s_coordinate_g2" in das,"grid schema changed")
        t,diff=decode_times(data[key],n)
        report[name]={"filename_label":filename_label(name),"decoded_model_time_labels":t,"time_differences_seconds":diff,
          "rho_grid_shape":[334,334],"vertical_s_levels":10,"u_grid_shape":[334,333],"v_grid_shape":[333,334],
          "has_static_rho_mask":"mask_rho[" in dds,"has_dynamic_rho_mask":"wetdry_mask_rho[" in dds,
          "angle_grid_advertised":"angle[" in dds,"model_not_observations":True}
    lat,lon,mask=[rows(data["model-grid.ascii"],k) for k in ("lat_rho","lon_rho","mask_rho")]
    wet=rows(data["model-grid.ascii"],"wetdry_mask_rho","[0]")
    zeta=rows(data["model-zeta.ascii"],"zeta","[0]")
    return {"catalog_url":BASE+"/catalog/modelo/catalog.xml","response_sha256":PINS,
            "catalogue_entries":len(ds),"child_catalogues":sum(x.tag.endswith("catalogRef") for x in root.iter()),
            "exact_timestamp_name_counts":{"marmenor":len(model),"temp_marmenor":len(temp),"other":len(ds)-len(model)-len(temp)},
            "filename_label_ranges":{"marmenor":[model[0],model[-1]],"temp_marmenor":[temp[0],temp[-1]]},
            "samples":report,"geometry_sha256":meta["archive_sha256"],"water_body_id":meta["water_body_id"],
            "grid_sample":classify_grid(lat,lon,mask,wet,zeta,g,tr),
            "source_kind":"ROMS/TOMS model history, model time not filename label. s levels not metres. Staggered grid components require co-location, angle and rotation/vertical transformation before directional maps. No full model or observation validation.",
            "production_approved":False}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("directory",type=Path);p.add_argument("geometry",type=Path);a=p.parse_args()
    print(json.dumps(run(a.directory,a.geometry),ensure_ascii=False,indent=2,allow_nan=False))
if __name__=="__main__":main()
