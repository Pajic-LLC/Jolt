"""Archive only the prepared iPhone source project and its pinned framework."""
import argparse
from pathlib import Path
import zipfile

DIRECTORIES = ("LocSim", "LocSimTunnel", "LocSimWidgets", "LiveActivity",
               "Packages", "Frameworks", "Config", "design/icon/AppIcon.icon", "LocSim.xcodeproj")
FILES = ("LICENSE", "THIRD_PARTY_LICENSES.md", "THIRD_PARTY_NOTICES.md", "project.yml")
SKIP = {".git", ".build", ".DS_Store", "xcuserdata", "Local.xcconfig", "Commit.xcconfig"}

def package(root, destination):
    root=root.resolve()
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
                if p.is_symlink() and (p.is_dir() or not p.resolve().is_relative_to(root)):
                    raise ValueError("Unsupported project symlink: "+str(name))
                if p.is_file():
                    z.write(p, name.as_posix())

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("destination",type=Path)
    a=p.parse_args()
    package(a.root,a.destination)
