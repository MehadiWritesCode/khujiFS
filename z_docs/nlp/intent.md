# Intent classification

A rule-based classifier (`khujifs.nlp.intent`) maps a command to SEARCH, LOCATE, DELETE, MOVE, COPY, CREATE or UNKNOWN
and extracts the target (and the destination for move and copy, or the items for create).
It only detects intent; it never changes a file.

## Safety bias

When unsure it falls back to SEARCH or UNKNOWN, never to DELETE. These are never DELETE:

- questions (`how to delete files safely`)
- negations (`do not delete doc34`, `doc34 delete korbo na`)
- two actions in one command, and a delete with no target
- a modal question (`can you delete doc34`)
- a search that merely mentions an action word (`find files about copy protection`, `find and delete doc34`)

LOCATE needs a file-like target (`doc34`, `report.pdf`).

## Topic-based targets (delete, move, copy)

`delete the files about education` or `porashona niye file ta delete koro` marks the target as a **topic**
(`by_content`). It applies only when: there is exactly one action verb, the verb is at the start or end of the command,
a topic word (`about`, `niye`, `নিয়ে`, ...) is present, and no search verb (`find`, `khuje`, ...) is present.
The chat then shows a list of guesses from content search; the user picks one, and the normal preview and confirmation follow.
Nothing is chosen automatically.

## Create

`create folder mylab and create subfolders abc.txt 1.txt 3.txt` or `just abc create koro` gives a list of
(folder or file, relative path). A bare name gets `.txt`. Weak verbs (`make`, `banao`) only count together with a folder word
or a file name with an allowed extension, so `make a copy of doc12.md` stays COPY. The parser only reads names;
all safety checks are in `khujifs.ops.create` (see [safe operations](../operations/safe-operations.md)).

## Evaluation

See [intent results](../benchmark/intent-results.md). Run: `python scripts\eval_intent.py`
(and `--file datasets\intent\commands_heldout.csv`).
The CREATE and topic-based rules are not part of those 96 and 40 commands; they are covered by unit tests only.

## Limits

The verb list is small, misspellings are not handled, and many natural verbs (`get rid of`, `take`, `put`) fall back to SEARCH.
That is safe but annoying. Every delete, move, copy or create still needs a preview and confirmation.
The create parser handles simple sentences; nested paths and complicated sentences are not understood, and a wrong reading
shows up in the preview (reading it is the user's job).
