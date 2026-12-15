import unittest
from unittest.mock import patch
from jolt import maps

class Maps(unittest.TestCase):
    def test_tile_bounds(self):
        self.assertEqual(maps.tile_coords("/api/maps/tile/2/3/0"),(2,3,0))
        for p in ("/api/maps/tile/2/4/0","/api/maps/tile/19/0/0","/api/maps/tile/2/0/-1","/api/maps/tile/2/0/0.png"):
            with self.assertRaises(ValueError):maps.tile_coords(p)
    @patch("jolt.maps.key",return_value="")
    def test_offline_default(self,k):
        with self.assertRaises(ValueError):maps.search("Miami")
    @patch("jolt.maps.request",return_value=b'{"features":[{"center":[-80,25],"place_name":"Test"},{"center":[1,95]}]}')
    def test_search_results(self,req):
        self.assertEqual(maps.search("Test"),[{"name":"Test","lat":25.0,"lon":-80.0}])
        self.assertEqual(req.call_args.args[1]["autocomplete"],"false")
    @patch("jolt.maps.request",return_value=b"not png")
    def test_bad_image(self,req):
        with self.assertRaises(ValueError):maps.tile("/api/maps/tile/0/0/0")
