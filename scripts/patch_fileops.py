from pathlib import Path
import sys

path = Path("src/khujifs/ops/fileops.py")
text = path.read_text(encoding="utf-8")

if "different kind of operation" in text:
    print("Already patched, nothing to do")
    sys.exit(0)

EXEC_OLD = '''    if row["status"] != "planned":
        return Result(False, "this approval token was already used or is no longer valid", op_id)
'''
EXEC_NEW = EXEC_OLD + '''    if row["op_type"] not in (MOVE, COPY):
        return Result(False, "this token belongs to a different kind of operation", op_id)
'''

UNDO_OLD = '''    if row["op_type"] == COPY:
'''
UNDO_NEW = '''    if row["op_type"] == "DELETE":
        return Result(False, "deleted files are in the Recycle Bin; restore them from there",
                      operation_id)
''' + UNDO_OLD

for name, old in (("execute guard", EXEC_OLD), ("undo guard", UNDO_OLD)):
    if text.count(old) != 1:
        print(f"NOT FOUND (or not unique): {name}. Nothing was written.")
        sys.exit(1)

text = text.replace(EXEC_OLD, EXEC_NEW, 1).replace(UNDO_OLD, UNDO_NEW, 1)
path.write_text(text, encoding="utf-8")
print("fileops.py patched")
