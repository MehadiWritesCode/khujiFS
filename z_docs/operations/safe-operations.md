# Safe move, copy, create and delete

Operations never run directly. Every operation goes through the same steps.

1. **Preview**: builds a plan and changes nothing on disk.
2. **Policy checks**: the source (or the target folder for create) must lie inside an enabled index root, after resolving `..` and symlinks.
   An existing target is never overwritten (rejected, no auto-rename). Copies check free disk space.
3. **Approval token**: a successful preview returns a random single-use token valid for 5 minutes.
   Execution needs it and repeats every check. A token only works for its own operation type.
4. **Execute and log**: every preview, rejection, execution and failure is written to `operation_log`.
5. **Undo**: see below.

## Move and copy

Source: an active, regular, non-symlink file. Destination folder must resolve inside the same root.
Undo of a move restores the file if the original location is free and the file is unchanged.
A copy is never deleted automatically.

## Delete

Sends the file to the Recycle Bin through `send2trash`; never permanent deletion.
The tools ask for the exact file name to be typed; files above 100 MB are refused (a cautious guess);
after the call the file must be gone from its old path, otherwise the operation is logged as failed.
A deleted file is marked `deleted` in the index. Undo is manual (restore from the Recycle Bin; the next scan marks it active).

## Create

Creates empty files and folders (`khujifs.ops.create`, name rules in `khujifs.policy.names`).

- Only inside an indexed root; with several roots the location must start with the root's folder name.
- Allowed file types: `txt md csv json log`. Rejected names: `..`, path separators, `: * ? " < > |`, control characters,
  trailing dot or space, names over 100 characters, Windows reserved names (`con`, `nul`, `com1` ...).
- An existing file or folder, or a repeated name, rejects the whole plan. At most 20 items.
- Files are created with exclusive mode, so an existing file can never be overwritten. If an error happens half-way,
  what was already created is removed again (empty items only).
- New files are added to the index at once, so filename search finds them.
- Undo removes only items that are still empty and folders that hold nothing but those items. An edited file, or a folder
  holding other files, stops the whole undo. Because empty items hold no data, undo deletes them directly and does not use the Recycle Bin.

## Checked by hand (sandbox folder)

- A move into `archive` succeeded; its undo restored the file (log status `undone`).
- A move to `..\escape` was rejected and logged.
- A delete with the correct name typed succeeded (log `done`); the author reports checking the Windows Recycle Bin.
- A delete with `yes` typed instead of the name printed `Cancelled`; the file stayed.
- Create: `create folder mylab and create subfolders abc.txt 1.txt 3.txt` showed a 4-line preview and created everything after `yes`;
  filename search found `abc.txt` at once; `just xyz create koro` created `xyz.txt`;
  `create ../evil.txt` and `create evil.exe` were rejected with nothing changed.
- Topic-based delete: `battery niye file ta delete koro` showed a list of guesses, chose nothing, and a non-number answer cancelled safely.

- The author reports that these also worked by hand: overwrite rejection of a repeated create, a successful topic-based delete with the typed name, and undo of a create (outputs were not recorded).

- The author reports that a deleted file was visible in the Windows Recycle Bin and came back to its folder after Restore.

**Not recorded by hand:** the refusal of a create-undo after a created file was edited.
Automated tests cover them with a temporary folder and a fake trash function.
Two symlink tests are skipped on Windows without Developer Mode.
