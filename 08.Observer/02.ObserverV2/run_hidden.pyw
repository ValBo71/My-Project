"""Starts the Job Tracker without a console window.

Double-click it (or use the Desktop shortcut); .pyw files run with pythonw.exe,
which has no console. It does the same as run.bat - installs the required
libraries, starts the Flask server and opens the browser - but shows nothing on
screen. What run.bat prints to the console goes to launcher.log; the server itself
still logs to app.log.

If the server is already running, only the browser is opened.
Stop the server with stop.pyw.
"""
import ctypes
import os
import socket
import subprocess
import sys
import time
import webbrowser

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from config import PORT

TITLE = "Jobs Tracker V2"
URL = f"http://127.0.0.1:{PORT}"
LOG_PATH = os.path.join(BASE_DIR, "launcher.log")
STARTUP_TIMEOUT = 60  # seconds to wait for the server to start answering

# The server must run under python.exe, not pythonw.exe: with CREATE_NO_WINDOW it
# gets a console that has no window, and the processes it starts (Playwright
# driver, Flask reloader in debug mode) inherit that console instead of each
# opening a window.
PYTHON = os.path.join(os.path.dirname(sys.executable), "python.exe")
if not os.path.exists(PYTHON):
    PYTHON = "python"


def show_error(text):
    ctypes.windll.user32.MessageBoxW(None, text, TITLE, 0x10)  # MB_ICONERROR


def server_is_running():
    try:
        with socket.create_connection(("127.0.0.1", PORT), timeout=1):
            return True
    except OSError:
        return False


def run_setup_step(log, args, error_text):
    """Runs 'python <args>' hidden; on failure shows error_text and exits."""
    log.write(f"> python {' '.join(args)}\n")
    log.flush()
    result = subprocess.run(
        [PYTHON, *args],
        cwd=BASE_DIR,
        stdin=subprocess.DEVNULL,
        stdout=log,
        stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if result.returncode != 0:
        show_error(f"{error_text}\n\nПодробности: {LOG_PATH}")
        sys.exit(1)


def main():
    if server_is_running():
        webbrowser.open(URL)
        return

    with open(LOG_PATH, "w", encoding="utf-8") as log:
        run_setup_step(
            log,
            ["-m", "pip", "install", "flask", "beautifulsoup4", "lxml", "playwright", "--quiet"],
            "Неуспешно инсталиране на Python библиотеките.",
        )
        run_setup_step(
            log,
            ["-m", "playwright", "install", "chromium"],
            "Неуспешно инсталиране на браузъра Chromium за Playwright.",
        )

        log.write("> python app.py\n")
        log.flush()
        # stdout only repeats what the server already writes to app.log; stderr
        # is kept because it carries errors raised before logging is set up.
        server = subprocess.Popen(
            [PYTHON, "app.py"],
            cwd=BASE_DIR,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=log,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )

    deadline = time.monotonic() + STARTUP_TIMEOUT
    while time.monotonic() < deadline and server.poll() is None:
        if server_is_running():
            webbrowser.open(URL)
            return
        time.sleep(0.5)

    show_error(
        "Сървърът не стартира.\n\n"
        f"Подробности: {LOG_PATH}\nи app.log в същата папка."
    )
    sys.exit(1)


if __name__ == "__main__":
    main()
