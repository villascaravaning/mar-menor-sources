"""Bounded read-only probes. Evidence is not permission to ingest or publish."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import gzip
import hashlib
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit, urljoin, quote
from urllib.request import build_opener, HTTPRedirectHandler, Request
import xml.etree.ElementTree as ET

from scripts.validators.probe_zenodo_api import USER_AGENT, Client, ProbeError
from scripts.validators.validate_sources import require, ValidationError

LIMIT = 2 * 1024 * 1024
CHS = "https://www.chsegura.es"
MAP = CHS + "/server/rest/services/VISOR_CHSIC3/VISOR_PUBLICO_ETRS89_v5_vectorial_dinamico/MapServer"
MITECO = "https://www.miteco.gob.es/es/ministerio/planes-estrategias/mar-menor/"
CARM = "https://canalmarmenor.carm.es/"
HOSTS = {"www.chsegura.es", "saihweb.chsegura.es", "www.miteco.gob.es", "canalmarmenor.carm.es",
         "api.obis.org", "www.marinespecies.org", "api.openalex.org", "eutils.ncbi.nlm.nih.gov",
         "ows.emodnet-bathymetry.eu", "catalogue.dataspace.copernicus.eu"}
ZENODO = {"zenodo-nautilus-11359174":11359174, "smartlagoon-swatplus-14929893":14929893,
    "zenodo-nitrate-14865102":14865102, "zenodo-ect-track-6798292":6798292,
    "zenodo-sediment-carbon-23170105":23170105, "zenodo-system-dynamics-7142764":7142764,
    "zenodo-sentinel-chl-18769187":18769187}

def permitted(url):
    p = urlsplit(url)
    return p.scheme == "https" and p.netloc in HOSTS and not p.fragment

class Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not permitted(newurl) or urlsplit(req.full_url).netloc != urlsplit(newurl).netloc:
            raise ProbeError("redirect_outside_allowed_host", code)
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def fetch(url, accept):
    require(permitted(url), "unapproved probe host")
    request = Request(url, headers={"User-Agent":USER_AGENT,"Accept":accept,"Accept-Encoding":"identity"})
    with build_opener(Redirect()).open(request, timeout=15) as f:
        require(f.status == 200 and permitted(f.geturl()), "unexpected response")
        raw = f.read(LIMIT+1)
        require(0 < len(raw) <= LIMIT, "response limit or empty body")
        if f.headers.get("Content-Encoding","").lower() == "gzip":
            with gzip.GzipFile(fileobj=io.BytesIO(raw)) as z:
                body = z.read(LIMIT+1)
            require(0 < len(body) <= LIMIT, "decompressed response limit")
        else:
            body = raw
        mime = f.headers.get_content_type()
        require(mime in {"application/json"} if accept == "application/json" else
                mime in {"text/xml","application/xml"} if accept == "application/xml" else
                mime == "text/html", "unexpected MIME type")
        return body, {"http_status":200,"content_type":mime,"bytes":len(body),
                      "sha256":hashlib.sha256(body).hexdigest()}

def getjson(url):
    raw,e = fetch(url,"application/json")
    return json.loads(raw),e

def run(source_id, url, fn, scope=None):
    item = {"source_id":source_id,"url":url}
    if scope: item["scope"] = scope
    try:
        status, evidence, summary = fn()
        return dict(item,status=status,evidence=evidence,summary=summary)
    except HTTPError as e:
        code = e.code; e.close()
        return dict(item,status="blocked",reason="http_error",http_status=code)
    except ProbeError as e:
        return dict(item,status="blocked",reason=e.kind, http_status=e.status)
    except (URLError, TimeoutError, ConnectionError):
        return dict(item,status="blocked",reason="network_error_or_timeout")
    except (ValidationError,ValueError,TypeError,KeyError,IndexError,OSError,ET.ParseError) as e:
        return dict(item,status="blocked",reason="response_validation_failed",detail=type(e).__name__)

def jurl(base, **params):
    return base + "?" + urlencode(params)

def arc_count(data):
    require(isinstance(data,dict) and "error" not in data and type(data.get("count")) is int
            and data["count"]>=0,"invalid ArcGIS count response")
    return data["count"]

def chs_layer(layer, required, where):
    meta,e = getjson(jurl(f"{MAP}/{layer}",f="json"))
    require("error" not in meta and meta.get("id")==layer and "Query" in meta.get("capabilities",""),
            "wrong ArcGIS layer or capability")
    require(set(required)<= {x["name"] for x in meta["fields"]},"missing expected fields")
    query=jurl(f"{MAP}/{layer}/query",f="json",where=where,returnCountOnly="true")
    result,qe=getjson(query)
    return {"layer":layer,"layer_name":meta["name"],"query":query,"fields_checked":required,
            "count":arc_count(result)}, {"layer":e,"count":qe}

def chs():
    def piezo():
        root,e=getjson(jurl(MAP,f="json"))
        require("error" not in root and "Query" in root.get("capabilities",""),"service missing Query")
        result,ev=chs_layer(1,["CodMasa","MSBT_Nombre","Series_cota","Series_prof"],"CodMasa='070.052'")
        return "related_api_pass",dict(service=e,**ev),dict(result,scope="station-layer records only; no historical series")
    def ground():
        result,ev=chs_layer(3,["CodMasa","NombreMasa","VisorSeries"],"CodMasa='070.052'")
        return "related_api_pass",ev,dict(result,scope="related CHS groundwater layer; not the registered coastal viewer or its time series")
    def flow():
        result,ev=chs_layer(10,["CodPuntoMedicion","DenominacionPtoMedicion","DenominacionVariable","UnidadMedida","EnlaceWeb"],
                            "DenominacionPtoMedicion LIKE '%Albuj%'")
        return "related_api_pass",ev,dict(result,scope="name-matching candidate records, not distinct stations, flows or a validated catchment")
    def nitrates():
        result,ev=chs_layer(319,["CodMasa","NomMasa","Media"],"NomMasa LIKE '%Cartagena%'")
        return "related_api_pass",ev,dict(result,scope="separate RD47/2022 layer; zero name matches not absence of pollution; not the registered 2021 report")
    return [run("chs-piezometry-series",MAP+"/1",piezo),
            run("chs-coastal-groundwater",MAP+"/3",ground),
            run("chs-saih",MAP+"/10",flow),
            run("chs-nitrates-2021",MAP+"/319",nitrates)]

class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.links=[]; self.title=[]; self.in_title=False
    def handle_starttag(self,tag,attrs):
        if tag=="title": self.in_title=True
        if tag=="a":
            href=dict(attrs).get("href")
            if href: self.links.append(href)
    def handle_endtag(self,tag):
        if tag=="title": self.in_title=False
    def handle_data(self,data):
        if self.in_title:self.title.append(data)

def html_summary(body,url,projects=False):
    page=Page();page.feed(body.decode("utf-8",errors="replace"))
    title=" ".join(page.title).strip()
    require(bool(title),"missing page title")
    if any(w in title.lower() for w in ("radware","access denied","captcha","attention required","just a moment")):
        return "blocked",{"reason":"access_challenge","page_title":title}
    links={urljoin(url,l).split("#",1)[0] for l in page.links}
    info={"page_title":title,"measurement_payload_verified":False}
    if projects:
        prefix=MITECO+"mapa-actuaciones-prioritarias/"
        info["unique_project_detail_links"]=len({l for l in links if l.startswith(prefix) and l!=prefix})
    else: info["direct_csv_or_xlsx_links"]=sum(urlsplit(l).path.lower().endswith((".csv",".xlsx")) for l in links)
    return "portal_only",info

def portal(source_id,url,projects=False):
    def check():
        body,e=fetch(url,"text/html")
        status,summary=html_summary(body,url,projects)
        return status,e,summary
    return run(source_id,url,check)

def obis_summary(data, classifier=None):
    require(type(data.get("total")) is int and data["total"]>=1 and len(data["results"])==1,"unexpected OBIS response")
    row=data["results"][0];lon=row["decimalLongitude"];lat=row["decimalLatitude"]
    require(type(lon) in (float,int) and type(lat) in (float,int) and -0.861<=lon<=-0.718 and 37.632<=lat<=37.820,
            "sample outside requested rectangle")
    return {"rectangle_candidates":data["total"],"sample_count":1,
            "sample_polygon_classification":classifier(lon,lat) if classifier else "not_tested",
            "scope":"rectangle query; not exact lagoon occurrence count or population"}

def xml_summary(body):
    # Refuse embedded entity definitions; do not resolve external DTDs or references.
    require(b"<!ENTITY" not in body.upper(),"unexpected XML entity definition")
    root=ET.fromstring(body)
    require(root.tag=="{http://www.opengis.net/wms}WMS_Capabilities","wrong WMS root")
    names=[n.text for n in root.findall(".//{http://www.opengis.net/wms}Layer/{http://www.opengis.net/wms}Name") if n.text]
    require(bool(names),"no named layers")
    return {"named_layers":len(set(names)),"mean_depth_layer_advertised":any("mean" in n.lower() for n in names),
            "scope":"WMS capabilities only; no bathymetric values verified"}

def zenodo_summary(data,rid):
    require(str(data.get("id"))==str(rid),"record ID mismatch")
    access=data.get("access",{})
    require(isinstance(access,dict),"missing access")
    doi=data.get("doi") or data.get("pids",{}).get("doi",{}).get("identifier")
    require(isinstance(doi,str) and bool(doi),"missing DOI")
    files=data.get("files",{})
    if isinstance(files,dict):
        count=files.get("count")
        if count is None: count=len(files.get("entries",{}))
    else: count=len(files)
    require(type(count) is int and count>=0,"invalid file count")
    rights=data.get("metadata",{}).get("rights",[])
    return {"record_id":rid,"doi":doi,"record_access":access.get("record"),"file_access":access.get("files"),
            "file_count":count,"rights_identifiers":[r.get("id") for r in rights if isinstance(r,dict) and r.get("id")],
            "scope":"record metadata only; no files downloaded, license scope or scientific relevance established"}

def zenodo():
    out=[]
    for sid,rid in ZENODO.items():
        url=f"https://zenodo.org/api/records/{rid}"
        def check():
            data,attempt=Client(attempts=1,timeout=15).json(url)
            return "bounded_api_pass",{"http_status":200,"attempts":attempt},zenodo_summary(data,rid)
        out.append(run(sid,url,check))
    return out

def api(source_id,url,summary_fn,accept="application/json"):
    def check():
        if accept=="application/json":data,e=getjson(url)
        else:data,e=fetch(url,accept)
        return "bounded_api_pass",e,summary_fn(data)
    return run(source_id,url,check)

def worms(d):
    require(isinstance(d,list) and len(d)==1 and d[0]["scientificname"]=="Hippocampus guttulatus" and
            type(d[0]["valid_AphiaID"]) is int,"taxon mismatch")
    return {"matched_records":1,"accepted_aphia_id":d[0]["valid_AphiaID"],"scope":"taxonomy only; no local occurrence"}

def openalex(d):
    rows=d["results"]
    require(len(rows)<=3 and len(rows)>0 and all(r.get("id") and "title" in r for r in rows),"unexpected search result")
    return {"sample_records":len(rows),"title_contains_mar_menor":sum("mar menor" in (r["title"] or "").lower() for r in rows),
            "scope":"bibliographic candidates only"}

def pubmed(d):
    r=d["esearchresult"]
    require(str(r["count"]).isdigit() and 0<len(r["idlist"])<=3 and all(str(i).isdigit() for i in r["idlist"]),"invalid PubMed result")
    return {"search_count":int(r["count"]),"sample_records":len(r["idlist"]),"scope":"bibliographic search only"}

def copernicus(d):
    r=d["value"]
    require(len(r)==1 and r[0]["Name"].startswith("S2") and
        "2024-07-16" <= r[0]["ContentDate"]["Start"] < "2024-07-19","satellite sample mismatch")
    return {"sample_products":1,"scope":"Sentinel-2 catalogue product intersects query point; no pixels, cloud mask or lagoon coverage verified"}

def main(geometry=None):
    classifier=None
    if geometry:
        from scripts.validators.audit_historical_geography import load_geometry, classify, srs, osr
        polygon,geo=load_geometry(Path(geometry))
        trans=osr.CoordinateTransformation(srs(4326),srs(25830))
        classifier=lambda lon,lat: classify(polygon,trans,lon,lat)
    tasks=[
        chs, zenodo,
        lambda:[portal("canal-dashboard",CARM),portal("canal-ctd",CARM+"informacion-actualizada-sobre-los-parametros-ctd/"),
                portal("canal-imida-nutrients",CARM+"laguna/informe-de-monitorizacion-del-imida-2/")],
        lambda:[portal("miteco-mapmm-projects",MITECO+"mapa-actuaciones-prioritarias.html",True),
                portal("miteco-mapmm-progress",MITECO+"novedades-avances.html")],
        lambda:[api("obis-occurrences",jurl("https://api.obis.org/v3/occurrence",geometry="POLYGON((-0.861 37.632,-0.718 37.632,-0.718 37.820,-0.861 37.820,-0.861 37.632))",size=1),lambda d:obis_summary(d,classifier))],
        lambda:[api("worms-taxonomy","https://www.marinespecies.org/rest/AphiaRecordsByName/"+quote("Hippocampus guttulatus")+"?like=false&marine_only=true",worms)],
        lambda:[api("openalex-works",jurl("https://api.openalex.org/works",search='"Mar Menor"',**{"per-page":3,"select":"id,doi,title,publication_year"}),openalex)],
        lambda:[api("pubmed-eutils",jurl("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi",db="pubmed",term='"Mar Menor"[Title/Abstract]',retmax=3,retmode="json"),pubmed)],
        lambda:[api("emodnet-bathymetry",jurl("https://ows.emodnet-bathymetry.eu/wms",service="WMS",version="1.3.0",request="GetCapabilities"),xml_summary,"application/xml")],
        lambda:[api("copernicus-dataspace",jurl("https://catalogue.dataspace.copernicus.eu/odata/v1/Products",**{"$filter":"Collection/Name eq 'SENTINEL-2' and ContentDate/Start ge 2024-07-16T00:00:00.000Z and ContentDate/Start lt 2024-07-19T00:00:00.000Z and OData.CSC.Intersects(area=geography'SRID=4326;POINT(-0.80 37.75)')","$top":1}),copernicus)]
    ]
    with ThreadPoolExecutor(max_workers=5) as pool:
        results=[r for group in pool.map(lambda f:f(),tasks) for r in group]
    for sid,reason in [("aemet-opendata","API key required"),("socib-data","API key required"),
                       ("copernicus-marine","authenticated product access not tested")]:
        results.append({"source_id":sid,"status":"not_tested","reason":reason})
    return {"checked_at":datetime.now(timezone.utc).isoformat(),"scope":"Manual bounded API and portal diagnostics; no data publication or ingestion approval",
            "geometry_reference":"metadata/zenodo-25014052-geography.json" if geometry else None,"results":results}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--geometry",type=Path)
    print(json.dumps(main(p.parse_args().geometry),indent=2,ensure_ascii=False))
