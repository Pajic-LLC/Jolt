import datetime
from pathlib import Path
import plistlib
import tempfile
import unittest
from unittest.mock import patch, Mock
from jolt.library import media_path, media_listing, backup_inventory, normalize_firmware

class Library(unittest.TestCase):
    def test_paths(self):
        self.assertEqual(media_path("//DCIM//"),"/DCIM")
        for v in ("DCIM","/../private","/a/./b","/a\\b","/a\x00b"):
            with self.assertRaises(ValueError):media_path(v)
    @patch("jolt.library.selected")
    @patch("jolt.library.shutil.which",return_value="pmd")
    @patch("jolt.library.subprocess.run")
    def test_listing(self,run,*args):
        run.return_value=Mock(returncode=0,stdout=b"DCIM\n")
        self.assertEqual(media_listing("12345678","/")["listing"],"DCIM\n")
        self.assertEqual(run.call_args.args[0],["pmd","afc","ls","--udid","12345678","--","/"])
    def test_backup_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"device";p.mkdir()
            (p/"Info.plist").write_bytes(plistlib.dumps({"Device Name":"Test","Last Backup Date":datetime.datetime(2025,1,1)}))
            (p/"Manifest.plist").write_bytes(plistlib.dumps({"IsEncrypted":True}))
            (p/"Status.plist").write_bytes(plistlib.dumps({"SnapshotState":"finished"}))
            b=backup_inventory([Path(tmp)])["backups"][0]
            self.assertEqual(b["name"],"Test")
            self.assertTrue(b["encrypted"])
            self.assertEqual(b["status"],"finished")
    def test_firmware(self):
        model="iPhone17,2"
        f={"identifier":model,"version":"18","signed":False,"filesize":1,"url":"https://example.invalid"}
        data=normalize_firmware({"identifier":model,"firmwares":[f,{**f,"identifier":"other"}]},model)
        self.assertEqual(len(data["firmwares"]),1)
        self.assertFalse(data["firmwares"][0]["signed"])
        self.assertNotIn("url",data["firmwares"][0])
        with self.assertRaises(ValueError):normalize_firmware({"identifier":"wrong"},model)
