"""Explicitly configured MapTiler integration; no default external network access."""
import json
import os
import re
import urllib.request
import urllib.parse
from .location import point

BASE = "https://api.maptiler.com/"
TILE = re.compile(r"/api/maps/tile/(\d{1,2})/(\d{1,7})/(\d{1,7})\Z")

def key():
    return os.environ.get("JOLT_MAPTILER_KEY", "").strip()

def request(path, params, limit):
    if not key():
        raise ValueError("Configure JOLT_MAPTILER_KEY to enable online maps.")
    url = BASE + path + "?" + urllib.parse.urlencode({**params,"key":key()})
    req=urllib.request.Request(url,headers={"User-Agent":"Jolt/0.4 (Pajic Systems)"})
    with urllib.request.urlopen(req, timeout=10) as r:
        data=r.read(limit+1)
        if len(data)>limit:
            raise ValueError("Map response too large")
        return data

def tile_coords(path):
    m=TILE.fullmatch(path)
    if not m:
        raise ValueError("Invalid tile")
    z,x,y=map(int,m.groups())
    if not 0<=z<=18 or not (0<=x<2**z and 0<=y<2**z):
        raise ValueError("Tile outside map")
    return z,x,y

def tile(path):
    z,x,y=tile_coords(path)
    data=request(f"maps/streets-v4/256/{z}/{x}/{y}.png",{},1024*1024)
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Invalid map image")
    return data

def search(query):
    if not isinstance(query,str) or not 2<=len(query.strip())<=160:
        raise ValueError("Enter a place or address (2–160 characters)")
    path="geocoding/"+urllib.parse.quote(query.strip(),safe="")+".json"
    result=json.loads(request(path,{"limit":5,"autocomplete":"false"},1024*1024))
    places=[]
    for f in result.get("features",[])[:5]:
        try:
            lon,lat=f["center"]
            lat,lon=point(lat,lon)
            places.append({"name":str(f.get("place_name") or f.get("text") or "Location")[:240],"lat":lat,"lon":lon})
        except (KeyError,TypeError,ValueError):
            continue
    return places
