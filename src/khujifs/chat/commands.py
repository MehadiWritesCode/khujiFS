from dataclasses import dataclass, field
from pathlib import Path

from khujifs.nlp.intent import (
    COPY, CREATE, DELETE, LOCATE, MOVE, SEARCH, UNKNOWN, Command, classify,
)
from khujifs.ops.create import execute_create, preview_create
from khujifs.ops.delete import execute_delete, preview_delete
from khujifs.ops.fileops import Plan, Result, execute, preview_copy, preview_move
from khujifs.retrieval.filename import search_filename
from khujifs.retrieval.keyword import search_keyword

MAX_CANDIDATES = 8
ACTIONS = (DELETE, MOVE, COPY)


@dataclass
class Response:
    kind: str  # "message", "results", "choose" or "preview"
    message: str = ""
    intent: str = ""
    results: list = field(default_factory=list)
    plan: Plan | None = None
    command: Command | None = None


def _describe(plan: Plan) -> str:
    if plan.op == "CREATE":
        lines = [f"CREATE in: {plan.source}"]
        lines += [f"   + {item}" for item in plan.items]
        lines.append("   Nothing has been created yet. This is only a preview.")
        return "\n".join(lines)
    lines = [f"{plan.op}: {plan.source}"]
    if plan.op != "DELETE":
        lines.append(f"   -> {plan.target}")
    else:
        lines.append("   -> Recycle Bin")
    lines.append(f"   size: {plan.size} bytes")
    lines.append("   Nothing has been changed yet. This is only a preview.")
    return "\n".join(lines)


def handle_command(conn, text: str, search=None) -> Response:
    """Turn a chat command into results or a preview. This function never changes
    any file: it only reads, and it may write a 'planned' row to the audit log."""
    search = search or (lambda q: search_keyword(conn, q, limit=10))
    command = classify(text)

    if command.intent == UNKNOWN:
        reason = command.reason or "unclear command"
        return Response(
            "message",
            f"I could not tell what to do ({reason}). Nothing was changed. "
            "Please rephrase, for example: 'delete doc34.txt', 'move doc34.txt to archive' "
            "or 'create folder mylab'.",
            UNKNOWN, command=command,
        )

    if command.intent == SEARCH:
        results = search(command.target)
        if not results:
            return Response("message", "No matching files.", SEARCH, command=command)
        return Response("results", f"{len(results)} file(s) found.", SEARCH,
                        results=results, command=command)

    if command.intent == LOCATE:
        results = search_filename(conn, command.target, limit=MAX_CANDIDATES)
        if not results:
            return Response("message", f"No file named like '{command.target}'.", LOCATE,
                            command=command)
        return Response("results", f"{len(results)} file(s) found.", LOCATE,
                        results=results, command=command)

    if command.intent == CREATE:
        plan = preview_create(conn, command.items, command.destination)
        if not plan.ok:
            return Response("message",
                            "Cannot create: " + "; ".join(plan.problems) + ". Nothing was changed.",
                            CREATE, command=command)
        return Response("preview", _describe(plan), CREATE, plan=plan, command=command)

    # DELETE, MOVE, COPY
    if command.intent in (MOVE, COPY) and not command.destination:
        return Response("message",
                        "Where should it go? Example: 'move doc34.txt to archive'. "
                        "Nothing was changed.", command.intent, command=command)

    if command.by_content:
        # the user described the files by topic: offer guesses, never pick one for them
        results = search(command.target)[:MAX_CANDIDATES]
        if not results:
            return Response("message",
                            f"No file matches the topic '{command.target}'. Nothing was changed.",
                            command.intent, command=command)
        return Response(
            "choose",
            f"{len(results)} file(s) may match '{command.target}' by content. These are best "
            "guesses, not exact matches. Pick the right file; you will still see a preview "
            "and a confirmation.",
            command.intent, results=results, command=command)

    # the target is a file name, never content
    matches = search_filename(conn, command.target, limit=MAX_CANDIDATES + 1)
    if not matches:
        return Response("message",
                        f"No file named like '{command.target}'. Nothing was changed.",
                        command.intent, command=command)
    if len(matches) > MAX_CANDIDATES:
        return Response("message",
                        f"More than {MAX_CANDIDATES} files match '{command.target}'. "
                        "Please give a more specific name. Nothing was changed.",
                        command.intent, command=command)
    if len(matches) > 1:
        return Response("choose",
                        f"{len(matches)} files match '{command.target}'. Which one?",
                        command.intent, results=matches, command=command)
    return preview_for(conn, command, matches[0]["file_id"])


def preview_for(conn, command: Command, file_id: int) -> Response:
    """Build the preview for one chosen file."""
    if command.intent == DELETE:
        plan = preview_delete(conn, file_id)
    elif command.intent == MOVE:
        plan = preview_move(conn, file_id, command.destination)
    elif command.intent == COPY:
        plan = preview_copy(conn, file_id, command.destination)
    else:
        return Response("message", "This command has no file operation.", command.intent,
                        command=command)

    if not plan.ok:
        return Response("message",
                        "Cannot do that: " + "; ".join(plan.problems) + ". Nothing was changed.",
                        command.intent, command=command)
    return Response("preview", _describe(plan), command.intent, plan=plan, command=command)


def confirm(conn, response: Response, typed: str, trash=None, now=None) -> Result:
    """Second, separate step. Delete needs the exact file name; the rest need 'yes'."""
    plan = response.plan
    if response.kind != "preview" or plan is None or not plan.ok or not plan.token:
        return Result(False, "there is nothing to confirm")

    if plan.op == "DELETE":
        name = Path(plan.source).name
        if typed.strip() != name:
            return Result(False, "Cancelled. The typed name did not match. Nothing was changed.")
        return execute_delete(conn, plan.token, now=now, trash=trash)

    if typed.strip().lower() != "yes":
        return Result(False, "Cancelled. Nothing was changed.")
    if plan.op == "CREATE":
        return execute_create(conn, plan.token, now=now)
    return execute(conn, plan.token, now=now)
