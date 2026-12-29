import unittest
try:
    import numpy as np
    from osgeo import ogr, osr
    from scripts.validators.audit_historical_geography import coordinates, classify, srs
    HAS_GEO=True
except (ImportError, OSError):
    HAS_GEO=False

@unittest.skipUnless(HAS_GEO,"GDAL, NumPy and libnetcdf required")
class GeographicAuditTests(unittest.TestCase):
    def coord(self,data,dim,unit):
        return {"data":np.array(data),"dimensions":dim,"attrs":{"units":unit}}
    def test_paired_stations(self):
        v={"latitude":self.coord([37,37,38],["station"],"degrees_north"),
           "longitude":self.coord([-1,-1,-2],["station"],"degrees_east")}
        pairs,total,valid,dims=coordinates(v,{"station":3})
        self.assertEqual((len(pairs),total,valid,dims),(2,3,3,["station"]))
    def test_grid_axis_and_mask(self):
        v={"latitude":self.coord([37,np.nan],["lat"],"degrees_north"),
           "longitude":self.coord([-1,-2],["lon"],"degrees_east")}
        pairs,total,valid,dims=coordinates(v,{"lat":2,"lon":2})
        self.assertEqual((len(pairs),total,valid),(2,4,2))
    def test_bad_units_rejected(self):
        v={"latitude":self.coord([37],["sample"],"m"),
           "longitude":self.coord([-1],["sample"],"degrees_east")}
        with self.assertRaises(ValueError):coordinates(v,{"sample":1})
    def test_missing_coordinates(self):
        self.assertIsNone(coordinates({},{}))
    def test_boundary_and_interior(self):
        g=ogr.CreateGeometryFromWkt("POLYGON ((0 0, 0 2, 2 2, 2 0, 0 0))")
        t=osr.CoordinateTransformation(srs(4326),srs(4326))
        self.assertEqual(classify(g,t,1,1),"inside")
        self.assertEqual(classify(g,t,0,1),"boundary")
        self.assertEqual(classify(g,t,3,1),"outside")
