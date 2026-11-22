import argparse
import sys
from pathlib import Path

from khujifs.memory.db import connect
from khujifs.ops.delete import execute_delete, preview_delete


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("file_id", type=int)
    parser.add_argument("--db", default="sandbox.db", help="database (default: sandbox.db)")
    args = parser.parse_args()

    conn = connect(Path(args.db).resolve())
    plan = preview_delete(conn, args.file_id)
    print(f"DELETE (to Recycle Bin): {plan.source}")
    print(f"   size: {plan.size} bytes")
    for problem in plan.problems:
        print(f"   PROBLEM: {problem}")
    if not plan.ok:
        sys.exit(1)

    name = Path(plan.source).name
    answer = input(f"Type the file name ({name}) to confirm: ").strip()
    if answer != name:
        print("Cancelled. Nothing was changed.")
        return
    print(execute_delete(conn, plan.token).message)


if __name__ == "__main__":
    main()
