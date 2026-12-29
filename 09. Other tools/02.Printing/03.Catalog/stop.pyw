"""Stops the Printing Catalog server, however it was started (run_hidden.pyw or run.bat).

Finds the Python process listening on the server port and ends it. This is the
way to stop a server that runs without a console window when no administrator
is at hand to use the Exit button in the app.
"""
import ctypes
import os
import re
import subprocess
import sys
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TITLE = "Printing Catalog"

MB_ICONINFORMATION = 0x40
MB_ICONERROR = 0x10
MB_YESNO_QUESTION = 0x04 | 0x20
IDYES = 6


def read_port():
    """The port is set in app.py; importing app.py would start the whole app."""
    with open(os.path.join(BASE_DIR, "app.py"), encoding="utf-8") as f:
        return int(re.search(r"^PORT\s*=\s*(\d+)", f.read(), re.MULTILINE).group(1))


PORT = read_port()


def message_box(text, flags=MB_ICONINFORMATION):
    return ctypes.windll.user32.MessageBoxW(None, text, TITLE, flags)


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
        # TCP    0.0.0.0:5050    0.0.0.0:0    LISTENING    41932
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
        message_box("Сървърът не работи - няма какво да се спира.")
        return

    # Other operators on the network may be working in the catalog right now.
    answer = message_box(
        "Сървърът ще спре за всички потребители в мрежата.\n\nДа го спра ли?",
        MB_YESNO_QUESTION,
    )
    if answer != IDYES:
        return

    for pid in pids:
        run(["taskkill", "/PID", pid, "/T", "/F"])

    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if not server_pids():
            message_box("Сървърът е спрян.")
            return
        time.sleep(0.5)

    message_box(f"Сървърът не можа да бъде спрян (порт {PORT} още е зает).", MB_ICONERROR)
    sys.exit(1)


if __name__ == "__main__":
    main()
