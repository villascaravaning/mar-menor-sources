"""Synthetic parsing/transport tests; real payload evidence is recorded separately."""
import json
import unittest
from scripts.validators.probe_priority_sources import (csv_summary,dap_schema,dap_coordinates,
    weather_summary,boe_summary,gbif_occ_summary,crossref_summary,datacite_summary,permitted,GBIF_ID)
from scripts.validators.validate_sources import ValidationError

DDS=b"""Dataset {
 Grid {
 ARRAY:
 Float32 Temperatura[time = 3][level = 2][longitude = 2][latitude = 2];
 MAPS:
 Int32 time[time = 3];
 } Temperatura;
} L2/Temperatura.nc;
"""
DAS=b'''Attributes {
 Temperatura { String standard_name "sea_water_temperature"; String units "C"; }
 latitude { String units "degree_north"; }
 longitude { String units "degree_east"; }
 level { String units "m"; String positive "down"; }
 time { String units "days since 1970-01-01 00:00:00"; String calendar "gregorian"; }
 NC_GLOBAL { String Conventions "CF-1.6"; }
}
'''
AXES=b"""Dataset {}
---------------------------------------------
latitude[2]
37.6, 37.7
longitude[2]
-0.8, -0.7
time[3]
0, 1, 1
"""
class PriorityProbeTests(unittest.TestCase):
    def test_csv_counts_not_values(self):
        r=csv_summary(b"Fecha,Medias,Desviaciones\n2024/01/02,-1,0.2\n2024/01/01,1,1\n2024/01/01,1.0,1.00\n2024/01/01,2,1\n")
        self.assertEqual(r["rows"],4);self.assertEqual(r["identical_duplicate_rows"],1)
        self.assertEqual(r["duplicate_date_rows"],2);self.assertEqual(r["conflicting_dates"],["2024-01-01"])
        self.assertFalse(r["ordered"]);self.assertEqual(r["negative_means"],1)
    def test_csv_rejects_wrong_header(self):
        with self.assertRaises(ValidationError):csv_summary(b"date,value\n2024,2\n")
    def test_csv_marks_bad_rows(self):
        r=csv_summary(b"Fecha,Medias,Desviaciones\n2024/01/01,NaN,0\n2024/01/02,,0\n")
        self.assertEqual(r["invalid_rows"],1);self.assertEqual(r["missing_value_rows"],1)
    def test_dap_schema_and_coordinates(self):
        s=dap_schema(DDS,DAS);r=dap_coordinates(AXES,s)
        self.assertEqual(s["units"],"C");self.assertEqual(r["time_start"],"1970-01-01")
        self.assertEqual(r["time_end"],"1970-01-02");self.assertEqual(r["duplicate_time_indices"],1)
        self.assertFalse(r["measurement_arrays_downloaded"])
    def test_transparency_three_dimensional_early_epoch(self):
        d=DDS.replace(b"Temperatura",b"temp").replace(b"[level = 2]",b"").replace(b"longitude",b"lon").replace(b"latitude",b"lat")
        a=DAS.replace(b"Temperatura",b"temp").replace(b"longitude",b"lon").replace(b"latitude",b"lat").replace(b"days since 1970-01-01 00:00:00",b"days since 0001-1-2 0:0:0")
        s=dap_schema(d,a);r=dap_coordinates(AXES.replace(b"latitude",b"lat").replace(b"longitude",b"lon"),s)
        self.assertNotIn("level",s["dimensions"])
        self.assertIsNone(r["time_start"]);self.assertEqual(r["zero_time_indices"],1)
        self.assertFalse(r["measurement_coverage_verified"])
    def test_dap_axis_size_mismatch(self):
        s=dap_schema(DDS,DAS)
        with self.assertRaises(ValidationError):dap_coordinates(AXES.replace(b"time[3]",b"time[2]"),s)
    def test_dap_unexpected_calendar(self):
        s=dap_schema(DDS,DAS);s["calendar"]="360_day"
        with self.assertRaises(ValidationError):dap_coordinates(AXES,s)
    def test_weather_scope_and_missing(self):
        d={"timezone":"Europe/Madrid","latitude":37.8,"longitude":-.8,
           "daily_units":{"temperature_2m_mean":"°C","precipitation_sum":"mm"},
           "daily":{"time":["2024-07-16","2024-07-17","2024-07-18"],"temperature_2m_mean":[1,None,2],"precipitation_sum":[0,1,2]}}
        r=weather_summary(json.dumps(d).encode());self.assertEqual(r["arrays"]["temperature_2m_mean"]["missing"],1)
        self.assertFalse(r["direct_station_measurements"]);d["daily_units"]["precipitation_sum"]="inch"
        with self.assertRaises(ValidationError):weather_summary(json.dumps(d).encode())
    def test_boe_identity_and_no_external_entities(self):
        body=b'<response><status><code>200</code></status><data><metadatos><identificador>BOE-A-2022-16019</identificador><numero_oficial>19/2022</numero_oficial><titulo>Mar Menor</titulo></metadatos></data></response>'
        self.assertEqual(boe_summary(body,"BOE-A-2022-16019","19/2022")["kind"],"legal_metadata")
        with self.assertRaises(ValidationError):boe_summary(body,"wrong","19/2022")
        with self.assertRaises(ValidationError):boe_summary(b"<!DOCTYPE x>"+body,"BOE-A-2022-16019","19/2022")
    def test_gbif_only_summary(self):
        b=json.dumps({"limit":1,"count":20,"results":[{"datasetKey":GBIF_ID,"decimalLatitude":37,"individualCount":100}]}).encode()
        r=gbif_occ_summary(b);self.assertEqual(r["reported_result_count"],20)
        self.assertNotIn("decimalLatitude",r);self.assertTrue(r["not_individual_population_count"])
    def test_crossref_relevance_not_assured(self):
        b=json.dumps({"status":"ok","message-type":"work-list","message":{"items":[{"DOI":"x","title":["Mar Menor"]},{"DOI":"y","title":["other"]}]}}).encode()
        self.assertEqual(crossref_summary(b)["titles_explicitly_containing_mar_menor"],1)
    def test_datacite_doi_identity(self):
        b=json.dumps({"data":{"id":"10.5281/zenodo.25014052"}}).encode()
        self.assertTrue(datacite_summary(b)["version_doi_verified"])
        with self.assertRaises(ValidationError):datacite_summary(b.replace(b"25014052",b"123"))
    def test_https_allowlist(self):
        self.assertTrue(permitted("https://marmenor.upct.es/thredds/x"))
        self.assertFalse(permitted("https://marmenor.upct.es.invalid/thredds/x"))
        self.assertFalse(permitted("http://marmenor.upct.es/thredds/x"))
        self.assertFalse(permitted("https://evil@api.gbif.org/v1/x"))
if __name__=="__main__":unittest.main()
