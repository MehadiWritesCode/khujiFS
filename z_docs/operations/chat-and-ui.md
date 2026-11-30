# Chat commands and user interfaces

## Command handling

`khujifs.chat.commands.handle_command` classifies the text and returns either results or a preview.
It never executes anything; `confirm` is a separate function.

| Command type | What happens |
|---|---|
| SEARCH | content search (keyword by default, hybrid with `--search hybrid`) |
| LOCATE | filename search, shows paths |
| DELETE, MOVE, COPY | target looked up **by file name only**. One match gives a preview; several give a pick-list; more than 8 asks for a more specific name |
| UNKNOWN | nothing happens, the user is asked to rephrase |

Move and copy without a destination produce no preview. Delete needs the exact file name typed; move and copy need `yes`.

## Interfaces

- `scripts/chat.py`: command-line chat.
- `scripts/serve.py`: local web server (FastAPI) and one HTML page; open `http://127.0.0.1:8000`.
- `scripts/desktop.py`: the same page in a native window (pywebview, Edge WebView2 on Windows).

All three accept `--db`, `--search keyword|hybrid` and `--auto-build`.

## Web safety choices

- Binds to `127.0.0.1` only; default database `sandbox.db`.
- The approval token never reaches the browser; the page gets a random one-use `preview_id` that expires after 5 minutes.
  A wrong confirmation uses it up.
- For delete the confirm button stays disabled until the exact name is typed, and the server checks it again.
- A pick-list accepts only files that were offered in it.
- Host-header and `X-KhujiFS: 1` header checks stop other websites; this is not a login.
- File names and snippets are inserted with `textContent`, never as HTML.

There is no login: any program on the same computer can call the local API.
