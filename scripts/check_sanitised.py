"""Fail if a tracked file names a real network: an unlisted IPv4 address or public domain.

Scenarios are modelled on real incidents. This check keeps real addresses and domains out of
the repository: only documentation ranges, one lab range, a few public resolvers, ``.lan``
names, ``example.*`` and a short list of third-party sites pass. Real hostnames cannot be
recognised by pattern, so those are caught locally by ``scripts/check_denylist.py`` against a
gitignored list.
"""

from __future__ import annotations

import ipaddress
import re
import subprocess
import sys
from pathlib import Path

ALLOWED_NETWORKS = tuple(
    ipaddress.ip_network(n)
    for n in (
        "192.0.2.0/24",  # RFC 5737 documentation
        "198.51.100.0/24",  # RFC 5737 documentation
        "203.0.113.0/24",  # RFC 5737 documentation
        "10.20.0.0/16",  # the fictional lab LAN used by scenarios
        "10.0.0.0/32",  # the bare network number, as written in "10.0.0.0/8"
        "255.0.0.0/8",  # netmasks such as 255.255.255.0, not addresses
        "127.0.0.0/8",
        "0.0.0.0/32",
        "1.1.1.1/32",
        "1.1.1.2/32",
        "8.8.8.8/32",
        "9.9.9.9/32",
    )
)
IPV4 = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")

# A domain is a dotted name ending in one of these. Only these endings are examined, so file
# names such as results.md or run.jsonl are not mistaken for domains. ".lan" is the fictional
# lab's own suffix and is never examined.
TLDS = (
    "com org net io guru dev ai app cloud info biz co us ca uk de eu me tv xyz online site tech "
    "local home internal lab"
).split()
DOMAIN = re.compile(
    r"(?<![\w.-])(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+(?:" + "|".join(TLDS) + r")(?![\w-])",
    re.IGNORECASE,
)
# A domain passes if it is one of these or a subdomain of one. Adding a name here is a reviewed
# decision: it becomes public. Documentation names first, then sites the docs and recorded
# commands refer to.
ALLOWED_DOMAINS = frozenset(
    {
        "example.com",
        "example.org",
        "example.net",
        "github.com",
        "google.com",
        "cloudflare.com",
        "conventionalcommits.org",
        "semver.org",
        "keepachangelog.com",
        "net.local",  # FreeBSD sysctl tree, as in net.local.stream.recvspace
        "net.dev",  # FreeBSD sysctl tree, as in net.dev.vtnet0.0.stats (batch 4 transcripts)
        "drill.de",  # a name a model chose to look up in a recorded transcript
    }
)
# Files that are not prose and carry third-party URLs of their own.
SKIPPED = frozenset({"uv.lock"})
ALWAYS_SKIPPED_DIRS = frozenset({".git", ".venv", "__pycache__", ".mypy_cache", ".ruff_cache"})


def _allowed(text: str) -> bool:
    try:
        address = ipaddress.ip_address(text)
    except ValueError:
        return True  # not an address (for example 999.1.1.1)
    return any(address in network for network in ALLOWED_NETWORKS)


def _domain_allowed(text: str) -> bool:
    name = text.lower()
    return any(name == allowed or name.endswith("." + allowed) for allowed in ALLOWED_DOMAINS)


def _files(root: Path) -> list[Path]:
    """Every file git tracks under ``root``, or every file under it when it is not a repository."""
    if (root / ".git").exists():
        listing = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z"], capture_output=True, check=True
        ).stdout.decode()
        names = sorted(name for name in listing.split("\0") if name)
        paths = [root / name for name in names]
    else:
        paths = sorted(
            p
            for p in root.rglob("*")
            if p.is_file() and not ALWAYS_SKIPPED_DIRS.intersection(p.relative_to(root).parts)
        )
    return [p for p in paths if p.is_file() and p.name not in SKIPPED]


def find_violations(root: Path) -> list[str]:
    """Return one ``path:line: text`` entry per disallowed IPv4 literal or domain under ``root``."""
    violations: list[str] = []
    for path in _files(root):
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue  # binary file
        for number, line in enumerate(text.splitlines(), start=1):
            relative = path.relative_to(root).as_posix()
            for match in IPV4.finditer(line):
                if not _allowed(match.group()):
                    violations.append(f"{relative}:{number}: {match.group()}")
            for match in DOMAIN.finditer(line):
                if not _domain_allowed(match.group()):
                    violations.append(f"{relative}:{number}: {match.group()}")
    return violations


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    violations = find_violations(root)
    for violation in violations:
        print(violation)
    if violations:
        print(
            f"{len(violations)} address(es) or domain(s) outside the allowed set", file=sys.stderr
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
