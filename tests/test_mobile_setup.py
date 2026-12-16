import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import zipfile
from jolt import mobile_setup

class MobileSetup(unittest.TestCase):
    def test_valid_project(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            archive=root/"kit.zip"
            with zipfile.ZipFile(archive,"w") as z:
                z.writestr("LocSim.xcodeproj/project.pbxproj","project")
            target=root/"target"
            mobile_setup.unpack(archive,target)
            self.assertEqual((target/"LocSim.xcodeproj/project.pbxproj").read_text(),"project")

    def test_reject_traversal(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            archive=root/"kit.zip"
            with zipfile.ZipFile(archive,"w") as z:
                z.writestr("../unsafe","bad")
            with self.assertRaises(ValueError):
                mobile_setup.unpack(archive,root/"target")

    def test_missing_project(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            archive=root/"kit.zip"
            with zipfile.ZipFile(archive,"w") as z:
                z.writestr("README.md","nothing")
            with self.assertRaises(ValueError):
                mobile_setup.unpack(archive,root/"target")

    @patch("jolt.mobile_setup.status",return_value={"available":False})
    def test_unavailable(self,_):
        with self.assertRaises(ValueError):
            mobile_setup.open_project()
