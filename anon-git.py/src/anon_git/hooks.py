"""--install-hook / --uninstall-hook: the post-commit hook."""

import os
import shlex
import sys
import tempfile

from anon_git.constants import (
    FLAG_INSTALL_HOOK,
    FLAG_UNINSTALL_HOOK,
    HOOK_FILE_MODE,
    HOOK_MARKER,
)
from anon_git.templates import HOOK_BODY, HOOK_HEADER
from anon_git.utils.errors import fail
from anon_git.utils.git import git, git_config_get, git_ok, require_git


# The post-commit hook path git actually runs. `--git-path hooks` honors
# core.hooksPath and resolves to the common dir in a linked worktree; a
# relative result is relative to the top-level dir.
def hook_file_path():
    top = git("rev-parse", "--show-toplevel")
    hooks_dir = git("-C", top, "rev-parse", "--git-path", "hooks")
    return os.path.join(top, hooks_dir, "post-commit")


# A symlink is never ours: writing through it would overwrite its target
# (e.g. a copy of anon-git.sh, which contains the marker text).
def hook_is_ours(hook_file):
    if os.path.islink(hook_file) or not os.path.isfile(hook_file):
        return False
    try:
        with open(hook_file, encoding="utf-8", errors="replace") as fh:
            return HOOK_MARKER in fh.read()
    except OSError as exc:
        fail(f"Error: failed to read {hook_file}: {exc.strerror}")


def require_work_tree_for(flag):
    require_git()
    if not git_ok("rev-parse", "--show-toplevel"):
        fail(f"Error: {flag} must be run inside a git repository.")


# A core.hooksPath from global/system/command config is shared by other
# repos: the hook would rewrite HEAD with --no-backup in every one of them.
def require_repo_local_hooks_path():
    status, scoped_value = git_config_get("core.hooksPath", "--show-scope")
    if status != 0:
        return
    scope, hooks_path = scoped_value.split("\t", 1)
    if scope in ("local", "worktree"):
        return
    fail(
        f"Error: core.hooksPath is set in {scope} config ({hooks_path}), shared with other "
        "repositories; refusing to install the hook there.\n"
        "  Set a repo-local one first: git config --local core.hooksPath .git/hooks"
    )


# Temp file renamed over the hook: a failed write (e.g. disk full) never
# truncates an installed hook into one without HOOK_MARKER, which both
# --install-hook and --uninstall-hook would then refuse to touch.
def write_hook(hook_file, content):
    hooks_dir = os.path.dirname(hook_file)
    os.makedirs(hooks_dir, exist_ok=True)
    fd, temp_path = tempfile.mkstemp(dir=hooks_dir, prefix=f".{os.path.basename(hook_file)}.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
        os.chmod(temp_path, HOOK_FILE_MODE)
        os.replace(temp_path, hook_file)
    finally:
        if os.path.lexists(temp_path):
            os.remove(temp_path)


# --install-hook: re-anonymizes HEAD in place after every commit, with
# --no-backup (would accumulate one branch per commit) and --quiet. Calls
# this exact interpreter, never whatever `anon-git` is first on $PATH.
def install_hook():
    require_work_tree_for(FLAG_INSTALL_HOOK)
    require_repo_local_hooks_path()
    hook_file = hook_file_path()
    if os.path.lexists(hook_file) and not hook_is_ours(hook_file):
        fail(
            f"Error: {hook_file} already exists and was not installed by anon-git.\n"
            "  Remove or back it up first, then re-run --install-hook."
        )
    header = HOOK_HEADER.format(marker=HOOK_MARKER, interpreter=shlex.quote(sys.executable))
    try:
        write_hook(hook_file, header + HOOK_BODY)
    except OSError as exc:
        fail(f"Error: failed to write {hook_file}: {exc.strerror}")
    print(f"Installed post-commit hook: {hook_file}")


# --uninstall-hook: guarded by the same HOOK_MARKER check install_hook uses,
# so a hook this tool didn't create is never touched.
def uninstall_hook():
    require_work_tree_for(FLAG_UNINSTALL_HOOK)
    hook_file = hook_file_path()
    if not os.path.lexists(hook_file):
        print(f"No post-commit hook installed at {hook_file}")
        return
    if not hook_is_ours(hook_file):
        fail(
            f"Error: {hook_file} was not installed by anon-git; refusing to remove it.\n"
            "  Remove it yourself if you are sure."
        )
    try:
        os.remove(hook_file)
    except OSError as exc:
        fail(f"Error: failed to remove {hook_file}: {exc.strerror}")
    print(f"Removed post-commit hook: {hook_file}")
