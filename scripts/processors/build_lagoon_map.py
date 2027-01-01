"""Approved, manually pinned single official water-body reference; no other features."""
import argparse
import hashlib
import json
from pathlib import Path
from osgeo import ogr, osr
from scripts.processors.build_portal_feed import encode, require

ARCHIVE_SHA="1acb66a18a4e25c383942badee403da565ed4e39eac4239f7696dbe48aa1e06e"
ID="ES070MSPF010300050"
VERSION="2023-09-25"
SOURCE="https://www.miteco.gob.es/es/cartografia-y-sig/ide/descargas/agua/masas-de-agua-phc-2022-2027.html"
DOWNLOAD="https://gis.miteco.gob.es/descargas/app/DescargaFichero?f=masas-agua-supp2022-27.zip"
RIGHTS=SOURCE
ATTRIBUTION="© Ministerio para la Transición Ecológica y el Reto Demográfico"

def digest(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def spatial(epsg):
    crs=osr.SpatialReference()
    crs.ImportFromEPSG(epsg)
    crs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    return crs

def extract(archive):
    ogr.UseExceptions()
    require(digest(archive)==ARCHIVE_SHA,"unreviewed map archive")
    ds=ogr.Open("/vsizip/"+str(Path(archive).resolve()))
    require(ds is not None,"map unreadable")
    layer=ds.GetLayer(0)
    require(layer.GetFeatureCount()==1334,"unexpected national layer")
    layer.SetAttributeFilter("CodMasa = '"+ID+"'")
    require(layer.GetFeatureCount()==1,"unique map feature required")
    f=layer.GetNextFeature()
    require(f["NombreMasa"]=="Mar Menor" and f["versionId"]==VERSION and
            f["Area"]==135.128 and f["UnidadArea"]=="km2","map metadata changed")
    g=f.GetGeometryRef().Clone()
    src=layer.GetSpatialRef()
    require(src.GetAuthorityCode(None)=="4258" and g.IsValid(),"invalid source CRS or geometry")
    src.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    require(g.Transform(osr.CoordinateTransformation(src,spatial(25830)))==0 and g.IsValid(),"invalid projected polygon")
    return g

def build(archive):
    full=extract(archive)
    simple=full.SimplifyPreserveTopology(25)
    require(simple.IsValid() and simple.GetGeometryName()=="MULTIPOLYGON","invalid simplified polygon")
    a,b,c,d=simple.GetEnvelope()
    scale=min(640/(b-a),440/(d-c))
    ox=(700-(b-a)*scale)/2; oy=(500-(d-c)*scale)/2
    def ring(r):
        coords=[(round(ox+(x-a)*scale,2),round(oy+(d-y)*scale,2)) for x,y,*_ in r.GetPoints()]
        return "M"+" L".join(f"{x},{y}" for x,y in coords)+" Z"
    path=" ".join(" ".join(ring(r) for r in poly) for poly in simple)
    wgs=simple.Clone();require(wgs.Transform(osr.CoordinateTransformation(spatial(25830),spatial(4326)))==0,"transform failed")
    require(wgs.IsValid(),"invalid geographic polygon")
    return {"schema_version":1,"kind":"official_cartographic_reference","id":ID,
            "name":"Mar Menor","version":VERSION,"plan_period":"2022-2027",
            "source":SOURCE,"download":DOWNLOAD,"rights_url":RIGHTS,"attribution":ATTRIBUTION,
            "source_archive_sha256":ARCHIVE_SHA,"reviewed_on":"2027-01-01",
            "source_scale":"1:25000","source_crs":"EPSG:4258","display_crs":"EPSG:25830",
            "simplified_metres":25,"official_area_km2":135.128,
            "geometry":json.loads(wgs.ExportToJson()),"path":path,"scale_px":round(5000*scale,2),
            "projected_frame":{"min_easting":a,"max_northing":d,"scale":scale,"offset_x":ox,"offset_y":oy}}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",required=True,type=Path)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[2])
    args=parser.parse_args()
    output=args.root/"data/portal/lagoon_map.json"
    raw=encode(build(args.archive)).encode()
    if args.check: require(output.read_bytes()==raw,"map differs from reviewed derivative")
    else:
        tmp=output.with_suffix(".json.tmp");tmp.write_bytes(raw);tmp.replace(output)
    print("PASS: one officially identified water body, source rights and attribution pinned")
if __name__=="__main__":main()
