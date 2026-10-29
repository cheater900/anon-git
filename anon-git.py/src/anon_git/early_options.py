"""Options handled before any repo check: help, version, completion, hooks."""

import os
import sys
from functools import partial
from importlib import resources

from anon_git.constants import (
    COMPLETION_FILES,
    DEFAULT_EMAIL,
    DEFAULT_NAME,
    FLAG_INSTALL_HOOK,
    FLAG_LIST_FLAGS,
    FLAG_PRINT_COMPLETION,
    FLAG_UNINSTALL_HOOK,
    FLAGS,
    FLAGS_DROPPED,
    FLAGS_HELP,
    FLAGS_VALUE,
    FLAGS_VERSION,
    VERSION,
)
from anon_git.hooks import install_hook, uninstall_hook
from anon_git.templates import HELP
from anon_git.utils.errors import fail


def show_help():
    print(HELP.format(DEFAULT_NAME=DEFAULT_NAME, DEFAULT_EMAIL=DEFAULT_EMAIL))


def show_version():
    print(f"anon-git {VERSION} (python)")


def list_flags():
    print("\n".join(FLAGS))


def completion_path(shell):
    return resources.files("anon_git") / "completions" / COMPLETION_FILES[shell]


def print_completion(shell):
    shell = shell or os.path.basename(os.environ.get("SHELL", ""))
    if shell not in COMPLETION_FILES:
        fail(f'Error: unsupported shell "{shell}" (expected bash, zsh, or fish)')
    sys.stdout.write(completion_path(shell).read_text())


def dropped_install_flag(flag):
    fail(
        f"Error: {flag} is not supported by the Python implementation.\n"
        "  Install: uv tool install ./anon-git.py\n"
        "  Remove:  uv tool uninstall anon-git"
    )


# Returns the action for the first early option in argv, or None.
def find_early_action(argv):
    if not argv:
        return show_help
    i = 0
    while i < len(argv):
        arg = argv[i]
        next_arg = argv[i + 1] if i + 1 < len(argv) else ""
        if arg in FLAGS_VALUE:
            # Skip the value, so `--name --help` uses "--help" as the name.
            i += 2
            continue
        if arg in FLAGS_HELP:
            return show_help
        if arg in FLAGS_VERSION:
            return show_version
        if arg == FLAG_LIST_FLAGS:
            return list_flags
        if arg == FLAG_PRINT_COMPLETION:
            return partial(print_completion, next_arg)
        if arg == FLAG_INSTALL_HOOK:
            return install_hook
        if arg == FLAG_UNINSTALL_HOOK:
            return uninstall_hook
        if arg in FLAGS_DROPPED:
            return partial(dropped_install_flag, arg)
        i += 1
    return None


# Handled before any git-repo/safety checks, so these work even outside a
# git repository or with a dirty working tree.
def handle_early_options(argv):
    action = find_early_action(argv)
    if action is None:
        return
    action()
    sys.exit(0)
