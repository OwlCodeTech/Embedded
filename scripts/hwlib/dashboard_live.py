from __future__ import annotations

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import webbrowser

from .dashboard import render_dashboard, write_dashboard_status_json
from .paths import project_root
from .status import record_operation


class DashboardHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/status.json"):
            write_dashboard_status_json()
        return super().do_GET()


def dashboard_live(port: int = 8765) -> None:
    record_operation("dashboard-live", "success", f"started local dashboard server on localhost:{port}")
    render_dashboard()
    directory = project_root() / "reports" / "dashboard"
    handler = partial(DashboardHandler, directory=str(directory))
    server = ThreadingHTTPServer(("127.0.0.1", port), handler)
    url = f"http://localhost:{port}/index.html"
    print(f"Dashboard live server: {url}", flush=True)
    print("Serving reports/dashboard in the foreground. Press Ctrl+C to stop.", flush=True)
    print("The page polls status.json every 2 seconds. No build, flash, debug, erase, or reset is executed.", flush=True)
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Dashboard live server stopped.", flush=True)
    finally:
        server.server_close()
