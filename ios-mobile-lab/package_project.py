"""Archive only the prepared iPhone source project and its pinned framework."""
import argparse
from pathlib import Path
import plistlib
import zipfile

DIRECTORIES = ("LocSim", "LocSimTunnel", "LocSimWidgets", "LiveActivity",
               "Packages", "Frameworks", "Config", "design/icon/AppIcon.icon", "LocSim.xcodeproj")
FILES = ("LICENSE", "THIRD_PARTY_LICENSES.md", "THIRD_PARTY_NOTICES.md", "project.yml")
SKIP = {".git", ".build", ".DS_Store", "xcuserdata", "Local.xcconfig", "Commit.xcconfig"}

FRAMEWORK = Path("Frameworks/IDevice.xcframework")

def device_manifest(root):
    """Keep the original physical iOS binary, excluding simulator and other platforms."""
    path=root/FRAMEWORK/"Info.plist"
    manifest=plistlib.loads(path.read_bytes())
    libraries=manifest["AvailableLibraries"]
    selected=[item for item in libraries if item.get("SupportedPlatform")=="ios"
              and not item.get("SupportedPlatformVariant")
              and "arm64" in item.get("SupportedArchitectures",[])]
    if len(selected)!=1:
        raise ValueError("Expected exactly one physical iPhone arm64 framework slice.")
    ids={item["LibraryIdentifier"] for item in libraries}
    if any(not isinstance(i,str) or Path(i).name!=i or i in ("",".","..") for i in ids):
        raise ValueError("Invalid framework library identifier.")
    keep=selected[0]["LibraryIdentifier"]
    if not (root/FRAMEWORK/keep/selected[0]["LibraryPath"]).exists():
        raise ValueError("Physical iPhone framework binary is missing.")
    manifest["AvailableLibraries"]=selected
    return ids-{keep},plistlib.dumps(manifest,sort_keys=False)

def package(root, destination):
    root=root.resolve()
    excluded,manifest=device_manifest(root)
    destination.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(destination,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for rel in (*DIRECTORIES,*FILES):
            start=root/rel
            if not start.exists():
                raise ValueError("Missing project component: "+rel)
            paths=sorted(start.rglob("*")) if start.is_dir() else [start]
            for p in paths:
                name=p.relative_to(root)
                if SKIP.intersection(name.parts):
                    continue
                if name.is_relative_to(FRAMEWORK):
                    relative=name.relative_to(FRAMEWORK)
                    if relative.parts and relative.parts[0] in excluded:
                        continue
                    if relative==Path('Info.plist'):
                        z.writestr(name.as_posix(),manifest)
                        continue
                if p.is_symlink() and (p.is_dir() or not p.resolve().is_relative_to(root)):
                    raise ValueError("Unsupported project symlink: "+str(name))
                if p.is_file():
                    z.write(p, name.as_posix())
    with zipfile.ZipFile(destination) as z:
        print(f"iPhone project: {destination.stat().st_size:,} compressed bytes; "
              f"{sum(x.file_size for x in z.infolist()):,} extracted bytes; "
              f"{len(z.infolist()):,} files")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("destination",type=Path)
    a=p.parse_args()
    package(a.root,a.destination)
