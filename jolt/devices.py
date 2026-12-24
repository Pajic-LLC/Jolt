"""Local, read-only trusted USB and network device inventory."""
import os
import plistlib
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor

ID = re.compile(r"[A-Fa-f0-9-]{8,64}\Z")

def run(args):
    return subprocess.run(args, capture_output=True, timeout=8, check=True).stdout

# Only pass the child process the platform's basic executable/locale settings.
# In particular, no USBMUXD_SOCKET_ADDRESS (or case variants), alternative
# provider selectors, proxies, loader settings, or unrelated credentials.
# https://github.com/libimobiledevice/libusbmuxd#environment
_LOCAL_ENV = {"PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "SYSTEMDRIVE",
              "LANG", "LC_ALL", "LC_CTYPE", "LC_MESSAGES"}

def run_discovery(args):
    env = {k:v for k,v in os.environ.items() if k.upper() in _LOCAL_ENV}
    return subprocess.run(args, capture_output=True, timeout=8, check=True, env=env).stdout

def plist(udid, domain=None, network=False, discovery_only=False):
    if not isinstance(udid, str) or not ID.fullmatch(udid):
        raise ValueError("Invalid device")
    args = ["ideviceinfo", "-u", udid, "-x"]
    if discovery_only:
        # Upstream -s is the simple connection: no automatic pairing or
        # handshake session. Never fall back to the regular connection.
        args += ["-s"]
    if network:
        args += ["--network"]
    if domain:
        args += ["-q", domain]
    data = plistlib.loads(run_discovery(args) if discovery_only else run(args))
    if not isinstance(data, dict):
        raise ValueError("Unexpected device response")
    return data

def optional(udid, domain, network=False, discovery_only=False):
    options = {"discovery_only": True} if discovery_only else {}
    try:
        return plist(udid, domain, network=True, **options) if network else plist(udid, domain, **options)
    except (OSError, ValueError, subprocess.SubprocessError, plistlib.InvalidFileException):
        return {}

def integer(data, key, maximum=None):
    n = data.get(key)
    return n if type(n) is int and n >= 0 and (maximum is None or n <= maximum) else None

def info(udid, network=False, discovery_only=False):
    options = {"discovery_only": True} if discovery_only else {}
    transport = "network" if network else "usb"
    try:
        p = plist(udid, network=True, **options) if network else plist(udid, **options)
    except (OSError, ValueError, subprocess.SubprocessError, plistlib.InvalidFileException):
        if discovery_only:
            # Enumeration is evidence of detection, not pairing or protected
            # metadata access. Do not attempt a pairing/validation fallback.
            return {"id":udid,"name":"Apple device","status":"detected","transport":transport}
        return {"id":udid,"name":"Apple device","status":"unavailable"}
    b = optional(udid, "com.apple.mobile.battery", network, **options)
    s = optional(udid, "com.apple.disk_usage", network, **options)
    total = integer(s, "TotalDataCapacity")
    free = integer(s, "TotalDataAvailable")
    if total is not None and free is not None and free > total:
        free = None
    return {"id":udid,"name":p.get("DeviceName") or "Apple device",
            "model":p.get("ProductType"),"os":p.get("ProductVersion"),
            "build":p.get("BuildVersion"),"kind":p.get("DeviceClass"),
            "status":"detected" if discovery_only else "ready","transport":transport,"battery":integer(b,"BatteryCurrentCapacity",100),
            "charging":b.get("BatteryIsCharging") if type(b.get("BatteryIsCharging")) is bool else None,
            "total":total,"free":free,
            "cycles":integer(b,"CycleCount"),
            "battery_max":integer(b,"MaximumCapacityPercent",100),
            "external_power":b.get("ExternalConnected") if type(b.get("ExternalConnected")) is bool else None,
            "fully_charged":b.get("FullyCharged") if type(b.get("FullyCharged")) is bool else None,
            "hardware_model":p.get("HardwareModel"),
            "model_number":p.get("ModelNumber"),
            "region":p.get("RegionInfo")}

def ids(network=False, discovery_only=False):
    args = ["idevice_id","-n" if network else "-l"]
    output = run_discovery(args) if discovery_only else run(args)
    return list(dict.fromkeys(x.strip() for x in output.decode().splitlines()
                              if ID.fullmatch(x.strip())))[:16]

def network_ids(discovery_only=False):
    options = {"discovery_only": True} if discovery_only else {}
    try:
        return ids(network=True, **options)
    except (OSError,ValueError,subprocess.SubprocessError):
        return []

def discover(discovery_only=False):
    options = {"discovery_only": True} if discovery_only else {}
    if not all(shutil.which(x) for x in ("idevice_id","ideviceinfo")):
        return {"state":"missing","devices":[],"message":"Install libimobiledevice to connect a device."}
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            usb=ids(**options)
            network=[u for u in network_ids(**options) if u not in usb]
            targets=[(u,False) for u in usb]+[(u,True) for u in network]
            found=list(pool.map(lambda t:info(*t, **options), targets))
        if discovery_only:
            message = ("Devices detected without a pairing handshake. Protected information may be unavailable."
                       if found else "No device reported by the local USB or Wi-Fi inventory.")
            return {"state":"ready","devices":found,"message":message}
        return {"state":"ready","devices":found,"message":"Device discovery complete." if found else "No device reported by USB or Wi-Fi. Unlock your iPhone and confirm it appears in Finder or Apple Devices."}
    except subprocess.CalledProcessError as e:
        return {"state":"error","devices":[],"message":f"Device discovery exited with code {e.returncode}. Check Finder can see your unlocked iPhone, then retry."}
    except subprocess.TimeoutExpired:
        return {"state":"error","devices":[],"message":"Device discovery timed out. Reconnect the unlocked device and retry."}
    except (OSError, ValueError):
        return {"state":"error","devices":[],"message":"Could not start device discovery. Check the installed libimobiledevice tools."}
