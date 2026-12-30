"""Read-only scoped approval evidence. No production collector or raw output."""
import argparse
import calendar
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
import hashlib
import io
import json
import re
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request
import zipfile

from scripts.validators.probe_zenodo_api import USER_AGENT, Client, ProbeError, METADATA_ACCEPT
from scripts.validators.probe_priority_sources import boe_summary
from scripts.validators.validate_sources import require, ValidationError
from scripts.validators.probe_remaining_sources import archive_summary

HOSTS={"api.crossref.org","api.datacite.org","www.boe.es","digital.csic.es","zenodo.org"}
LIMIT=2*1024*1024
CROSSREF_DOI="10.1016/j.marpolbul.2025.118347"
DATACITE_DOI="10.5281/zenodo.25014052"
CROSSREF="https://api.crossref.org/works/"+CROSSREF_DOI
DATACITE="https://api.datacite.org/dois/"+DATACITE_DOI
BOE="https://www.boe.es/datosabiertos/api/legislacion-consolidada/id/BOE-A-2022-16019/metadatos"
CSIC="https://digital.csic.es/bitstream/10261/402365/3/Rodriguez_et_al_2025_dataset.zip"
CSIC_SHA="a22316e2ffc87c03499c96875b330a0c41e9d9f1290ba0cf11f1b75efbbc67ae"
RECORDS={"zenodo-nautilus-11359174":11359174,"smartlagoon-swatplus-14929893":14929893,
         "zenodo-ect-track-6798292":6798292,"zenodo-sediment-carbon-23170105":23170105,
         "zenodo-sentinel-chl-18769187":18769187}

def permitted(url):
    p=urlsplit(url)
    return p.scheme=="https" and p.netloc in HOSTS and not p.fragment
class Redirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not permitted(newurl) or urlsplit(req.full_url).netloc!=urlsplit(newurl).netloc:
            raise ValidationError("unexpected redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def fetch(url,accept):
    require(permitted(url),"unexpected HTTPS host")
    req=Request(url,headers={"User-Agent":USER_AGENT,"Accept":accept,"Accept-Encoding":"identity"})
    with build_opener(Redirect()).open(req,timeout=15) as f:
        require(f.status==200 and permitted(f.geturl()),"unexpected response")
        raw=f.read(LIMIT+1)
        require(0<len(raw)<=LIMIT,"empty/oversized payload")
        mime=f.headers.get_content_type()
        require(mime in {"application/json","application/vnd.inveniordm.v1+json","application/xml","text/xml","application/octet-stream","application/zip"},"unexpected media type")
        return raw,{"http_status":200,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
                    "content_type":mime}
def iso(value):
    require(isinstance(value,str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}",value) is not None,"exact ISO day absent")
    return date.fromisoformat(value).isoformat()
def crossref_facts(raw):
    d=json.loads(raw)
    require(d.get("status")=="ok","Crossref application status")
    w=d["message"]
    require(w["DOI"].lower()==CROSSREF_DOI and w["type"]=="journal-article","exact DOI/type mismatch")
    require(any("mar menor" in t.lower() for t in w.get("title",[])),"lagoon title relevance not verified")
    # This record has month precision in published-print, no online date.
    # Bounds are calendar intervals, not a fabricated publication day.
    p=w["published-print"]["date-parts"][0]
    require(len(p)==2 and all(type(x) is int for x in p),"expected printed publication month absent")
    y,m=p;start=date(y,m,1).isoformat();end=date(y,m,calendar.monthrange(y,m)[1]).isoformat()
    require(w.get("published",{}).get("date-parts")==[p],"published date does not match print month")
    return {"record_count":1,"doi":w["DOI"].lower(),"publication_month":f"{y:04d}-{m:02d}",
            "coverage_start":start,"coverage_end":end,"date_precision":"month","date_basis":"Crossref published-print",
            "type":w["type"],"explicit_lagoon_title_match":True,
            "allowed_fields":["doi","publication_month","type","source_link"],"excluded":"authors, abstracts, full text, subjects, references, funding, coordinates and all other payload fields"}
def datacite_facts(raw):
    a=json.loads(raw)["data"]["attributes"]
    require(a["doi"].lower()==DATACITE_DOI and a.get("types",{}).get("resourceTypeGeneral")=="Dataset","exact DOI/type mismatch")
    require(a.get("state")=="findable","not a findable public DOI")
    require(any("mar menor" in t.get("title","").lower() for t in a["titles"]),"lagoon title relevance not verified")
    issued=[x["date"] for x in a.get("dates",[]) if x.get("dateType")=="Issued"]
    require(len(set(issued))==1,"unique issued date absent")
    day=iso(issued[0]);require(int(day[:4])==a["publicationYear"],"issued date/year conflict")
    require("25014052" in a.get("url",""),"pinned dataset version mismatch")
    return {"record_count":1,"doi":a["doi"].lower(),"publication_date":day,"date_basis":"DataCite Issued",
            "type":"Dataset","explicit_lagoon_title_match":True,"pinned_record_id":"25014052",
            "allowed_fields":["doi","publication_date","type","source_link"],
            "excluded":"authors, abstracts, file content, personal data and all other payload fields"}
def legal_facts(raw):
    d=boe_summary(raw,"BOE-A-2022-16019","19/2022")
    pub=datetime.strptime(d["publication_date"],"%Y%m%d").date().isoformat()
    update=datetime.strptime(d["metadata_updated"],"%Y%m%dT%H%M%SZ").isoformat()+"Z"
    return {"record_count":1,"identifier":d["identifier"],"number":d["number"],
            "publication_date":pub,"provider_metadata_updated":update,
            "explicit_lagoon_title_match":True,"legal_text_downloaded":False,
            "allowed_fields":["identifier","number","publication_date","provider_metadata_updated","source_link"],
            "excluded":"consolidated text, legal interpretation, validity conclusion, names and all other fields"}
def workbook_audit(raw):
    # A known archive, no new versions selected without review.
    require(hashlib.sha256(raw).hexdigest()==CSIC_SHA,"CSIC ZIP differs from previous reviewed snapshot")
    a=archive_summary(raw)
    from openpyxl import load_workbook
    out=[]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        files=[f for f in z.infolist() if f.filename.lower().endswith(".xlsx")]
        require(len(files)==1,"unexpected workbook count")
        x=z.read(files[0])
        with zipfile.ZipFile(io.BytesIO(x)) as zz:
            require(len(zz.infolist())<=500 and sum(i.file_size for i in zz.infolist())<=30*1024*1024,"workbook decompression bound")
        w=load_workbook(io.BytesIO(x),read_only=True,data_only=False,keep_links=False)
        try:
            require(len(w.worksheets)<=30,"too many workbook tabs")
            for sh in w.worksheets:
                require(sh.max_row is not None and sh.max_column is not None and
                        sh.max_row*sh.max_column<=1_000_000,"sheet extent beyond cap")
                rows=0;cells=Counter()
                for row in sh.iter_rows():
                    nonempty=False
                    for c in row:
                        if c.value is None:continue
                        nonempty=True
                        k="formula" if c.data_type=="f" else "date" if isinstance(c.value,(date,datetime)) else "numeric" if type(c.value) in (int,float) else "text_or_other"
                        cells[k]+=1
                    rows+=nonempty
                out.append({"sheet_index":len(out)+1,"reported_rows":sh.max_row,"reported_columns":sh.max_column,
                            "nonempty_rows":rows,"cell_kind_counts":dict(cells)})
        finally:w.close()
    return {"archive":a,"sheets":out,"workbook_sha256":hashlib.sha256(x).hexdigest(),
            "scope":"read-only workbook structure and cell types; not measurement semantics, data quality, geography or licence approval"}
def zenodo_inventory(raw,rid):
    d=json.loads(raw)
    require(str(d["id"])==str(rid),"record ID mismatch")
    require(d["access"]["record"]=="public" and d["access"]["files"]=="public","record or files not public")
    rights=[r.get("id") for r in d["metadata"].get("rights",[])]
    require("cc-by-4.0" in rights,"advertised rights differ")
    entries=d["files"]["entries"];require(isinstance(entries,dict) and bool(entries),"file entries absent")
    files=[]
    for f in entries.values():
        size=f["size"];require(type(size) is int and size>0,"invalid advertised file size")
        checksum=f.get("checksum","")
        require(isinstance(checksum,str) and re.fullmatch(r"md5:[0-9a-f]{32}",checksum),"no publisher MD5")
        ext=Path(f.get("key","")).suffix.lower()
        files.append({"extension":ext,"bytes":size,"publisher_md5_advertised":True})
    return {"record_id":rid,"rights_identifiers":rights,"advertised_file_count":len(files),
            "advertised_bytes":sum(f["bytes"] for f in files),"file_types":dict(Counter(f["extension"] for f in files)),
            "file_sizes":sorted(files,key=lambda f:(f["extension"],f["bytes"])),
            "scope":"publisher metadata only; no payload file download or upstream rights verification"}
def run(sid,url,accept,fn):
    try:
        raw,e=fetch(url,accept)
        return {"source_id":sid,"url":url,"status":"passed","transport":e,"result":fn(raw)}
    except HTTPError as e:
        c=e.code;e.close();return {"source_id":sid,"url":url,"status":"blocked","reason":"http_error","http_status":c}
    except (TimeoutError,URLError,ConnectionError):return {"source_id":sid,"url":url,"status":"blocked","reason":"network_timeout_or_error"}
    except (ValidationError,ValueError,TypeError,KeyError,IndexError,OSError,zipfile.BadZipFile,ImportError) as e:
        return {"source_id":sid,"url":url,"status":"blocked","reason":"response_validation_failed","error_type":type(e).__name__}
def main():
    jobs=[("crossref-works",CROSSREF,"application/json",crossref_facts),
          ("datacite-metadata",DATACITE,"application/json",datacite_facts),
          ("boe-api",BOE,"application/xml",legal_facts),
          ("csic-sgd-general",CSIC,"application/octet-stream",workbook_audit)]
    with ThreadPoolExecutor(max_workers=4) as executor:
        results=list(executor.map(lambda args:run(*args),jobs))
    # One at a time, no repeat for failed requests or access controls.
    for sid,rid in RECORDS.items():
        results.append(run(sid,"https://zenodo.org/api/records/"+str(rid),METADATA_ACCEPT,lambda b,rid=rid:zenodo_inventory(b,rid)))
    return {"checked_at":datetime.now(timezone.utc).isoformat(),"scope":"Manual scoped reference metadata validation and file inventory; no dataset ingestion or website publication",
            "results":results,"counts":dict(Counter(r["status"] for r in results)),"github_runner_verified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--crossref-only",action="store_true")
    a=p.parse_args()
    print(json.dumps(run("crossref-works",CROSSREF,"application/json",crossref_facts) if a.crossref_only else main(),indent=2,ensure_ascii=False))
