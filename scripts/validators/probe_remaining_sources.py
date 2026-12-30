"""Final diagnostic wave: small public requests only, no source approval or publication."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit, urlencode
from urllib.request import build_opener, HTTPRedirectHandler, Request
import xml.etree.ElementTree as ET

from scripts.validators.probe_zenodo_api import USER_AGENT
from scripts.validators.probe_secondary_sources import Page
from scripts.validators.validate_sources import require, ValidationError

LIMIT=2*1024*1024
HOSTS=set("""api.iucnredlist.org boe.es www.boe.es canalmarmenor.carm.es cds.climate.copernicus.eu centrodedescargas.cnig.es chsegura.es www.chsegura.es contrataciondelestado.es cordis.europa.eu datos.gob.es digital.csic.es ec.europa.eu econet.carm.es graph.openaire.eu info.igme.es mapas.igme.es marmenor.upct.es nereidas.um.es portalrecerca.uab.cat portuscopia.puertos.es pro.iepnb.gob.es transparencia.carm.es water.europa.eu www.asambleamurcia.es www.borm.es www.catastro.hacienda.gob.es www.eea.europa.eu www.ieo.es www.imida.es www.ine.es servicios.ine.es www.infosubvenciones.es www.mapa.gob.es www.miteco.gob.es www.poderjudicial.es www.tribunalconstitucional.es zenodo.org wms.mapa.gob.es wms.mapama.gob.es www.fega.gob.es sigpac-hubcloud.es ovc.catastro.meh.es servicios.idee.es datosabiertos.carm.es transparencia.carm.es discodata.eea.europa.eu api.openaire.eu api.datacite.org dataverse.csuc.cat www.dataverse.csuc.cat""".split())
# Fixed paths for the reviewed sources. These requests never follow a discovered download link.
WMS={
 "sigpac-mapa-fega":"https://wms.mapa.gob.es/sigpac/wms",
 "mapa-wms":"https://wms.mapama.gob.es/sig/Agricultura/MapaCultivos2000-2010",
 "catastro-inspire":"https://ovc.catastro.meh.es/cartografia/INSPIRE/spadgcwms.aspx",
 "ign-siose":"https://servicios.idee.es/wms-inspire/ocupacion-suelo",
 "igme-isopiezas":"https://mapas.igme.es/gis/services/Cartografia_Tematica/IGME_Hidrogeologico_200/MapServer/WMSServer"}
DATOS="https://datos.gob.es/apidata/catalog/dataset/"
CATALOG_IDS={
 "csic-sgd-general":"ea0041268-hydrological-physicochemical-and-microbial-characterization-of-the-mar-menor-lagoon-and-its-groundwater-sources-general-dataset-dataset",
 "csic-sgd-microbial-supplement":"ea0041268-informacion-de-apoyo-impacto-de-la-descarga-submarina-de-aguas-subterraneas-en-comunidades-microbianas-en-una-laguna-costera-altamente-antropizada-mar-menor-se-espana-dataset-traduccion-automatica",
 "datos-gob-catalogue":"a14002961-estaciones-meteorologicas-de-la-red-siam-carm1"}
AUTH={"iucn-redlist":"IUCN API v4 key and use/republication terms required",
      "cds-era5":"CDS personal API token and dataset terms acceptance required for selected access method",
      "cds-agromet":"CDS personal API token and dataset terms acceptance required; product selection and coverage unresolved"}
def no_fragment(u):
    p=urlsplit(u);return urlunsplit(p._replace(fragment=""))
def permitted(u):
    p=urlsplit(u)
    return p.scheme=="https" and p.netloc in HOSTS and not p.fragment
def host_group(u):
    h=urlsplit(u).netloc
    for d in ("boe.es","chsegura.es","carm.es","mapa.gob.es","mapama.gob.es","eea.europa.eu","marmenor.upct.es","datos.gob.es"):
        if h==d or h.endswith("."+d):return d
    return h
class Redirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not permitted(newurl) or host_group(req.full_url)!=host_group(newurl):
            raise ValidationError("redirect outside same reviewed organisation")
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def url(base,**params):return base+"?"+urlencode(params)
def read(u, mode="full", accept="*/*"):
    require(permitted(u),"unapproved HTTPS host")
    headers={"User-Agent":USER_AGENT,"Accept":accept,"Accept-Encoding":"identity"}
    if mode=="pdf":headers["Range"]="bytes=0-1023"
    req=Request(u,headers=headers)
    with build_opener(Redirect()).open(req,timeout=12) as res:
        require(res.status in (200,206) and permitted(res.geturl()),"unexpected HTTP response")
        cap=1024 if mode=="pdf" else 512*1024 if mode=="html" else LIMIT+1
        b=res.read(cap)
        enc=res.headers.get("Content-Encoding","").lower()
        if enc=="gzip":
            # Never decompress an unbounded or intentionally partial document.
            require(mode=="full" and len(b)<=LIMIT,"compressed partial payload")
            with gzip.GzipFile(fileobj=io.BytesIO(b)) as g:b=g.read(LIMIT+1)
        require(bool(b) and len(b)<=LIMIT,"empty or oversized response")
        e={"http_status":res.status,"content_type":res.headers.get_content_type(),"bytes_read":len(b),
           "sha256_of_bytes_read":hashlib.sha256(b).hexdigest(),
           "response_scope":"bounded prefix only" if mode!="full" else "full response within cap"}
        if res.geturl()!=u:e["final_url"]=res.geturl()
        return b,e
def root_xml(b):
    require(b"<!ENTITY" not in b.upper(),"XML entity declaration refused")
    return ET.fromstring(b)
def local_name(x):return x.rsplit("}",1)[-1]
def wms_summary(b):
    root=root_xml(b)
    require(local_name(root.tag) in ("WMS_Capabilities","WMT_MS_Capabilities"),"not WMS capabilities")
    names=[c.text for x in root.iter() if local_name(x.tag)=="Layer" for c in x if local_name(c.tag)=="Name" and c.text]
    require(bool(names),"no named WMS layers")
    return {"named_layers":len(set(names)),"layer_names":sorted(set(names))[:12],
            "scope":"service capabilities only; no parcels, pixels, ownership, measurements or exact local coverage verified"}
def thredds_summary(b):
    x=root_xml(b)
    require(local_name(x.tag)=="catalog","wrong THREDDS root")
    refs=[a for a in x.iter() if local_name(a.tag)=="catalogRef"]
    files=[a for a in x.iter() if local_name(a.tag)=="dataset" and a.get("urlPath")]
    require(bool(refs or files),"empty catalogue")
    nc=[a for a in files if a.get("urlPath","").lower().endswith((".nc",".nc4"))]
    return {"child_catalogues":len(refs),"dataset_entries":len(files),"netcdf_entries":len(nc),
            "scope":"catalogue entries only, not time series or observations"}
def portal_summary(b):
    h=Page();h.feed(b.decode("utf-8",errors="replace"));title=" ".join(h.title).strip()
    lo=title.lower()
    if any(w in lo for w in ("radware","captcha","access denied","attention required","just a moment","request rejected","forbidden")):
        return "blocked",{"reason":"access_challenge"}
    require(bool(title),"HTML title absent; content not verified")
    return "portal_only",{"page_title":title[:200],"scope":"HTML prefix; no document content, data values or completeness verified"}
def json_data(b):
    d=json.loads(b);require(isinstance(d,(dict,list)),"invalid JSON shape");return d
def ine_summary(d):
    require(isinstance(d,list) and len(d)>0,"no INE series")
    matches=[r for r in d if any(x in (r.get("Nombre","").lower()) for x in ("cartagena","san javier","san pedro del pinatar","alcázares"))]
    require(bool(matches),"no local municipality candidates")
    require(all(isinstance(x.get("Data"),list) for x in matches),"no series data arrays")
    return {"series_returned":len(d),"lagoon_municipality_name_candidates":len(matches),
            "nonmissing_sample_values":sum(row.get("Valor") is not None for x in matches for row in x["Data"]),
            "scope":"municipality demographic statistics, not lagoon-specific indicators or catchment population"}
def eurostat_summary(d):
    require(d.get("class")=="dataset" and "ES62" in d["dimension"]["geo"]["category"]["index"],"wrong regional dataset")
    require("2024" in d["dimension"]["time"]["category"]["index"],"wrong time")
    size=d.get("size");require(isinstance(size,list) and all(type(v) is int and v>0 for v in size),"bad dimension")
    return {"region":"ES62","year":2024,"dimensions":d["id"],"returned_cell_count":len(d["value"]),
            "unit":list(d["dimension"]["unit"]["category"]["index"]),"scope":"Murcia NUTS2 demographic context; not Mar Menor municipality or catchment"}
def catalog_summary(d,expected):
    require(isinstance(d,dict),"wrong catalogue structure")
    items=d.get("result",{}).get("items",[])
    require(len(items)==1 and expected in json.dumps(items[0],ensure_ascii=False),"exact catalogue identity absent")
    return {"matched_records":1,"catalogue_id":expected,"scope":"registered metadata only; no distribution file or licence scope verified"}
def datacite_summary(d):
    a=d["data"]["attributes"]
    require(a["doi"].lower()=="10.34810/data1894","dataset DOI mismatch")
    return {"doi":a["doi"],"rights_identifiers":[x.get("rightsIdentifier") for x in a.get("rightsList",[]) if x.get("rightsIdentifier")],
            "scope":"dataset DOI metadata, not article DOI or sediment-data file"}
def openaire_summary(d):
    require(isinstance(d,dict) and isinstance(d.get("header"),dict) and 0<len(d.get("results",[]))<=2,"wrong OpenAIRE response")
    return {"sample_records":len(d["results"]),"scope":"bibliographic candidates; not full text or independent scientific validation"}
def siam_summary(b):
    import csv
    rows=list(csv.reader(io.StringIO(b.decode("utf-8-sig")),delimiter=";"))
    if len(rows[0])<2:rows=list(csv.reader(io.StringIO(b.decode("utf-8-sig"))))
    require(len(rows)>1 and len(rows[0])>=2 and all(len(r)==len(rows[0]) for r in rows[1:] if r),"unexpected station CSV")
    # Headers and counts only; no station coordinate values returned.
    return {"header_columns":len(rows[0]),"records":sum(bool(r) for r in rows[1:]),"scope":"regional station inventory, not observations or independently verified catchment"}
def api_probe(sid,u,fn,kind="json",scope="bounded_api_pass"):
    b,e=read(u,accept="application/json" if kind=="json" else "*/*")
    summary=fn(json_data(b) if kind=="json" else b)
    return dict(source_id=sid,url=u,status=scope,evidence=e,summary=summary)
def probe(r):
    sid=r["source_id"];u=no_fragment(r["source_url"])
    if sid=="historical-integrated-24086446":
        return {"source_id":sid,"url":u,"status":"previously_verified","summary":{"scope":"Prior pinned Zenodo v4 and 9 files verified 2026-12-29; not re-downloaded","manifest":"metadata/zenodo-api-test-results.json"}}
    if sid in AUTH:return {"source_id":sid,"url":u,"status":"not_tested","reason":AUTH[sid]}
    if sid in WMS:
        u=url(WMS[sid],service="WMS",version="1.3.0",request="GetCapabilities")
        return api_probe(sid,u,wms_summary,"xml","related_api_pass" if sid in ("igme-isopiezas","ign-siose") else "bounded_api_pass")
    if sid.startswith("upct-") and "/thredds/catalog/" in u:
        u=u.replace("catalog.html","catalog.xml")
        return api_probe(sid,u,thredds_summary,"xml")
    if sid in CATALOG_IDS:
        expected=CATALOG_IDS[sid];u=DATOS+expected
        return api_probe(sid,u,lambda d:catalog_summary(d,expected))
    if sid=="cora-sediment-metals":
        u="https://api.datacite.org/dois/10.34810/data1894"
        return api_probe(sid,u,datacite_summary)
    if sid=="ine-statistics":
        u="https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/2883?nult=1"
        return api_probe(sid,u,ine_summary)
    if sid=="eurostat-data":
        u=url("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_r_pjanaggr3",lang="EN",geo="ES62",time="2024",sex="T",age="TOTAL",unit="NR")
        return api_probe(sid,u,eurostat_summary)
    if sid=="openaire-graph":
        u=url("https://api.openaire.eu/graph/v4/research-products",search="Mar Menor",page_size=2,select="id,mainTitle,publicationDate")
        return api_probe(sid,u,openaire_summary)
    if sid=="imida-siam":
        u="https://datosabiertos.carm.es/odata/Agricultura/IMIDA_estaciones.csv"
        return api_probe(sid,u,siam_summary,"csv","related_api_pass")
    # BOE API documentation is paired with the two successful exact law requests in the preceding wave.
    if sid=="boe-api":
        return {"source_id":sid,"url":u,"status":"previously_verified","summary":{"scope":"Two exact law API tests 2026-12-29; no full legal analysis","manifest":"metadata/priority-api-test-results.json"}}
    if sid=="bdns-api":
        # Public calls only, not concessions or named beneficiaries. Explicit page-size and title filter.
        u=url("https://www.infosubvenciones.es/bdnstrans/api/convocatorias",page=0,pageSize=2,descripcion="Mar Menor")
        def calls(d):
            require(isinstance(d,dict) and isinstance(d.get("content"),list) and len(d["content"])<=2,"unexpected page")
            require(all("mar menor" in json.dumps(x,ensure_ascii=False).lower() for x in d["content"]),"filter not verified")
            require(bool(d["content"]),"no candidate in bounded page")
            return {"sample_calls":len(d["content"]),"scope":"candidate grant calls; not awards, payments, beneficiaries or expenditure"}
        return api_probe(sid,u,calls)
    pdf=("pdf" in r["access_type"].lower() or ".pdf" in urlsplit(u).path.lower()) and sid not in ("umu-monitoring-2023",)
    if sid=="umu-monitoring-2023":
        # Prior wave encountered access controls at this host; no further automated request in this wave.
        return {"source_id":sid,"url":u,"status":"not_tested","reason":"Prior Canal Mar Menor access challenges; no automated PDF request attempted"}
    if pdf:
        b,e=read(u,"pdf","application/pdf")
        require(b.startswith(b"%PDF-"),"no PDF signature at bounded prefix")
        return {"source_id":sid,"url":u,"status":"document_prefix_pass","evidence":e,"summary":{"scope":"PDF signature only, not document text or legal/reuse validation"}}
    b,e=read(u,"html","text/html")
    status,s=portal_summary(b)
    return {"source_id":sid,"url":u,"status":status,"evidence":e,"summary":s}
def attempted_url(r):
    sid=r["source_id"];u=no_fragment(r["source_url"])
    if sid in WMS:return url(WMS[sid],service="WMS",version="1.3.0",request="GetCapabilities")
    if sid in CATALOG_IDS:return DATOS+CATALOG_IDS[sid]
    if sid.startswith("upct-") and "/thredds/catalog/" in u:return u.replace("catalog.html","catalog.xml")
    if sid=="imida-siam":return "https://datosabiertos.carm.es/odata/Agricultura/IMIDA_estaciones.csv"
    if sid=="bdns-api":return url("https://www.infosubvenciones.es/bdnstrans/api/convocatorias",page=0,pageSize=2,descripcion="Mar Menor")
    return u
def safe_probe(r):
    try:return probe(r)
    except HTTPError as e:
        c=e.code;e.close();return {"source_id":r["source_id"],"url":attempted_url(r),"status":"blocked","reason":"http_error","http_status":c}
    except (TimeoutError,URLError,ConnectionError):return {"source_id":r["source_id"],"url":attempted_url(r),"status":"blocked","reason":"network_timeout_or_error"}
    except (ValidationError,ValueError,TypeError,KeyError,IndexError,OSError,ET.ParseError) as e:
        return {"source_id":r["source_id"],"url":attempted_url(r),"status":"blocked","reason":"response_validation_failed","error_type":type(e).__name__}
def atom_summary(b):
    x=root_xml(b)
    require(x.tag=="{http://www.w3.org/2005/Atom}feed","not an Atom feed")
    entries=x.findall("{http://www.w3.org/2005/Atom}entry")
    require(bool(entries),"empty feed")
    return {"entries":len(entries),"scope":"download catalogue only; no agricultural parcels or local areas retrieved"}
def catalog_xml_summary(b, expected):
    x=root_xml(b)
    require(local_name(x.tag)=="RDF","not RDF catalogue")
    matches=[e for e in x.iter() if local_name(e.tag)=="Dataset"]
    require(len(matches)>=1 and expected in b.decode("utf-8","replace"),"dataset identity absent")
    return {"catalogue_id":expected,"dataset_elements":len(matches),"scope":"RDF metadata; no dataset payload read"}
def siam_json_summary(d):
    # Some regional endpoints wrap the records; require list of objects and station-specific field names.
    rows=d if isinstance(d,list) else next((d[k] for k in ("data","value","results","estaciones") if isinstance(d.get(k),list)),None)
    require(rows and all(isinstance(r,dict) for r in rows),"no SIAM station rows")
    fields=set().union(*(r.keys() for r in rows))
    require(any("estaci" in f.lower() or "codigo" in f.lower() for f in fields),"station identity not verified")
    return {"station_rows":len(rows),"fields":sorted(fields),"scope":"station inventory only, not weather observations"}
def bdns_summary(d):
    require(isinstance(d,dict) and isinstance(d.get("content"),list) and 0<len(d["content"])<=2,"unexpected bounded page")
    require(all("mar menor" in json.dumps(x,ensure_ascii=False).lower() for x in d["content"]),"Mar Menor description filter not verified")
    return {"sample_calls":len(d["content"]),"scope":"grant-call candidates only; not concessions, payments or expenditure"}
def archive_summary(b):
    import zipfile
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        entries=[f for f in z.infolist() if not f.is_dir()]
        require(0<len(entries)<=100 and sum(f.file_size for f in entries)<=20*1024*1024,"unsafe archive extent")
        require(all(not f.filename.startswith(("/", chr(92))) and ".." not in Path(f.filename).parts for f in entries),"unsafe archive path")
        require(z.testzip() is None,"archive CRC failed")
        return {"members":len(entries),"uncompressed_bytes":sum(f.file_size for f in entries),
                "extensions":dict(Counter(Path(f.filename).suffix.lower() for f in entries)),
                "scope":"ZIP structure and CRC only; publisher checksum, actual data content and QC not verified"}
def microbial_doi(d):
    a=d["data"]["attributes"]
    require(a["doi"].lower()=="10.20350/digitalcsic/17911" and a.get("types",{}).get("resourceTypeGeneral")=="Dataset","DOI type or identity mismatch")
    return {"doi":a["doi"],"rights_identifiers":[x.get("rightsIdentifier") for x in a.get("rightsList",[]) if x.get("rightsIdentifier")],
            "scope":"supporting dataset metadata, not content or overlap verification"}
def followup(root,extra=False):
    rows={r["source_id"]:r for r in json.loads((root/"data/kilderegister.json").read_text())["sources"]}
    plan=[
      ("sigpac-mapa-fega","https://www.fega.gob.es/atom/es.fega.sigpac.xml",atom_summary,"xml","related_api_pass"),
      ("sigpac-mapa-fega",url("https://sigpac-hubcloud.es/wms",service="WMS",version="1.3.0",request="GetCapabilities"),wms_summary,"xml","bounded_api_pass"),
      ("bdns-api",url("https://www.infosubvenciones.es/bdnstrans/api/convocatorias/busqueda",page=0,pageSize=2,order="numeroConvocatoria",direccion="asc",vpd="GE",descripcion="Mar Menor",descripcionTipoBusqueda=2),bdns_summary,"json","bounded_api_pass"),
      ("imida-siam","https://transparencia.carm.es/rest-services/services/restAPI/ImidaEstaciones",siam_json_summary,"json","related_api_pass"),
      ("csic-sgd-general",rows["csic-sgd-general"]["source_url"]+".xml",lambda b:catalog_xml_summary(b,CATALOG_IDS["csic-sgd-general"]),"xml","related_api_pass"),
      ("csic-sgd-microbial-supplement",rows["csic-sgd-microbial-supplement"]["source_url"]+".xml",lambda b:catalog_xml_summary(b,CATALOG_IDS["csic-sgd-microbial-supplement"]),"xml","related_api_pass"),
      ("datos-gob-catalogue","https://datos.gob.es/es/catalogo/"+CATALOG_IDS["datos-gob-catalogue"]+".xml",lambda b:catalog_xml_summary(b,CATALOG_IDS["datos-gob-catalogue"]),"xml","related_api_pass"),
    ]
    if extra:
        plan=[
          ("csic-sgd-general",rows["csic-sgd-general"]["api_url"],archive_summary,"zip","archive_structure_pass"),
          ("csic-sgd-microbial-supplement","https://api.datacite.org/dois/10.20350/digitalCSIC/17911",microbial_doi,"json","related_api_pass"),
        ]
    def check(t):
        sid,u,fn,kind,status=t
        try:return api_probe(sid,u,fn,kind,status)
        except HTTPError as e:
            c=e.code;e.close();return {"source_id":sid,"url":u,"status":"blocked","reason":"http_error","http_status":c}
        except (URLError,TimeoutError,ConnectionError):return {"source_id":sid,"url":u,"status":"blocked","reason":"network_timeout_or_error"}
        except (ValidationError,ValueError,TypeError,KeyError,IndexError,OSError,ET.ParseError) as e:
            return {"source_id":sid,"url":u,"status":"blocked","reason":"response_validation_failed","error_type":type(e).__name__}
    # Keep one request at a time for any host.
    groups=defaultdict(list)
    for t in plan:groups[host_group(t[1])].append(t)
    with ThreadPoolExecutor(max_workers=5) as pool:
        return [r for g in pool.map(lambda ts:[check(t) for t in ts],groups.values()) for r in g]

def main(root,checkpoint=None):
    rows=json.loads((root/"data/kilderegister.json").read_text())["sources"]
    rows=[r for r in rows if not ("priority_api_probe_status" in r or "secondary_api_probe_status" in r)]
    groups=defaultdict(list)
    for r in rows:groups[host_group(attempted_url(r))].append(r)
    def group(rs):
        return [safe_probe(r) for r in rs]
    results=[]
    with ThreadPoolExecutor(max_workers=8) as pool:
        for fut in as_completed([pool.submit(group,g) for g in groups.values()]):
            for x in fut.result():
                results.append(x)
                if checkpoint:
                    with checkpoint.open("a",encoding="utf-8") as f:f.write(json.dumps(x,ensure_ascii=False)+"\n")
    results.sort(key=lambda x:x["source_id"])
    return {"checked_at":datetime.now(timezone.utc).isoformat(),"scope":"Read-only pre-ingestion diagnostics, no source approval",
            "results":results,"counts":dict(Counter(r["status"] for r in results)),
            "github_runner_verified":False,"approved_sources_added":0}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--checkpoint",type=Path)
    p.add_argument("--followup",action="store_true");p.add_argument("--extra",action="store_true");p.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[2]);a=p.parse_args()
    print(json.dumps(followup(a.root,a.extra) if a.followup or a.extra else main(a.root,a.checkpoint),indent=2,ensure_ascii=False))
