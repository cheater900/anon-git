# Notes

## Layout decisions

- Split by concern, unlike `anon-git.sh`. The single-file rule applies only to
  the shell implementation. Module names follow the shell script's sections
  and functions, so the two can be compared side by side. See
  [`DEVELOPMENT.md`](DEVELOPMENT.md#code-layout) for the module table.
- Data types live in `models.py`, not `types.py`, to avoid confusion with the
  stdlib `types` module.
- `__init__.py` only re-exports `main`. The console script points at
  `anon_git.cli:main`; `python -m anon_git` (used by the generated
  post-commit hook) goes through `__main__.py`.

## Tests

- `tests/helpers.py` holds shared constants and helpers; `tests/conftest.py`
  holds fixtures only.
- `tests/unit/` runs without git repos, `tests/integration/` runs `anon-git`
  against real repos (including parity with `anon-git.sh`), `tests/e2e/`
  drives real bash/zsh/fish sessions.
- pytest runs with `--import-mode=importlib` and `pythonpath = ["tests"]`, so
  test files in different folders may share a basename (e.g. both
  `unit/test_random_dates.py` and `integration/test_random_dates.py`).

## Configurable values

- No new settings were added. Default name, email and date are already
  configurable by flag, `git config anon-git.*` or `ANON_GIT_*` envvar; the
  pager by `$PAGER`.
- Branch suffixes (`_anonymized_`, `_backup_`) and the random suffix range
  stay fixed so branch names match what `anon-git.sh` creates.

## Dry-run preview escaping

- `--dry-run` shows control characters in commit names, emails and messages
  (except tab and newline) as `\xNN`, so a cloned repo can't inject terminal
  escape sequences. Output differs from `anon-git.sh` only for such commits.

## Unplanned fixes

- `--random-*`: `read_history` raises a traceback on a commit with an empty
  `%ad` (malformed date) that is neither target nor anchor.
- `clean_cache` shows a raw `OSError` traceback when `.git/filter-repo`
  can't be removed (e.g. permission denied). It runs before branch creation,
  so nothing is left behind.
- `validation.commit_graph` builds `HistoryCommit` with dummy epoch and
  offset, and reads history like `random_dates.read_history`. Let
  `find_anchors` take `(hash, parents)` pairs instead.
- `validation` imports `decode_metadata` from `preview`; move it to `utils`.
- `test_bogus_timezone_offset_rewrites_without_crash` could use
  `checkout_dated_commit`.

## Date check

- Every target commit date is checked before branch creation, even in
  default mode, which never parses original dates. A malformed or
  out-of-range date (which `git fsck` rejects as `badDate`) is refused there
  too, though the rewrite would have replaced it.
