"""Pinned CHS polygon comparison and Zenodo 14865102 raster diagnostics only."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile

import numpy as np
from osgeo import gdal, ogr, osr
from scripts.validators.audit_historical_geography import srs, classify, load_geometry
from scripts.validators.audit_hydrometeorology import strings
from scripts.validators.netcdf_read import read
from scripts.validators.validate_sources import require

POLYGONS={
 "catchment-111.geojson":("64911046be5ddbd08cc91778f76985f54e19cc4170309ea84f1c1c3362fcc78b","Cuenca vertiente Mar Menor",111),
 "catchment-300.geojson":("5fc5a7db1400eabc5a5d21f6261d7ada56dd759b294ac728fc20d3ae3a8e22e6","Cuenca vertiente Mar Menor",300),
 "albujon-111.geojson":("321f8f00b35a791e068724d1b6a827d95e30288197ebae9a072f58ecef72deca","Cuenca vertienteRambla del Albujón",111)
}
MAP="https://www.chsegura.es/server/rest/services/VISOR_CHSIC3/VISOR_PUBLICO_ETRS89_v5_vectorial_dinamico/MapServer"
DOC="README_Arauzo et al 2024, Nitrate in Segura Hydrological District, Est Geol.pdf"
ZIP="Map of nitrate in groundwater 2021_Segura.zip"
TIFF="MAP OF NITRATE IN GROUNDWATER_SEGURA.tif"
PINS={DOC:(17870173,"9839917790a2acaec340b2747ffdea95","32804c51c79776089e2ed8d0a7ac5b76106fd7f408b192e34302310fb018d72b"),
      ZIP:(5058143,"53ba32f0ff28b2e443b950172652f407","bb5e20321e5453b2ee6a90b8e76747086c69e1adb3dd5e0149ad4c2a64f1ac4a")}
def sha(b):return hashlib.sha256(b).hexdigest()

def load_polygon(path,expected):
    checksum,label,layer=expected
    require(sha(path.read_bytes())==checksum,"CHS response changed")
    ds=ogr.Open(str(path));l=ds.GetLayer(0);require(l.GetFeatureCount()==1,"not exact single feature")
    f=l.GetNextFeature();require(f.GetField("CUENVERT")==label,"name mismatch")
    g=f.GetGeometryRef().Clone();crs=l.GetSpatialRef();crs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    require(crs.IsSame(srs(4326)) and g.IsValid() and not g.IsEmpty(),"not valid WGS84 GeoJSON")
    g.Transform(osr.CoordinateTransformation(crs,srs(25830)));require(g.IsValid(),"invalid projection")
    return g,{"layer":layer,"label":label,"source":f"{MAP}/{layer}","sha256":checksum,
              "attribute_hectares":f.GetField("HECTAREAS"),"projected_area_km2":round(g.GetArea()/1e6,6)}

def raster_counts(data,nodata,mask=None):
    good=np.isfinite(data)&(data!=nodata)
    select=np.ones(data.shape,dtype=bool) if mask is None else mask.astype(bool)
    require(select.shape==data.shape,"mask shape mismatch")
    return {"pixels":int(select.sum()),"numeric":int((select&good).sum()),
            "nodata_or_nonfinite":int((select&~good).sum()),"negative_numeric":int((select&good&(data<0)).sum()),
            "zero_numeric":int((select&good&(data==0)).sum())}

def within(d,geom):
    # Rasterize at existing grid resolution, default center-of-pixel rule.
    gdal.UseExceptions()
    gt=d.GetGeoTransform();require(gt[2]==0 and gt[4]==0 and gt[1]==25 and gt[5]==-25,"unexpected raster lattice")
    x0,x1,y0,y1=geom.GetEnvelope()
    left=max(0,int(np.floor((x0-gt[0])/25)));right=min(d.RasterXSize,int(np.ceil((x1-gt[0])/25)))
    top=max(0,int(np.floor((gt[3]-y1)/25)));bottom=min(d.RasterYSize,int(np.ceil((gt[3]-y0)/25)))
    if right<=left or bottom<=top:return {"pixels":0,"numeric":0,"nodata_or_nonfinite":0,"negative_numeric":0,"zero_numeric":0}
    mem=gdal.GetDriverByName("MEM").Create("",right-left,bottom-top,1,gdal.GDT_Byte)
    mem.SetGeoTransform((gt[0]+25*left,25,0,gt[3]-25*top,0,-25));mem.SetProjection(d.GetProjection())
    v=ogr.GetDriverByName("Memory").CreateDataSource("");l=v.CreateLayer("polygon",srs(25830),geom.GetGeometryType())
    f=ogr.Feature(l.GetLayerDefn());f.SetGeometry(geom);require(l.CreateFeature(f)==0,"feature write failed")
    require(gdal.RasterizeLayer(mem,[1],l,burn_values=[1])==0,"rasterize failed")
    b=d.GetRasterBand(1)
    return raster_counts(b.ReadAsArray(left,top,right-left,bottom-top),b.GetNoDataValue(),mem.ReadAsArray())

def run(chs,nitrate,historical,water):
    ogr.UseExceptions();gdal.UseExceptions()
    geos={};evidence=[]
    for path,expected in POLYGONS.items():
        g,e=load_polygon(chs/path,expected);geos[path]=g;evidence.append(e)
    a=geos["catchment-111.geojson"];b=geos["catchment-300.geojson"];alb=geos["albujon-111.geojson"]
    require(a.Equals(b),"two CHS layers differ")
    watergeo,wm=load_geometry(water)
    with zipfile.ZipFile(historical/"Hydrology.zip") as z, tempfile.TemporaryDirectory() as td:
        raw=z.read("Hydrology/PR/SIAM_PR.nc")
        # Same member as historical audit.
        from scripts.validators.audit_temperature_salinity import ROOT
        idx=json.loads((ROOT/"metadata/zenodo-25014052-validation.json").read_text())["file_index"]
        require(sha(raw)==next(x["sha256"] for x in idx if x["file"]=="Hydrology/PR/SIAM_PR.nc"),"SIAM changed")
        p=Path(td)/"candidate.nc";p.write_bytes(raw);v=read(p)["variables"]
        tr=osr.CoordinateTransformation(srs(4326),srs(25830));stations=[]
        for i,code in enumerate(strings(v["station_code"])):
            lo,la=v["longitude"]["data"][i],v["latitude"]["data"][i]
            stations.append({"station_code":code,"source_catchment_flag":int(v["catchment"]["data"][i]),
                             "CHS_Mar_Menor":classify(a,tr,lo,la),"CHS_Albujon":classify(alb,tr,lo,la)})
    record=json.loads((nitrate/"record.json").read_text())
    require(record["id"]==14865102 and record["metadata"]["license"]["id"]=="cc-by-4.0","dataset identity/license changed")
    files=[]
    for name,(size,md5,digest) in PINS.items():
        raw=(nitrate/name).read_bytes();require(len(raw)==size and hashlib.md5(raw).hexdigest()==md5 and sha(raw)==digest,"file pin mismatch")
        e=next(x for x in record["files"] if x["key"]==name)
        require(e["size"]==size and e["checksum"]=="md5:"+md5,"record file mismatch")
        files.append({"name":name,"bytes":size,"publisher_md5":md5,"sha256":digest})
    with zipfile.ZipFile(nitrate/ZIP) as z,tempfile.TemporaryDirectory() as td:
        require(z.testzip() is None,"raster ZIP CRC failure")
        info=z.getinfo(TIFF);require(info.file_size==125467167,"TIFF size changed")
        p=Path(td)/"raster.tif";p.write_bytes(z.read(TIFF));ds=gdal.Open(str(p))
        require(ds.RasterCount==1 and ds.GetSpatialRef().IsSame(srs(25830)),"raster CRS/bands mismatch")
        rb=ds.GetRasterBand(1);require(rb.GetNoDataValue()==-32768 and rb.DataType==gdal.GDT_Int16,"raster data type changed")
        gt=ds.GetGeoTransform();require(gt[1]==25 and gt[5]==-25 and gt[2]==gt[4]==0,"pixel dimensions changed")
        totals=raster_counts(rb.ReadAsArray(),rb.GetNoDataValue())
        r={"raster_member":TIFF,"raster_member_sha256":sha(p.read_bytes()),"raster_size":[ds.RasterXSize,ds.RasterYSize],
           "spatial_reference_equivalent":"EPSG:25830","pixel_size_m":[25,25],"encoding":"Int16","nodata":-32768,
           "band_units":rb.GetUnitType() or None,"scale":rb.GetScale(),"offset":rb.GetOffset(),
           "all_pixels":totals,"center_pixel_overlays":{"CHS_Mar_Menor":within(ds,a),"CHS_Albujon":within(ds,alb),
                 "official_lagoon_water_polygon":within(ds,watergeo)},
           "source_kind":"2021 aquifer-by-aquifer IDW interpolation from annual means; not observation points or time series",
           "record_and_zip_metadata_Ebro_reference_conflicts_with_Segura_readme_and_title":True}
        ds=None
    return {"chs_polygon_responses":evidence,"CHS_111_300_geometry_equal":True,
            "CHS_two_named_polygon_intersection_km2":round(a.Intersection(alb).GetArea()/1e6,6),
            "station_classification":stations,"source_flagged_inside_count":sum(x["source_catchment_flag"] for x in stations),
            "source_flagged_inside_matching_CHS_Mar_Menor_count":sum(x["source_catchment_flag"]==1 and x["CHS_Mar_Menor"]=="inside" for x in stations),
            "full_catchment_geometry_independently_verified":False,
            "water_polygon_sha256":wm["archive_sha256"],"zenodo_record":14865102,"doi":"10.5281/zenodo.14865102",
            "record_license":"CC BY 4.0; upstream scope review pending","publisher_files":files,"raster":r,
            "production_approved":False,"scope":"Geometry comparison and raster cell counts only. Limited named administrative polygons not the entire terrestrial or groundwater catchment. No nitrate pixel values, coordinates or raster file retained in repository."}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("chs",type=Path);p.add_argument("nitrate",type=Path);p.add_argument("historical",type=Path);p.add_argument("water_geometry",type=Path);a=p.parse_args()
    print(json.dumps(run(a.chs,a.nitrate,a.historical,a.water_geometry),ensure_ascii=False,indent=2,allow_nan=False))
if __name__=="__main__":main()
