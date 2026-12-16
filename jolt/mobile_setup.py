"""Open the packaged iPhone development project; never sign or pair automatically."""
import hashlib
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import tempfile
import threading
import zipfile

KIT = Path(__file__).parent / "mobile" / "Jolt-iPhone-project.zip"
LOCK = threading.Lock()
PROJECT = "LocSim.xcodeproj"
LIMIT = 512 * 1024 * 1024

def status():
    return {"available": sys.platform == "darwin" and KIT.is_file(),
            "requires_signing": True}

def unpack(archive, destination):
    with zipfile.ZipFile(archive) as z:
        entries = z.infolist()
        if len(entries) > 20000 or sum(x.file_size for x in entries) > LIMIT:
            raise ValueError("iPhone project exceeds size limit.")
        seen = set()
        for entry in entries:
            p = PurePosixPath(entry.filename)
            if (not p.parts or p.is_absolute() or ".." in p.parts
                    or "\\" in entry.filename or p in seen
                    or ((entry.external_attr >> 16) & 0o170000) == 0o120000):
                raise ValueError("Invalid bundled project archive.")
            seen.add(p)
        z.extractall(destination)
    if not (destination / PROJECT / "project.pbxproj").is_file():
        raise ValueError("Bundled iPhone project is incomplete.")

def open_project():
    if not status()["available"]:
        raise ValueError("iPhone setup is available in the packaged Mac app.")
    with LOCK:
        # Keep each version separate; do not overwrite local signing settings.
        with KIT.open("rb") as f:
            digest=hashlib.file_digest(f,"sha256").hexdigest()
        root=Path.home()/"Library"/"Application Support"/"Jolt"/"iPhone"
        root.mkdir(parents=True,exist_ok=True)
        target=root/digest[:20]
        if target.is_symlink():
            raise ValueError("Invalid local project folder.")
        if not target.exists():
            with tempfile.TemporaryDirectory(dir=root,prefix="prepare-") as tmp:
                staging=Path(tmp)/"project"
                staging.mkdir()
                unpack(KIT,staging)
                staging.rename(target)
        project=target/PROJECT
        if project.is_symlink() or not (project/"project.pbxproj").is_file():
            raise ValueError("Local project is incomplete. Reinstall the Mac preview.")
        # No shell, arbitrary URLs, device credentials or silent installation.
        result=subprocess.run(["/usr/bin/open","-a","Xcode",str(project)],
                              capture_output=True,timeout=15)
        if result.returncode:
            raise ValueError("Could not open Xcode. Install Xcode and try again.")
        return {"message":"iPhone project opened. Choose your Apple Developer team and connected iPhone in Xcode, then Run. Only Jolt will be installed."}
