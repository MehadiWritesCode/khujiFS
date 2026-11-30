# Intent classification

A rule-based classifier (`khujifs.nlp.intent`) maps a command to SEARCH, LOCATE, DELETE, MOVE, COPY or UNKNOWN
and extracts the target (and the destination for move and copy). It only detects intent; it never changes a file.

## Safety bias

When unsure it falls back to SEARCH or UNKNOWN, never to DELETE. These are never DELETE:

- questions (`how to delete files safely`)
- negations (`do not delete doc34`, `doc34 delete korbo na`)
- two actions in one command
- a delete with no target, or a modal question (`can you delete doc34`)
- a search that merely mentions an action word (`find files about copy protection`)

LOCATE needs a file-like target (`doc34`, `report.pdf`).

## Evaluation

See [intent results](../benchmark/intent-results.md). Run: `python scripts\eval_intent.py` (and `--file datasets\intent\commands_heldout.csv`).

## Limits

The verb list is small, misspellings are not handled, and many natural verbs (`get rid of`, `take`, `put`) fall back to SEARCH.
That is safe but annoying. The chat adds a second safety layer: every delete, move or copy still needs a preview and confirmation.
