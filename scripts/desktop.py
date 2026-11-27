import argparse
import socket
import sys
import threading
import time
from pathlib import Path

import uvicorn

from khujifs.chat.searcher import load_file_language
from khujifs.web.app import create_app


def free_port() -> int:
    # let the OS pick an unused port so the app never clashes with another program
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_until_up(port: int, timeout: float = 15.0) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.3):
                return True
        except OSError:
            time.sleep(0.1)
    return False


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="sandbox.db", help="database (default: sandbox.db)")
    parser.add_argument("--search", default="keyword", choices=["keyword", "hybrid"])
    parser.add_argument("--auto-build", action="store_true",
                        help="rebuild an out-of-date embedding index at start-up (slow)")
    args = parser.parse_args()

    try:
        import webview
    except ImportError:
        sys.exit("pywebview is not installed. Run: pip install pywebview")

    port = free_port()
    app = create_app(Path(args.db), search_mode=args.search, file_language=load_file_language(),
                      auto_build=args.auto_build)
    # bound to localhost on purpose: there is no login, so never expose it to the network
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    if not wait_until_up(port):
        server.should_exit = True
        sys.exit("The local server did not start.")

    webview.create_window(f"KhujiFS ({args.db})", f"http://127.0.0.1:{port}",
                          width=900, height=700)
    try:
        webview.start()  # blocks until the window is closed
    finally:
        server.should_exit = True
        thread.join(timeout=5)


if __name__ == "__main__":
    main()
