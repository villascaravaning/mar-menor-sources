"""Small synthetic test fixtures only; never treated as environmental evidence."""
import unittest
from scripts.validators.probe_remaining_sources import (
    permitted, no_fragment, host_group, wms_summary, thredds_summary,
    portal_summary, ine_summary, eurostat_summary, catalog_summary,
    datacite_summary, openaire_summary, siam_summary, root_xml, atom_summary, archive_summary, microbial_doi
)
from scripts.validators.validate_sources import ValidationError

class RemainingProbeTests(unittest.TestCase):
    def test_https_allowlist(self):
        self.assertTrue(permitted("https://www.boe.es/buscar/doc.php?id=BOE"))
        self.assertFalse(permitted("https://www.boe.es.example.com"))
        self.assertFalse(permitted("http://www.boe.es"))
        self.assertFalse(permitted("https://www.boe.es/#page=2"))
        self.assertEqual(no_fragment("https://www.boe.es/a#page=2"),"https://www.boe.es/a")
        self.assertEqual(host_group("https://boe.es"),host_group("https://www.boe.es"))

    def test_wms_layer_names(self):
        x=b'<WMS_Capabilities xmlns="http://www.opengis.net/wms"><Capability><Layer><Layer><Name>fixture</Name></Layer></Layer></Capability></WMS_Capabilities>'
        self.assertEqual(wms_summary(x)["named_layers"],1)
        with self.assertRaises(ValidationError):wms_summary(b"<ServiceExceptionReport/>")

    def test_no_xml_entities(self):
        with self.assertRaises(ValidationError):root_xml(b'<!DOCTYPE foo [<!ENTITY x "x">]><foo/>')

    def test_thredds_catalogue(self):
        x=b'<catalog xmlns="http://www.unidata.ucar.edu/namespaces/thredds/InvCatalog/v1.0"><dataset name="fixture" urlPath="a/b.nc"/><catalogRef/></catalog>'
        self.assertEqual(thredds_summary(x)["netcdf_entries"],1)
        with self.assertRaises(ValidationError):thredds_summary(b"<catalog/>")

    def test_challenge_not_portal(self):
        self.assertEqual(portal_summary(b"<title>Radware Captcha Page</title>")[0],"blocked")
        self.assertEqual(portal_summary(b"<title>Fixture PDF index</title>")[0],"portal_only")

    def test_ine_local_name(self):
        d=[{"Nombre":"Cartagena. Total","Data":[{"Valor":123},{"Valor":None}]}]
        self.assertEqual(ine_summary(d)["nonmissing_sample_values"],1)
        with self.assertRaises(ValidationError):ine_summary([{"Nombre":"Madrid","Data":[]}])

    def test_eurostat_region_period(self):
        d={"class":"dataset","dimension":{"geo":{"category":{"index":{"ES62":0}}},"time":{"category":{"index":{"2024":0}}},"unit":{"category":{"index":{"NR":0}}}},"size":[1,1,1],"id":["geo","time","unit"],"value":{"0":123}}
        self.assertEqual(eurostat_summary(d)["returned_cell_count"],1)
        d["dimension"]["geo"]["category"]["index"]={"ES61":0}
        with self.assertRaises(ValidationError):eurostat_summary(d)

    def test_catalogue_identity(self):
        d={"result":{"items":[{"_about":"urn:example:fixture"}]}}
        self.assertEqual(catalog_summary(d,"fixture")["matched_records"],1)
        with self.assertRaises(ValidationError):catalog_summary(d,"unrelated")

    def test_datacite_doi(self):
        d={"data":{"attributes":{"doi":"10.34810/data1894"}}}
        self.assertEqual(datacite_summary(d)["doi"],"10.34810/data1894")
        d["data"]["attributes"]["doi"]="10.1234/fixture"
        with self.assertRaises(ValidationError):datacite_summary(d)

    def test_openaire_bounded(self):
        self.assertEqual(openaire_summary({"header":{},"results":[{}]})["sample_records"],1)
        with self.assertRaises(ValidationError):openaire_summary({"header":{},"results":[{}, {}, {}]})

    def test_siam_no_coord_output(self):
        s=siam_summary(b"station;lon;lat\nA;1;2\n")
        self.assertEqual(s["records"],1)
        self.assertNotIn("lon",s)

    def test_atom_feed(self):
        x=b'<feed xmlns="http://www.w3.org/2005/Atom"><entry/></feed>'
        self.assertEqual(atom_summary(x)["entries"],1)
        with self.assertRaises(ValidationError):atom_summary(b"<feed/>")

    def test_archive_structure_and_path_rejection(self):
        import io,zipfile
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:z.writestr("fixture.csv",b"fixture")
        self.assertEqual(archive_summary(b.getvalue())["members"],1)
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:z.writestr("../fixture",b"fixture")
        with self.assertRaises(ValidationError):archive_summary(b.getvalue())

    def test_microbial_dataset_doi(self):
        d={"data":{"attributes":{"doi":"10.20350/digitalCSIC/17911","types":{"resourceTypeGeneral":"Dataset"},"rightsList":[{"rightsIdentifier":"cc-by-nc-nd-4.0"}]}}}
        self.assertEqual(microbial_doi(d)["rights_identifiers"],["cc-by-nc-nd-4.0"])
        d["data"]["attributes"]["types"]["resourceTypeGeneral"]="JournalArticle"
        with self.assertRaises(ValidationError):microbial_doi(d)

if __name__=="__main__":unittest.main()
