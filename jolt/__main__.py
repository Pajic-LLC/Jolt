"""Loopback-only application server."""
import argparse
import hmac
import json
import secrets
import subprocess
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from . import maps, library, mobile_setup
from .devices import discover
from .location import Session

WEB=Path(__file__).parent/"web"
ASSETS={"/":("index.html","text/html; charset=utf-8"),"/app.js":("app.js","text/javascript; charset=utf-8"),
        "/library.js":("library.js","text/javascript; charset=utf-8"),"/map.js":("map.js","text/javascript; charset=utf-8"),"/style.css":("style.css","text/css; charset=utf-8"),"/logo.svg":("logo.svg","image/svg+xml")}

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass
    def respond(self,status,body,kind="application/json"):
        self.send_response(status)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'self'; img-src 'self' blob:; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)
    def json(self,status,data):
        self.respond(status,json.dumps(data).encode())
    def permitted(self,write=False):
        if self.headers.get("Host") != self.server.authority:
            self.json(403,{"error":"Invalid host"})
            return False
        if write and self.headers.get("Origin") != "http://"+self.server.authority:
            self.json(403,{"error":"Invalid origin"})
            return False
        return True
    def token(self):
        if not hmac.compare_digest(self.headers.get("X-Jolt-Token","").encode(),self.server.token.encode()):
            self.json(403,{"error":"Invalid token"})
            return False
        return True
    def do_GET(self):
        if not self.permitted():
            return
        path=urlsplit(self.path).path
        if path in ASSETS:
            name,kind=ASSETS[path]
            body=(WEB/name).read_bytes()
            if path=="/":
                mode=b"discovery-only" if self.server.discovery_only else b"normal"
                body=body.replace(b"__TOKEN__",self.server.token.encode()).replace(b"__MODE__",mode)
            self.respond(200,body,kind)
        elif self.server.discovery_only and path!="/api/devices":
            self.json(403,{"error":"Discovery-only mode permits device inventory only."})
        elif path=="/api/mobile/setup":
            if self.token():
                self.json(200,{"available":self.server.desktop and mobile_setup.status()["available"]})
        elif path in ("/api/devices","/api/location"):
            if self.token():
                if path=="/api/devices":
                    self.json(200,discover(discovery_only=True) if self.server.discovery_only else discover())
                else:
                    self.json(200,self.server.session.status())
        elif path in ("/api/library/media","/api/library/backups","/api/library/firmware"):
            if not self.token():
                return
            q=parse_qs(urlsplit(self.path).query)
            arg=lambda k,d="":q.get(k,[d])[0]
            try:
                if path.endswith("/media"):
                    data=library.media_listing(arg("device"),arg("path","/"))
                elif path.endswith("/backups"):
                    data=library.backup_inventory()
                else:
                    data=library.catalogue(library.selected(arg("device")).get("model"))
                self.json(200,data)
            except ValueError as e:
                self.json(400,{"error":str(e)})
            except (OSError,subprocess.SubprocessError):
                self.json(503,{"error":"Provider or connection unavailable."})
        elif path=="/api/maps/config" or path=="/api/maps/search" or path.startswith("/api/maps/tile/"):
            if not self.token():
                return
            try:
                if path=="/api/maps/config":
                    self.json(200,{"configured":bool(maps.key())})
                elif path=="/api/maps/search":
                    q=parse_qs(urlsplit(self.path).query).get("q",[""])[0]
                    self.json(200,{"places":maps.search(q)})
                else:
                    self.respond(200,maps.tile(path),"image/png")
            except ValueError as e:
                self.json(400,{"error":str(e)})
            except (OSError,TimeoutError):
                self.json(503,{"error":"Map provider unavailable or key rejected."})
        else:
            self.json(404,{"error":"Not found"})
    def do_POST(self):
        if not self.permitted(True) or not self.token():
            return
        if self.server.discovery_only:
            self.json(403,{"error":"Discovery-only mode permits device inventory only."})
            return
        if self.path=="/api/mobile/setup":
            if not self.server.desktop:
                self.json(403,{"error":"Setup is only available in the desktop app."})
                return
            try:
                self.json(200,mobile_setup.open_project())
            except (ValueError,OSError,subprocess.SubprocessError) as e:
                self.json(503,{"error":str(e) if isinstance(e,ValueError) else "Could not prepare the local iPhone project."})
            return
        action={"/api/location/set":"set","/api/location/clear":"clear"}.get(self.path)
        if not action:
            self.json(404,{"error":"Not found"})
            return
        try:
            if self.headers.get_content_type()!="application/json":
                raise ValueError("JSON required")
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=4096:
                raise ValueError("Invalid body length")
            self.connection.settimeout(5)
            data=json.loads(self.rfile.read(n))
            if not isinstance(data,dict):
                raise ValueError("Expected object")
            self.json(200,self.server.session.request(action,data))
        except (ValueError,TypeError) as e:
            self.json(400,{"error":str(e)})
        except (OSError,subprocess.SubprocessError):
            self.json(503,{"error":"Provider or connection failed. Device state is not confirmed."})

def make_server(enabled=False,desktop=False,discovery_only=False):
    if discovery_only and enabled:
        raise ValueError("Discovery-only mode cannot enable location.")
    server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
    server.authority=f"127.0.0.1:{server.server_port}"
    server.token=secrets.token_urlsafe(32)
    server.session=Session(enabled)
    server.desktop=desktop
    server.discovery_only=discovery_only
    return server

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--enable-location",action="store_true")
    p.add_argument("--no-browser",action="store_true")
    a=p.parse_args()
    s=make_server(a.enable_location)
    url="http://"+s.authority
    print("Jolt:",url,flush=True)
    if not a.no_browser:
        webbrowser.open(url)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        s.session.close()
        s.server_close()
        print("If you tested location, verify real GPS on your device.")

if __name__=="__main__":
    main()
