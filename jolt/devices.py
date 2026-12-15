"""Local, read-only trusted USB device inventory."""
import plistlib
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor

ID = re.compile(r"[A-Fa-f0-9-]{8,64}\Z")

def run(args):
    return subprocess.run(args, capture_output=True, timeout=8, check=True).stdout

def plist(udid, domain=None):
    if not isinstance(udid, str) or not ID.fullmatch(udid):
        raise ValueError("Invalid device")
    args = ["ideviceinfo", "-u", udid, "-x"]
    if domain:
        args += ["-q", domain]
    data = plistlib.loads(run(args))
    if not isinstance(data, dict):
        raise ValueError("Unexpected device response")
    return data

def optional(udid, domain):
    try:
        return plist(udid, domain)
    except (OSError, ValueError, subprocess.SubprocessError, plistlib.InvalidFileException):
        return {}

def integer(data, key, maximum=None):
    n = data.get(key)
    return n if type(n) is int and n >= 0 and (maximum is None or n <= maximum) else None

def info(udid):
    try:
        p = plist(udid)
    except (OSError, ValueError, subprocess.SubprocessError, plistlib.InvalidFileException):
        return {"id":udid,"name":"Apple device","status":"unavailable"}
    b = optional(udid, "com.apple.mobile.battery")
    s = optional(udid, "com.apple.disk_usage")
    total = integer(s, "TotalDataCapacity")
    free = integer(s, "TotalDataAvailable")
    if total is not None and free is not None and free > total:
        free = None
    return {"id":udid,"name":p.get("DeviceName") or "Apple device",
            "model":p.get("ProductType"),"os":p.get("ProductVersion"),
            "build":p.get("BuildVersion"),"kind":p.get("DeviceClass"),
            "status":"ready","battery":integer(b,"BatteryCurrentCapacity",100),
            "charging":b.get("BatteryIsCharging") if type(b.get("BatteryIsCharging")) is bool else None,
            "total":total,"free":free,
            "cycles":integer(b,"CycleCount"),
            "battery_max":integer(b,"MaximumCapacityPercent",100),
            "external_power":b.get("ExternalConnected") if type(b.get("ExternalConnected")) is bool else None,
            "fully_charged":b.get("FullyCharged") if type(b.get("FullyCharged")) is bool else None,
            "hardware_model":p.get("HardwareModel"),
            "model_number":p.get("ModelNumber"),
            "region":p.get("RegionInfo")}

def ids():
    return list(dict.fromkeys(x.strip() for x in run(["idevice_id","-l"]).decode().splitlines()
                              if ID.fullmatch(x.strip())))[:16]

def discover():
    if not all(shutil.which(x) for x in ("idevice_id","ideviceinfo")):
        return {"state":"missing","devices":[],"message":"Install libimobiledevice to connect a device."}
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            found = list(pool.map(info, ids()))
        return {"state":"ready","devices":found,"message":"USB discovery complete." if found else "Connect and trust your iPhone or iPad."}
    except (OSError, ValueError, subprocess.SubprocessError):
        return {"state":"error","devices":[],"message":"USB discovery failed. Check the connection and drivers."}
