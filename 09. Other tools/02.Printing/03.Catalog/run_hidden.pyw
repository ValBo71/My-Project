"""Starts the Printing Catalog server without a console window.

Run it with pythonw.exe: the Desktop shortcut that run.bat creates does that, and
on a computer with Python installed a double-click works too. It does what
run.bat does - verifies the dependencies, starts the server and opens the
browser - but shows nothing on screen. Everything run.bat would print to the
console, including the server's own messages, goes to catalog.log.

A computer without Python has to run run.bat once first: it downloads the
portable Python that this file then uses.

If the server is already running, only the browser is opened.
Stop the server with the Exit button in the app (administrators) or with stop.pyw.
"""
import ctypes
import os
import re
import socket
import subprocess
import sys
import time
import webbrowser

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TITLE = "Printing Catalog"
LOG_PATH = os.path.join(BASE_DIR, "catalog.log")
STARTUP_TIMEOUT = 60  # seconds to wait for the server to start answering


def read_port():
    """The port is set in app.py; importing app.py would start the whole app."""
    with open(os.path.join(BASE_DIR, "app.py"), encoding="utf-8") as f:
        return int(re.search(r"^PORT\s*=\s*(\d+)", f.read(), re.MULTILINE).group(1))


PORT = read_port()
URL = f"http://localhost:{PORT}"


def show_error(text):
    ctypes.windll.user32.MessageBoxW(None, text, TITLE, 0x10)  # MB_ICONERROR


def server_is_running():
    try:
        with socket.create_connection(("127.0.0.1", PORT), timeout=1):
            return True
    except OSError:
        return False


def run_hidden(log, command, error_text):
    """Runs a command with no window; on failure shows error_text and exits."""
    log.write("> " + " ".join(command) + "\n")
    log.flush()
    result = subprocess.run(
        command,
        cwd=BASE_DIR,
        stdin=subprocess.DEVNULL,
        stdout=log,
        stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if result.returncode != 0:
        show_error(f"{error_text}\n\nПодробности: {LOG_PATH}")
        sys.exit(1)


def find_python(log):
    """Picks the interpreter the way run.bat does: the virtual environment if it
    exists, else the portable Python. With neither, a virtual environment is
    created from the Python that is running this file.

    It is always python.exe, not pythonw.exe: with CREATE_NO_WINDOW the server
    gets a console that has no window, so its output can be sent to the log.
    """
    venv_python = os.path.join(BASE_DIR, ".venv", "Scripts", "python.exe")
    portable_python = os.path.join(BASE_DIR, "python_portable", "python.exe")
    if os.path.exists(venv_python):
        return venv_python
    if os.path.exists(portable_python):
        return portable_python

    system_python = os.path.join(os.path.dirname(sys.executable), "python.exe")
    if not os.path.exists(system_python):
        system_python = "python"
    run_hidden(log, [system_python, "-m", "venv", ".venv"],
               "Неуспешно създаване на виртуалната среда (.venv).")
    return venv_python


def main():
    if server_is_running():
        webbrowser.open(URL)
        return

    with open(LOG_PATH, "w", encoding="utf-8") as log:
        python = find_python(log)
        run_hidden(log, [python, "-m", "pip", "install", "-r", "requirements.txt"],
                   "Неуспешно инсталиране на Python библиотеките.")

        for folder in ("database", "uploads"):
            os.makedirs(os.path.join(BASE_DIR, folder), exist_ok=True)
        # The Exit button leaves this marker for run.bat; nothing waits for it here.
        exit_marker = os.path.join(BASE_DIR, "database", ".exit_requested")
        if os.path.exists(exit_marker):
            os.remove(exit_marker)

        log.write("> python app.py\n")
        log.flush()
        # Output goes to a file instead of a console, so Python would otherwise
        # encode it with the system code page (the server prints Cyrillic, which
        # fails on a non-Cyrillic Windows) and hold it back in a buffer that is
        # lost when the Exit button ends the process.
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
        server = subprocess.Popen(
            [python, "app.py"],
            cwd=BASE_DIR,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )

    deadline = time.monotonic() + STARTUP_TIMEOUT
    while time.monotonic() < deadline and server.poll() is None:
        if server_is_running():
            webbrowser.open(URL)
            return
        time.sleep(0.5)

    show_error(f"Сървърът не стартира.\n\nПодробности: {LOG_PATH}")
    sys.exit(1)


if __name__ == "__main__":
    main()
