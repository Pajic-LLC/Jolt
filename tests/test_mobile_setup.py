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

class DeviceProjectPackage(unittest.TestCase):
    def test_only_physical_ios_framework_is_packaged(self):
        import importlib.util
        import plistlib
        spec=importlib.util.spec_from_file_location("package_project",
            Path(__file__).resolve().parents[1]/"ios-mobile-lab"/"package_project.py")
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)/"source"
            root.mkdir()
            for rel in module.DIRECTORIES:
                (root/rel).mkdir(parents=True,exist_ok=True)
            for rel in module.FILES:
                (root/rel).write_text("fixture")
            (root/"LocSim.xcodeproj/project.pbxproj").write_text("project")
            framework=root/module.FRAMEWORK
            framework.mkdir()
            libraries=[]
            for ident,platform,variant in (("ios-arm64","ios",None),
                ("ios-simulator","ios","simulator"),("macos-arm64","macos",None)):
                (framework/ident).mkdir()
                (framework/ident/"lib.a").write_bytes(ident.encode())
                item={"LibraryIdentifier":ident,"LibraryPath":"lib.a",
                    "SupportedArchitectures":["arm64"],"SupportedPlatform":platform}
                if variant:
                    item["SupportedPlatformVariant"]=variant
                libraries.append(item)
            (framework/"Info.plist").write_bytes(plistlib.dumps({"AvailableLibraries":libraries}))
            (root/"Config/Local.xcconfig").write_text("must not ship")
            archive=Path(directory)/"kit.zip"
            module.package(root,archive)
            target=Path(directory)/"target"
            mobile_setup.unpack(archive,target)
            bundled=target/module.FRAMEWORK
            self.assertEqual((bundled/"ios-arm64/lib.a").read_bytes(),b"ios-arm64")
            self.assertFalse((bundled/"ios-simulator").exists())
            self.assertFalse((bundled/"macos-arm64").exists())
            self.assertFalse((target/"Config/Local.xcconfig").exists())
            self.assertEqual(len(plistlib.loads((bundled/"Info.plist").read_bytes())["AvailableLibraries"]),1)
            self.assertEqual(len(plistlib.loads((framework/"Info.plist").read_bytes())["AvailableLibraries"]),3)
