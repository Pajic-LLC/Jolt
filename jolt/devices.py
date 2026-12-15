"""Local, read-only trusted USB and network device inventory."""
import plistlib
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor

ID = re.compile(r"[A-Fa-f0-9-]{8,64}\Z")

def run(args):
    return subprocess.run(args, capture_output=True, timeout=8, check=True).stdout

def plist(udid, domain=None, network=False):
    if not isinstance(udid, str) or not ID.fullmatch(udid):
        raise ValueError("Invalid device")
    args = ["ideviceinfo", "-u", udid, "-x"]
    if network:
        args += ["--network"]
    if domain:
        args += ["-q", domain]
    data = plistlib.loads(run(args))
    if not isinstance(data, dict):
        raise ValueError("Unexpected device response")
    return data

def optional(udid, domain, network=False):
    try:
        return plist(udid, domain, network=True) if network else plist(udid, domain)
    except (OSError, ValueError, subprocess.SubprocessError, plistlib.InvalidFileException):
        return {}

def integer(data, key, maximum=None):
    n = data.get(key)
    return n if type(n) is int and n >= 0 and (maximum is None or n <= maximum) else None

def info(udid, network=False):
    try:
        p = plist(udid, network=True) if network else plist(udid)
    except (OSError, ValueError, subprocess.SubprocessError, plistlib.InvalidFileException):
        return {"id":udid,"name":"Apple device","status":"unavailable"}
    b = optional(udid, "com.apple.mobile.battery", network)
    s = optional(udid, "com.apple.disk_usage", network)
    total = integer(s, "TotalDataCapacity")
    free = integer(s, "TotalDataAvailable")
    if total is not None and free is not None and free > total:
        free = None
    return {"id":udid,"name":p.get("DeviceName") or "Apple device",
            "model":p.get("ProductType"),"os":p.get("ProductVersion"),
            "build":p.get("BuildVersion"),"kind":p.get("DeviceClass"),
            "status":"ready","transport":"network" if network else "usb","battery":integer(b,"BatteryCurrentCapacity",100),
            "charging":b.get("BatteryIsCharging") if type(b.get("BatteryIsCharging")) is bool else None,
            "total":total,"free":free,
            "cycles":integer(b,"CycleCount"),
            "battery_max":integer(b,"MaximumCapacityPercent",100),
            "external_power":b.get("ExternalConnected") if type(b.get("ExternalConnected")) is bool else None,
            "fully_charged":b.get("FullyCharged") if type(b.get("FullyCharged")) is bool else None,
            "hardware_model":p.get("HardwareModel"),
            "model_number":p.get("ModelNumber"),
            "region":p.get("RegionInfo")}

def ids(network=False):
    return list(dict.fromkeys(x.strip() for x in run(["idevice_id","-n" if network else "-l"]).decode().splitlines()
                              if ID.fullmatch(x.strip())))[:16]

def network_ids():
    try:
        return ids(network=True)
    except (OSError,ValueError,subprocess.SubprocessError):
        return []

def discover():
    if not all(shutil.which(x) for x in ("idevice_id","ideviceinfo")):
        return {"state":"missing","devices":[],"message":"Install libimobiledevice to connect a device."}
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            usb=ids()
            network=[u for u in network_ids() if u not in usb]
            targets=[(u,False) for u in usb]+[(u,True) for u in network]
            found=list(pool.map(lambda t:info(*t), targets))
        return {"state":"ready","devices":found,"message":"Device discovery complete." if found else "No device reported by USB or Wi-Fi. Unlock your iPhone and confirm it appears in Finder or Apple Devices."}
    except subprocess.CalledProcessError as e:
        return {"state":"error","devices":[],"message":f"Device discovery exited with code {e.returncode}. Check Finder can see your unlocked iPhone, then retry."}
    except subprocess.TimeoutExpired:
        return {"state":"error","devices":[],"message":"Device discovery timed out. Reconnect the unlocked device and retry."}
    except (OSError, ValueError):
        return {"state":"error","devices":[],"message":"Could not start device discovery. Check the installed libimobiledevice tools."}
