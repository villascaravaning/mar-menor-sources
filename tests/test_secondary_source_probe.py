"""Synthetic fixtures test parsers only; no fixture is used as actual source evidence."""
import unittest
from scripts.validators.probe_secondary_sources import (
    arc_count, obis_summary, html_summary, xml_summary, zenodo_summary,
    copernicus, permitted, MITECO,
)
from scripts.validators.validate_sources import ValidationError

class SecondaryProbeTests(unittest.TestCase):
    def test_arcgis_error_not_empty_count(self):
        with self.assertRaises(ValidationError):arc_count({"error":{"code":400}})
        with self.assertRaises(ValidationError):arc_count({"count":True})
        self.assertEqual(arc_count({"count":0}),0)

    def test_obis_bounds_and_no_raw_coords(self):
        d={"total":100,"results":[{"decimalLongitude":-0.8,"decimalLatitude":37.75}]}
        s=obis_summary(d,lambda lon,lat:"inside")
        self.assertEqual(s["rectangle_candidates"],100)
        self.assertEqual(s["sample_polygon_classification"],"inside")
        self.assertNotIn("decimalLongitude",s)
        d["results"][0]["decimalLongitude"]=-1
        with self.assertRaises(ValidationError):obis_summary(d)

    def test_challenge_not_portal_success(self):
        self.assertEqual(html_summary(b"<title>Radware Page</title>",MITECO)[0],"blocked")

    def test_project_links_deduplicated(self):
        page=b'<title>Projects</title><a href="mapa-actuaciones-prioritarias/a.html">a</a><a href="mapa-actuaciones-prioritarias/a.html#section">a</a>'
        status,s=html_summary(page,MITECO+"mapa-actuaciones-prioritarias.html",True)
        self.assertEqual(status,"portal_only")
        self.assertEqual(s["unique_project_detail_links"],1)
        self.assertFalse(s["measurement_payload_verified"])

    def test_wms_capabilities(self):
        body=b'<WMS_Capabilities xmlns="http://www.opengis.net/wms"><Capability><Layer><Name>mean_depth</Name></Layer></Capability></WMS_Capabilities>'
        self.assertTrue(xml_summary(body)["mean_depth_layer_advertised"])
        with self.assertRaises(ValidationError):xml_summary(b"<html/>")
        with self.assertRaises(ValidationError):xml_summary(b'<!DOCTYPE foo [<!ENTITY x "x">]><foo/>')

    def test_zenodo_id_check_and_scope(self):
        d={"id":123,"doi":"10.1234/fixture","access":{"record":"public","files":"public"},"files":{"count":9},"metadata":{"rights":[{"id":"cc-by-4.0"}]}}
        self.assertEqual(zenodo_summary(d,123)["file_count"],9)
        with self.assertRaises(ValidationError):zenodo_summary(d,456)

    def test_catalogue_time_validation(self):
        d={"value":[{"Name":"S2_fixture","ContentDate":{"Start":"2024-07-17T00:00:00Z"}}]}
        self.assertEqual(copernicus(d)["sample_products"],1)
        d["value"][0]["ContentDate"]["Start"]="2024-07-19T00:00:00Z"
        with self.assertRaises(ValidationError):copernicus(d)

    def test_host_allowlist(self):
        self.assertTrue(permitted("https://api.obis.org/v3/occurrence"))
        self.assertFalse(permitted("https://api.obis.org.example.org/v3/occurrence"))
        self.assertFalse(permitted("http://api.obis.org/v3/occurrence"))

if __name__=="__main__":unittest.main()
