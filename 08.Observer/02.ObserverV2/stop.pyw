"""Stops the Job Tracker server, however it was started (run_hidden.pyw or run.bat).

Finds the Python process listening on the server port and ends it together with
everything it started (Playwright browser, Flask reloader in debug mode).
"""
import ctypes
import os
import subprocess
import sys
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from config import PORT

TITLE = "Jobs Tracker V2"


def show_message(text, icon=0x40):  # MB_ICONINFORMATION
    ctypes.windll.user32.MessageBoxW(None, text, TITLE, icon)


def run(args):
    return subprocess.run(
        args,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


def listening_pids():
    """PIDs of the processes listening on PORT."""
    pids = set()
    for line in run(["netstat", "-ano", "-p", "TCP"]).stdout.splitlines():
        # TCP    127.0.0.1:5000    0.0.0.0:0    LISTENING    41932
        # The state column is translated on non-English Windows, so a listening
        # socket is recognised by its remote address instead.
        parts = line.split()
        if (len(parts) == 5 and parts[0] == "TCP"
                and parts[1].endswith(f":{PORT}") and parts[2] == "0.0.0.0:0"):
            pids.add(parts[4])
    return pids


def is_python(pid):
    output = run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"]).stdout
    return output.lower().startswith('"python')


def server_pids():
    return [pid for pid in listening_pids() if is_python(pid)]


def main():
    pids = server_pids()
    if not pids:
        show_message("Сървърът не работи - няма какво да се спира.")
        return

    for pid in pids:
        run(["taskkill", "/PID", pid, "/T", "/F"])

    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if not server_pids():
            show_message("Сървърът е спрян.")
            return
        time.sleep(0.5)

    show_message(f"Сървърът не можа да бъде спрян (порт {PORT} още е зает).", 0x10)  # MB_ICONERROR
    sys.exit(1)


if __name__ == "__main__":
    main()
