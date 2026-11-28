# Contributing

This is a single-maintainer project run as if it had a team, so that every change can be traced
and reviewed.

## Workflow

1. **Issue first.** Every change starts as an issue that states what will change and how it will
   be verified.
2. **Branch.** `feat/<topic>`, `fix/<topic>`, `docs/<topic>` or `chore/<topic>` from `main`.
3. **Small pull request.** One issue, one pull request. Tests come with the code that they test.
4. **CI must be green.** Lint, format, type check, tests and the sanitising check.
5. **Review, then squash merge.** The maintainer reviews and merges. The pull request title
   becomes the commit on `main`.

`main` always passes CI. Nothing is pushed to it directly after the initial scaffold commit.

## Changelog

Do not edit `CHANGELOG.md` in a pull request. Add a fragment instead,
`changes/<issue>.<kind>.md`, holding the changelog bullet (see `changes/README.md`). Fragments are
assembled into `CHANGELOG.md` at release, so pull requests never conflict over it.

## Commit and pull request titles

[Conventional Commits](https://www.conventionalcommits.org/): `type(scope): summary`, with types
`feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `ci`. Example: `feat(policy): deny-by-default
command policy`.

## Rules for the code

- The policy is enforced in code and denies by default. Nothing the model writes reaches a shell.
- A scenario's `truth.toml` never reaches the model.
- No real IP addresses, hostnames, domains or credentials. CI runs `scripts/check_sanitised.py`
  over every tracked file; it flags addresses outside the fictional lab range and public domains
  outside `example.*` and `.lan` (see its allowlists). Real hostnames have no recognisable shape,
  so enable the local hook once per clone with `git config core.hooksPath .githooks`, and list
  your real hosts, domains and subnets, one per line, in `.sanitise-denylist` at the repository
  root. That file is gitignored and must never be committed.
- Write the failing test first.
- A design choice that someone could reasonably have made differently gets a decision record in
  `docs/adr/`.

## Releases

Semantic versioning. Each release has a section in `CHANGELOG.md`, a `vX.Y.Z` tag and a GitHub
release.
