"""Synthetic parser and scheduling tests; no fixtures used as source evidence."""
import json
import unittest
from scripts.validators.audit_conditional_sources import crossref_facts,datacite_facts,CROSSREF_DOI,DATACITE_DOI,zenodo_inventory
from scripts.validators.validate_sources import validate_automation_permission,ValidationError

class ConditionalSourceTests(unittest.TestCase):
    def test_crossref_month_not_invented_day(self):
        w={"DOI":CROSSREF_DOI,"type":"journal-article","title":["Mar Menor fixture"],"published-print":{"date-parts":[[2025,11]]},"published":{"date-parts":[[2025,11]]}}
        d={"status":"ok","message":w};result=crossref_facts(json.dumps(d).encode())
        self.assertEqual(result["publication_month"],"2025-11")
        self.assertEqual(result["coverage_end"],"2025-11-30")
        self.assertNotIn("publication_date",result)
        self.assertNotIn("title",result)
        w["DOI"]="10.1234/fixture"
        with self.assertRaises(ValidationError):crossref_facts(json.dumps(d).encode())

    def test_datacite_exact_day_and_version(self):
        a={"doi":DATACITE_DOI,"types":{"resourceTypeGeneral":"Dataset"},"state":"findable","titles":[{"title":"Mar Menor fixture"}],"dates":[{"date":"2026-12-09","dateType":"Issued"}],"publicationYear":2026,"url":"https://zenodo.org/records/25014052"}
        d={"data":{"attributes":a}}
        self.assertEqual(datacite_facts(json.dumps(d).encode())["publication_date"],"2026-12-09")
        a["dates"][0]["date"]="2026"
        with self.assertRaises(ValidationError):datacite_facts(json.dumps(d).encode())

    def test_zenodo_metadata_inventory_no_names(self):
        d={"id":123,"access":{"record":"public","files":"public"},"metadata":{"rights":[{"id":"cc-by-4.0"}]},"files":{"entries":{"fixture.csv":{"key":"fixture.csv","size":10,"checksum":"md5:"+"a"*32}}}}
        r=zenodo_inventory(json.dumps(d).encode(),123)
        self.assertEqual(r["advertised_bytes"],10)
        self.assertNotIn("fixture",json.dumps(r))
        d["access"]["files"]="restricted"
        with self.assertRaises(ValidationError):zenodo_inventory(json.dumps(d).encode(),123)

    def test_manual_reference_cannot_schedule(self):
        s=[{"source_id":"reference","approval_status":"approved","validation_evidence":{"approval_scope_type":"manual_reference_snapshot","scheduled_collection_allowed":False,"production_runtime_verified":False}}]
        validate_automation_permission({"automation_enabled":False,"production_source_ids":[]},s)
        for status in [{"automation_enabled":True},{"automation_enabled":True,"production_source_ids":["reference"]},{"automation_enabled":False,"production_source_ids":["reference"]}]:
            with self.assertRaises(ValidationError):validate_automation_permission(status,s)

    def test_explicit_runner_gate(self):
        s=[{"source_id":"candidate","approval_status":"approved","validation_evidence":{"scheduled_collection_allowed":True,"production_runtime_verified":True}}]
        validate_automation_permission({"automation_enabled":True,"production_source_ids":["candidate"]},s)
        s[0]["validation_evidence"]["production_runtime_verified"]=False
        with self.assertRaises(ValidationError):validate_automation_permission({"automation_enabled":True,"production_source_ids":["candidate"]},s)

    def test_csic_screen_preserves_missing_and_invalid_coordinates(self):
        from datetime import date
        from scripts.validators.audit_csic_workbook import screen,VARIABLES
        names=["Sample_ID","Day","Lat","Lon",*VARIABLES]
        class Sheet:
            def iter_rows(self,values_only=True):
                return iter([names,["fixture",date(2021,1,1),37.75,-.8]+[None]*len(VARIABLES),
                             ["fixture",date(2021,1,2),100,-.8]+[-1]*len(VARIABLES)])
        s,c=screen(Sheet())
        self.assertEqual(s["nonempty_data_rows"],2)
        self.assertEqual(s["rows_with_invalid_coordinate_pair"],1)
        self.assertEqual(s["repeated_sample_id_rows"],1)
        self.assertEqual(s["variable_cell_counts"]["TEMP"],{"empty":1,"numeric":1,"negative":1})
        self.assertNotIn("fixture",json.dumps(s))
        self.assertEqual(len(c),1)

if __name__=="__main__":unittest.main()
