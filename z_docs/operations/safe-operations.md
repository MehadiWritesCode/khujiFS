# Safe move, copy and delete

Operations never run directly. Every operation goes through the same steps.

1. **Preview**: builds a plan (source, target, size) and changes nothing on disk.
2. **Policy checks**: the source must be an active, regular, non-symlink file inside an enabled index root.
   For move and copy the destination folder must resolve (after `..` and symlinks) inside the same root,
   an existing file at the destination is never overwritten (rejected, no auto-rename), and copies check free disk space.
3. **Approval token**: a successful preview returns a random single-use token valid for 5 minutes.
   Execution needs it and repeats every check (the file size must still match the preview).
   A token only works for its own operation type.
4. **Execute and log**: every preview, rejection, execution and failure is written to `operation_log`.
5. **Undo**: a completed move can be reversed if the original location is free and the file is unchanged.
   A copy is never deleted automatically. A delete cannot be undone from here.

## Delete

Sends the file to the operating-system Recycle Bin through `send2trash`; it never deletes permanently.
Extra rules: the tools ask for the exact file name to be typed; files above 100 MB are refused
(a cautious guess, not a measured limit); after the call the file must be gone from its old path,
otherwise the operation is logged as failed and the index is not changed.
A deleted file is marked `deleted` in the index. Undo is manual: restore from the Recycle Bin;
the next scan marks it active again. There is no built-in restore.

## Checked by hand (sandbox folder)

- A move into `archive` succeeded and updated the index; its undo restored the file (log status `undone`).
- A move to `..\escape` was rejected and logged; nothing moved.
- A delete with the correct name typed succeeded (log status `done`), and the author reports checking the Windows Recycle Bin.
- A delete with `yes` typed instead of the name printed `Cancelled` and the file stayed.
- Restoring a file from the Recycle Bin was not recorded.

Automated tests use a fake trash function. Two symlink tests are skipped on Windows without Developer Mode.
