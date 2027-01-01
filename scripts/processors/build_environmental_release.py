"""Fail-closed manual historical daily/monthly product admission. No network calls."""
import argparse
import calendar
import hashlib
import json
import math
import re
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlsplit
from scripts.processors.build_portal_feed import encode, require, safe_url
from scripts.validators.validate_sources import validate_repository

FIELDS={"product_id","source_id","parameter","unit","station_id","station_name","depth_m","longitude","latitude",
        "source_url","source_version","source_sha256","license_url","attribution","reviewed_on",
        "date_basis","method","resolution","start","end","points"}
APPROVAL_FIELDS={"product_id","source_id","candidate_sha256","approved_on","checks"}
CHECKS={"source_identity","rights_attribution","time_basis","unit_method","quality_missingness",
        "geographic_scope","privacy","release_scope"}
UNITS={"oxygen":"mg/L","temperature":"°C","transparency":"m","salinity":"1",
       "chlorophyll":"mg/m³","turbidity":"NTU","rain":"mm"}
MAX_BYTES=512*1024
MAX_POINTS=4000
ID=re.compile(r"[a-z0-9][a-z0-9-]{0,80}")

def iso(v):
    require(type(v) is str,"date is not text")
    d=date.fromisoformat(v)
    require(d.isoformat()==v,"date must be ISO day")
    return d

def text(v,limit=800):
    require(type(v) is str and 0<len(v)<=limit and v==v.strip() and
            not any(ord(ch)<32 for ch in v),"invalid metadata text")

def sha(v):
    return type(v) is str and re.fullmatch(r"[a-f0-9]{64}",v) is not None

def validate_approval(a):
    require(set(a)==APPROVAL_FIELDS,"approval fields changed")
    for k in ("product_id","source_id"):
        require(type(a[k]) is str and ID.fullmatch(a[k]),"invalid identity")
    require(sha(a["candidate_sha256"]),"candidate digest missing")
    iso(a["approved_on"])
    require(type(a["checks"]) is dict and set(a["checks"])==CHECKS,"release evidence incomplete")
    for check in a["checks"].values():
        require(type(check) is dict and set(check)=={"status","evidence"} and check["status"]=="passed",
                "release evidence not passed")
        text(check["evidence"])

def validate_product(p,a,register):
    require(type(p) is dict and set(p)==FIELDS,"unexpected product fields")
    validate_approval(a)
    for k in ("product_id","source_id","station_id"):
        require(type(p[k]) is str and ID.fullmatch(p[k]),"invalid product identity")
    require(p["product_id"]==a["product_id"] and p["source_id"]==a["source_id"],"product identity mismatch")
    sources={r["source_id"]:r for r in register["sources"]}
    require(p["source_id"] in sources and sources[p["source_id"]]["approval_status"] in {"conditional","approved"},
            "source not reviewed for product scope")
    require(p["parameter"] in UNITS and p["unit"]==UNITS[p["parameter"]],"unsupported parameter/unit")
    require(p["depth_m"] is None or type(p["depth_m"]) in (int,float) and
            math.isfinite(p["depth_m"]) and 0<=p["depth_m"]<=10,"invalid documented depth")
    require(p["parameter"]=="rain" or p["depth_m"] is not None,"water sample depth required")
    require(type(p["longitude"]) in (int,float) and math.isfinite(p["longitude"]) and -180<=p["longitude"]<=180 and
            type(p["latitude"]) in (int,float) and math.isfinite(p["latitude"]) and -90<=p["latitude"]<=90,
            "documented station coordinates required")
    require(sha(p["source_sha256"]),"original source checksum required")
    for k in ("source_url","license_url"):require(safe_url(p[k]),"unsafe or missing provenance link")
    for k in ("station_name","source_version","attribution","date_basis","method"):text(p[k])
    require(iso(p["reviewed_on"])==iso(a["approved_on"]),"review date mismatch")
    begin,end=iso(p["start"]),iso(p["end"])
    require(begin<=end<=iso(a["approved_on"]),"invalid historical period")
    require(p["resolution"] in {"day","month"},"unsupported label precision")
    if p["resolution"]=="month":require(begin.day==1 and end.day==1,"month labels use first-day encoding")
    def next_label(d):
        if p["resolution"]=="day":return d+timedelta(days=1)
        return (d.replace(day=calendar.monthrange(d.year,d.month)[1])+timedelta(days=1))
    require(type(p["points"]) is list and 0<len(p["points"])<=MAX_POINTS,"invalid series length")
    expected=begin;numeric=0
    for row in p["points"]:
        require(type(row) is dict and set(row)=={"date","value","count"},"unexpected observation fields")
        require(iso(row["date"])==expected and expected<=end,"duplicate, unordered or omitted period label")
        n=row["count"];v=row["value"]
        require(type(n) is int and n>=0,"invalid sample count")
        if v is None:require(n==0,"missing value must have zero sample count")
        else:
            require(type(v) in (int,float) and math.isfinite(v) and n>0,"invalid observed value/count")
            numeric+=1
        expected=next_label(expected)
    require(expected==next_label(end) and numeric>0,"incomplete or empty series")

def load_approvals(root):
    doc=json.loads((root/"metadata/environmental-product-approvals.json").read_text())
    require(set(doc)=={"schema_version","reviewed_on","policy","approved"} and doc["schema_version"]==1,
            "approval schema mismatch")
    require(type(doc["approved"]) is list,"bad approvals")
    iso(doc["reviewed_on"]);text(doc["policy"])
    seen=set()
    for a in doc["approved"]:
        validate_approval(a)
        require(iso(a["approved_on"])<=iso(doc["reviewed_on"]),"future approval")
        require(a["product_id"] not in seen,"duplicate approval")
        seen.add(a["product_id"])
    return doc

def position(p,archive,reference):
    from osgeo import ogr, osr
    from scripts.processors.build_lagoon_map import extract, spatial, build as build_map
    require(archive is not None,"pinned map archive required for approved station")
    require(reference==build_map(archive),"map reference does not match pinned geometry")
    full=extract(archive)
    pt=ogr.Geometry(ogr.wkbPoint)
    pt.AddPoint_2D(p["longitude"],p["latitude"])
    require(pt.Transform(osr.CoordinateTransformation(spatial(4326),spatial(25830)))==0,"station transform failed")
    require(pt.Within(full),"station not strictly inside official lagoon water body")
    frame=reference["projected_frame"]
    x=frame["offset_x"]+(pt.GetX()-frame["min_easting"])*frame["scale"]
    y=frame["offset_y"]+(frame["max_northing"]-pt.GetY())*frame["scale"]
    require(0<=x<=700 and 0<=y<=500,"station outside map frame")
    return {"x":round(x,2),"y":round(y,2)}

def build(root,candidate_dir,archive=None):
    root=Path(root);validate_repository(root)
    raw=(root/"data/kilderegister.json").read_bytes()
    reg=json.loads(raw)
    revision=hashlib.sha1(f"blob {len(raw)}\x00".encode()+raw).hexdigest()
    approvals=load_approvals(root)
    products=[]
    for a in approvals["approved"]:
        # Candidate files never enter the public repo except exact approved projection.
        pth=Path(candidate_dir)/(a["product_id"]+".json")
        require(pth.stat().st_size<=MAX_BYTES,"candidate too large")
        payload=pth.read_bytes()
        require(hashlib.sha256(payload).hexdigest()==a["candidate_sha256"],"candidate digest mismatch")
        p=json.loads(payload)
        require(payload==encode(p).encode(),"candidate must use canonical reviewed serialization")
        validate_product(p,a,reg)
        reference=json.loads((root/"data/portal/lagoon_map.json").read_text())
        products.append({**p,"display_point":position(p,archive,reference)})
    out={"schema_version":1,"kind":"historical_observations_only",
         "source_registry_blob_sha":revision,"reviewed_on":approvals["reviewed_on"],"products":products}
    require(len(encode(out).encode())<=MAX_BYTES,"release too large; split under review")
    return out

def release_count(root, register, revision):
    """Check exact approved canonical products before reflecting their count in the registry."""
    approvals=load_approvals(root)
    release=json.loads((root/"data/portal/environmental_release.json").read_text())
    require(set(release)=={"schema_version","kind","source_registry_blob_sha","reviewed_on","products"} and
            release["schema_version"]==1 and release["kind"]=="historical_observations_only" and
            release["source_registry_blob_sha"]==revision and release["reviewed_on"]==approvals["reviewed_on"],
            "release/registry revision changed")
    require(type(release["products"]) is list and len(release["products"])==len(approvals["approved"]),
            "release/approval count mismatch")
    for p,a in zip(release["products"],approvals["approved"]):
        require(type(p) is dict and set(p)==FIELDS|{"display_point"},"invalid released fields")
        core={k:v for k,v in p.items() if k!="display_point"}
        validate_product(core,a,register)
        require(hashlib.sha256(encode(core).encode()).hexdigest()==a["candidate_sha256"],"released candidate changed")
        point=p["display_point"]
        require(type(point) is dict and set(point)=={"x","y"} and all(
            type(point[k]) in (int,float) and math.isfinite(point[k]) and 0<=point[k]<=lim
            for k,lim in (("x",700),("y",500))),"invalid station display")
    return len(release["products"])

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[2])
    parser.add_argument("--candidate-dir",type=Path,required=True)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--archive",type=Path)
    args=parser.parse_args()
    output=args.root/"data/portal/environmental_release.json"
    d=build(args.root,args.candidate_dir,args.archive);raw=encode(d).encode()
    if args.check:require(output.read_bytes()==raw,"release differs from reviewed data")
    else:
        tmp=output.with_suffix(".json.tmp");tmp.write_bytes(raw);tmp.replace(output)
    print("PASS:",len(d["products"]),"approved historical products; no current-state claims")
if __name__=="__main__":main()
