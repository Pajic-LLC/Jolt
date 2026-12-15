"""Desktop webview shell; no privileged JS bridge."""
import argparse
import threading
from .__main__ import make_server

def main():
    p=argparse.ArgumentParser(description="Jolt desktop")
    p.add_argument("--enable-location",action="store_true")
    a=p.parse_args()
    try:
        import webview
    except ImportError:
        p.exit(1,"Install requirements-desktop.txt first.\n")
    s=make_server(a.enable_location)
    worker=threading.Thread(target=s.serve_forever,daemon=True)
    worker.start()
    try:
        webview.create_window("Jolt", "http://"+s.authority, width=1240,height=820,min_size=(420,560))
        webview.start(debug=False)
    finally:
        s.shutdown()
        s.server_close()
        worker.join(timeout=5)
        s.session.close()
        print("If you tested location, independently verify real GPS on the device.")

if __name__=="__main__":
    main()
