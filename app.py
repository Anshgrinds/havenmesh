#!/usr/bin/env python3
"""
HavenMesh Desktop Launcher.
Starts the HavenMesh emergency response hub and opens the UI in Edge app mode or default browser.
"""

import sys
import time
import socket
import threading
import webbrowser
import subprocess
from pathlib import Path

# Add package directory to path
root_dir = Path(__file__).parent.resolve()
sys.path.insert(0, str(root_dir))

from havenmesh.server import run_server, get_local_ips
from havenmesh.qr import QRCode


def find_free_port(start_port: int = 8080) -> int:
    port = start_port
    while port < 65535:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
            port += 1
    return start_port


def main():
    port = find_free_port(8080)
    db_path = str(root_dir / "havenmesh.db")

    server = run_server(host="0.0.0.0", port=port, db_path=db_path)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()

    local_ips = get_local_ips()
    primary_ip = local_ips[0] if local_ips else "127.0.0.1"
    station_url = f"http://{primary_ip}:{port}"
    localhost_url = f"http://127.0.0.1:{port}"

    print("=" * 60)
    print("🚨 HAVENMESH DISASTER RESPONSE NODE RUNNING")
    print(f"Local Access:   {localhost_url}")
    print(f"Wi-Fi Hotspot:  {station_url}")
    print("=" * 60)

    # Launch desktop UI
    opened = False
    if sys.platform == "win32":
        edge_paths = [
            Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
            Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
        ]
        for p in edge_paths:
            if p.exists():
                try:
                    subprocess.Popen([str(p), f"--app={localhost_url}", "--window-size=1080,780"])
                    opened = True
                    break
                except Exception:
                    pass

    if not opened:
        webbrowser.open(localhost_url)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down HavenMesh...")
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
