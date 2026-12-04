"""Start the local dashboard and Telegram workers in one console."""

import argparse
import errno
import http.client
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import webbrowser


PROJECT = Path(__file__).resolve().parent
ADDRESS = "127.0.0.1"
PORT = 8000
URL = f"http://{ADDRESS}:{PORT}/"
ENV = {**os.environ, "DJANGO_SETTINGS_MODULE": "config.settings"}


def run(*args):
    result = subprocess.run([sys.executable, *args], cwd=PROJECT, env=ENV, timeout=120)
    return result.returncode == 0


def start(*args):
    return subprocess.Popen([sys.executable, "-u", *args], cwd=PROJECT, env=ENV)


def port_is_available():
    # A connection to an unused port can time out before Windows rejects it.
    # Test whether the local address can be bound instead.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        if sys.platform == "win32":
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            probe.bind((ADDRESS, PORT))
        except OSError as exc:
            if exc.errno == errno.EADDRINUSE or getattr(exc, "winerror", None) == 10048:
                print(f"Port {PORT} is already in use. Open {URL} if your dashboard is already running.", flush=True)
                return False
            raise OSError(f"Could not bind {ADDRESS}:{PORT}: {exc}") from exc
    return True


def dashboard_is_ready(process):
    deadline = time.monotonic() + 20
    while process.poll() is None and time.monotonic() < deadline:
        connection = http.client.HTTPConnection(ADDRESS, PORT, timeout=1)
        try:
            connection.request("GET", "/static/app.css")
            response = connection.getresponse()
            if response.status == 200 and response.getheader("Content-Type", "").startswith("text/css"):
                return process.poll() is None
            if response.status in (301, 400, 404):
                print(f"CSS check returned HTTP {response.status}. Check WhiteNoise and the local HTTP settings.", flush=True)
                return False
        except (OSError, http.client.HTTPException):
            pass
        finally:
            connection.close()
        time.sleep(0.25)
    return False


def stop(processes, grace):
    deadline = time.monotonic() + grace
    for process in reversed(processes):
        if process.poll() is not None:
            continue
        try:
            process.wait(timeout=max(0, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            process.terminate()
    for process in processes:
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check the existing project and MySQL connection")
    parser.add_argument("--dashboard-only", action="store_true", help="Start without Telegram workers")
    parser.add_argument("--no-browser", action="store_true", help="Print the dashboard address without opening it")
    args = parser.parse_args()

    if not (PROJECT / "manage.py").is_file():
        parser.error("Place start_local.py in the same folder as manage.py.")
    if not (PROJECT / ".env").is_file():
        parser.error("The project configuration file .env is missing.")
    if not run("manage.py", "check_database"):
        print("On Windows, check Get-Service MySQL84. If Stopped, run Start-Service -Name MySQL84 in Administrator PowerShell.", flush=True)
        return 1
    if not run("manage.py", "check"):
        return 1
    if args.check:
        print("Project and database checks passed.", flush=True)
        return 0

    if not port_is_available():
        return 1

    if not run("manage.py", "collectstatic", "--noinput"):
        return 1

    processes = []
    grace = 0
    try:
        dashboard = start("-m", "waitress", f"--listen={ADDRESS}:{PORT}", "config.wsgi:application")
        processes.append(dashboard)
        if not dashboard_is_ready(dashboard):
            print("The dashboard did not start with styling. Check the Waitress output above.", flush=True)
            return 1

        workers = {}
        if not args.dashboard_only:
            for label, command in (("Telegram poller", "run_telegram"), ("Notification worker", "run_notifications")):
                process = start("manage.py", command)
                processes.append(process)
                workers[label] = process

        print(f"Dashboard ready at {URL}\nPress Ctrl+C in this window to stop the application.", flush=True)
        if not args.no_browser:
            try:
                webbrowser.open(URL)
            except webbrowser.Error:
                pass  # The console already shows the address.

        while dashboard.poll() is None:
            for label, process in tuple(workers.items()):
                if process.poll() is not None:
                    print(f"{label} stopped with exit code {process.returncode}. Check its output above.", flush=True)
                    del workers[label]
            time.sleep(0.5)
        print(f"Dashboard stopped with exit code {dashboard.returncode}.", flush=True)
        return 1
    except KeyboardInterrupt:
        grace = 4
        print("Stopping the application...", flush=True)
        return 0
    finally:
        stop(processes, grace)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"Startup failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from None
