"""Send a console Ctrl+C to one process (given by its id) that runs in its own console, so it can shut down
cleanly. The helper detaches from its own console, attaches to the target's, ignores Ctrl+C itself, and sends
CTRL_C_EVENT to the processes on that console (the target, and itself, which ignores it).

Usage: python -I ppcr_c6b7d9_pilot_ctrlc.py PID      Exit 0 when the event was sent.
"""
import ctypes
import sys
import time
from ctypes import wintypes

k = ctypes.WinDLL("kernel32", use_last_error=True)
k.AttachConsole.argtypes = [wintypes.DWORD]
k.GenerateConsoleCtrlEvent.argtypes = [wintypes.DWORD, wintypes.DWORD]
k.SetConsoleCtrlHandler.argtypes = [ctypes.c_void_p, wintypes.BOOL]


def main():
    pid = int(sys.argv[1])
    k.FreeConsole()
    if not k.AttachConsole(pid):
        print("AttachConsole failed: %d" % ctypes.get_last_error())
        return 2
    k.SetConsoleCtrlHandler(None, True)
    ok = k.GenerateConsoleCtrlEvent(0, 0)  # CTRL_C_EVENT, process group 0: everything on this console
    err = ctypes.get_last_error()
    time.sleep(1)
    k.FreeConsole()
    if not ok:
        print("GenerateConsoleCtrlEvent failed: %d" % err)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
