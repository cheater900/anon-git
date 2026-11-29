# Changelog

Condensed from git history, newest first. No dates: anon-git anonymizes
this repository's own commits, so their dates are not real.

## Added

- `anon-git.py`: **recipes** follow standard names and groups. New
  `just run`, `just setup`, `just check`, `just install`, `just uninstall`;
  `just lint` also checks format, so `just format-check` and `just all` are
  gone. CI runs `just check`.
- `anon-git.sh`: `just coverage` recipe, line coverage via optional
  kcov; HTML report in `coverage/index.html`.
- `anon-git.py`: Python port. Same flags, messages and exit codes; runs
  `git_filter_repo` in-process. Install with `uv tool install`, so shell-only
  `--install`, `--install-system` and `--uninstall` are dropped. Parity tests
  compare its output with `anon-git.sh`.
- Docs: top-level `KNOWN_ISSUES` for issues shared by both implementations;
  shell `KNOWN_ISSUES`; Python `DEVELOPMENT`, `NOTES`, `KNOWN_ISSUES`;
  top-level `IDEA`.
- `--random-time`, `--random-day`, `--random-month`: randomize finer date
  fields, keep relative commit order.
- `anon-git.sh`: rewrites author and committer name, email and date of chosen
  commits or entire history via git-filter-repo. Merged from separate history
  and commit scripts.
- Flags: `--name`, `--email`, `--date`, `--keep-user`, `--keep-date`,
  `--keep-year`, `--keep-month`, `--keep-day`, `--strip-timezone`,
  `--no-confirm`, `--no-backup`, `--current-branch`, `--entire-history`,
  `--dry-run`, `--quiet`, `--verbose`.
- Rewrite goes to new branch by default. No arguments shows help (breaking
  change).
- Option sources: `ANON_GIT_*` envvars, repo `git config anon-git.*`
  (outranks envvars).
- bash, zsh and fish completion; `--install`, `--install-system`,
  `--uninstall`; `--install-hook`, `--uninstall-hook`.
- GPL-3.0 license, CONTRIBUTING, CI on Linux and macOS, `just` recipes.

## Changed

- `--version` names the implementation: `anon-git 0.1.0 (bash)` or
  `anon-git 0.1.0 (python)`.
- Shell implementation moved into `anon-git.sh/`.
- Shell usage docs merged into top-level `README.md`; `anon-git.py/README.md`
  covers only Python install + usage. Shell `CONTRIBUTING.md` moved to
  `anon-git.sh/docs/DEVELOPMENT.md`. Examples call installed `anon-git`.
- Random dates come from OS entropy, not Mersenne Twister.
- Scratch files created owner-only.
- CI runs Python lint, format and tests; `GITHUB_TOKEN` limited to read
  contents.
- Test suite migrated to bats. Each test copies pristine template repo;
  random target replayable via `TEST_RANDOM_INDEX`.
- Bool options table-driven; date conflicts checked as one at-most-one rule.

## Fixed

- `anon-git.py`: clear errors instead of tracebacks for missing `git`,
  unreadable, unwritable or unremovable post-commit hook, and malformed,
  overflowing or past-year-9999 target commit dates, checked in local time and
  UTC (rejected before branch creation). Hook written via temp file + rename:
  failed reinstall keeps installed hook, symlink at hook path is replaced, not
  followed. Symlinked
  `.git/filter-repo` cache removed, not followed, like `anon-git.sh`.
- Non-UTF-8 `--name`/`--email` bytes (e.g. from Latin-1 terminal) written
  as given. Rewrite no longer crashes with `UnicodeEncodeError` after branch
  creation.
- Random-date pass, scratch files and filter-repo cache cleanup run before
  new/backup branch creation. Their failure (e.g. missing `$TMPDIR`) no
  longer leaves stray branch with user switched onto it.
- Post-commit hook pops its stash on any exit. Ctrl-C or kill mid-run no
  longer hides partial-commit changes in `git stash`. Existing hooks need
  `--install-hook` re-run.
- `anon-git.sh --install`, `--install-system`: copy staged, then renamed
  over old one. Old copy no longer rewritten in place under running
  instance or through symlink into another checkout; failed copy leaves no
  truncated script.
- `anon-git.*` git config read from repo-local scope only, as help says. A
  global `anon-git.keepuser` no longer applies to every repo.
- `anon-git.sh`: thousands of target commits (`$(git log --format=%H)`) no
  longer fail with "Argument list too long" after branch creation. Hashes go
  to embedded Python via scratch file, not one envvar. Commits resolved and
  reachability checked in one git call each.
- `--random-*` dates never land in the future: picks capped at current time
  (a commit from 10:00 no longer gets 17:00 when it is now 14:00).
- `--random-*` dates stay in commit's local calendar unit; same-second
  commits keep order.
- zsh completion inserted `--date=`, `--name=`, `--email=`, which both parsers
  reject. Now completes value as next word.
- Post-commit hook refuses symlinked hook file and `core.hooksPath` shared via
  global or system config. Pops only stash it pushed. Explains missing
  install instead of failing every commit.
- `--dry-run` preview escapes terminal control chars in commit metadata.
- Detached HEAD with `--current-branch` reported before confirmation prompt.
- Out-of-range timezone offsets (`+9999`) no longer crash. Python only: Ctrl-C
  and filter-repo failures reported without traceback.
- Input validated before confirmation and branch creation: date, identity
  chars, commits not reachable from HEAD, `ANON_GIT_ENTIREHISTORY=1` with a
  commit argument, repo without commits.
- `--dry-run` forwarded to filter-repo: preview never rewrites history, signed
  commits keep hash.
- Post-commit hook skips rebase, cherry-pick and revert; survives partial
  commits; honors `core.hooksPath`; shell-quotes script path.
- Higher-priority source owns whole identity or date option group instead of
  conflicting with lower one.
- Random dates bounded by real parent and child commits, not log-order
  neighbors.
- Annotated tags peeled to their commit.
- Confirmation read from terminal, not stdin.
- `--name --install` uses `--install` as name instead of installing.
- `--uninstall` refuses files that are not anon-git.
- `PAGER` runs through `sh`, so it may carry arguments.
- Completions installed alongside script.
- Safety errors and no-backup warning go to stderr.
- Smaller: non-UTF-8 metadata in dry-run, empty array under bash 3.2 `set -u`,
  filter-repo cache found from subdir, scratch files named before creation so
  kill trap removes them.
- Timezone respected when keeping year, month or day.
- Stale filter-repo cache cleared before each run.
- Refuses dirty working tree; help still works there.
- Non-hash refs resolved; incompatible envvar combinations caught.
- Scratch files removed on any exit via EXIT trap.

## Tests

- Python: unit, property (hypothesis), integration, and pexpect completion
  tests.
- Shell: isolated from user's git config, `ANON_GIT_*` and `PAGER`. Embedded
  Python compiled as bash expands it. Stricter checks on kept date fields,
  random-date units and rejection messages.
- `test_manually.sh` generates realistic-looking history.
