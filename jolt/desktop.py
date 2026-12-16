"""Desktop webview shell; no privileged JS bridge."""
import argparse
import threading
from .__main__ import make_server

def main():
    p=argparse.ArgumentParser(description="Jolt desktop")
    p.add_argument("--enable-location",action="store_true")
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test:
        import webview
        from .__main__ import ASSETS, WEB
        for name,_ in ASSETS.values():
            if not (WEB/name).is_file():
                raise RuntimeError("Missing asset "+name)
        s=make_server()
        s.server_close()
        return
    import os, sys
    if sys.platform=="darwin":
        os.environ["PATH"]=os.pathsep.join(dict.fromkeys(os.environ.get("PATH","").split(os.pathsep)+["/opt/homebrew/bin","/usr/local/bin",os.path.expanduser("~/.local/bin"),os.path.expanduser("~/Library/Python/3.12/bin")]))
    try:
        import webview
    except ImportError:
        p.exit(1,"Install requirements-desktop.txt first.\n")
    s=make_server(True,desktop=True)
    worker=threading.Thread(target=s.serve_forever,daemon=True)
    worker.start()
    try:
        webview.create_window("Jolt", "http://"+s.authority, width=1280,height=860,min_size=(760,600))
        webview.start(debug=False)
    finally:
        s.shutdown()
        s.server_close()
        worker.join(timeout=5)
        s.session.close()
        print("If you tested location, independently verify real GPS on the device.")

if __name__=="__main__":
    main()
