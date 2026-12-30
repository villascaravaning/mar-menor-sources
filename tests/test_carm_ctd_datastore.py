"""Synthetic software fixtures only, never environmental data."""
import unittest
from scripts.validators.probe_carm_ctd_datastore import datastore_csv, compare_rows, package_meta, permitted
from scripts.validators.validate_sources import ValidationError

def response():
    return {"resource_id":"r","total":2,"fields":[{"id":x} for x in ("_id","Fecha","Medias","Desviaciones")],
            "records":[{"_id":1,"Fecha":"2024/01/01","Medias":"1.0","Desviaciones":"0.1"},
                       {"_id":2,"Fecha":"2024/01/01","Medias":"1","Desviaciones":"0.10"}]}

class DatastoreTests(unittest.TestCase):
    def test_exact_decimal_multiset_with_duplicates(self):
        raw=datastore_csv(response(),"r")
        other=b"Fecha,Medias,Desviaciones\n2024/01/01,1,0.10\n2024/01/01,1.00,0.1\n"
        self.assertTrue(compare_rows(raw,other)["numeric_row_multisets_equal"])
        diff=compare_rows(raw,b"Fecha,Medias,Desviaciones\n2024/01/01,1,0.1\n")
        self.assertFalse(diff["numeric_row_multisets_equal"])
        self.assertEqual(diff["ckan_only_rows"],1)

    def test_partial_estimated_and_wrong_resource_rejected(self):
        for r in ({**response(),"total":3},{**response(),"total_was_estimated":True},{**response(),"resource_id":"x"}):
            with self.assertRaises(ValidationError): datastore_csv(r,"r")

    def test_duplicate_row_id_rejected(self):
        r=response();r["records"][1]["_id"]=1
        with self.assertRaises(ValidationError): datastore_csv(r,"r")

    def test_null_values_not_inferred(self):
        r=response();r["records"][0]["Medias"]=None
        with self.assertRaises(ValidationError): datastore_csv(r,"r")

    def test_bad_field_blocked(self):
        r=response();r["fields"].append({"id":"unknown"})
        with self.assertRaises(ValidationError): datastore_csv(r,"r")

    def test_scope_and_redirect_allowlist(self):
        self.assertTrue(permitted("https://datosabiertos.regiondemurcia.es/admin/api/3/action/package_show?id=x"))
        for url in ("http://datosabiertos.regiondemurcia.es/admin/api/3/action/package_show","https://other.invalid/admin/api/3/action/package_show","https://datosabiertos.regiondemurcia.es/other"):
            self.assertFalse(permitted(url))

    def test_package_must_be_public_and_match_resource(self):
        p={"name":"slug","private":False,"state":"active","resources":[{"url":"u","id":"r","datastore_active":True}]}
        self.assertEqual(package_meta(p,"slug","u")["resource_id"],"r")
        for bad in ({**p,"private":True},{**p,"resources":[]},{**p,"resources":[{"url":"u","id":"r","datastore_active":False}]}):
            with self.assertRaises(ValidationError):package_meta(bad,"slug","u")
