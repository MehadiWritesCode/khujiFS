import argparse
import sys
from pathlib import Path

from khujifs.chat.commands import confirm, handle_command, preview_for
from khujifs.chat.searcher import build_search, load_file_language
from khujifs.indexing.refresh import refresh
from khujifs.memory.db import connect
from khujifs.retrieval.dense import index_db_tag


def show(results) -> None:
    for i, r in enumerate(results, 1):
        print(f"  {i}. {r['name']}  ({r['path']})")
        if r.get("snippet"):
            print(f"     {r['snippet']}")


def turn(conn, text: str, search=None) -> None:
    response = handle_command(conn, text, search=search)

    if response.kind == "choose":
        print(response.message)
        show(response.results)
        pick = input("Pick a number (Enter to cancel): ").strip()
        if not pick.isdigit() or not 1 <= int(pick) <= len(response.results):
            print("Cancelled. Nothing was changed.")
            return
        response = preview_for(conn, response.command, response.results[int(pick) - 1]["file_id"])

    if response.kind == "preview":
        print(response.message)
        if response.plan.op == "DELETE":
            name = Path(response.plan.source).name
            typed = input(f"Type the file name ({name}) to confirm: ")
        else:
            typed = input("Type yes to confirm: ")
        print(confirm(conn, response, typed).message)
        return

    print(response.message)
    if response.kind == "results":
        show(response.results)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="sandbox.db", help="database (default: sandbox.db)")
    parser.add_argument("--search", default="keyword", choices=["keyword", "hybrid"])
    parser.add_argument("--auto-build", action="store_true",
                        help="rebuild an out-of-date embedding index at start-up (slow)")
    args = parser.parse_args()

    db = Path(args.db).resolve()
    conn = connect(db)
    print('Rescanning known folders:', refresh(conn, db))
    search, note = build_search(conn, args.search, load_file_language(),
                                db_name=index_db_tag(db), auto_build=args.auto_build)
    print("Content search:", note)
    print("KhujiFS chat. Empty line or 'exit' to quit. Using:", args.db)
    while True:
        try:
            text = input("\n> ").strip()
        except EOFError:
            break
        if not text or text.lower() in ("exit", "quit"):
            break
        turn(conn, text, search)


if __name__ == "__main__":
    main()
