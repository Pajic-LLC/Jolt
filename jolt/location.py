"""Experimental developer location provider. Never infers persistence from process state."""
import math
import os
import re
import shutil
import subprocess
import threading
from .devices import ID, ids, info, network_ids

def point(lat, lon):
    if type(lat) not in (int,float) or type(lon) not in (int,float):
        raise ValueError("Numeric coordinates required")
    if not (math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Coordinates outside valid range")
    return float(lat), float(lon)

def command(exe, udid, version, action, coordinates=None, transport='usb'):
    if not isinstance(udid,str) or not ID.fullmatch(udid):
        raise ValueError("Invalid device identifier")
    if not isinstance(version,str) or not re.fullmatch(r"\d+(?:\.\d+){0,3}",version):
        raise ValueError("Unknown OS version")
    if action not in ("set","clear"):
        raise ValueError("Unsupported operation")
    args = [exe,"developer"] + (["dvt"] if int(version.split(".")[0]) >= 17 else [])
    if transport not in ("usb","network"):
        raise ValueError("Unknown transport")
    args += ["simulate-location",action,"--udid",udid]
    if transport=="network":
        args.append("--mobdev2")
    if action == "set":
        lat,lon = point(*coordinates)
        args += ["--",str(lat),str(lon)]
    return args

def provider_env():
    # Prevent inherited device or tunnel selectors from overriding the UI choice.
    return {k:v for k,v in os.environ.items()
            if not k.upper().startswith("PYMOBILEDEVICE3_")
            and k.upper()!="USBMUXD_SOCKET_ADDRESS"}

class Session:
    def __init__(self, enabled=False):
        self.enabled=enabled
        self.lock=threading.RLock()
        self.proc=None
        self.device=None
        self.state="idle"
        self.message="No location request in this session."
        self.mode=None
        self.transport=None

    def status(self):
        with self.lock:
            if self.proc is not None and self.proc.poll() is not None:
                code=self.proc.returncode
                self.proc=None
                self.state="unknown"
                self.message=(f"Legacy command exited ({code}); verify on-device location. Persistence is unverified." if self.mode=="legacy" else f"Developer session ended ({code}); location state is unknown. Reconnect and clear if needed.")
            return {"enabled":self.enabled,"provider":bool(shutil.which("pymobiledevice3")),
                    "state":self.state,"device":self.device,"message":self.message,
                    "mode":self.mode,"transport":self.transport,"persistence":"unverified"}

    def stop_process(self):
        if self.proc is not None:
            p=self.proc
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait(timeout=3)
            self.proc=None

    def request(self, action, data):
        with self.lock:
            if not self.enabled:
                raise ValueError("Restart Jolt with --enable-location for experimental testing.")
            if action not in ("set","clear") or data.get("ack") is not True:
                raise ValueError("Explicit test acknowledgement required")
            udid=data.get("device")
            if not isinstance(udid,str) or not ID.fullmatch(udid):
                raise ValueError("Select a trusted device")
            self.status()
            if self.device is not None and self.device != udid:
                raise ValueError("Clear the prior device before using another device")
            if action=="set" and self.device is not None:
                raise ValueError("Clear the previous request first")
            coords=point(data.get("lat"),data.get("lon")) if action=="set" else None
            exe=shutil.which("pymobiledevice3")
            if not exe:
                raise ValueError("Install pymobiledevice3 separately")
            if udid in ids():
                d=info(udid)
                transport="usb"
            elif udid in network_ids():
                d=info(udid, network=True)
                transport="network"
            else:
                raise ValueError("Reconnect and trust the selected device, or enable paired Wi-Fi sync.")
            if d.get("status")!="ready" or d.get("kind") not in ("iPhone","iPad"):
                raise ValueError("Device is not ready for testing")
            args=command(exe,udid,d.get("os"),action,coords,transport)
            self.device=udid
            self.mode="dvt" if int(d["os"].split(".")[0])>=17 else "legacy"
            self.transport=transport
            self.state="unknown"
            self.message="Provider request interrupted or not confirmed; reconnect and verify GPS."
            if action=="set":
                self.proc=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=provider_env())
                self.state="requested"
                self.message=("Legacy override requested; independently verify location before and after unplugging." if self.mode=="legacy" else "DVT session requested; a live host connection may be required. Actual location is unverified.")
            else:
                self.stop_process()
                r=subprocess.run(args,stdin=subprocess.DEVNULL,capture_output=True,timeout=45,env=provider_env())
                if r.returncode==0:
                    self.state="clear_requested"
                    self.message="Clear command completed. Independently verify real GPS before continuing."
                    self.device=None
                else:
                    self.message=f"Clear command failed (exit {r.returncode}). Reconnect and retry; GPS state is unknown."
            return self.status()

    def close(self):
        with self.lock:
            self.stop_process()
