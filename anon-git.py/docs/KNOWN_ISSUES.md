# Known issues

Python implementation only. Issues shared with `anon-git.sh` live in
[`../../docs/KNOWN_ISSUES.md`](../../docs/KNOWN_ISSUES.md).

- Missing `git` binary shows a raw `FileNotFoundError` traceback. Message
  already names `git`; anon-git is useless without it anyway.
- `$PAGER` not found: `sh` prints its own error and `--dry-run` exits 0.
  Pager exit codes are not checked, since a pager quit early (`q` in `less`,
  `| head`) is normal.
- An unreadable or unwritable post-commit hook file raises a raw `OSError`.
- `clean_cache` raises if `.git/filter-repo` is a symlink (`shutil.rmtree`
  refuses symlinks, so nothing outside `.git` is deleted). Planting it needs
  write access to `.git`, which already allows running code via hooks.
