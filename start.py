"""
One-click launcher for the Wealth Builder web app.

  python start.py

Opens http://localhost:8888 in your browser automatically.
Keep this terminal window open — Ctrl+C to stop.
"""

import subprocess
import sys
import threading
import time
import webbrowser

PORT = 8888
URL  = f"http://localhost:{PORT}"


def install_deps():
    print("Checking dependencies…")
    result = subprocess.run(
        [sys.executable, "-m", "pip", "install", "-r", "requirements.txt", "-q"],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        print("Dependency install failed:\n", result.stderr)
        sys.exit(1)


def open_browser():
    time.sleep(2.5)
    webbrowser.open(URL)
    print(f"\nOpened {URL} in your browser.")


if __name__ == "__main__":
    install_deps()

    print(f"\nStarting Wealth Builder at {URL}")
    print("Press Ctrl+C to stop.\n")

    threading.Thread(target=open_browser, daemon=True).start()

    import uvicorn
    uvicorn.run("web.app:app", host="0.0.0.0", port=PORT, reload=False,
                log_level="warning")
