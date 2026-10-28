# Known issues

Python implementation only. Issues shared with `anon-git.sh` live in
[`../../docs/KNOWN_ISSUES.md`](../../docs/KNOWN_ISSUES.md).

- `$PAGER` not found: `sh` prints its own error and `--dry-run` exits 0.
  Pager exit codes are not checked, since a pager quit early (`q` in `less`,
  `| head`) is normal.
