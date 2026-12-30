"""Pinned nutrient and Albujon input screening; public output contains diagnostics only."""
import argparse
from collections import defaultdict
from datetime import date, timedelta
import hashlib
import io
import json
import math
from pathlib import Path
import tempfile
import zipfile

import numpy as np
from scripts.validators.audit_temperature_salinity import (ROOT,EPOCH,digest,count,days_range,align,geographic_mask,key_values,write_private_preview)
from scripts.validators.audit_historical_geography import load_geometry,srs,osr
from scripts.validators.audit_historical_netcdf import broadcast_coord
from scripts.validators.netcdf_read import read
from scripts.validators.validate_sources import require

LAGOON=("NO3","NO2","NH4","PO4","SiO4","NO3_OX","NO2_OX","PO4_OX","SiO4_OX","DIN","NPR")
HYDRO=("NO3","PO4","FLOW")
PREFIXES={"Biogeochemical.zip":tuple("Biogeochemical/"+x+"/" for x in LAGOON),
          "Hydrology.zip":tuple("Hydrology/"+x+"/" for x in HYDRO)}
DIRECT=("NO3","NO2","NH4","PO4","SiO4")
LAB={x:f"Biogeochemical/{x}/DMMEM_BELICH_{x}.nc" for x in (*DIRECT,"DIN","NPR")}
LOD_CHANGE=(date(2024,4,17)-EPOCH).days

def category(n):return n.split("/")[1]
def semantic_scope(member,name):
    x=category(member)
    if member.startswith("Hydrology/"):
        return "albujon_external_input_not_lagoon_concentration" if x!="FLOW" else "albujon_discharge_not_total_lagoon_input"
    if x.endswith("_OX"):return "post_oxidation_exclude_from_unoxidized_series"
    if x in ("DIN","NPR"):return "source_derived_not_independent_measurement"
    if "IEO_COMUHIST_1" in member:return "relative_surface_bottom_not_numeric_depth"
    if "EUROGEL" in member:return "source_includes_approximate_rambla_coordinates_and_depth_specific_fields"
    if "DECOMAR" in member:return "survey_without_numeric_sample_depth"
    return "lab_discrete_samples_file_depth_label"

def units_allowed(member,name,unit):
    if category(member)=="NPR":return unit=="1"
    if category(member)=="FLOW":
        if name=="accumulated_water_volume_transport":return unit=="m3"
        return name=="water_volume_transport_in_river_channel" and unit==("L s-1" if "CARM_" in member else "m3 s-1")
    return unit=="umol L-1"

def flag_masks(f,v):
    q=v.get(f["attrs"].get("ancillary_variables",""))
    require(q is not None and q["attrs"].get("flag_values")==[1.,9.] and q["attrs"].get("flag_meanings")=="good_value missing_value","unknown source flags")
    qa=broadcast_coord(q,f);require(qa is not None,"unaligned QC")
    return (~f["mask"])&(qa==1),{"numeric_other_flag":count((~f["mask"])&(qa!=1)),
        "missing_flag_1":count(f["mask"]&(qa==1)),"unknown_flag":count((qa!=1)&(qa!=9))}

def positions(v,f,g,trans):
    lat,lon=align(v,"latitude",f),align(v,"longitude",f)
    if lat is None or lon is None:return lat,lon,np.zeros(f["shape"],dtype=np.uint8)
    require(v["latitude"]["attrs"].get("units")=="degrees_north" and v["longitude"]["attrs"].get("units")=="degrees_east","unexpected coordinate units")
    return lat,lon,geographic_mask(lat,lon,g,trans)

def date_set(t,m):
    return set(int(x) for x in np.floor(t[m&np.isfinite(t)]))
def censor_summary(t,data,mask):
    return {p:{"numeric":count(mask&m),"source_zero":count(mask&m&(data==0))} for p,m in
            (("before_2024_04_17",t<LOD_CHANGE),("on_2024_04_17",np.floor(t)==LOD_CHANGE),
             ("after_2024_04_17",np.floor(t)>LOD_CHANGE))}
def field_audit(member,name,f,v,g,trans):
    unit=f["attrs"].get("units")
    require(units_allowed(member,name,unit),"unexpected unit")
    good,flags=flag_masks(f,v)
    t=align(v,"time",f)
    require(t is not None and v["time"]["attrs"].get("units")=="days since 1970-01-01 00:00:00" and v["time"]["attrs"].get("calendar","standard") in ("standard","gregorian"),"unverified time")
    lat,lon,geo=positions(v,f,g,trans)
    d=align(v,"depth",f)
    timed=good&np.isfinite(t); inside=timed&(geo==1)
    r={"variable":name,"units":unit,"numeric":count(~f["mask"]),"missing":count(f["mask"]),"source_flag_1_numeric":count(good),
       "flag_consistency":flags,"spatial_cells":{label:count(good&(geo==i)) for i,label in enumerate(("unknown","inside","outside","boundary"))},
       "source_date_range":days_range(t,timed),"distinct_source_date_labels":len(date_set(t,timed)),
       "negative_numeric_flag_1":count(good&(f["data"]<0)),"zero_numeric_flag_1":count(good&(f["data"]==0)),
       "lagoon_inside_date_range":days_range(t,inside),"inside_with_numeric_coordinate_depth":count(inside&np.isfinite(d)&(d>=0)) if d is not None else 0,
       "has_depth_coordinate":d is not None,"has_relative_vertical_position":"vertical_position" in v,"scope":semantic_scope(member,name),
       "scientific_quality_verified":False}
    keymap=None
    if member in LAB.values():
        require(d is not None and lat is not None and lon is not None and v["depth"]["attrs"].get("units") in ("m","meters")
                and v["depth"]["attrs"].get("positive")=="down","missing laboratory source depth/coordinates")
        selection=inside&(d==4)
        require(not any(flags.values()) and not count(selection&(f["data"]<0)),"candidate flag/value anomaly")
        keymap=key_values(t,d,lat,lon,f["data"],selection)
        require(len(keymap)==count(selection),"duplicate candidate key")
        r["nominal_4m_lab_candidate"]={"numeric_cells":len(keymap),"distinct_dates":len(date_set(t,selection)),
                        "range":days_range(t,selection),"coordinate_pairs":len({k[2:] for k in keymap}),
                        "zero_cells":count(selection&(f["data"]==0))}
    if member=="Hydrology/PO4/CARM_Albujon_PO4.nc":
        comment=f["attrs"].get("comment","")
        require(all(x in comment for x in ("recoded to zero","0.061 mg PO4 L-1","0.2 mg PO4 L-1","17 April 2024")),"LOD metadata changed")
        r["source_censoring"]={"zero_means_potential_below_detection_not_confirmed_zero":True,
                              "pre_change_lod_mg_PO4_L":0.061,"post_change_lod_mg_PO4_L":0.2,
                              "change_date":"2024-04-17","date_groups":censor_summary(t,f["data"],timed)}
    return r,keymap,date_set(t,timed)

def monthly_product(values,param,member,sha):
    require(param in DIRECT,"only direct lab analytes eligible")
    positions=sorted({k[2:] for k in values});slots={p:i+1 for i,p in enumerate(positions)}
    bins=defaultdict(list)
    for (t,d,y,x),value in values.items():
        require(d==4 and math.isfinite(value) and value>=0,"wrong laboratory series scope")
        month=(EPOCH+timedelta(days=int(math.floor(t)))).isoformat()[:7]
        bins[(slots[(y,x)],month)].append(value)
    records=[{"station_slot":slot,"month":month,"sample_count":len(v),"sample_mean":math.fsum(v)/len(v)}
             for (slot,month),v in sorted(bins.items())]
    require(sum(r["sample_count"] for r in records)==len(values),"missing inputs")
    return {"parameter":param,"unit":"umol L-1","source_member":member,"sha256":sha,"nominal_file_depth_m":4,
            "station_slot_definition":"Sort exact coordinate pairs in this source member, not official station name.",
            "aggregation":"Arithmetic sample means by month and coordinate slot. No interpolation, time weighting, gap filling, lagunewide mean, or cross-file station slot assumption.",
            "records":records}

def derived_checks(maps):
    n3,n2,nh,p,din,npr=[maps[x] for x in ("NO3","NO2","NH4","PO4","DIN","NPR")]
    k=set(n3)&set(n2)&set(nh)
    dk=k&set(din); pk=set(din)&set(p)&set(npr)
    def comparison(keys,expected,observed):
        same=sum(math.isclose(expected(q),observed[q],rel_tol=1e-6,abs_tol=1e-6) for q in keys)
        return {"paired":len(keys),"within_screening_tolerance":same,"outside_screening_tolerance":len(keys)-same}
    valid={q for q in pk if p[q]>0}
    return {"comparison_tolerance":{"relative":1e-6,"absolute":1e-6,"not_scientific_validation":True},
            "DIN":{**comparison(dk,lambda q:n3[q]+n2[q]+nh[q],din),"all_three_species_exact_keys":len(k),
                   "DIN_only_keys":len(set(din)-k),"species_only_keys":len(k-set(din))},
            "NPR":{**comparison(valid,lambda q:din[q]/p[q],npr),"zero_or_negative_phosphate_excluded":len(pk-valid),
                   "source_NPR_keys":len(npr),
                   "sensitivity_screen_matched":{str(tol):sum(math.isclose(din[q]/p[q],npr[q],rel_tol=tol,abs_tol=1e-6) for q in valid)
                                                 for tol in (0.001,0.01,0.05,0.1)}},
            "basis":"Exact time, coordinates and 4 m file label; only source cells; no reconstruction of missing values or corrections."}

def overlap(a,b):
    return {"common_date_labels":len(a&b),"left_only":len(a-b),"right_only":len(b-a)}
def file_integrity(directory,inventory,arch):
    raw=(directory/arch).read_bytes(); expected=inventory[arch]
    require(len(raw)==expected["size"] and hashlib.md5(raw).hexdigest()==expected["md5"] and digest(raw)==expected["sha256"],"archive changed")
    return raw

def audit(directory,geometry,preview_path=None):
    reg=json.loads((ROOT/"data/kilderegister.json").read_text())
    src=next(s for s in reg["sources"] if s["source_id"]=="historical-integrated-24086446")
    inv={x["name"]:x for x in src["source_file_inventory"]}
    old=json.loads((ROOT/"metadata/zenodo-25014052-validation.json").read_text())
    index={x["file"]:x for x in old["file_index"]}
    g,meta=load_geometry(geometry);trans=osr.CoordinateTransformation(srs(4326),srs(25830))
    methods=file_integrity(directory,inv,"measurement_and_analytical_methods.xlsx")
    results=[];maps={};dates={};archives={}
    for archive,prefix in PREFIXES.items():
        raw=file_integrity(directory,inv,archive);archives[archive]=digest(raw)
        selected={n:e for n,e in index.items() if n.startswith(prefix)}
        with zipfile.ZipFile(io.BytesIO(raw)) as z,tempfile.TemporaryDirectory() as td:
            require(z.testzip() is None and {n for n in z.namelist() if n.startswith(prefix) and n.endswith(".nc")}==set(selected),"member scope mismatch")
            for n,e in sorted(selected.items()):
                b=z.read(n);require(digest(b)==e["sha256"],"member changed")
                path=Path(td)/"candidate.nc";path.write_bytes(b);f=read(path);v=f["variables"]
                fields=[]
                for spec in e["measurements"]:
                    name=spec["name"];r,k,daylabels=field_audit(n,name,v[name],v,g,trans)
                    fields.append(r);dates[(n,name)]=daylabels
                    if k is not None:maps[category(n)]=k
                results.append({"file":n,"sha256":e["sha256"],"category":category(n),
                                "domain":"lagoon_study" if n.startswith("Biogeochemical/") else "albujon_external_input","fields":fields})
    require(len(maps)==7 and len(results)==31,"scope changed")
    products=[monthly_product(maps[p],p,LAB[p],index[LAB[p]]["sha256"]) for p in DIRECT]
    preview={"status":"private_candidate_not_approved","production_approved":False,"source_doi":"10.5281/zenodo.25014052","products":products}
    if preview_path is not None:write_private_preview(preview_path,preview)
    summary={}
    for domain,groups in (("lagoon_study",LAGOON),("albujon_external_input",HYDRO)):
        summary[domain]={}
        for c in groups:
            fs=[r for r in results if r["domain"]==domain and r["category"]==c]
            a=[x for r in fs for x in r["fields"]]
            summary[domain][c]={"files":len(fs),"arrays":len(a),"numeric":sum(x["numeric"] for x in a),
                                "missing":sum(x["missing"] for x in a),"inside_flag1":sum(x["spatial_cells"]["inside"] for x in a),
                                "outside_flag1":sum(x["spatial_cells"]["outside"] for x in a),
                                "unknown_flag1":sum(x["spatial_cells"]["unknown"] for x in a),
                                "boundary_flag1":sum(x["spatial_cells"]["boundary"] for x in a),
                                "missing_flag_1":sum(x["flag_consistency"]["missing_flag_1"] for x in a),
                                "other_flag_conflict":sum(x["flag_consistency"]["numeric_other_flag"]+x["flag_consistency"]["unknown_flag"] for x in a),
                                "negative_flag1":sum(x["negative_numeric_flag_1"] for x in a),
                                "zero_flag1":sum(x["zero_numeric_flag_1"] for x in a)}
    pairs={}
    for p,var in (("NO3","nitrate"),("PO4","phosphate")):
        carm=dates[(f"Hydrology/{p}/CARM_Albujon_{p}.nc",var)]
        chs=dates[(f"Hydrology/{p}/CHS_Albujon_{p}.nc",var)]
        carmflow=dates[("Hydrology/FLOW/CARM_Albujon_FLOW.nc","water_volume_transport_in_river_channel")]
        chsdaily=dates[("Hydrology/FLOW/CHS_Albujon_FLOW_DAILY.nc","water_volume_transport_in_river_channel")]
        pairs[p]={"CARM_concentration_vs_CARM_flow":overlap(carm,carmflow),"CHS_concentration_vs_CHS_daily_flow_end_labels":overlap(chs,chsdaily),
                  "CARM_vs_CHS_concentration":overlap(carm,chs)}
    return {"source_doi":"10.5281/zenodo.25014052","archive_sha256":archives,"methods_workbook_sha256":digest(methods),
            "geometry_sha256":meta["archive_sha256"],"geometry_water_body":meta["water_body_id"],
            "scope":"Numeric cell counts, not independent samples. Lagoon position WGS84 interpretation provisional if no explicit datum. River source physically distinct; no assumed coordinates for CARM reach. No measurement values retained in public diagnostics.",
            "summary":summary,"files":results,"derived_consistency":derived_checks(maps),
            "albujon_date_label_overlap":pairs,
            "load_policy":"No mass/load calculated: missing sampling hour, campaign-date approximation, end-labelled aggregates, DST uncertainty, diversions and ungauged outlets. Date-label overlap is not co-temporality, and gauge flow is not whole-catchment input.",
            "private_candidate_summaries":[{"parameter":p["parameter"],"monthly_records":len(p["records"]),
              "input_samples":sum(r["sample_count"] for r in p["records"])} for p in products],
            "private_preview_written_locally":preview_path is not None,"production_approved":False}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive_directory",type=Path);p.add_argument("geometry",type=Path);p.add_argument("--private-preview",type=Path);a=p.parse_args()
    print(json.dumps(audit(a.archive_directory,a.geometry,a.private_preview),ensure_ascii=False,indent=2,allow_nan=False))
if __name__=="__main__":main()
