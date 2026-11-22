"""Checks that run before anything is touched."""

import subprocess
import sys
from datetime import MAXYEAR, MINYEAR

from anon_git.constants import IDENT_FORBIDDEN_CHARS
from anon_git.early_options import show_help
from anon_git.models import HistoryCommit
from anon_git.preview import decode_metadata
from anon_git.random_dates import find_anchors, kept_calendar_unit
from anon_git.utils.dates import is_supported_git_date, parse_target_date
from anon_git.utils.errors import fail
from anon_git.utils.git import git, git_ok, require_git


# Dies unless inside a git repo with a clean working tree. Everything after
# this can assume a usable repo.
def safety_checks():
    require_git()
    if not git_ok("rev-parse", "--git-dir"):
        fail("AnonGit must be run inside a git repository.")
    # Bare repo or inside .git: the dirty-tree check below would misreport.
    if git("rev-parse", "--is-inside-work-tree") != "true":
        fail(
            "Error: AnonGit must be run inside a work tree "
            "(not a bare repository or .git directory)."
        )
    if not git_ok("rev-parse", "--quiet", "--verify", "HEAD"):
        fail("Error: repository has no commits yet; nothing to anonymize.")
    if not git_ok("diff-index", "--quiet", "HEAD", "--") or not git_ok("diff-files", "--quiet"):
        fail(
            "Repository has uncommitted changes. "
            "Commit or stash first to prevent losing the changes."
        )


# Without a commit target or --entire-history, show help instead of silently
# defaulting to HEAD.
def require_target(opts):
    if not opts.commits and not opts.entirehistory:
        show_help()
        sys.exit(0)


# Pre-1970 is rejected: git writes the negative timestamp, but fsck (and so
# most hosts on push) rejects the commit as badDate.
def validate_date(opts):
    try:
        valid = parse_target_date(opts.date).timestamp() >= 0
    except ValueError:
        valid = False
    if not valid:
        fail(
            f'Error: invalid date "{opts.date}" '
            '(expected e.g. "2025-03-10 13:37:00 +0000", not before 1970)'
        )


# fast-import aborts mid-rewrite on an ident with <, > or a newline, after
# the new/backup branch already exists; reject it before anything runs.
def validate_identity(opts):
    if opts.keepuser:
        return
    for field, value in (("name", opts.name), ("email", opts.email)):
        if any(char in value for char in IDENT_FORBIDDEN_CHARS):
            fail(f'Error: {field} must not contain "<", ">" or a newline (got "{value}")')


# --current-branch rewrites the checked-out branch, so there must be one.
def require_branch_to_overwrite(opts):
    if opts.currentbranch and not git("branch", "--show-current"):
        fail(
            "Error: HEAD is detached, so there is no current branch to overwrite. "
            "Drop --current-branch or check out a branch first."
        )


# Only HEAD's history is rewritten (--refs HEAD), so any other target would
# silently stay untouched.
def require_reachable(opts):
    if not opts.commits:
        return
    reachable = set(git("rev-list", "HEAD").splitlines())
    for commit in opts.commits:
        if commit not in reachable:
            fail(
                f"Error: commit {git('rev-parse', '--short', commit)} is not reachable "
                "from HEAD; check out a branch containing it first."
            )


# HEAD's commit graph alone: read_history parses `%ad`, which a malformed
# date leaves empty. find_anchors reads only hash + parents.
def commit_graph():
    for line in git("rev-list", "--parents", "HEAD").splitlines():
        commit, *parents = line.split()
        yield HistoryCommit(commit, 0, "", parents)


# Raw author + committer dates, as fast-export hands them to the rewrite,
# of the commits it parses: targets, plus their real neighbors under
# --random-*. `%ad` would show a malformed or overflowing date as empty or 0.
# Yields (hash, date bytes).
def parsed_commit_dates(opts):
    commits = set(opts.commits)
    if not opts.entirehistory and kept_calendar_unit(opts):
        commits |= find_anchors(commit_graph(), commits)
    revs = ["HEAD"] if opts.entirehistory else ["--no-walk=unsorted", "--stdin"]
    log = subprocess.run(
        ["git", "log", "--format=raw", *revs],
        input="".join(f"{commit}\n" for commit in commits).encode(),
        capture_output=True,
        check=True,
    ).stdout
    commit = None
    for line in log.splitlines():
        if line.startswith(b"commit "):
            commit = line.split()[1].decode()
        elif line.startswith((b"author ", b"committer ")):
            yield commit, line.rpartition(b">")[2].strip()


# A malformed date or one outside years 1..9999 would crash the rewrite
# after the new/backup branch exists. git fsck rejects such commits anyway.
def require_supported_dates(opts):
    for commit, date in parsed_commit_dates(opts):
        if not is_supported_git_date(date):
            fail(
                f"Error: commit {git('rev-parse', '--short', commit)} has malformed or "
                f'out-of-range date "{decode_metadata(date)}" (years {MINYEAR}..{MAXYEAR} only), '
                "which anon-git can't rewrite."
            )
