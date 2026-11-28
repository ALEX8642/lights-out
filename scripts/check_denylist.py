"""Pre-commit check: fail if staged changes contain a name from a local, private denylist.

``scripts/check_sanitised.py`` catches what has a recognisable shape (addresses, domains). Real
hostnames and the home subnet have none, so this check reads them from a file that is never
committed: ``.sanitise-denylist`` at the repository root (gitignored), or the file named by
``LIGHTS_OUT_DENYLIST``. One name per line, ``#`` for comments, matched as a case-insensitive
substring. The check reports ``path:line`` only and never prints the name it matched, so the
real names stay out of terminals, logs and CI output.

Install the hook once per clone: ``git config core.hooksPath .githooks``.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

DENYLIST_NAME = ".sanitise-denylist"


def load_denylist(path: Path) -> list[str]:
    """Return the names in ``path``, without blanks and comments."""
    entries: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        entry = line.strip()
        if entry and not entry.startswith("#"):
            entries.append(entry)
    return entries


def find_denied(text: str, entries: list[str]) -> list[int]:
    """Return the 1-based numbers of the lines that contain any entry."""
    lowered = [entry.lower() for entry in entries]
    return [
        number
        for number, line in enumerate(text.splitlines(), start=1)
        if any(entry in line.lower() for entry in lowered)
    ]


def _git(repo: Path, *args: str) -> bytes:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True).stdout


def scan_staged(repo: Path, entries: list[str]) -> list[str]:
    """Return ``path:line`` for each staged line, and ``path (file name)``, that hits an entry."""
    listing = _git(repo, "diff", "--cached", "--name-only", "-z", "--diff-filter=ACMR")
    hits: list[str] = []
    for name in sorted(n for n in listing.decode().split("\0") if n):
        if find_denied(name, entries):
            hits.append(f"{name} (file name)")
        try:
            text = _git(repo, "show", f":{name}").decode("utf-8")
        except UnicodeDecodeError:
            continue  # binary file
        hits.extend(f"{name}:{number}" for number in find_denied(text, entries))
    return hits


def main() -> int:
    repo = Path(_git(Path.cwd(), "rev-parse", "--show-toplevel").decode().strip())
    path = Path(os.environ.get("LIGHTS_OUT_DENYLIST") or repo / DENYLIST_NAME)
    if not path.is_file():
        print(
            f"check_denylist: no denylist at {path.name}; real names are not being checked "
            "locally (CI still runs check_sanitised.py)",
            file=sys.stderr,
        )
        return 0
    hits = scan_staged(repo, load_denylist(path))
    for hit in hits:
        print(hit)
    if hits:
        print(
            f"{len(hits)} staged location(s) contain a name from the private denylist",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
