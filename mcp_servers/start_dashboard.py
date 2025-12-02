#!/usr/bin/env python3
"""
Simple HTTP server to serve the MCP Mastery Dashboard
Run this to access your dashboard via web browser
"""

import http.server
import os
import socketserver
import webbrowser
from pathlib import Path


def main():
    """Start the dashboard server"""

    # Change to dashboard directory
    dashboard_dir = Path(__file__).parent / "dashboard"
    os.chdir(dashboard_dir)

    PORT = 8080

    # Try to find an available port
    for port in range(8080, 8090):
        try:
            with socketserver.TCPServer(
                ("", port), http.server.SimpleHTTPRequestHandler
            ) as httpd:
                print(f"🚀 MCP Mastery Dashboard Server Starting...")
                print(f"📊 Dashboard URL: http://localhost:{port}")
                print(f"📁 Serving from: {dashboard_dir}")
                print(f"🌟 Open your browser and navigate to the URL above")
                print(f"⏹️  Press Ctrl+C to stop the server")
                print("-" * 50)

                # Try to open browser automatically
                try:
                    webbrowser.open(f"http://localhost:{port}")
                    print("🌐 Opening dashboard in your default browser...")
                except:
                    print(
                        "💡 Please manually open http://localhost:{port} in your browser"
                    )

                httpd.serve_forever()
        except OSError:
            continue

    print("❌ Could not find an available port between 8080-8089")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n👋 Dashboard server stopped. Happy learning!")
        print("🔥 Remember: Consistency beats intensity - 1 hour daily!")
