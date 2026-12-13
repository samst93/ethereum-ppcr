"""Test stand-in for a node (pilot P1B; from pilot P1's ppcr_c6b7d9_pilot_dummy_node.py), used only to test the
launcher and the sequencer without the client. It serves a rising block number over JSON-RPC on 127.0.0.1 and
handles a console Ctrl+C by writing a marker file and exiting with code 0.
P1B additions: --env-out FILE writes the value of DOTNET_BUNDLE_EXTRACT_BASE_DIR it was started with (T2 test);
--pid-out FILE writes its process ID; --grow-dir DIR --grow-bytes N writes N bytes into DIR after start (cap test).

Usage: python -I ppcr_c6b7d9_p1b_dummy_node.py --port N --marker FILE [--rate 10] [--stall-at N]
                                               [--exit-at N] [--ignore-ctrl-c] [--env-out FILE] [--pid-out FILE]
                                               [--grow-dir DIR --grow-bytes N]
"""
import os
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
    ap.add_argument("--env-out")
    ap.add_argument("--pid-out")
    ap.add_argument("--grow-dir")
    ap.add_argument("--grow-bytes", type=int, default=0)
    a = ap.parse_args()
    if a.env_out:
        with open(a.env_out, "w", encoding="utf-8") as f:
            f.write(json.dumps({"DOTNET_BUNDLE_EXTRACT_BASE_DIR": os.environ.get("DOTNET_BUNDLE_EXTRACT_BASE_DIR")}))
    if a.pid_out:
        with open(a.pid_out, "w", encoding="utf-8") as f:
            f.write(str(os.getpid()))
    if a.grow_dir and a.grow_bytes:
        os.makedirs(a.grow_dir, exist_ok=True)
        with open(os.path.join(a.grow_dir, "grow.bin"), "wb") as f:
            f.write(bytes(a.grow_bytes))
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
