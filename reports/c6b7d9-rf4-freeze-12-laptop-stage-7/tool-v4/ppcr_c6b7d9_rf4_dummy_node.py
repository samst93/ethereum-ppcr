"""C6B7D9 RF4, tool-v4: a stand-in for Nethermind, used only by the tests (TR8). It never touches a network beyond
this computer's own loopback address, and holds no genuine research input.

It behaves as Nethermind did in P1 and P1B, as far as the tools can see:
- with --Era.From and --Era.To it "imports" blocks and prints Nethermind's progress lines, colour codes included;
  the count is of blocks imported in this run, and JSON-RPC answers only once the import has ended;
- without them it answers JSON-RPC after a short start-up;
- its data folder holds arena files: a new database gets 2, its first restart adds "restartArenas" more (DEF-28);
- on a console Ctrl+C it stores its head and exits.

Faults and speeds come from the JSON file named in the environment variable RF4_DUMMY, so that the command line can be
the real one. Keys: headers (a file with the synthetic blocks), rate (blocks a second), rpcDelay, stopSeconds,
arenaBytes, restartArenas, growPerBlock, memoryMB, ignoreCtrlC, stallAt, exitAt, failAt, wrongHashAt, newDbOnVersion,
passTarget (blocks imported beyond --Era.To, as if the client did not honour it), headExtra (blocks a query-only run reports
beyond those the import counted), unpack (a folder with the stand-in's "bundled" files, unpacked at its first start as .NET does),
bundleFault ({"run": probe, import or query, "kind": change, delete, extra or folder}: what happens to those files then).
"""
import argparse
import json
import os
import shutil
import signal
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def stamp():
    return time.strftime("%d %b %H:%M:%S", time.localtime())


def say(text):
    print("\x1b[97m\x1b[37m%s\x1b[97m\x1b[37m | \x1b[97m%s\x1b[0m" % (stamp(), text), flush=True)


def unpack(conf, kind):
    """As .NET does with nethermind.exe: unpack the bundled files at the first start, and use them again later. Nethermind itself
    keeps a startup log beside them when it runs."""
    if not conf.get("unpack"):
        return
    base = os.path.join(os.environ["DOTNET_BUNDLE_EXTRACT_BASE_DIR"], "nethermind", "test0bundle0")
    if not os.path.isdir(base):
        shutil.copytree(conf["unpack"], base)
    if kind != "probe":
        with open(os.path.join(base, "log.txt"), "a") as f:
            f.write("the stand-in is starting up\n")
    fault = conf.get("bundleFault") or {}
    if fault.get("run") == kind:
        program = os.path.join(base, "Program.dll")
        if fault["kind"] == "change":
            with open(program, "r+b") as f:
                f.write(b"X")                                  # the same size, other contents
        elif fault["kind"] == "delete":
            os.remove(program)
        elif fault["kind"] == "extra":
            shutil.copyfile(program, os.path.join(base, "Another.dll"))
        elif fault["kind"] == "folder":
            os.makedirs(os.path.join(base, "plugins"), exist_ok=True)


def main():
    if "--version" in sys.argv or "--help" in sys.argv:
        conf = json.load(open(os.environ["RF4_DUMMY"], encoding="utf-8"))
        unpack(conf, "probe")
        if conf.get("newDbOnVersion"):
            os.makedirs(conf["newDbOnVersion"], exist_ok=True)
        time.sleep(conf.get("probeSeconds", 0.2))
        print("Version: 2.3.0 (stand-in)" if "--version" in sys.argv else "Usage: stand-in [options]", flush=True)
        return conf.get("probeExit", 0)
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--JsonRpc.Port", dest="port", type=int, required=True)
    ap.add_argument("--Era.From", dest="first", type=int)
    ap.add_argument("--Era.To", dest="last", type=int)
    a, _ = ap.parse_known_args()
    conf = json.load(open(os.environ["RF4_DUMMY"], encoding="utf-8"))
    unpack(conf, "query" if a.first is None else "import")
    blocks = {int(k): v for k, v in json.load(open(conf["headers"], encoding="utf-8")).items()}
    db = os.path.join(a.data_dir, "nethermind_db")
    arena = os.path.join(db, "arena")
    os.makedirs(arena, exist_ok=True)
    state_file = os.path.join(a.data_dir, "state.json")
    state = json.load(open(state_file)) if os.path.exists(state_file) else {"head": 0, "starts": 0}
    state["starts"] += 1
    n_arena = len(os.listdir(arena))
    for i in range(2 if state["starts"] == 1 else conf.get("restartArenas", 0) if state["starts"] == 2 else 0):
        with open(os.path.join(arena, "arena_%04d.bin" % (n_arena + i)), "wb") as f:
            f.write(bytes(conf.get("arenaBytes", 1 << 20)))
    ballast = bytearray(conf.get("memoryMB", 0) * (1 << 20))
    for i in range(0, len(ballast), 4096):
        ballast[i] = 1
    rpc_up = threading.Event()
    head = {"n": state["head"] + (conf.get("headExtra", 0) if a.first is None else 0)}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *x):
            pass

        def do_POST(self):
            req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            m, p = req["method"], req.get("params") or []
            res = {"eth_blockNumber": hex(head["n"]), "net_peerCount": "0x0", "eth_chainId": "0x1", "net_version": "1",
                   "web3_clientVersion": "stand-in", "eth_syncing": False}.get(m)
            if m == "eth_getBlockByNumber":
                n = int(p[0], 16)
                res = dict(blocks[n]) if n in blocks and n <= head["n"] else None
                if res and n == conf.get("wrongHashAt"):
                    res["stateRoot"] = "0x" + "11" * 32
            body = json.dumps({"jsonrpc": "2.0", "id": req["id"], "result": res}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(("127.0.0.1", a.port), H, bind_and_activate=False)

    def serve():
        rpc_up.wait()
        server.server_bind()
        server.server_activate()
        server.serve_forever()
    threading.Thread(target=serve, daemon=True).start()

    stopping = threading.Event()

    def on_ctrl_c(signum, frame):
        if conf.get("ignoreCtrlC"):
            say("ignoring Ctrl+C (test)")
            return
        stopping.set()

    signal.signal(signal.SIGINT, on_ctrl_c)
    signal.signal(signal.SIGBREAK, on_ctrl_c)
    say("stand-in node starting, head %d" % head["n"])

    def shut_down():
        time.sleep(conf.get("stopSeconds", 0.2))
        json.dump(state, open(state_file, "w"))
        say("Nethermind is shut down (stand-in)")
        sys.stdout.flush()
        os._exit(0)

    if a.first is not None:
        if a.first != head["n"] + 1:
            say("The import failed with the message: From %d does not follow head %d" % (a.first, head["n"]))
            rpc_up.set()
        else:
            total, n, t0 = a.last - a.first + 1, 0, time.time()
            grow = open(os.path.join(db, "blocks.bin"), "ab")
            top = total + conf.get("passTarget", 0)
            while n < top and not stopping.is_set():
                time.sleep(0.2)
                want = min(top, int((time.time() - t0) * conf.get("rate", 100)))
                block = a.first - 1 + want
                if conf.get("stallAt") is not None and block >= conf["stallAt"]:
                    block = conf["stallAt"]
                    want = block - a.first + 1
                if conf.get("failAt") is not None and block >= conf["failAt"]:
                    n = conf["failAt"] - a.first
                    head["n"] = state["head"] = conf["failAt"] - 1
                    say("The import failed with the message: Mismatched receipt root. Block number %d." % conf["failAt"])
                    break
                if want > n:
                    grow.write(bytes((want - n) * conf.get("growPerBlock", 0)))
                    grow.flush()
                    n = want
                    head["n"] = state["head"] = a.first - 1 + n
                say("Era import %12s / %10s (%6.2f %%) [bar] current %7d Blk/s" % (
                    format(n, ","), format(total, ","), 100.0 * n / total, conf.get("rate", 100)))
                if conf.get("exitAt") is not None and head["n"] >= conf["exitAt"]:
                    say("stand-in exits by itself (test)")
                    json.dump(state, open(state_file, "w"))
                    sys.stdout.flush()
                    os._exit(7)
            grow.close()
            if n >= total:
                rpc_up.set()
            elif conf.get("failAt") is not None and n == conf["failAt"] - a.first:
                rpc_up.set()
    else:
        time.sleep(conf.get("rpcDelay", 0.5))
        rpc_up.set()
    while not stopping.is_set():
        time.sleep(0.1)
    shut_down()


if __name__ == "__main__":
    sys.exit(main())
