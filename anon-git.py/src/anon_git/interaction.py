"""Informational output and the confirmation prompt."""

from anon_git.constants import CONFIRM_PROMPT, CONFIRM_YES_KEYS, VERBOSE_FLAG_MESSAGES
from anon_git.utils.errors import fail
from anon_git.utils.git import git
from anon_git.utils.terminal import read_terminal_key


# One rev-parse for the repo's abbrev length, not one per commit.
def short_hashes(commits):
    length = len(git("rev-parse", "--short", commits[0]))
    return [commit[:length] for commit in commits]


# Gated on flags explicitly passed on the CLI (not the resolved value), so
# e.g. ANON_GIT_KEEPUSER in a shell profile doesn't spam this on every run.
def verbose_info(opts):
    if opts.quiet:
        return
    if opts.entirehistory:
        print("Anonymizing entire history!")
    else:
        print(f"Anonymizing commit(s): {' '.join(short_hashes(opts.commits))} ")
    for opt, message in VERBOSE_FLAG_MESSAGES.items():
        if opts.cli_flags.get(opt):
            print(message)
    print()


# Skipped for --no-confirm or --dry-run (nothing is touched either way).
def confirm(opts):
    if opts.noconfirm or opts.dryrun:
        return
    try:
        reply = read_terminal_key(CONFIRM_PROMPT)
    except OSError:
        fail("Error: no terminal to ask for confirmation; pass --no-confirm.")
    print()
    if reply not in CONFIRM_YES_KEYS:
        fail("Aborted.")
