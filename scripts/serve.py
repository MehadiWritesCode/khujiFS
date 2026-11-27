import argparse
from pathlib import Path

import uvicorn

from khujifs.chat.searcher import load_file_language
from khujifs.web.app import create_app


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="sandbox.db", help="database (default: sandbox.db)")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--search", default="keyword", choices=["keyword", "hybrid"])
    parser.add_argument("--auto-build", action="store_true",
                        help="rebuild an out-of-date embedding index at start-up (slow)")
    args = parser.parse_args()

    app = create_app(Path(args.db), search_mode=args.search, file_language=load_file_language(),
                      auto_build=args.auto_build)
    print(f"KhujiFS UI: http://127.0.0.1:{args.port}   database: {args.db}   search: {args.search}")
    # bound to localhost on purpose: there is no login, so never expose it to the network
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
