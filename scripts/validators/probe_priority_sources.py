"""Read-only live probes for priority Mar Menor sources; no data publication."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlencode
from urllib.request import build_opener, HTTPRedirectHandler, Request
import xml.etree.ElementTree as ET

from scripts.validators.probe_zenodo_api import delay_for, ProbeError, USER_AGENT
from scripts.validators.validate_sources import require, ValidationError

LIMIT=2*1024*1024
HOSTS={"marmenor.upct.es","archive-api.open-meteo.com","api.gbif.org","api.crossref.org","api.datacite.org","www.boe.es"}
L4=["upct-l4-temperature","upct-l4-salinity","upct-l4-oxygen","upct-l4-turbidity","upct-l4-transparency","upct-l4-chlorophyll","upct-l4-pe","upct-l4-cdom"]
L2=["upct-l2-cdom","upct-l2-clorofila","upct-l2-oxigeno","upct-l2-pe","upct-l2-salinidad","upct-l2-temperatura","upct-l2-transparency","upct-l2-turbidez"]
DATE_START="2024-07-16"; DATE_END="2024-07-18"
METEO="https://archive-api.open-meteo.com/v1/archive?"+urlencode({"latitude":37.79169444,"longitude":-0.81957778,"start_date":DATE_START,"end_date":DATE_END,"daily":"precipitation_sum,temperature_2m_mean","timezone":"Europe/Madrid","models":"era5_land","cell_selection":"land"})
METEO_ERA5=METEO.replace("models=era5_land","models=era5")
GBIF_ID="cfe86372-1ca4-45f0-a828-b2c4b7758c02"
GBIF_DATA="https://api.gbif.org/v1/dataset/"+GBIF_ID
GBIF_OCC="https://api.gbif.org/v1/occurrence/search?"+urlencode({"dataset_key":GBIF_ID,"limit":1})
CROSSREF="https://api.crossref.org/works?"+urlencode({"query.bibliographic":"Mar Menor","rows":3,"select":"DOI,title"})
DATACITE="https://api.datacite.org/dois/10.5281/zenodo.25014052"
BOE="https://www.boe.es/datosabiertos/api/legislacion-consolidada/id/"

def permitted(url):
    try:
        p=urlsplit(url)
        return p.scheme=="https" and p.netloc in HOSTS and not p.fragment
    except (ValueError,TypeError):return False

class Redirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not permitted(newurl) or urlsplit(req.full_url).netloc!=urlsplit(newurl).netloc:
            raise ProbeError("redirect_outside_allowed_host",code)
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def fetch(url,accept,*,opener=None,sleep=time.sleep):
    require(permitted(url),"unexpected HTTPS host")
    opener=opener or build_opener(Redirect())
    for attempt in (1,2):
        try:
            with opener.open(Request(url,headers={"User-Agent":USER_AGENT,"Accept":accept,"Accept-Encoding":"identity"},method="GET"),timeout=15) as f:
                if f.status!=200:raise ProbeError("unexpected_http_status",f.status)
                require(permitted(f.geturl()) and urlsplit(f.geturl()).netloc==urlsplit(url).netloc,"unexpected final host")
                started=time.monotonic(); chunks=[];size=0
                while True:
                    if time.monotonic()-started>40:raise ProbeError("transfer_deadline")
                    chunk=f.read(65536)
                    if not chunk:break
                    size+=len(chunk)
                    require(size<=LIMIT,"response size limit exceeded")
                    chunks.append(chunk)
                body=b"".join(chunks)
                require(bool(body),"empty response")
                mime=f.headers.get_content_type()
                if mime=="text/html": raise ProbeError("unexpected_html")
                if accept=="application/json" and mime!="application/json":raise ProbeError("unexpected_json_mime")
                if accept=="application/xml" and mime not in {"application/xml","text/xml"}:raise ProbeError("unexpected_xml_mime")
                return body,{"http_status":200,"attempts":attempt,"bytes":size,"sha256":hashlib.sha256(body).hexdigest(),"content_type":mime}
        except HTTPError as e:
            code=e.code; h=e.headers;e.close()
            if code not in {429,500,502,503,504} or attempt==2:raise ProbeError("http_error",code) from None
            sleep(delay_for(h,attempt))
        except (URLError,TimeoutError,ConnectionError):
            if attempt==2:raise ProbeError("network_error") from None
            sleep(2)

def csv_summary(body):
    reader=csv.reader(io.StringIO(body.decode("utf-8-sig"),newline=""))
    require(next(reader,None)==["Fecha","Medias","Desviaciones"],"unexpected L4 columns")
    dates=[]; groups=defaultdict(set); seen=Counter(); invalid=missing=negative_mean=negative_sd=0;rows=0
    for row in reader:
        rows+=1
        if len(row)!=3:invalid+=1;continue
        try:d=datetime.strptime(row[0],"%Y/%m/%d").date()
        except ValueError:invalid+=1;continue
        dates.append(d)
        if not row[1].strip() or not row[2].strip():missing+=1;continue
        try:
            m,s=Decimal(row[1]),Decimal(row[2])
            if not m.is_finite() or not s.is_finite():raise InvalidOperation()
        except InvalidOperation:invalid+=1;continue
        negative_mean+=m<0;negative_sd+=s<0
        groups[d].add((m,s));seen[(d,m,s)]+=1
    require(rows>0 and dates,"no dated data")
    return {"rows":rows,"start":min(dates).isoformat(),"end":max(dates).isoformat(),
        "distinct_dates":len(set(dates)),"duplicate_date_rows":len(dates)-len(set(dates)),
        "identical_duplicate_rows":sum(n-1 for n in seen.values()),"conflicting_dates":[d.isoformat() for d,v in sorted(groups.items()) if len(v)>1],
        "invalid_rows":invalid,"missing_value_rows":missing,"negative_means":negative_mean,"negative_sd":negative_sd,
        "ordered":all(a<=b for a,b in zip(dates,dates[1:])),"units_declared":False}

def dap_schema(dds,das):
    d=dds.decode("utf-8");a=das.decode("utf-8")
    grid=re.search(r"ARRAY:\s*\w+\s+(\w+)\s*((?:\[\w+\s*=\s*\d+\])+);",d)
    require(grid is not None,"unrecognized DAP grid schema")
    variable=grid.group(1);dims={k:int(n) for k,n in re.findall(r"\[(\w+)\s*=\s*(\d+)\]",grid.group(2))}
    require((set(dims)=={"time","level","longitude","latitude"} or (variable=="temp" and set(dims)=={"time","lat","lon"})) and all(0<n<=10000 for n in dims.values()),"unexpected grid dimensions")
    lat,lon=("lat","lon") if "lat" in dims else ("latitude","longitude")
    def attr(name,key):
        block=re.search(r"(?:^|\n)\s*"+re.escape(name)+r"\s*\{([^{}]*)\}",a,re.S)
        if not block:return None
        m=re.search(r'String\s+'+re.escape(key)+r'\s+"([^"]+)"\s*;',block.group(1))
        return m.group(1) if m else None
    return {"variable":variable,"dimensions":dims,"units":attr(variable,"units"),"standard_name":attr(variable,"standard_name"),
            "time_units":attr("time","units"),"calendar":attr("time","calendar"),
            "latitude_units":attr(lat,"units"),"longitude_units":attr(lon,"units"),"latitude_axis":lat,"longitude_axis":lon,
            "depth_units":attr("level","units"),"depth_positive":attr("level","positive"),"cf_declared":attr("NC_GLOBAL","Conventions")}

def dap_coordinates(data,schema):
    t=data.decode("utf-8")
    require("----" in t,"missing ASCII response separator")
    lines=t.splitlines();fields={}
    lat,lon=schema["latitude_axis"],schema["longitude_axis"]
    for i,line in enumerate(lines):
        match=re.fullmatch(r"(time|latitude|longitude|lat|lon)\[(\d+)\]",line.strip())
        if not match:continue
        name,n=match.group(1),int(match.group(2))
        require(name not in fields and n==schema["dimensions"][name],"coordinate length mismatch")
        try:values=[float(v.strip()) for v in lines[i+1].split(",")]
        except (ValueError,IndexError):raise ValidationError("invalid coordinate numbers") from None
        require(len(values)==n and all(math.isfinite(v) for v in values),"invalid coordinate array")
        fields[name]=values
    require(set(fields)=={"time",lat,lon},"missing coordinate axes")
    require(schema["calendar"] in {"gregorian","standard"},"unsupported calendar")
    time_axis=fields["time"]
    require(all(v.is_integer() and -30000<v<1000000 for v in time_axis),"unexpected time coordinates")
    require(all(abs(v)<=90 for v in fields[lat]) and all(abs(v)<=180 for v in fields[lon]),"invalid geographic axes")
    result={"time_indices":len(time_axis),"zero_time_indices":sum(v==0 for v in time_axis),
        "raw_time_min":int(min(time_axis)),"raw_time_max":int(max(time_axis)),
        "duplicate_time_indices":len(time_axis)-len(set(time_axis)),"time_ordered":all(a<=b for a,b in zip(time_axis,time_axis[1:])),
        "latitude_extent":[min(fields[lat]),max(fields[lat])],"longitude_extent":[min(fields[lon]),max(fields[lon])],
        "grid_water_mask_verified":False,"measurement_arrays_downloaded":False,"measurement_coverage_verified":False}
    if schema["time_units"]=="days since 1970-01-01 00:00:00":
        require(all(-30000<v<50000 for v in time_axis),"unexpected epoch offset")
        def iso(v):return (date(1970,1,1)+timedelta(days=int(v))).isoformat()
        result.update(time_start=iso(min(time_axis)),time_end=iso(max(time_axis)),time_conversion="1970 epoch; zero value not assumed valid measurement",
                      earliest_nonzero_time=iso(min(v for v in time_axis if v!=0)) if any(v!=0 for v in time_axis) else None)
    elif schema["time_units"]=="days since 0001-1-2 0:0:0":
        result.update(time_start=None,time_end=None,time_conversion="requires CF mixed Gregorian/Julian calendar conversion; no naive Python datetime conversion performed")
    else:
        raise ValidationError("unsupported time units")
    return result

def json_obj(body):
    value=json.loads(body);require(isinstance(value,dict),"expected JSON object");return value

def weather_summary(body,model="era5_land"):
    d=json_obj(body);v=d["daily"];u=d["daily_units"]
    require(v["time"]==["2024-07-16","2024-07-17","2024-07-18"],"wrong date window")
    require(u["temperature_2m_mean"]=="°C" and u["precipitation_sum"]=="mm","unexpected weather units")
    require(d["timezone"]=="Europe/Madrid","timezone mismatch")
    summary={}
    for k in ("temperature_2m_mean","precipitation_sum"):
        a=v[k];require(len(a)==3,"wrong weather array length")
        require(all(x is None or (type(x) in (float,int) and math.isfinite(x)) for x in a),"invalid weather values")
        summary[k]={"units":u[k],"nonmissing":sum(x is not None for x in a),"missing":sum(x is None for x in a)}
    require(abs(d["latitude"]-37.79169444)<.2 and abs(d["longitude"]+.81957778)<.2,"returned grid not near requested point")
    return {"kind":"reanalysis","model_requested":model,"period":[DATE_START,DATE_END],"returned_grid_latitude":d["latitude"],"returned_grid_longitude":d["longitude"],"timezone":d["timezone"],"arrays":summary,"direct_station_measurements":False}

def boe_summary(body,identifier,number):
    require(b"<!DOCTYPE" not in body.upper() and b"<!ENTITY" not in body.upper(),"unexpected XML declaration")
    root=ET.fromstring(body)
    require(root.tag=="response" and root.findtext("status/code")=="200","BOE status not successful")
    node=root.find("data/metadatos");require(node is not None,"missing BOE metadata")
    require(node.findtext("identificador")==identifier and node.findtext("numero_oficial")==number,"wrong law identifier")
    require("Mar Menor" in (node.findtext("titulo") or ""),"law not specific to lagoon")
    return {"identifier":identifier,"number":number,"publication_date":node.findtext("fecha_publicacion"),
          "metadata_updated":node.findtext("fecha_actualizacion"),"kind":"legal_metadata","legal_text_downloaded":False}

def gbif_summary(body):
    d=json_obj(body);require(d["key"]==GBIF_ID,"wrong GBIF dataset")
    return {"dataset_id":GBIF_ID,"version":d.get("version"),"license":d.get("license"),"kind":"dataset_metadata"}

def gbif_occ_summary(body):
    d=json_obj(body);r=d["results"]
    require(d["limit"]==1 and len(r)==1 and r[0]["datasetKey"]==GBIF_ID,"wrong bounded sample")
    return {"returned_records":len(r),"reported_result_count":d["count"],"kind":"occurrence_records","dataset_id":GBIF_ID,
            "sensitive_location_fields_not_emitted":True,"not_individual_population_count":True}

def crossref_summary(body):
    d=json_obj(body);require(d["status"]=="ok" and d["message-type"]=="work-list","Crossref status mismatch")
    r=d["message"]["items"];require(0<len(r)<=3 and all(isinstance(x.get("DOI"),str) for x in r),"invalid Crossref sample")
    return {"returned_records":len(r),"titles_explicitly_containing_mar_menor":sum("mar menor" in " ".join(x.get("title",[])).lower() for x in r),"kind":"bibliographic_metadata","relevance_fully_verified":False}

def datacite_summary(body):
    d=json_obj(body)["data"];require(d["id"].lower()=="10.5281/zenodo.25014052","wrong DataCite DOI")
    return {"doi":d["id"],"kind":"bibliographic_metadata","version_doi_verified":True}

def one(sid,url,accept,parser,kind):
    r={"source_id":sid,"endpoint":url,"probe_kind":kind,"production_approved":False}
    try:
        body,transport=fetch(url,accept);r["transport"]=transport;r["result"]=parser(body);r["status"]="passed"
    except (ProbeError,ValidationError,ValueError,KeyError,TypeError,AttributeError,ET.ParseError,OSError) as exc:
        r.update(status="blocked",error=exc.kind if isinstance(exc,ProbeError) else type(exc).__name__)
        if isinstance(exc,ProbeError):r["http_status"]=exc.status
        if isinstance(exc,ValidationError):r["detail"]=str(exc)
    print(sid+": "+r["status"],file=sys.stderr,flush=True)
    return r

def l4(sources):
    results=[]
    for sid in L4:
        s=sources[sid];url=s["api_url"]
        require(url.startswith("https://marmenor.upct.es/thredds/fileServer/L4/"),"unexpected L4 endpoint")
        r=one(sid,url,"*/*",csv_summary,"full_derived_csv")
        if r["status"]=="passed":r["matches_prior_sha256"]=r["transport"]["sha256"]==s["data_quality"]["sha256"]
        results.append(r)
    return results

def l2(sources):
    results=[]
    for sid in L2:
        u=sources[sid]["api_url"];r={"source_id":sid,"endpoint":u,"probe_kind":"dap_schema_and_axes_only","production_approved":False,"steps":{}}
        require(u.startswith("https://marmenor.upct.es/thredds/dodsC/L2/"),"unexpected L2 endpoint")
        try:
            d,r["steps"]["dds"]=fetch(u+".dds","text/plain")
            a,r["steps"]["das"]=fetch(u+".das","text/plain")
            r["schema"]=dap_schema(d,a)
            c,r["steps"]["coordinates"]=fetch(u+".ascii?time,"+r["schema"]["latitude_axis"]+","+r["schema"]["longitude_axis"],"text/plain")
            r["coordinates"]=dap_coordinates(c,r["schema"]);r["status"]="passed"
        except (ProbeError,ValidationError,ValueError,KeyError,TypeError,AttributeError,OSError) as exc:
            r.update(status="blocked",error=exc.kind if isinstance(exc,ProbeError) else type(exc).__name__)
            if isinstance(exc,ProbeError):r["http_status"]=exc.status
            if isinstance(exc,ValidationError):r["detail"]=str(exc)
        print(sid+": "+r["status"],file=sys.stderr,flush=True);results.append(r)
    return results

def weather_probe():
    r=one("open-meteo-historical",METEO,"application/json",weather_summary,"bounded_reanalysis_sample")
    r["alternate_model_probe"]=one("open-meteo-historical",METEO_ERA5,"application/json",lambda b:weather_summary(b,"era5"),"bounded_reanalysis_sample")
    return [r]

def run(root):
    register=json.loads((root/"data/kilderegister.json").read_text())
    sources={s["source_id"]:s for s in register["sources"]}
    jobs=[lambda:l4(sources),lambda:l2(sources),
          weather_probe,
          lambda:[one("gbif-seahorse",GBIF_DATA,"application/json",gbif_summary,"dataset_metadata"),one("gbif-occurrences",GBIF_OCC,"application/json",gbif_occ_summary,"one_dataset_specific_occurrence")],
          lambda:[one("crossref-works",CROSSREF,"application/json",crossref_summary,"bounded_bibliography_query")],
          lambda:[one("datacite-metadata",DATACITE,"application/json",datacite_summary,"exact_doi_metadata")],
          lambda:[one("boe-ley-3-2020",BOE+"BOE-A-2020-9793/metadatos","application/xml",lambda b:boe_summary(b,"BOE-A-2020-9793","3/2020"),"legal_metadata"),
                  one("boe-ley-19-2022",BOE+"BOE-A-2022-16019/metadatos","application/xml",lambda b:boe_summary(b,"BOE-A-2022-16019","19/2022"),"legal_metadata")]]
    # Two sequential UPCT workers; each other host sequential, no large archive requests.
    with ThreadPoolExecutor(max_workers=5) as pool:
        groups=list(pool.map(lambda f:f(),jobs))
    results=[r for group in groups for r in group]
    require(all(r["source_id"] in sources for r in results),"unknown source ID")
    return {"scope":"Live read-only connection and bounded payload probes; no ingestion or production approval",
            "source_count":len(results),"passed":sum(x["status"]=="passed" for x in results),
            "blocked":sum(x["status"]!="passed" for x in results),"results":results,
            "not_tested":[{"source_id":"aemet-opendata","reason":"API key and exact official stations required; no credential requested or bypass attempted."}],
            "production_approved":False,"automation_enabled":False,"github_runner_tested":False}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.parse_args()
    report=run(Path(__file__).resolve().parents[2]);print(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False))
    return int(report["blocked"]>0)
if __name__=="__main__":raise SystemExit(main())
