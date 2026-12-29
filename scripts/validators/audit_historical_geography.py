"""Offline screening against the pinned MITECO 2022–27 water-body geometry.
Requires GDAL Python bindings, NumPy, system libnetcdf and pdftotext.
No raw coordinates or measurement values emitted; no ingestion approval.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile
import numpy as np
from osgeo import ogr, osr
from scripts.validators.netcdf_read import read
from scripts.validators.audit_historical_netcdf import broadcast_coord
from scripts.validators.validate_historical_archive import inspect_file, file_digest

GEOMETRY_SHA256 = "1acb66a18a4e25c383942badee403da565ed4e39eac4239f7696dbe48aa1e06e"
WATER_ID = "ES070MSPF010300050"

def srs(epsg):
    crs=osr.SpatialReference()
    crs.ImportFromEPSG(epsg)
    crs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    return crs

def load_geometry(path):
    if file_digest(path,"sha256") != GEOMETRY_SHA256: raise ValueError("MITECO archive differs from reviewed local file")
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None: raise ValueError("MITECO CRC mismatch")
    ogr.UseExceptions()
    ds=ogr.Open("/vsizip/"+str(path.resolve()))
    layer=ds.GetLayer(0)
    count=layer.GetFeatureCount()
    crs=layer.GetSpatialRef()
    if crs.GetAuthorityCode(None)!="4258": raise ValueError("unexpected CRS")
    crs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    layer.SetAttributeFilter("CodMasa = '"+WATER_ID+"'")
    if layer.GetFeatureCount()!=1: raise ValueError("nonunique water-body code")
    f=layer.GetNextFeature(); attrs=f.items()
    if attrs["NombreMasa"]!="Mar Menor": raise ValueError("unexpected water body")
    g=f.GetGeometryRef().Clone()
    if not g.IsValid() or g.IsEmpty(): raise ValueError("invalid water polygon")
    g.Transform(osr.CoordinateTransformation(crs,srs(25830)))
    if not g.IsValid(): raise ValueError("invalid projected geometry")
    meta=dict(catalogue="https://www.miteco.gob.es/es/cartografia-y-sig/ide/descargas/agua/masas-de-agua-phc-2022-2027.html",
        download="https://gis.miteco.gob.es/descargas/app/DescargaFichero?f=masas-agua-supp2022-27.zip",
        attribution="© Ministerio para la Transición Ecológica y el Reto Demográfico",
        version=attrs["versionId"], scale="1:25000", water_body_id=WATER_ID,
        source_crs="EPSG:4258", calculation_crs="EPSG:25830",
        geometry_type=g.GetGeometryName(), valid=True, archive_sha256=GEOMETRY_SHA256,
        publisher_checksum_available=False, archive_bytes=path.stat().st_size, zip_crc_passed=True,
        national_feature_count=count, feature_area_attribute_km2=attrs["Area"],
        projected_area_km2=round(g.GetArea()/1e6,6), source_type=attrs["NomTipoNa"])
    return g,meta

def coordinates(v,dims):
    lat,lon=v.get("latitude"),v.get("longitude")
    if not lat or not lon or "data" not in lat or "data" not in lon: return None
    if lat["attrs"].get("units")!="degrees_north" or lon["attrs"].get("units")!="degrees_east":
        raise ValueError("unexpected angular units: "+str((lat["attrs"].get("units"),lon["attrs"].get("units"))))
    cd=list(dict.fromkeys(lat["dimensions"]+lon["dimensions"]))
    target=dict(dimensions=cd,shape=tuple(dims[d] for d in cd))
    a,b=broadcast_coord(lat,target),broadcast_coord(lon,target)
    if a is None or b is None: raise ValueError("unalignable spatial axes")
    good=np.isfinite(a)&np.isfinite(b)&(abs(a)<=90)&(abs(b)<=180)
    pairs=np.column_stack((b[good],a[good]))
    unique=np.unique(pairs,axis=0)
    return unique,int(good.size),int(good.sum()),cd

def classify(g,trans,lon,lat):
    x,y,*_=trans.TransformPoint(float(lon),float(lat))
    p=ogr.Geometry(ogr.wkbPoint);p.AddPoint_2D(x,y)
    status="inside" if g.Contains(p) else ("boundary" if g.Intersects(p) else "outside")
    return status

def siam(f,pdf_text):
    v=f["variables"]
    rows=re.findall(r"^\s*([A-Z]{2}\d{2})\s+.*?(\d{2}/\d{2}/\d{4})\s+(\d+\.\d+)\s+(-\d+\.\d+)\s+(\d+)\s+(Yes|No)\s*$",pdf_text,re.M)
    ref={r[0]:r[1:] for r in rows}
    def strings(name):
        q=v[name]; w=q["shape"][-1]
        return [q["text_bytes"][i:i+w].decode().strip("\x00 ") for i in range(0,len(q["text_bytes"]),w)]
    codes=strings("station_code");dates=strings("installation_date")
    flags=v["catchment"]["data"];lat=v["latitude"]["data"];lon=v["longitude"]["data"];alt=v["altitude"]["data"]
    if len(ref)!=17 or len(codes)!=17 or set(codes)!=set(ref): raise ValueError("SIAM code mismatch")
    for i,code in enumerate(codes):
        dt,la,lo,al,flag=ref[code]
        if (dt!=dates[i] or abs(float(la)-lat[i])>1e-6 or
                abs(float(lo)-lon[i])>1e-6 or int(al)!=alt[i] or (flag=="Yes")!=bool(flags[i])):
            raise ValueError("SIAM PDF station mismatch: "+code)
    p=v["precipitation"]; aligned=broadcast_coord(v["catchment"],p)
    if aligned is None or not np.all(np.isin(aligned,[0,1])):raise ValueError("unusable catchment flags")
    result={"classification_source":"Zenodo location PDF Table 1 and NetCDF catchment flags; independent catchment polygon not verified",
            "station_count":len(codes),"pdf_match":True,"coordinate_tolerance_degrees":1e-6}
    for flag,label in ((1,"inside_catchment"),(0,"outside_catchment")):
        selected=aligned==flag
        result[label]={"stations":int(np.count_nonzero(flags==flag)),"station_codes":[c for c,k in zip(codes,flags) if k==flag],
                       "nonmissing_finite_cells":int(np.count_nonzero(selected&~p["mask"])),
                       "missing_cells":int(np.count_nonzero(selected&p["mask"]))}
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("geometry",type=Path)
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[2]
    register=json.loads((root/"data/kilderegister.json").read_text())
    source=next(s for s in register["sources"] if s["source_id"]=="historical-integrated-24086446")
    existing=json.loads((root/"metadata/zenodo-25014052-validation.json").read_text())
    hashes={r["file"]:r["sha256"] for r in existing["file_index"]}
    g,meta=load_geometry(args.geometry)
    trans=osr.CoordinateTransformation(srs(4326),srs(25830))
    cache={};rows=[];siam_result=None
    pdf=args.directory/"sampling_and_monitoring_locations.pdf"
    docs=[]
    for expected in source["source_file_inventory"]:
        res=inspect_file(args.directory/expected["name"],expected)
        if not expected["name"].endswith(".zip"):docs.append(res)
    pdf_text=subprocess.check_output(["pdftotext","-layout",str(pdf),"-"],text=True)
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)/"candidate.nc"
        for expected in source["source_file_inventory"]:
            if not expected["name"].endswith(".zip"):continue
            with zipfile.ZipFile(args.directory/expected["name"]) as z:
                for m in z.infolist():
                    if not m.filename.endswith(".nc"):continue
                    tmp.write_bytes(z.read(m))
                    if file_digest(tmp,"sha256")!=hashes[m.filename]:raise ValueError("NetCDF hash mismatch")
                    f=read(tmp);v=f["variables"]
                    r={"file":m.filename,"dataset_id":f["attrs"].get("dataset_id")}
                    coords=coordinates(v,f["dims"])
                    if coords is None:
                        r["status"]="no_numeric_coordinate_pair"
                    else:
                        pairs,positions,valid,cd=coords
                        count=Counter()
                        for lo,la in pairs:
                            key=(float(lo),float(la))
                            if key not in cache:cache[key]=classify(g,trans,*key)
                            count[cache[key]]+=1
                        r.update(status="screened",spatial_dimensions=cd,coordinate_positions=positions,valid_coordinate_positions=valid,
                                 unique_coordinate_pairs=len(pairs),inside_pairs=count["inside"],boundary_pairs=count["boundary"],outside_pairs=count["outside"])
                    if m.filename=="Hydrology/PR/SIAM_PR.nc":siam_result=siam(f,pdf_text)
                    rows.append(r)
    if len(rows)!=154 or {r["file"] for r in rows}!=set(hashes) or siam_result is None:raise ValueError("incomplete audit")
    summary=Counter()
    for r in rows:
        if r["status"]!="screened":summary["no_numeric_coordinates"]+=1;continue
        summary["files_screened"]+=1
        for k in ("unique_coordinate_pairs","inside_pairs","boundary_pairs","outside_pairs","coordinate_positions","valid_coordinate_positions"):summary[k]+=r[k]
        summary["files_with_outside_pairs"]+=bool(r["outside_pairs"])
        summary["files_with_inside_pairs"]+=bool(r["inside_pairs"])
        summary["files_with_boundary_pairs"]+=bool(r["boundary_pairs"])
        summary["files_mixed_inside_outside"]+=bool(r["inside_pairs"] and r["outside_pairs"])
    print(json.dumps(dict(version_doi="10.5281/zenodo.25014052",review_date="2026-12-29",
      scope="Strict point-in-polygon screening, not study-specific historical shorelines or independent station counts. Coordinate pairs deduplicated within each file only. Geographic lon/lat angular units interpreted as WGS84 for screening; exact datum/epoch not independently confirmed for every file. Polygon outside is not proof of Mediterranean location. Atmospheric, derived and catchment products are not lagoon water observations merely by location.",
      geometry=meta,summary=dict(summary),verified_documentation=docs,siam=siam_result,files=rows,production_approved=False),
      indent=2,ensure_ascii=False,allow_nan=False))
if __name__=="__main__":main()
