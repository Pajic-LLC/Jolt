"""Read-only media inventory, backup metadata and optional firmware catalogue."""
import datetime
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from .devices import ID, ids, info

def media_path(path):
    if not isinstance(path,str) or not path.startswith("/") or len(path)>1024:
        raise ValueError("Enter an absolute media path")
    if any(ord(c)<32 or ord(c)==127 for c in path) or "\\" in path or any(p in (".","..") for p in path.split("/")):
        raise ValueError("Invalid media path")
    return "/" + "/".join(p for p in path.split("/") if p)

def selected(udid):
    if not isinstance(udid,str) or not ID.fullmatch(udid):
        raise ValueError("Select a connected device")
    if udid not in ids():
        raise ValueError("Reconnect and trust the selected device")
    d=info(udid)
    if d.get("status")!="ready" or d.get("kind") not in ("iPhone","iPad"):
        raise ValueError("Device unavailable")
    return d

def media_listing(udid,path):
    path=media_path(path)
    selected(udid)
    exe=shutil.which("pymobiledevice3")
    if not exe:
        raise ValueError("Install pymobiledevice3 to browse device media.")
    p=subprocess.run([exe,"afc","ls","--udid",udid,"--",path],
                     stdin=subprocess.DEVNULL,capture_output=True,timeout=20,
                     env={**os.environ,"NO_COLOR":"1","TERM":"dumb"})
    if p.returncode:
        raise ValueError("Could not list this media path. Check trust, provider and connection.")
    out=p.stdout.decode("utf-8",errors="replace")
    return {"path":path,"listing":out[:100000],"truncated":len(out)>100000}

def backup_roots():
    home=Path.home()
    if sys.platform=="darwin":
        return [home/"Library/Application Support/MobileSync/Backup"]
    if sys.platform=="win32":
        appdata=os.environ.get("APPDATA")
        return [home/"Apple/MobileSync/Backup"]+([Path(appdata)/"Apple Computer/MobileSync/Backup"] if appdata else [])
    return []

def read_plist(path):
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size>8*1024*1024:
            return {}
        with path.open("rb") as f:
            v=plistlib.load(f)
        return v if isinstance(v,dict) else {}
    except (OSError,ValueError,OverflowError,plistlib.InvalidFileException):
        return {}

def backup_inventory(roots=None):
    result=[]
    roots=backup_roots() if roots is None else roots
    errors=0
    for root in roots:
        try:
            if not root.is_dir():
                continue
            for p in sorted(root.iterdir(),key=lambda x:x.name)[:500]:
                if p.is_symlink() or not p.is_dir():
                    continue
                i=read_plist(p/"Info.plist")
                m=read_plist(p/"Manifest.plist")
                s=read_plist(p/"Status.plist")
                if not i and not m:
                    continue
                date=i.get("Last Backup Date") or s.get("Date")
                encrypted=m.get("IsEncrypted")
                result.append({"name":str(i.get("Device Name") or i.get("Display Name") or "Apple device")[:160],
                               "model":str(i.get("Product Type") or "")[:80],
                               "os":str(i.get("Product Version") or "")[:40],
                               "date":date.isoformat() if isinstance(date,datetime.datetime) else None,
                               "encrypted":encrypted if type(encrypted) is bool else None,
                               "status":str(s.get("SnapshotState") or "Unknown")[:80]})
        except OSError:
            errors+=1
    return {"backups":sorted(result,key=lambda x:x["date"] or "",reverse=True),"supported":bool(roots),"errors":errors}

MODEL=re.compile(r"(?:iPhone|iPad)\d{1,3},\d{1,3}\Z")
def catalogue(model):
    if not isinstance(model,str) or not MODEL.fullmatch(model):
        raise ValueError("Unknown iPhone/iPad model")
    url="https://api.ipsw.me/v4/device/"+urllib.parse.quote(model,safe=",")+"?type=ipsw"
    req=urllib.request.Request(url,headers={"User-Agent":"Jolt/0.5"})
    with urllib.request.urlopen(req,timeout=12) as r:
        raw=r.read(2*1024*1024+1)
    if len(raw)>2*1024*1024:
        raise ValueError("Firmware response too large")
    return normalize_firmware(json.loads(raw),model)

def normalize_firmware(data,model):
    if not isinstance(data,dict) or data.get("identifier")!=model or not isinstance(data.get("firmwares"),list):
        raise ValueError("Unexpected firmware catalogue")
    result=[]
    for f in data["firmwares"][:250]:
        if not isinstance(f,dict) or f.get("identifier")!=model:
            continue
        size=f.get("filesize")
        signed=f.get("signed")
        result.append({"version":str(f.get("version") or "")[:40],"build":str(f.get("buildid") or "")[:40],
                       "signed":signed if type(signed) is bool else None,
                       "bytes":size if type(size) is int and size>0 else None,
                       "release":str(f.get("releasedate") or "")[:32]})
    return {"model":model,"firmwares":result}
