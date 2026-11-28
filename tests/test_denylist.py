import subprocess
from pathlib import Path

import pytest
from check_denylist import find_denied, load_denylist, main, scan_staged

# Stand-ins for real names. The real list is a local, gitignored file and is never committed.
NAME = "secret" + "host" + "7"


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def make_repo(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q")
    return tmp_path


def test_load_ignores_blank_lines_and_comments(tmp_path: Path) -> None:
    path = tmp_path / "deny"
    path.write_text(f"# real names\n\n  {NAME}  \n10.99.7.\n")
    assert load_denylist(path) == [NAME, "10.99.7."]


def test_match_is_a_case_insensitive_substring() -> None:
    text = f"fine\nsee {NAME.upper()}-2 here\nfine\n"
    assert find_denied(text, [NAME]) == [2]


def test_no_entries_match_nothing() -> None:
    assert find_denied(f"{NAME}\n", []) == []


def test_staged_content_is_scanned_not_the_working_tree(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    (repo / "a.md").write_text(f"clean\n{NAME}\n")
    git(repo, "add", "a.md")
    (repo / "a.md").write_text("clean again\n")  # fixed after staging: the commit still has it
    assert scan_staged(repo, [NAME]) == ["a.md:2"]


def test_a_denied_name_in_a_file_name_is_found(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    (repo / f"{NAME}.md").write_text("clean\n")
    git(repo, "add", ".")
    assert scan_staged(repo, [NAME]) == [f"{NAME}.md (file name)"]


def test_nothing_staged_is_clean(tmp_path: Path) -> None:
    assert scan_staged(make_repo(tmp_path), [NAME]) == []


def test_main_blocks_and_does_not_print_the_denied_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = make_repo(tmp_path)
    (repo / ".sanitise-denylist").write_text(f"{NAME}\n")
    (repo / "a.md").write_text(f"{NAME}\n")
    git(repo, "add", "a.md")
    monkeypatch.chdir(repo)
    assert main() == 1
    out = capsys.readouterr()
    assert "a.md:1" in out.out
    assert NAME not in out.out + out.err


def test_main_without_a_denylist_warns_and_passes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = make_repo(tmp_path)
    (repo / "a.md").write_text(f"{NAME}\n")
    git(repo, "add", "a.md")
    monkeypatch.chdir(repo)
    monkeypatch.delenv("LIGHTS_OUT_DENYLIST", raising=False)
    assert main() == 0
    assert "no denylist" in capsys.readouterr().err
