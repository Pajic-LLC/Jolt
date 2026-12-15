import unittest
from unittest.mock import patch, Mock
from jolt import devices
from jolt.location import Session, command, provider_env

UDID="00008110-001234567890001E"
OTHER="00008110-001234567890001F"

class Wireless(unittest.TestCase):
    @patch("jolt.devices.run",return_value=(UDID+"\n").encode())
    def test_network_discovery_args(self,run):
        self.assertEqual(devices.network_ids(),[UDID])
        run.assert_called_once_with(["idevice_id","-n"])
    @patch("jolt.devices.run",return_value=(UDID+"\n").encode())
    def test_usb_only_discovery(self,run):
        self.assertEqual(devices.ids(),[UDID])
        run.assert_called_once_with(["idevice_id","-l"])
    @patch("jolt.devices.shutil.which",return_value="tool")
    @patch("jolt.devices.run",side_effect=__import__("subprocess").CalledProcessError(2,["idevice_id","-l"]))
    def test_discovery_error_is_not_empty_inventory(self,*args):
        result=devices.discover()
        self.assertEqual(result["state"],"error")
        self.assertIn("code 2",result["message"])
    def test_explicit_network_transport(self):
        self.assertIn("--mobdev2",command("p",UDID,"27.2","set",(25,-80),"network"))
        self.assertNotIn("--mobdev2",command("p",UDID,"27.2","clear"))
        with self.assertRaises(ValueError):
            command("p",UDID,"27.2","clear",transport="unknown")
    @patch.dict("os.environ",{"PYMOBILEDEVICE3_UDID":"other","PYMOBILEDEVICE3_TUNNEL":"other","USBMUXD_SOCKET_ADDRESS":"other","JOLT_TEST":"ok"})
    def test_provider_environment(self):
        self.assertNotIn("PYMOBILEDEVICE3_UDID",provider_env())
        self.assertNotIn("PYMOBILEDEVICE3_TUNNEL",provider_env())
        self.assertNotIn("USBMUXD_SOCKET_ADDRESS",provider_env())
        self.assertEqual(provider_env()["JOLT_TEST"],"ok")
    @patch("jolt.devices.run")
    def test_network_query_args(self,run):
        import plistlib
        run.return_value=plistlib.dumps({"DeviceName":"Test"})
        self.assertEqual(devices.plist(UDID,network=True)["DeviceName"],"Test")
        run.assert_called_once_with(["ideviceinfo","-u",UDID,"-x","--network"])
    @patch("jolt.devices.shutil.which",return_value="tool")
    @patch("jolt.devices.ids",return_value=[UDID])
    @patch("jolt.devices.network_ids",return_value=[UDID,OTHER])
    @patch("jolt.devices.info",side_effect=lambda u,n:{"id":u,"transport":"network" if n else "usb"})
    def test_prefer_usb_and_deduplicate(self,*args):
        self.assertEqual(devices.discover()["devices"],[{"id":UDID,"transport":"usb"},{"id":OTHER,"transport":"network"}])
    @patch("jolt.location.ids",return_value=[])
    @patch("jolt.location.network_ids",return_value=[UDID])
    @patch("jolt.location.info",return_value={"status":"ready","kind":"iPhone","os":"27.2"})
    @patch("jolt.location.shutil.which",return_value="p")
    @patch("jolt.location.subprocess.Popen")
    def test_network_location_request(self,popen,which,info,*args):
        popen.return_value.poll.return_value=None
        s=Session(True)
        result=s.request("set",{"device":UDID,"ack":True,"lat":25,"lon":-80})
        info.assert_called_once_with(UDID,network=True)
        self.assertIn("--mobdev2",popen.call_args.args[0])
        self.assertEqual(result["transport"],"network")
        self.assertEqual(result["mode"],"dvt")
        self.assertEqual(result["persistence"],"unverified")
    def test_exited_legacy_is_not_verified(self):
        s=Session(True);s.mode="legacy";s.proc=Mock()
        s.proc.poll.return_value=0;s.proc.returncode=0
        r=s.status()
        self.assertEqual(r["state"],"unknown")
        self.assertEqual(r["persistence"],"unverified")
