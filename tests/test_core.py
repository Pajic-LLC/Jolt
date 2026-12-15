import unittest
from unittest.mock import patch,Mock
from jolt.devices import integer,info
from jolt.location import point,command,Session

UDID="00008110-001234567890001E"
class Core(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual(point(-90,180),(-90.0,180.0))
        for x,y in [(91,0),(0,181),(float("nan"),0),(True,0),("1",0)]:
            with self.assertRaises(ValueError):point(x,y)
    def test_legacy(self):
        self.assertEqual(command("p",UDID,"16.7","clear"),["p","developer","simulate-location","clear","--udid",UDID])
    def test_modern(self):
        self.assertEqual(command("p",UDID,"27.2","set",(25,-80)),["p","developer","dvt","simulate-location","set","--udid",UDID,"--","25.0","-80.0"])
    def test_invalid_device(self):
        with self.assertRaises(ValueError):command("p","--evil","27","clear")
    def test_integer(self):
        self.assertIsNone(integer({"v":True},"v"))
        self.assertIsNone(integer({"v":101},"v",100))
        self.assertEqual(integer({"v":0},"v"),0)
    @patch("jolt.devices.plist",side_effect=[{"DeviceName":"Test","DeviceClass":"iPhone"},{"BatteryCurrentCapacity":91,"BatteryIsCharging":False},{"TotalDataCapacity":100,"TotalDataAvailable":20}])
    def test_info(self,p):
        d=info(UDID);self.assertEqual(d["battery"],91);self.assertEqual(d["free"],20);self.assertFalse(d["charging"])
    def test_disabled(self):
        with self.assertRaises(ValueError):Session().request("set",{})
    def test_ack(self):
        with self.assertRaises(ValueError):Session(True).request("clear",{"device":UDID})
    def test_exit_not_verified(self):
        s=Session(True);s.proc=Mock();s.proc.poll.return_value=0;s.proc.returncode=0
        self.assertEqual(s.status()["state"],"unknown")
    @patch("jolt.location.info",return_value={"status":"ready","kind":"iPhone","os":"27.2"})
    @patch("jolt.location.ids",return_value=[UDID])
    @patch("jolt.location.shutil.which",return_value="p")
    @patch("jolt.location.subprocess.Popen")
    def test_set_and_device_lock(self,popen,*args):
        popen.return_value.poll.return_value=None
        s=Session(True);r=s.request("set",{"device":UDID,"ack":True,"lat":1,"lon":2})
        self.assertEqual(r["state"],"requested")
        with self.assertRaises(ValueError):s.request("set",{"device":UDID,"ack":True,"lat":1,"lon":2})
        with self.assertRaises(ValueError):s.request("clear",{"device":"12345678","ack":True})
