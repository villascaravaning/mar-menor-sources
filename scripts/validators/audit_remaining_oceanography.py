"""Last 35 historical members: physical oceanography, pH/redox, PAR/SPM.
Diagnostics only; optional local private descriptive station/month summaries.
"""
import argparse
from collections import defaultdict
from datetime import timedelta
import io
import json
import math
from pathlib import Path
import tempfile
import zipfile

import numpy as np
from scripts.validators.audit_nutrients import file_integrity, flag_masks
from scripts.validators.audit_temperature_salinity import (ROOT,EPOCH,TRANSITION,digest,count,days_range,
    align,geographic_mask,key_values,write_private_preview)
from scripts.validators.audit_historical_geography import load_geometry,srs,osr
from scripts.validators.netcdf_read import read
from scripts.validators.validate_sources import require

SCOPE={"Biogeochemical.zip":("Biogeochemical/pH/","Biogeochemical/REDOX/"),
       "Oceanography.zip":tuple("Oceanography/"+x+"/" for x in ("COND","CURR","DENS","PTEMP","SL")),
       "Particles and Optics.zip":("Particles and Optics/PAR/","Particles and Optics/SPM/")}
UNITS={"pH":{"pH":"1"},"REDOX":{"oxidation_reduction_potential":"mV"},
       "COND":{"sea_water_electrical_conductivity":"S m-1"},
       "CURR":{"eastward_sea_water_velocity":"m s-1","northward_sea_water_velocity":"m s-1",
               "sea_water_speed":"m s-1","sea_water_velocity_to_direction":"degree"},
       "DENS":{"density":"kg m-3"},"PTEMP":{"sea_water_potential_temperature":"degree_Celsius"},
       "SL":{"sea_level_anomaly":"mm"},"PAR":{"PAR":"umol m-2 s-1","PAR_at_bottom":"umol m-2 s-1"},
       "SPM":{"suspended_particulate_matter":"mg L-1"}}
NO_QC="Biogeochemical/pH/DMMEM_LAGOON_SEP2017_pH.nc"
PH="Biogeochemical/pH/DMMEM_BELICH_pH.nc"
COND=("Oceanography/COND/SMLG_COND.nc","Oceanography/COND/SMLG_COND_25C.nc")
VENOM="Oceanography/SL/VENOM_SL.nc"
VENOM_ATM="Meteorology/ATM_TEMP/VENOM_ATM_TEMP.nc"
CAMPAIGNS=("FEB2017","JUN2017","NOV2016","SEP2017")
def cat(member):return member.split("/")[1]

def scope(member,name):
    kind=cat(member)
    if kind=="CURR":return "exchange_channel_height_above_floor" if "ESTACIO" in member else "lagoon_transect_ADCP_depth_axis"
    if kind=="SL":return "harbour_relative_to_processed_median_not_absolute_datum"
    if kind=="COND":return "temperature_normalized_25C_derived" if "25C" in member else "in_situ_conductivity_not_salinity"
    if kind in ("DENS","PTEMP"):return "derived_CTD_transect_not_independent"
    if kind=="SPM":return "gravimetric_discrete_sample_not_turbidity"
    if kind=="PAR":return "separate_bottom_light_flux" if name=="PAR_at_bottom" else "photosynthetic_irradiance_not_secchi"
    if kind=="REDOX":return "redox_potential_signed_reference_electrode_review"
    return "pH_logarithmic_scale_method_specific"

def depth_axis(member,name,f,v):
    # The field's declared physical coordinate is preferred, not an array index.
    if name=="PAR_at_bottom":return None,"separate_bottom_label_no_numeric_depth"
    if "ESTACIO" in member:
        z="height_above_sea_floor";role="height_above_seafloor_not_depth"
    elif "depth_profile" in v:
        z="depth_profile";role="profile_depth"
    else:
        z="depth"
        role="numeric_depth"
        if "IEO_COMUHIST_3" in member:role="relative_surface_bottom_not_measured_depth"
        elif "DMMEM_BELICH" in member:role="representative_standardized_depth_label"
        elif "SMLG" in member:role="nominal_buoy_depth"
    d=align(v,z,f)
    if d is None:return None,"unknown_or_not_applicable"
    require(v[z]["attrs"].get("units") in ("m","meters") and v[z]["attrs"].get("positive")==("up" if "ESTACIO" in member else "down"),"unexpected depth axis")
    return d,role

def field_audit(member,name,f,v,g,tr):
    kind=cat(member)
    require(f["attrs"].get("units")==UNITS[kind][name],"unexpected unit")
    numeric=~f["mask"];has_qc=bool(f["attrs"].get("ancillary_variables"))
    if has_qc:good,flags=flag_masks(f,v)
    else:
        require(member==NO_QC and name=="pH","unexpected missing QC")
        good=np.zeros(f["shape"],dtype=bool)
        flags=None
    t=align(v,"time",f);require(t is not None and v["time"]["attrs"].get("units")=="days since 1970-01-01 00:00:00" and
                               v["time"]["attrs"].get("calendar","standard") in ("standard","gregorian"),"invalid time metadata")
    lat,lon=align(v,"latitude",f),align(v,"longitude",f)
    if lat is not None and lon is not None:
        require(v["latitude"]["attrs"].get("units")=="degrees_north" and v["longitude"]["attrs"].get("units")=="degrees_east","invalid position unit")
        geo=geographic_mask(lat,lon,g,tr)
    else:geo=np.zeros(f["shape"],dtype=np.uint8)
    d,role=depth_axis(member,name,f,v)
    timed=numeric&np.isfinite(t);inside=good&(geo==1)&np.isfinite(t)
    data=f["data"]
    r={"variable":name,"units":f["attrs"]["units"],"scope":scope(member,name),"numeric":count(numeric),"missing":count(f["mask"]),
       "source_flag_1_numeric":count(good),"numeric_without_QC_reference":count(numeric) if not has_qc else 0,"flag_consistency":flags,
       "numeric_spatial_counts":{label:count(numeric&(geo==i)) for i,label in enumerate(("unknown","inside","outside","boundary"))},
       "flag1_spatial_counts":{label:count(good&(geo==i)) for i,label in enumerate(("unknown","inside","outside","boundary"))},
       "source_date_range":days_range(t,timed),"numeric_without_time":count(numeric&~np.isfinite(t)),
       "vertical_axis_role":role,"numeric_with_nonnegative_vertical_coordinate":count(numeric&np.isfinite(d)&(d>=0)) if d is not None else 0,
       "negative_numeric":count(numeric&(data<0)),"zero_numeric":count(numeric&(data==0)),"scientific_quality_verified":False}
    if kind=="pH":
        require(f["attrs"].get("standard_name")=="sea_water_ph_reported_on_total_scale","different pH scale")
        r["reported_scale"]="total scale (source attribute; method/scale not independently confirmed for all programs)"
        r["outside_0_14_screen_only"]=count(numeric&((data<0)|(data>14)))
    if kind=="PAR":r["above_BELICH_instrument_range_screen_only"]=count(numeric&(data>5000)) if member.endswith("BELICH_PAR.nc") else None
    if member==PH:
        require(d is not None and "representative" in role,"unexpected representative depth")
        r["post_2022_10_26_outside_documented_accuracy_range_screen_only"]=count(inside&(t>=TRANSITION)&((data<2)|(data>12)))
    if member==VENOM:
        x=v["time"]["data"];dt=np.diff(x)
        require(np.isfinite(x).all() and np.all(dt>0),"nonunique sea-level time axis")
        r["minute_grid"]={"labels":len(x),"one_minute_steps":count(np.isclose(dt,1/1440,rtol=0,atol=1e-8)),
                          "positive":count(numeric&(data>0)),"negative":count(numeric&(data<0)),"zero":count(numeric&(data==0))}
    k=None
    if member==PH or member in COND:
        require(d is not None and lat is not None and lon is not None and has_qc and not any(flags.values()),"candidate incomplete")
        chosen=inside&np.isfinite(d)&(d>=0)
        if member==PH:chosen&=(d==0)&(t>=TRANSITION)&(data>=2)&(data<=12)
        else:
            require(not count(chosen&(data<0)),"negative conductivity")
            chosen&=np.isin(d,[1,3,6])
        k=key_values(t,d,lat,lon,data,chosen)
        r["candidate_inputs"]={"cells":len(k),"date_range":days_range(t,chosen),"depth_labels_m":sorted(float(i) for i in np.unique(d[chosen]))}
    return r,k

def circular_distance(a,b):return np.abs((a-b+180)%360-180)

def vector_diagnostics(e,n,s,d,em,nm,sm,dm):
    require(e.shape==n.shape==s.shape==d.shape==em.shape==nm.shape==sm.shape==dm.shape,"vector shape mismatch")
    pair=em&nm;mag=np.hypot(e,n);speed=pair&sm
    nonzero=pair&(mag>0);direction=nonzero&dm
    angle=np.mod(np.degrees(np.arctan2(e,n)),360)
    difference=circular_distance(angle[direction],d[direction])
    return {"component_pairs":count(pair),"east_only":count(em&~nm),"north_only":count(nm&~em),
            "speed_pairs":count(speed),"speed_matches":count(np.isclose(mag[speed],s[speed],rtol=1e-6,atol=1e-6)),
            "speed_without_components":count(sm&~pair),"direction_pairs_nonzero":count(direction),
            "direction_matches":count(difference<=1e-6),"direction_outside_0_to_under_360":count(dm&((d<0)|(d>=360))),
            "zero_vector":count(pair&(mag==0)),"direction_present_for_zero_vector":count(pair&(mag==0)&dm),
            "basis":"Exact same array indices after identical dimensions, time and spatial axes; direction TO clockwise from true north, circular distance in degrees; zero vector has undefined direction. No speed or direction repaired."}

def check_current(v):
    names=tuple(UNITS["CURR"])
    a=[v[k] for k in names];require(all(x["dimensions"]==a[0]["dimensions"] for x in a),"current dimensions differ")
    require("clockwise from true north" in a[3]["attrs"].get("comment",""),"direction convention unknown")
    vals=[x["data"] for x in a];good=[flag_masks(x,v)[0] for x in a]
    r=vector_diagnostics(*vals,*good)
    t=v["time"]["data"];r["time_axis_count"]=len(t);r["time_axis_duplicate_count"]=len(t)-len(np.unique(t));r["time_axis_out_of_order"]=count(np.diff(t)<0)
    return r

def private_product(member,values,sha):
    require(member in (PH,*COND),"unsupported candidate")
    slots={p:i+1 for i,p in enumerate(sorted({(k[2],k[3]) for k in values}))}
    bins=defaultdict(list)
    for (t,depth,lat,lon),x in values.items():
        require(math.isfinite(x),"nonfinite input")
        if member==PH:require(depth==0 and t>=TRANSITION and 2<=x<=12,"invalid pH input")
        else:require(depth in (1,3,6) and x>=0,"invalid conductivity input")
        month=(EPOCH+timedelta(days=int(math.floor(t)))).isoformat()[:7]
        bins[(slots[(lat,lon)],depth,month)].append(x)
    records=[{"station_slot":slot,"source_depth_label_m":depth,"month":month,"sample_count":len(vals),
              "sample_median_pH" if member==PH else "arithmetic_sample_mean_S_m":float(np.median(vals)) if member==PH else math.fsum(vals)/len(vals)}
             for (slot,depth,month),vals in sorted(bins.items())]
    require(sum(r["sample_count"] for r in records)==len(values),"missing inputs")
    return {"source_member":member,"member_sha256":sha,"parameter":"pH_total_scale_source_label" if member==PH else
            "conductivity_normalized_25C" if member==COND[1] else "conductivity",
            "method":"sample median pH (log scale, not hydrogen-ion mean)" if member==PH else "arithmetic sample means, not time-weighted; uncorrected and 25C normalized kept separate",
            "station_slot":"exact coordinate pair sorted within this member; not official station ID","records":records}

def run(directory,geometry,preview=None):
    reg=json.loads((ROOT/"data/kilderegister.json").read_text())
    src=next(s for s in reg["sources"] if s["source_id"]=="historical-integrated-24086446")
    inv={x["name"]:x for x in src["source_file_inventory"]}
    idx={x["file"]:x for x in json.loads((ROOT/"metadata/zenodo-25014052-validation.json").read_text())["file_index"]}
    g,meta=load_geometry(geometry);tr=osr.CoordinateTransformation(srs(4326),srs(25830))
    methods=file_integrity(directory,inv,"measurement_and_analytical_methods.xlsx")
    results=[];maps={};curr={};profile_times={};archives={};venom_times=None
    for archive,prefix in SCOPE.items():
        raw=file_integrity(directory,inv,archive);archives[archive]=digest(raw)
        selected={n for n in idx if n.startswith(prefix)}
        with zipfile.ZipFile(io.BytesIO(raw)) as z,tempfile.TemporaryDirectory() as td:
            require(z.testzip() is None and {n for n in z.namelist() if n.startswith(prefix) and n.endswith(".nc")}==selected,"member scope mismatch")
            for n in sorted(selected):
                b=z.read(n);require(digest(b)==idx[n]["sha256"],"member changed")
                p=Path(td)/"candidate.nc";p.write_bytes(b);f=read(p);v=f["variables"]
                fields=[]
                for spec in idx[n]["measurements"]:
                    name=spec["name"];r,k=field_audit(n,name,v[name],v,g,tr);fields.append(r)
                    if k is not None:maps[n]=k
                results.append({"file":n,"sha256":digest(b),"category":cat(n),"fields":fields})
                if cat(n)=="CURR":curr[n]=check_current(v)
                if "DMMEM_LAGOON" in n and cat(n) in ("CURR","DENS","PTEMP"):
                    profile_times[n]=(v["time"]["data"],v["latitude"]["data"],v["longitude"]["data"],v["depth"]["data"])
                if n==VENOM:venom_times=(v["time"]["data"],~v["sea_level_anomaly"]["mask"],v["latitude"]["data"],v["longitude"]["data"])
    require(len(results)==35 and len(maps)==3 and len(curr)==7 and venom_times is not None,"scope changed")
    # Full pinned archive coverage, no double count of hydrology flow members.
    prior={};prior_rows={}
    for n in ("temperature-salinity-audit","water-quality-audit","nutrient-audit","hydrometeorology-audit"):
        a=json.loads((ROOT/"metadata"/(n+".json")).read_text())
        rows=a["historical"]["files"] if n.startswith("temperature") else a["files"]
        prior[n]={r["file"] for r in rows}
        for row in rows:
            for f in row["fields"]:
                k=(row["file"],f["variable"]);v=(f["numeric"],f["missing"])
                require(k not in prior_rows or prior_rows[k]==v,"previous duplicate audit counts differ")
                prior_rows[k]=v
    seen=set().union(*prior.values());new={r["file"] for r in results}
    require(len(seen)==119 and not seen&new and seen|new==set(idx),"unexpected coverage")
    indexed={(r["file"],x["name"]):(x["nonmissing_finite_cells"],x["missing_cells"]) for r in idx.values() for x in r["measurements"]}
    individual={**prior_rows,**{(r["file"],f["variable"]):(f["numeric"],f["missing"]) for r in results for f in r["fields"]}}
    require(individual==indexed,"individual audit count mismatch with original archive index")
    # Compare nominal profile axes only, not density equation of state.
    pairing={}
    for camp in CAMPAIGNS:
        names={k:f"Oceanography/{k}/DMMEM_LAGOON_{camp}_{k}.nc" for k in ("CURR","DENS","PTEMP")}
        a,b,c=(profile_times[names[k]] for k in ("CURR","DENS","PTEMP"))
        pairing[camp]={"density_potential_temperature_exact_time_axis":bool(np.array_equal(b[0],c[0],equal_nan=True)),
           "density_current_exact_time_axis":bool(np.array_equal(b[0],a[0],equal_nan=True)),
           "potential_temperature_current_exact_time_axis":bool(np.array_equal(c[0],a[0],equal_nan=True)),
           "density_potential_temperature_exact_position_axes":all(np.array_equal(x,y,equal_nan=True) for x,y in zip(b[1:3],c[1:3])),
           "density_current_exact_position_axes":all(np.array_equal(x,y,equal_nan=True) for x,y in zip(b[1:3],a[1:3])),
           "density_potential_temperature_exact_depth_axis":bool(np.array_equal(b[3],c[3],equal_nan=True)),
           "density_current_common_exact_time_labels":len(np.intersect1d(b[0],a[0])),
           "density_current_common_date_labels":len(np.intersect1d(np.floor(b[0]),np.floor(a[0])))}
    raw=file_integrity(directory,inv,"Meteorology.zip")
    with zipfile.ZipFile(io.BytesIO(raw)) as z,tempfile.TemporaryDirectory() as td:
        b=z.read(VENOM_ATM);require(digest(b)==idx[VENOM_ATM]["sha256"],"VENOM atmosphere member changed")
        p=Path(td)/"a.nc";p.write_bytes(b);v=read(p)["variables"]
        t,good,lat,lon=venom_times;ta=v["time"]["data"];ga=~v["air_temperature"]["mask"]
        _,a,b=np.intersect1d(t,ta,return_indices=True)
        vv={"common_exact_labels":len(a),"common_numeric_labels":count(good[a]&ga[b]),"sea_level_only_labels":len(t)-len(a),
            "air_temperature_only_labels":len(ta)-len(a),"exact_same_coordinates":bool(np.array_equal(lat,v["latitude"]["data"]) and np.array_equal(lon,v["longitude"]["data"])),
            "basis":"same exact source label; not datum alignment; no correction for atmospheric pressure"}
    a,b=(maps[n] for n in COND);common=set(a)&set(b)
    cond={"exact_common_keys":len(common),"uncorrected_only":len(set(a)-common),"normalized_only":len(set(b)-common),
          "normalized_25C_is_source_derived_not_independent":True}
    prods=[private_product(n,maps[n],idx[n]["sha256"]) for n in (PH,*COND)]
    if preview:write_private_preview(preview,{"status":"private_candidate_not_approved","production_approved":False,"source_doi":"10.5281/zenodo.25014052","products":prods})
    summary={}
    for k in UNITS:
        files=[x for x in results if x["category"]==k];fields=[f for x in files for f in x["fields"]]
        summary[k]={"files":len(files),"arrays":len(fields),"numeric":sum(x["numeric"] for x in fields),
           "missing":sum(x["missing"] for x in fields),
           "no_qc_numeric":sum(x["numeric_without_QC_reference"] for x in fields),
           "flag_conflict_cells":sum(sum(x["flag_consistency"].values()) if x["flag_consistency"] else 0 for x in fields),
           "numeric_inside":sum(x["numeric_spatial_counts"]["inside"] for x in fields),
           "numeric_outside":sum(x["numeric_spatial_counts"]["outside"] for x in fields),
           "numeric_unknown":sum(x["numeric_spatial_counts"]["unknown"] for x in fields),
           "negative_numeric":sum(x["negative_numeric"] for x in fields),"zero_numeric":sum(x["zero_numeric"] for x in fields)}
    return {"source_doi":"10.5281/zenodo.25014052","archive_sha256":archives,"methods_workbook_sha256":digest(methods),
       "geometry_sha256":meta["archive_sha256"],"water_body_id":meta["water_body_id"],"summary":summary,"files":results,
       "currents":curr,"profile_axis_comparison":pairing,"conductivity_pairing":cond,"VENOM_air_sea_level_label_comparison":vv,
       "private_candidate_summaries":[{"parameter":p["parameter"],"member":p["source_member"],"monthly_records":len(p["records"]),
          "input_samples":sum(r["sample_count"] for r in p["records"])} for p in prods],
       "private_preview_written_locally":preview is not None,
       "full_archive_coverage":{"earlier_unique_members":len(seen),"new_members":len(new),"all_unique_members":len(seen|new),
         "all_indexed_arrays":len(indexed),"all_numeric_nonmissing_cells":sum(x[0] for x in indexed.values()),
         "all_missing_cells":sum(x[1] for x in indexed.values()),"all_individual_counts_exact_match_index":True,"counts_do_not_imply_approval":True},
       "production_approved":False,"scope":"Counts and source metadata only; no raw or derived environmental measurement values. Source flags not scientific validation. No current transport or absolute sea level reconstruction; no wave observations identified in this archive."}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("directory",type=Path);p.add_argument("geometry",type=Path);p.add_argument("--private-preview",type=Path);a=p.parse_args()
    print(json.dumps(run(a.directory,a.geometry,a.private_preview),ensure_ascii=False,indent=2,allow_nan=False))
if __name__=="__main__":main()
