"""One sample by default. --watch streams. --dashboard mirrors the same stream."""
import argparse
import json
import secrets
import sys
import time
import webbrowser
from contextlib import contextmanager, nullcontext
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from .sensors.models import Provider
from .sensors.nvidia import Nvidia

ROOT = Path(__file__).resolve().parents[1]


# ADR 0005: the command line overrides a valid JSON configuration for one run.
def interval(path, override):
    # Reject boolean and non-finite numbers before passing them to sleep().
    config = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(config, dict) or set(config) != {"interval_seconds"}:
        raise ValueError("Expected a JSON object containing only interval_seconds.")
    seconds = override if override is not None else config["interval_seconds"]
    if type(seconds) not in (float, int) or not 0.5 <= seconds <= 60:
        raise ValueError("Use an interval from 0.5 to 60 seconds.")
    return seconds


# ADR 0006: expose the latest sample only for this local session.
@contextmanager
def dashboard(seconds):
    # The browser receives a random session URL. Never serve project files by path.
    token = "/" + secrets.token_urlsafe(32)
    folder = ROOT / "prototype/live"
    assets = {token + "/" + name: (kind, (folder / name).read_bytes())
              for name, kind in [("index.html","text/html"),("live.css","text/css"),
                                 ("live.js","text/javascript")]}
    latest = None

    def publish(snapshot):
        nonlocal latest
        # Replace the entire JSON payload so a request cannot see a half-written sample.
        latest = json.dumps(dict(asdict(snapshot), interval=seconds), allow_nan=False).encode()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass  # Keep session URLs out of access logs.

        def do_GET(self):
            # Reject requests addressed to a different host or sent from another origin.
            if self.headers.get("Host") != host or self.headers.get("Origin", origin) != origin:
                return self.send_error(403)
            if self.path == token + "/sample" and latest:
                kind, body = "application/json", latest
            elif self.path in assets:
                kind, body = assets[self.path]
            else:
                return self.send_error(404)
            self.send_response(200)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    # Port zero lets the OS select an available port on loopback.
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        host = f"127.0.0.1:{server.server_port}"
        origin = "http://" + host
        url = origin + token + "/index.html"
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            print("Local dashboard (keep this address private):", url, flush=True)
            webbrowser.open(url)
            yield publish
        finally:
            server.shutdown()
            thread.join()


def stream(provider: Provider, seconds, repeat, publish):
    # Only the Python process polls hardware. Opening more tabs cannot increase its rate.
    while True:
        start = time.monotonic()
        snapshot = provider.sample()
        if publish:
            publish(snapshot)
        print(f"\n{snapshot.timestamp}  {snapshot.source}  {snapshot.error}")
        valid = False
        for gpu in snapshot.devices:
            print(f"{gpu.label}  {gpu.name}  {gpu.error}")
            for item in gpu.readings:
                if item.error:
                    value = f"Unavailable ({item.error})"
                else:
                    value = f"{item.value} {item.unit}".rstrip()
                    # A power or clock reading alone cannot confirm temperature access.
                    valid |= item.label == "GPU temperature"
                print(f"  {item.label:<30} {value}")
        sys.stdout.flush()
        if not repeat:
            return 0 if valid else 1
        # Avoid catch-up bursts when driver queries take longer than the interval.
        delay = seconds - (time.monotonic() - start)
        time.sleep(delay if delay > 0 else seconds)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--watch", action="store_true")
    parser.add_argument("--dashboard", action="store_true", help="Stream to terminal and browser")
    parser.add_argument("--interval", type=float, help="Seconds between samples")
    parser.add_argument("--config", type=Path, default=ROOT / "live.json")
    args = parser.parse_args()
    try:
        seconds = interval(args.config, args.interval)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    try:
        # Load the optional driver binding only after validating the command and settings.
        import pynvml as api
    except ImportError:
        parser.error("Install NVIDIA support with python -m pip install -r requirements-nvidia.txt")
    try:
        api.nvmlInit()
        try:
            with dashboard(seconds) if args.dashboard else nullcontext() as publish:
                return stream(Nvidia(api), seconds, args.watch or args.dashboard, publish)
        finally:
            # Only shut down a library that initialized successfully.
            api.nvmlShutdown()
    except KeyboardInterrupt:
        return 0
    except (api.NVMLError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
