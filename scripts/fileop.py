import argparse
import sys
from pathlib import Path

from khujifs.indexing.scanner import scan_root
from khujifs.memory.db import connect
from khujifs.ops.create import undo_any
from khujifs.ops.fileops import execute, preview_copy, preview_move, recent_operations


def show_plan(plan) -> None:
    print(f"{plan.op}: {plan.source}")
    print(f"   -> {plan.target}")
    for problem in plan.problems:
        print(f"   PROBLEM: {problem}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="sandbox.db", help="database (default: sandbox.db)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    scan = sub.add_parser("scan")
    scan.add_argument("folder")
    sub.add_parser("list")
    sub.add_parser("log")
    for name in ("move", "copy"):
        cmd = sub.add_parser(name)
        cmd.add_argument("file_id", type=int)
        cmd.add_argument("destination")
    undo_cmd = sub.add_parser("undo")
    undo_cmd.add_argument("operation_id", type=int)
    args = parser.parse_args()

    db = Path(args.db).resolve()
    conn = connect(db)

    if args.cmd == "scan":
        print(scan_root(conn, args.folder, exclude_paths=[db]))
    elif args.cmd == "list":
        for r in conn.execute("SELECT file_id, current_path FROM files WHERE status = 'active'"):
            print(r["file_id"], r["current_path"])
    elif args.cmd == "log":
        for r in recent_operations(conn):
            print(r)
    elif args.cmd in ("move", "copy"):
        make_plan = preview_move if args.cmd == "move" else preview_copy
        plan = make_plan(conn, args.file_id, args.destination)
        show_plan(plan)
        if not plan.ok:
            sys.exit(1)
        if input("Type yes to proceed: ").strip().lower() != "yes":
            print("Cancelled. Nothing was changed.")
            return
        print(execute(conn, plan.token).message)
    elif args.cmd == "undo":
        print(undo_any(conn, args.operation_id).message)


if __name__ == "__main__":
    main()
