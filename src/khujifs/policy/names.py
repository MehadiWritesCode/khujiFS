"""Rules for the names of files and folders that this tool is allowed to create."""

ALLOWED_FILE_EXTENSIONS = {"txt", "md", "csv", "json", "log"}
MAX_ITEMS = 20
MAX_NAME_LENGTH = 100

_INVALID_CHARS = set('<>:"/\\|?*')
_RESERVED = {"con", "prn", "aux", "nul"}
_RESERVED |= {f"com{i}" for i in range(1, 10)}
_RESERVED |= {f"lpt{i}" for i in range(1, 10)}


def file_extension(name: str) -> str:
    """Lower-case extension without the dot, or an empty string."""
    return name.rsplit(".", 1)[1].lower() if "." in name else ""


def validate_component(name: str, kind: str) -> list[str]:
    """Problems with ONE path component (separators are not allowed in it).
    kind is 'file' or 'folder'. An empty list means the name is acceptable."""
    label = repr(name)
    if not name or not name.strip():
        return ["a name is empty"]
    problems = []
    if name != name.strip():
        problems.append(f"{label}: must not start or end with a space")
    if name in (".", "..") or name.endswith("."):
        problems.append(f"{label}: must not be '.' or '..' and must not end with a dot")
    bad = sorted({c for c in name if c in _INVALID_CHARS or ord(c) < 32})
    if bad:
        shown = " ".join(repr(c) if ord(c) < 32 else c for c in bad)
        problems.append(f"{label}: contains characters that are not allowed ({shown})")
    if len(name) > MAX_NAME_LENGTH:
        problems.append(f"{label}: longer than {MAX_NAME_LENGTH} characters")
    if name.split(".")[0].lower() in _RESERVED:
        problems.append(f"{label}: is a reserved Windows name")
    if kind == "file" and file_extension(name) not in ALLOWED_FILE_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_FILE_EXTENSIONS))
        problems.append(f"{label}: only these file types can be created: {allowed}")
    return problems
