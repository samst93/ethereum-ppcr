"""Test stand-in for a node, used only to test the pilot launcher offline. It serves a rising block number
over JSON-RPC on 127.0.0.1 and handles a console Ctrl+C by writing a marker file and exiting with code 0.

Usage: python -I ppcr_c6b7d9_pilot_dummy_node.py --port N --marker FILE [--rate 10] [--stall-at N]
                                                 [--exit-at N] [--ignore-ctrl-c]
"""
import argparse
import json
import signal
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--marker", required=True)
    ap.add_argument("--rate", type=float, default=10.0)
    ap.add_argument("--stall-at", type=int)
    ap.add_argument("--exit-at", type=int)
    ap.add_argument("--ignore-ctrl-c", action="store_true")
    a = ap.parse_args()
    t0 = time.time()

    def head():
        h = int((time.time() - t0) * a.rate)
        return min(h, a.stall_at) if a.stall_at is not None else h

    class H(BaseHTTPRequestHandler):
        def log_message(self, *x):
            pass

        def do_POST(self):
            req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            res = {"eth_blockNumber": hex(head()), "net_peerCount": "0x0", "eth_chainId": "0x1",
                   "web3_clientVersion": "dummy-node", "eth_syncing": False, "net_version": "1"}.get(req["method"])
            body = json.dumps({"jsonrpc": "2.0", "id": req["id"], "result": res}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(("127.0.0.1", a.port), H)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def on_ctrl_c(signum, frame):
        print("dummy: console Ctrl+C received, shutting down", flush=True)
        with open(a.marker, "w") as f:
            f.write("graceful\n")
        server.shutdown()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal.SIG_IGN if a.ignore_ctrl_c else on_ctrl_c)
    last = None
    while True:
        h = head()
        if h != last:
            print("dummy: head %d" % h, flush=True)
            last = h
        if a.exit_at is not None and h >= a.exit_at:
            print("dummy: exiting by itself", flush=True)
            server.shutdown()
            return 0
        time.sleep(0.2)


if __name__ == "__main__":
    sys.exit(main())
