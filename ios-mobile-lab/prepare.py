"""Prepare a separate, pinned MIT-licensed LocSim reference checkout for Jolt hardware QA.

Does not install the app, acquire pairing credentials, or alter the upstream checkout
unless explicitly pointed at a clean checkout. The reference retains upstream UI and notices.
"""
import argparse
from pathlib import Path
import subprocess

REVISION = "4e91ba82e84fbd26e07fa1a3fe9f14be31f00f74"
OLD = "com.rockykln.locsim"
NEW = "us.pajic.jolt.mobilelab"
TEXT = {".swift", ".plist", ".entitlements", ".yml", ".yaml", ".xcconfig", ".sh", ".ps1"}

def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args],text=True).strip()

def prepare(root, branded=False):
    root=root.resolve()
    if git(root,"rev-parse","HEAD")!=REVISION:
        raise ValueError("Reference revision does not match the reviewed lock")
    if git(root,"status","--porcelain"):
        raise ValueError("Use a clean, dedicated upstream checkout")
    license=(root/"LICENSE").read_text(encoding="utf-8")
    if "MIT License" not in license or "Copyright (c) 2026 rockykln" not in license:
        raise ValueError("Unexpected upstream license")
    for p in ("project.yml","LocSim/LocSim.entitlements","LocSimTunnel/LocSimTunnel.entitlements",
              "LocSimWidgets/LocSimWidgets.entitlements","LiveActivity/WidgetSnapshot.swift"):
        if not (root/p).is_file():
            raise ValueError("Expected upstream file absent: "+p)
    # Replace bundle IDs, app groups, provider IDs and setup destinations consistently.
    modified=[]
    for rel in git(root,"ls-files").splitlines():
        p=root/rel
        if p.suffix not in TEXT or p.is_symlink() or not p.is_file() or rel.startswith(".github/"):
            continue
        text=p.read_text(encoding="utf-8")
        revised=text.replace(OLD,NEW)
        if rel=="project.yml":
            revised=revised.replace("bundleIdPrefix: com.rockykln","bundleIdPrefix: us.pajic.jolt")
        if revised!=text:
            p.write_text(revised,encoding="utf-8")
            modified.append(rel)
    project=(root/"project.yml").read_text(encoding="utf-8")
    for suffix in ("",".tunnel",".widgets"):
        if "PRODUCT_BUNDLE_IDENTIFIER: "+NEW+suffix+"\n" not in project:
            raise ValueError("Reference bundle ID migration incomplete")
    if not modified:
        raise ValueError("No bundle IDs changed")
    if branded:
        from branding import apply
        apply(root)
    return modified

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("checkout",type=Path)
    p.add_argument("--branded",action="store_true")
    args=p.parse_args()
    print("Prepared reference build:")
    for name in prepare(args.checkout, branded=args.branded):
        print(" -",name)
