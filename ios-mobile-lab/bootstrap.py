"""Create a reproducible, locally signable Mobile Lab project on a Mac.

No Apple credentials, pairing records or profiles are requested or uploaded.
Signing, installation and device trust are deliberately left to Xcode and its user.
"""
import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from prepare import REVISION, prepare

UPSTREAM = "https://github.com/Rockykln/locsim.git"
FRAMEWORK = "https://github.com/jkcoxson/idevice/releases/download/v0.1.68/idevice-xcframework-v0.1.68.zip"
FRAMEWORK_SHA256 = "c9eccdd1942de756d746a2569d93302774ab0eff1cff314ec8118f768b3d8dc7"
WORK = Path(__file__).resolve().parent / ".work"

def run(args, cwd=None):
    subprocess.run([str(x) for x in args], cwd=cwd, check=True)

def team_config(team):
    if not re.fullmatch(r"[A-Z0-9]{10}",team):
        raise ValueError("Enter a 10-character Apple development team ID")
    return "DEVELOPMENT_TEAM = "+team+"\n"

def check_archive(path):
    with path.open("rb") as f:
        digest=hashlib.sha256()
        for chunk in iter(lambda:f.read(1024*1024),b""):
            digest.update(chunk)
    if digest.hexdigest()!=FRAMEWORK_SHA256:
        raise ValueError("Pinned framework checksum mismatch; refusing to extract.")

def xcode_version(output):
    m=re.search(r"^Xcode (\d+)(?:\.(\d+))?(?:\.\d+)?\s*$",output,re.MULTILINE)
    if not m:
        raise ValueError("Could not determine Xcode version.")
    return int(m.group(1)),int(m.group(2) or 0)

def prerequisites():
    if sys.platform!="darwin":
        raise ValueError("A Mac with Xcode 27.0 or later is required for this lab.")
    for tool in ("git","curl","ditto","xcodegen","xcodebuild"):
        if not shutil.which(tool):
            raise ValueError("Missing "+tool+". Install Xcode and XcodeGen locally first.")
    version=subprocess.check_output(["xcodebuild","-version"],text=True)
    selected=xcode_version(version)
    if selected<(27,0):
        raise ValueError("Jolt Mobile Lab requires Xcode 27.0 or later.")
    sdk=subprocess.check_output(["xcodebuild","-version","-sdk","iphoneos","SDKVersion"],text=True).strip()
    if not re.fullmatch(r"\d+(?:\.\d+){0,2}",sdk) or int(sdk.split(".")[0])<27:
        raise ValueError("Install the iOS 27 SDK in the selected Xcode.")
    if selected==(27,0):
        print("Xcode 27.0 compatibility preview: full iPhone Duo inner-screen support requires a newer SDK; location compatibility is not yet hardware-verified.")

def finish(dest,args,config):
    project=dest/"LocSim.xcodeproj"
    print("Prepared:",project)
    print("Select your paid Apple Developer team for the app and both extensions; build to your own iPhone.")
    print("Do not upload a pairing record or signing material to GitHub.")
    if args.verifier:
        # Keep generated Xcode projects and signing settings in the ignored lab workspace.
        original=Path(__file__).resolve().parent.parent/"ios-verifier"
        target=WORK/"verify"
        if not target.exists():
            target.mkdir(mode=0o700)
            shutil.copytree(original/"Sources",target/"Sources")
            shutil.copy2(original/"project.yml",target/"project.yml")
            if config:
                team=config.split("=",1)[1].strip()
                p=target/"project.yml"
                source=p.read_text(encoding="utf-8")
                marker="        PRODUCT_BUNDLE_IDENTIFIER:"
                if source.count(marker)!=1:
                    raise ValueError("Unexpected verifier project layout")
                p.write_text(source.replace(marker,"        DEVELOPMENT_TEAM: "+team+"\n"+marker),encoding="utf-8")
            run(["xcodegen","generate"],target)
        if not (target/"JoltVerifier.xcodeproj").is_dir():
            raise ValueError("Verifier preparation incomplete; move .work/verify aside and retry")
        print("Verifier:",target/"JoltVerifier.xcodeproj")
        if args.open:
            run(["open",target/"JoltVerifier.xcodeproj"])
    if args.open:
        run(["open",project])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--team",help="Optional local Apple development team ID, not a secret")
    p.add_argument("--open",action="store_true",help="Open the prepared project in Xcode")
    p.add_argument("--reference",action="store_true",help="Keep the unbranded reference UI")
    p.add_argument("--reuse",action="store_true",help="Open an existing prepared project without overwriting it")
    p.add_argument("--verifier",action="store_true",help="Also generate Jolt Verify for independent testing")
    args=p.parse_args()
    try:
        config=team_config(args.team) if args.team else None
        prerequisites()
        WORK.mkdir(mode=0o700,parents=True,exist_ok=True)
        dest=WORK/("reference" if args.reference else "jolt-lab")
        if dest.exists() or dest.is_symlink():
            if not args.reuse or dest.is_symlink() or not (dest/"LocSim.xcodeproj").is_dir():
                raise ValueError("A lab checkout already exists. Use --reuse to open an intact project, or move it aside manually.")
            if config:
                (dest/"Config/Local.xcconfig").write_text(config,encoding="utf-8")
            finish(dest,args,config)
            return
        with tempfile.TemporaryDirectory(prefix="prepare-",dir=WORK) as tmp:
            root=Path(tmp)/"reference"
            run(["git","init",root])
            run(["git","remote","add","origin",UPSTREAM],root)
            run(["git","fetch","--depth","1","origin",REVISION],root)
            run(["git","checkout","--detach","FETCH_HEAD"],root)
            prepare(root, branded=not args.reference)
            archive=Path(tmp)/"idevice.zip"
            run(["curl","--fail","--location","--retry","3","--output",archive,FRAMEWORK])
            check_archive(archive)
            extracted=Path(tmp)/"framework"
            run(["ditto","-x","-k",archive,extracted])
            source=extracted/"swift/IDevice.xcframework"
            if not source.is_dir():
                raise ValueError("Pinned archive is missing its XCFramework")
            (root/"Frameworks").mkdir(exist_ok=True)
            shutil.move(str(source),str(root/"Frameworks/IDevice.xcframework"))
            if config:
                (root/"Config/Local.xcconfig").write_text(config,encoding="utf-8")
            run(["xcodegen","generate"],root)
            root.rename(dest)
        finish(dest,args,config)
    except (ValueError,OSError,subprocess.CalledProcessError) as e:
        p.exit(1,"Mobile Lab: "+str(e)+"\n")

if __name__=="__main__":
    main()
