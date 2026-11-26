"""
HavenMesh CLI and Standalone Hub Runner.
"""

import argparse
import os
import sys
import threading
import time
import webbrowser

from havenmesh.server import run_server, get_local_ips
from havenmesh.qr import QRCode


BANNER = r"""
  ██╗  ██╗ █████╗ ██╗   ██╗███████╗███╗   ██╗███╗   ███╗███████╗███████╗██╗  ██╗
  ██║  ██║██╔══██╗██║   ██║██╔════╝████╗  ██║████╗ ████║██╔════╝██╔════╝██║  ██║
  ███████║███████║██║   ██║█████╗  ██╔██╗ ██║██╔████╔██║█████╗  ███████╗███████║
  ██╔══██║██╔══██║╚██╗ ██╔╝██╔══╝  ██║╚██╗██║██║╚██╔╝██║██╔══╝  ╚════██║██╔══██║
  ██║  ██║██║  ██║ ╚████╔╝ ███████╗██║ ╚████║██║ ╚═╝ ██║███████╗███████║██║  ██║
  ╚═╝  ╚═╝╚═╝  ╚═╝  ╚═══╝  ╚══════╝╚═╝  ╚═══╝╚═╝     ╚═╝╚══════╝╚══════╝╚═╝  ╚═╝
"""


def main():
    parser = argparse.ArgumentParser(
        description="HavenMesh: Zero-Dependency Offline Disaster Response & Emergency Mesh Hub"
    )
    parser.add_argument("--port", type=int, default=8080, help="Port to bind server (default: 8080)")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Host interface to bind (default: 0.0.0.0)")
    parser.add_argument("--db", type=str, default="havenmesh.db", help="Path to SQLite database file")
    parser.add_argument("--no-browser", action="store_true", help="Do not automatically launch web browser")
    parser.add_argument("--desktop", action="store_true", help="Launch in native desktop window (Edge WebView2)")
    args = parser.parse_args()

    print("\033[91m" + BANNER + "\033[0m")
    print("\033[1;37m" + "  ═" * 38 + "\033[0m")
    print("  \033[1;32m🚨 HAVENMESH ACTIVE — OFFLINE CRISIS RESPONSE NODE\033[0m")
    print("  \033[90mZero Internet Required • Zero App Install • Store-and-Forward Mesh\033[0m")
    print("\033[1;37m" + "  ═" * 38 + "\033[0m\n")

    local_ips = get_local_ips()
    primary_ip = local_ips[0] if local_ips else "127.0.0.1"
    station_url = f"http://{primary_ip}:{args.port}"
    localhost_url = f"http://localhost:{args.port}"

    print(f"  \033[1;36m▶ Local Machine Access:\033[0m  {localhost_url}")
    print(f"  \033[1;33m▶ Wi-Fi / Hotspot Access:\033[0m {station_url}")
    if len(local_ips) > 1:
        for ip in local_ips[1:]:
            print(f"    - Alternate IP:       http://{ip}:{args.port}")

    # Generate Terminal QR Code for instant phone access
    try:
        qr = QRCode(station_url)
        print("\n  \033[1;37mScan QR code with any smartphone camera to open HavenMesh:\033[0m")
        print(qr.to_terminal_ascii(compact=True))
    except Exception as e:
        print(f"  [QR Note: {e}]")

    print("\n  \033[90mPress Ctrl+C to safely shut down node.\033[0m\n")

    server = run_server(host=args.host, port=args.port, db_path=args.db)

    # Launch browser / desktop if requested
    if not args.no_browser:
        def open_client():
            time.sleep(0.6)
            if args.desktop and sys.platform == "win32":
                # Launch Edge in app mode
                os.system(f'start msedge --app="{localhost_url}"')
            else:
                webbrowser.open(localhost_url)

        threading.Thread(target=open_client, daemon=True).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\033[1;33m[!] Shutting down HavenMesh emergency node safely...\033[0m")
        server.shutdown()
        server.server_close()
        print("\033[1;32m[✓] Node offline.\033[0m")


if __name__ == "__main__":
    main()
