import argparse
import sys
from pathlib import Path

from khujifs.chat.commands import confirm, handle_command, preview_for
from khujifs.indexing.indexer import index_content
from khujifs.memory.db import connect


def show(results) -> None:
    for i, r in enumerate(results, 1):
        print(f"  {i}. {r['name']}  ({r['path']})")
        if r.get("snippet"):
            print(f"     {r['snippet']}")


def turn(conn, text: str) -> None:
    response = handle_command(conn, text)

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
    args = parser.parse_args()

    conn = connect(Path(args.db).resolve())
    index_content(conn)  # incremental: only new or changed files are read
    print("KhujiFS chat. Empty line or 'exit' to quit. Using:", args.db)
    while True:
        try:
            text = input("\n> ").strip()
        except EOFError:
            break
        if not text or text.lower() in ("exit", "quit"):
            break
        turn(conn, text)


if __name__ == "__main__":
    main()
