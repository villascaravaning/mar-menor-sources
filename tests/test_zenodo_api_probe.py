"""Synthetic transport/integrity tests only. Not evidence of Zenodo availability."""
from copy import deepcopy
from email.message import Message
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
from urllib.error import HTTPError, URLError
from urllib.parse import quote

from scripts.validators.probe_zenodo_api import (
    API, LATEST, RECORD_ID, PARENT_ID, METADATA_ACCEPT, Client, ProbeError, ZenodoRedirects,
    check_metadata, check_latest, probe, public_zenodo_url, pinned_inventory,
)

def headers(content_type="application/json", **extra):
    d = Message()
    d["Content-Type"] = content_type
    for k,v in extra.items(): d[k.replace("_","-")] = str(v)
    return d

class Response(io.BytesIO):
    status=200
    def __init__(self,body,url=API,content_type="application/json",**extra):
        super().__init__(body)
        self.url=url; self.headers=headers(content_type,**extra)
    def geturl(self): return self.url

class ZenodoProbeTests(unittest.TestCase):
    def setUp(self):
        # Synthetic documentation file only, not a medical/environmental observation.
        self.payload=b"test-only"
        self.name="sample fixture.txt"
        self.inventory={self.name:{"name":self.name,"size":len(self.payload),
                        "md5":hashlib.md5(self.payload).hexdigest(),
                        "sha256":hashlib.sha256(self.payload).hexdigest()}}
        self.url=API+"/files/"+quote(self.name,safe="")+"/content"
        self.record={"id":RECORD_ID,"parent":{"id":PARENT_ID,"pids":{"doi":{"identifier":"10.5281/zenodo."+PARENT_ID}}},
          "pids":{"doi":{"identifier":"10.5281/zenodo."+RECORD_ID}},"is_published":True,"is_draft":False,
          "versions":{"index":4,"is_latest":True},"access":{"record":"public","files":"public","embargo":{"active":False}},
          "metadata":{"rights":[{"id":"cc-by-4.0"}]},"links":{"latest":LATEST},
          "files":{"entries":{self.name:{"key":self.name,"access":{"hidden":False},"size":len(self.payload),
                          "checksum":"md5:"+self.inventory[self.name]["md5"],"links":{"content":self.url}}}}}
    def response(self,record=None,url=API):
        return Response(json.dumps(record or self.record).encode(),url,METADATA_ACCEPT)
    def client(self,*results):
        opener=Mock();opener.open.side_effect=results
        return Client(opener=opener,sleep=Mock()),opener
    def test_pinned_inventory_is_complete(self):
        root=Path(__file__).resolve().parents[1]
        inv=pinned_inventory(root)
        self.assertEqual(len(inv),9)
        self.assertEqual(sum(f["size"] for f in inv.values()),29308073)
    def test_metadata_match(self):
        summary,urls=check_metadata(self.record,self.inventory)
        self.assertEqual(summary["version_index"],4);self.assertEqual(urls[self.name],self.url)
    def test_checksum_file_size_access_license_url_changes_block(self):
        for mutation in ("checksum","size","license","embargo","url","hidden","extra"):
            with self.subTest(mutation=mutation):
                r=deepcopy(self.record);f=r["files"]["entries"][self.name]
                if mutation=="checksum": f["checksum"]="md5:"+"0"*32
                if mutation=="size": f["size"]+=1
                if mutation=="license": r["metadata"]["rights"]=[{"id":"other"}]
                if mutation=="embargo": r["access"]["embargo"]["active"]=True
                if mutation=="url": f["links"]["content"]="https://example.com/file"
                if mutation=="hidden": f["access"]["hidden"]=True
                if mutation=="extra": r["files"]["entries"]["new.txt"]={}
                with self.assertRaises(ValueError):check_metadata(r,self.inventory)
    def test_external_redirect_blocked(self):
        from urllib.request import Request
        self.assertFalse(public_zenodo_url("https://zenodo.org.example.com/api/records/1"))
        self.assertFalse(public_zenodo_url("https://zenodo.org:443/api/records/1"))
        self.assertFalse(public_zenodo_url("http://zenodo.org/api/records/1"))
        self.assertFalse(public_zenodo_url(API+"?access_token=secret"))
        with self.assertRaises(ProbeError):
            ZenodoRedirects().redirect_request(Request(API),None,302,"",{},"https://outside.invalid/file")
    def test_live_metadata_only_uses_two_gets(self):
        c,op=self.client(self.response(),self.response(url=LATEST))
        r=probe(self.inventory,c)
        self.assertEqual(r["status"],"metadata_only_passed");self.assertEqual(op.open.call_count,2)
        for call in op.open.call_args_list:
            self.assertEqual(call.args[0].get_method(),"GET")
            self.assertNotIn("Authorization",call.args[0].headers)
            self.assertEqual(call.args[0].get_header("Accept"), METADATA_ACCEPT)
    def test_new_version_stops_before_file_download(self):
        r=deepcopy(self.record);r["id"]="25014053";r["pids"]["doi"]["identifier"]="10.5281/zenodo.25014053";r["versions"]["index"]=5
        c,op=self.client(self.response(),self.response(r,LATEST))
        result=probe(self.inventory,c,download=True)
        self.assertEqual(result["status"],"new_version_review_required");self.assertEqual(op.open.call_count,2)
    def test_latest_wrong_concept_rejected(self):
        r=deepcopy(self.record);r["parent"]["id"]="999"
        with self.assertRaises(ValueError):check_latest(r)
    def test_same_id_wrong_version_rejected(self):
        r=deepcopy(self.record);r["versions"]["index"]=5
        with self.assertRaises(ValueError):check_latest(r)
    def test_successful_synthetic_transport(self):
        c,op=self.client(self.response(),self.response(url=LATEST),
              Response(self.payload,self.url,"text/plain",Content_Length=len(self.payload)))
        r=probe(self.inventory,c,download=True)
        self.assertEqual(r["status"],"file_integrity_passed")
        self.assertTrue(r["live_file_download_verified"])
        self.assertEqual(r["files"][0]["origin"],"live_api_download")
    def test_same_size_corrupt_payload_not_accepted(self):
        c,_=self.client(self.response(),self.response(url=LATEST),
              Response(b"wrongdata",self.url,"text/plain",Content_Length=len(self.payload)))
        r=probe(self.inventory,c,download=True)
        self.assertEqual(r["status"],"file_validation_failed");self.assertFalse(r["live_file_download_verified"])
    def test_truncated_oversize_html_transfer_blocked(self):
        for body,mime,kind in [(b"x","text/plain","truncated_file"),
                              (b"012345678901","text/plain","file_size_limit_exceeded"),
                              (b"<html>","text/html","unexpected_file_content_type")]:
            with self.subTest(kind=kind):
                c,_=self.client(self.response(),self.response(url=LATEST),Response(body,self.url,mime))
                r=probe(self.inventory,c,download=True)
                self.assertEqual(r["files"][0]["error"],kind)
    def test_429_respects_retry_after(self):
        c,op=self.client(HTTPError(API,429,"",headers(Retry_After=3),None),self.response())
        result,attempts=c.json(API)
        self.assertEqual(attempts,2);c.sleep.assert_called_once_with(3)
    def test_long_retry_after_fails_without_early_retry(self):
        c,op=self.client(HTTPError(API,429,"",headers(Retry_After=120),None))
        with self.assertRaisesRegex(ProbeError,"server_requested_longer_backoff"):c.json(API)
        c.sleep.assert_not_called();self.assertEqual(op.open.call_count,1)
    def test_504_bounded_retries(self):
        c,op=self.client(*[HTTPError(API,504,"",headers(),None) for _ in range(3)])
        r=probe(self.inventory,c)
        self.assertEqual(r["http_status"],504);self.assertEqual(op.open.call_count,3)
    def test_403_no_retry(self):
        c,op=self.client(HTTPError(API,403,"",headers(),None))
        r=probe(self.inventory,c)
        self.assertEqual(r["http_status"],403);self.assertEqual(op.open.call_count,1)
    def test_network_failure_reported(self):
        c,op=self.client(*[URLError(TimeoutError()) for _ in range(3)])
        r=probe(self.inventory,c)
        self.assertEqual(r["error"],"network_timeout");self.assertFalse(r["live_file_download_verified"])
    def test_offline_never_calls_network_and_preserves_original(self):
        c,op=self.client()
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/self.name;p.write_bytes(self.payload)
            r=probe(self.inventory,c,snapshot=self.record,local=Path(td))
            self.assertEqual(r["status"],"file_integrity_passed")
            self.assertEqual(r["latest"]["status"],"not_live_checked")
            self.assertEqual(r["files"][0]["origin"],"existing_local_file")
            self.assertEqual(p.read_bytes(),self.payload)
        op.open.assert_not_called()
    def test_verified_local_cache_not_downloaded_again(self):
        c,op=self.client(self.response(),self.response(url=LATEST))
        with tempfile.TemporaryDirectory() as td:
            (Path(td)/self.name).write_bytes(self.payload)
            r=probe(self.inventory,c,download=True,local=Path(td))
        self.assertEqual(r["status"],"file_integrity_passed")
        self.assertFalse(r["live_file_download_verified"]);self.assertEqual(op.open.call_count,2)
    def test_invalid_cached_file_preserved_then_temp_retry(self):
        c,op=self.client(self.response(),self.response(url=LATEST),Response(self.payload,self.url,"text/plain"))
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/self.name;p.write_bytes(b"bad")
            r=probe(self.inventory,c,download=True,local=Path(td))
            self.assertEqual(p.read_bytes(),b"bad")
        self.assertTrue(r["live_file_download_verified"]);self.assertEqual(op.open.call_count,3)

if __name__=="__main__":unittest.main()
