# Known issues

Shell implementation only. Issues shared with `anon-git.py` live in
[`../../docs/KNOWN_ISSUES.md`](../../docs/KNOWN_ISSUES.md).

- `just coverage` shows each embedded Python string
  (`python_commit_callback`, `python_compute_random_dates`,
  `python_parse_target_date`) as one line. That code runs in `python3`, not
  bash, so kcov can't trace it. kcov also marks some heredocs, `case` arms
  and multi-line commands as missed. Python-side coverage needs
  `anon-git.py`'s tests.
- A commit timestamp beyond year 9999 makes the embedded Python raise a
  `ValueError` traceback. `git fsck` rejects such commits (`badDate`), so
  real repos don't carry them.
- Missing `git` binary prints "AnonGit must be run inside a git repository."
  Misleading, but anon-git is useless without `git` anyway.
- An unreadable post-commit hook that anon-git did install is reported as
  "not installed by anon-git" by `--install-hook` and `--uninstall-hook`.
  The marker check can't read the file; making it unreadable needs write
  access to `.git`.
- `--install-hook` checks the hook file, then writes it; a symlink swapped in
  between is followed. Swapping it needs write access to `.git`, which
  already allows running code via hooks. `anon-git.py` renames a temp file
  over the hook instead, so it replaces the symlink.
