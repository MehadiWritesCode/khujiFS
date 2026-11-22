import os
from pathlib import Path


def enabled_roots(conn) -> list[Path]:
    rows = conn.execute("SELECT path FROM index_roots WHERE enabled = 1").fetchall()
    return [Path(r["path"]) for r in rows]


def _real(path) -> str:
    # realpath follows symlinks and junctions, even for parts that do not exist yet
    return os.path.normcase(os.path.abspath(os.path.realpath(str(path))))


def is_within(path, root) -> bool:
    """True if path, after resolving symlinks and '..', is root or inside root."""
    p, r = _real(path), _real(root)
    try:
        return os.path.commonpath([p, r]) == r
    except ValueError:  # different drives
        return False


def containing_root(path, roots) -> Path | None:
    for root in roots:
        if is_within(path, root):
            return root
    return None


def resolve_destination(root, destination) -> Path:
    """Relative destinations are taken relative to the root. '..' is normalised away
    here, and the result is still checked with is_within before use."""
    dest = Path(destination)
    if not dest.is_absolute():
        dest = Path(root) / dest
    return Path(os.path.normpath(str(dest)))


def check_source(path, roots) -> list[str]:
    """Problems that make a file unsafe to operate on (empty list means OK)."""
    path = Path(path)
    if not os.path.lexists(path):
        return ["source file does not exist"]
    if path.is_symlink():
        return ["symbolic links are not supported"]
    if not path.is_file():
        return ["only regular files are supported"]
    if containing_root(path, roots) is None:
        return ["source is outside the indexed roots"]
    return []


def check_destination_dir(dest_dir, root) -> list[str]:
    problems = []
    if not is_within(dest_dir, root):
        problems.append("destination is outside the root of the source file")
    elif os.path.lexists(dest_dir) and not Path(dest_dir).is_dir():
        problems.append("destination exists but is not a folder")
    return problems
