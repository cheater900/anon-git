# Known issues

Shared by both implementations. Issues affecting one only live in
[`anon-git.sh/docs/KNOWN_ISSUES.md`](../anon-git.sh/docs/KNOWN_ISSUES.md) and
[`anon-git.py/docs/KNOWN_ISSUES.md`](../anon-git.py/docs/KNOWN_ISSUES.md).

## Identity leaks

anon-git rewrites only author and committer name, email and date, by design.
Identities can still leak through:

- Message trailers (`Signed-off-by:`, `Co-authored-by:`, ...) stay in the
  commit message as written. Rewriting free text risks mangling messages.
- Annotated tags keep their tagger name, email and date.
- The original branch stays untouched next to the anonymized copy, so `git
  push --all` publishes both. Push only the anonymized branch, or delete the
  original once satisfied.
- `--random-*` gives a commit whose local date is still ahead of UTC (e.g.
  `+1400` just after midnight) the current time. Staying out of the future
  wins over keeping the local calendar date, so that date reveals when
  anon-git ran.

## Rewrite side effects

- Rewriting a commit invalidates any GPG signature on it, same as `git
  filter-branch` or `git rebase`. Re-sign afterward if you sign your commits.
- A commit timestamp beyond year 9999 raises a Python `ValueError` traceback.
  `git fsck` rejects such commits (`badDate`), so real repos don't carry them.

## Hook install

- `--install-hook` checks the hook file, then writes it; a symlink swapped in
  between is followed. Swapping it needs write access to `.git`, which
  already allows running code via hooks.
