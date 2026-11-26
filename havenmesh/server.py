"""
HavenMesh HTTP Server and REST API.
Zero-dependency, multi-threaded disaster response emergency server.
"""

import http.server
import json
import os
import socket
import urllib.parse
from typing import Dict, Any, Optional, Tuple, List

from havenmesh.database import Database
from havenmesh.compendium import list_protocols, get_protocol, search_protocols
from havenmesh.sync import generate_capsule, import_capsule
from havenmesh.qr import QRCode


def get_local_ips() -> List[str]:
    """Detects available IPv4 network addresses on this machine."""
    ips = set()
    try:
        # Try finding outbound IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.2)
        try:
            s.connect(("8.8.8.8", 80))
            ips.add(s.getsockname()[0])
        except Exception:
            pass
        finally:
            s.close()

        # Hostname resolution
        hostname = socket.gethostname()
        for ip in socket.gethostbyname_ex(hostname)[2]:
            if not ip.startswith("127."):
                ips.add(ip)
    except Exception:
        pass

    if not ips:
        ips.add("127.0.0.1")
    return sorted(list(ips))


class HavenMeshRequestHandler(http.server.BaseHTTPRequestHandler):
    db: Database = None  # Injected by server
    web_dir: str = ""

    def log_message(self, format, *args):
        # Concise quiet logging for disaster battery preservation
        pass

    def _send_json(self, data: Any, status: int = 200):
        body = json.dumps(data, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def _send_error(self, message: str, status: int = 400):
        self._send_json({"error": message, "status": status}, status=status)

    def _read_json_body(self) -> Optional[Dict[str, Any]]:
        content_len = int(self.headers.get("Content-Length", 0))
        if content_len == 0:
            return {}
        try:
            raw = self.rfile.read(content_len).decode("utf-8")
            return json.loads(raw)
        except Exception as e:
            return None

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        # REST API Routes
        if path == "/api/status" or path == "/api/stats":
            self._send_json(self.db.get_stats())
            return

        if path == "/api/config":
            self._send_json({
                "node_id": self.db.get_node_id(),
                "station_name": self.db.get_config("station_name", "Haven Outpost"),
                "incident_name": self.db.get_config("incident_name", "Active Crisis"),
                "lamport_clock": int(self.db.get_config("lamport_clock", "1"))
            })
            return

        if path == "/api/sos":
            triage = query.get("triage", [None])[0]
            status = query.get("status", [None])[0]
            self._send_json(self.db.list_sos(triage=triage, status=status))
            return

        if path.startswith("/api/sos/"):
            sos_id = path.split("/api/sos/")[1]
            sos = self.db.get_sos(sos_id)
            if sos:
                self._send_json(sos)
            else:
                self._send_error("SOS request not found", 404)
            return

        if path == "/api/persons":
            search = query.get("search", [None])[0]
            status = query.get("status", [None])[0]
            self._send_json(self.db.list_persons(search=search, status=status))
            return

        if path.startswith("/api/persons/"):
            p_id = path.split("/api/persons/")[1]
            p = self.db.get_person(p_id)
            if p:
                self._send_json(p)
            else:
                self._send_error("Person not found", 404)
            return

        if path == "/api/resources":
            res_type = query.get("type", [None])[0]
            self._send_json(self.db.list_resources(resource_type=res_type))
            return

        if path == "/api/bulletins":
            self._send_json(self.db.list_bulletins())
            return

        if path == "/api/compendium":
            search = query.get("search", [None])[0]
            cat = query.get("category", [None])[0]
            if search:
                self._send_json(search_protocols(search))
            else:
                self._send_json(list_protocols(cat))
            return

        if path.startswith("/api/compendium/"):
            proto_id = path.split("/api/compendium/")[1]
            proto = get_protocol(proto_id)
            if proto:
                self._send_json(proto)
            else:
                self._send_error("Protocol not found", 404)
            return

        if path == "/api/sync/export":
            capsule = generate_capsule(self.db)
            self._send_json(capsule)
            return

        if path == "/api/qr" or path == "/api/qr/generate":
            target_url = query.get("url", [None])[0] or query.get("text", ["http://127.0.0.1:8080"])[0]
            fmt = query.get("format", ["svg" if path == "/api/qr" else "json"])[0]
            try:
                qr = QRCode(target_url)
                svg = qr.to_svg(scale=8)
                if fmt == "json" or path == "/api/qr/generate":
                    self._send_json({"url": target_url, "svg": svg, "ascii": qr.to_ascii()})
                else:
                    self.send_response(200)
                    self.send_header("Content-Type", "image/svg+xml; charset=utf-8")
                    self.send_header("Content-Length", str(len(svg.encode("utf-8"))))
                    self.end_headers()
                    self.wfile.write(svg.encode("utf-8"))
            except Exception as e:
                self._send_error(f"Failed to generate QR: {e}", 500)
            return

        # Static File Serving
        self._serve_static(path)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        data = self._read_json_body()
        if data is None:
            self._send_error("Invalid JSON body", 400)
            return

        if path == "/api/config":
            if "station_name" in data:
                self.db.set_config("station_name", data["station_name"])
            if "incident_name" in data:
                self.db.set_config("incident_name", data["incident_name"])
            self._send_json({"ok": True})
            return

        if path == "/api/sos":
            if not data.get("location") or not data.get("description"):
                self._send_error("Location and description are required for emergency dispatch", 400)
                return
            created = self.db.create_sos(data)
            self._send_json(created, 201)
            return

        if path.startswith("/api/sos/") and path.endswith("/update"):
            parts = path.split("/")
            sos_id = parts[3]
            updated = self.db.update_sos(sos_id, data)
            if updated:
                self._send_json(updated)
            else:
                self._send_error("SOS request not found", 404)
            return

        if path == "/api/persons":
            if not data.get("full_name"):
                self._send_error("Full name is required to register person", 400)
                return
            created = self.db.register_person(data)
            self._send_json(created, 201)
            return

        if path.startswith("/api/persons/") and path.endswith("/update"):
            parts = path.split("/")
            p_id = parts[3]
            updated = self.db.update_person(p_id, data)
            if updated:
                self._send_json(updated)
            else:
                self._send_error("Person not found", 404)
            return

        if path == "/api/resources":
            if not data.get("title") or not data.get("location"):
                self._send_error("Title and location are required", 400)
                return
            created = self.db.create_resource(data)
            self._send_json(created, 201)
            return

        if path.startswith("/api/resources/") and path.endswith("/update"):
            parts = path.split("/")
            res_id = parts[3]
            updated = self.db.update_resource(res_id, data)
            if updated:
                self._send_json(updated)
            else:
                self._send_error("Resource not found", 404)
            return

        if path == "/api/bulletins":
            content = data.get("content") or data.get("message")
            if not data.get("title") or not content:
                self._send_error("Title and content are required", 400)
                return
            data["content"] = content
            created = self.db.create_bulletin(data)
            self._send_json(created, 201)
            return

        if path == "/api/sync/import":
            success, msg, stats = import_capsule(self.db, data)
            if success:
                self._send_json({"ok": True, "success": True, "message": msg, "stats": stats})
            else:
                self._send_error(msg, 400)
            return

        self._send_error("Endpoint not found", 404)

    def do_PATCH(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        data = self._read_json_body()
        if data is None:
            self._send_error("Invalid JSON body", 400)
            return

        if path.startswith("/api/sos/"):
            sos_id = path.rstrip("/").split("/")[-1]
            updated = self.db.update_sos(sos_id, data)
            if updated:
                self._send_json(updated)
            else:
                self._send_error("SOS request not found", 404)
            return

        if path.startswith("/api/persons/"):
            p_id = path.rstrip("/").split("/")[-1]
            updated = self.db.update_person(p_id, data)
            if updated:
                self._send_json(updated)
            else:
                self._send_error("Person not found", 404)
            return

        if path.startswith("/api/resources/"):
            res_id = path.rstrip("/").split("/")[-1]
            updated = self.db.update_resource(res_id, data)
            if updated:
                self._send_json(updated)
            else:
                self._send_error("Resource not found", 404)
            return

        self._send_error("Endpoint not found", 404)

    def _serve_static(self, path: str):
        if path == "/" or path == "":
            path = "/index.html"

        # Sanitize path
        rel_path = path.lstrip("/\\")
        safe_path = os.path.normpath(os.path.join(self.web_dir, rel_path))
        if not safe_path.startswith(self.web_dir):
            self._send_error("Access denied", 403)
            return

        if not os.path.isfile(safe_path):
            # Fallback to index.html for Single Page App routing
            safe_path = os.path.join(self.web_dir, "index.html")
            if not os.path.isfile(safe_path):
                self._send_error("File not found", 404)
                return

        mime_types = {
            ".html": "text/html; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".js": "application/javascript; charset=utf-8",
            ".json": "application/json; charset=utf-8",
            ".svg": "image/svg+xml; charset=utf-8",
            ".png": "image/png",
            ".ico": "image/x-icon",
        }
        _, ext = os.path.splitext(safe_path)
        content_type = mime_types.get(ext.lower(), "application/octet-stream")

        try:
            with open(safe_path, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(content)
        except Exception as e:
            self._send_error(f"Error serving file: {e}", 500)


def run_server(host: str = "0.0.0.0", port: int = 8080, db_path: str = "havenmesh.db") -> http.server.ThreadingHTTPServer:
    db = Database(db_path)
    pkg_dir = os.path.dirname(os.path.abspath(__file__))
    web_dir = os.path.join(pkg_dir, "web")

    class CustomHandler(HavenMeshRequestHandler):
        pass

    CustomHandler.db = db
    CustomHandler.web_dir = web_dir

    server = http.server.ThreadingHTTPServer((host, port), CustomHandler)
    return server
