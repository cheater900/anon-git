"""Pinned-down edge cases: merges, detached HEAD, odd repos, injection, filter-repo."""

import os
import shutil
import subprocess
from pathlib import Path

import git_filter_repo as fr
import pytest
from helpers import (
    CLI,
    EMPTY_TREE,
    PAGER_CAT,
    REWRITE,
    branch_count,
    checkout_raw_commit,
    commit_author,
    git,
    head,
    new_repo,
    run_cli,
    run_cli_without_tty,
)

from anon_git import cli, random_dates
from anon_git.cli import main, run


def merge_side_branch(before_merge=None):
    original_branch = git("branch", "--show-current")
    git("switch", "-q", "--create", "feature")
    Path("feature_file.txt").write_text("feature work\n")
    git("add", "feature_file.txt")
    git("commit", "-q", "-m", "Add feature file")
    git("switch", "-q", original_branch)
    if before_merge:
        before_merge()
    git("merge", "-q", "--no-ff", "-m", "Merge feature branch", "feature")


def add_main_ancestor():
    Path("main_ancestor_file.txt").write_text("main ancestor work\n")
    git("add", "main_ancestor_file.txt")
    git("commit", "-q", "-m", "Add main ancestor file")


def test_rejects_detached_head_with_current_branch(repo, head_before):
    git("checkout", "-q", "--detach", "HEAD")
    result = run_cli(*REWRITE, "HEAD")
    assert result.returncode == 1
    assert "detached" in result.stderr
    assert head() == head_before


def test_detached_head_check_runs_before_confirmation(repo, head_before):
    # No terminal and no --no-confirm: the detached-HEAD error must win over
    # the prompt, so nothing waits for a "y" that can't be acted on.
    git("checkout", "-q", "--detach", "HEAD")
    result = run_cli_without_tty("--current-branch", "HEAD")
    assert result.returncode == 1
    assert "HEAD is detached" in result.stderr
    assert head() == head_before


def test_detached_head_new_branch_named_after_commit(repo):
    git("checkout", "-q", "--detach", "HEAD")
    short = git("rev-parse", "--short", "HEAD")
    result = run_cli("--no-confirm", "HEAD")
    assert result.returncode == 0, result.stderr
    assert git("branch", "--show-current").startswith(f"detached-{short}_anonymized_")


def test_entire_history_handles_merge_commits(repo):
    merge_side_branch()
    result = run_cli(*REWRITE, "--entire-history", "--name", "Merge Tester")
    assert result.returncode == 0, result.stderr
    assert set(git("log", "--format=%an").splitlines()) == {"Merge Tester"}


def test_merge_commit_by_hash_keeps_topology(repo):
    merge_side_branch()
    parents = git("show", "-s", "--format=%P", "HEAD")
    parent_author = commit_author("HEAD^1")
    tree = git("show", "-s", "--format=%T", "HEAD")
    result = run_cli(*REWRITE, "--name", "Merge Single", "--email", "m@example.com", "HEAD")
    assert result.returncode == 0, result.stderr
    assert commit_author("HEAD") == "Merge Single <m@example.com>"
    assert git("show", "-s", "--format=%P", "HEAD") == parents
    assert git("show", "-s", "--format=%T", "HEAD") == tree
    assert commit_author("HEAD^1") == parent_author
    git("fsck", "--full")


def test_merge_ancestor_rewrite_cascades_parent_pointer(repo):
    merge_side_branch(add_main_ancestor)
    other_parent = git("rev-parse", "HEAD^2")
    tree = git("show", "-s", "--format=%T", "HEAD")
    result = run_cli(*REWRITE, "--name", "Ancestor Tester", "--email", "a@example.com", "HEAD^1")
    assert result.returncode == 0, result.stderr
    assert commit_author("HEAD^1") == "Ancestor Tester <a@example.com>"
    assert len(git("show", "-s", "--format=%P", "HEAD").split()) == 2
    assert git("rev-parse", "HEAD^2") == other_parent
    assert git("show", "-s", "--format=%T", "HEAD") == tree
    git("fsck", "--full")


def test_outside_git_repo_fails_cleanly(outside_repo):
    result = run_cli("--no-confirm")
    assert result.returncode == 1
    assert "git repository" in result.stderr


def test_bare_repo_fails_with_work_tree_message(repo, tmp_path):
    bare = tmp_path / "bare"
    git("clone", "-q", "--bare", str(repo), str(bare))
    result = run_cli("--no-confirm", "HEAD", cwd=bare)
    assert result.returncode == 1
    assert "not a bare repository" in result.stderr


def test_unset_home_keeps_startup_working(outside_repo):
    env = {k: v for k, v in os.environ.items() if k != "HOME"}
    result = subprocess.run([*CLI, "--version"], env=env, capture_output=True)
    assert result.returncode == 0


def test_unborn_head_fails_with_clear_message(tmp_path, monkeypatch):
    new_repo(tmp_path / "unborn")
    monkeypatch.chdir(tmp_path / "unborn")
    result = run_cli("--no-confirm", "HEAD")
    assert result.returncode == 1
    assert "no commits yet" in result.stderr


def test_linked_worktree_run_and_hook_install(repo, tmp_path):
    worktree = tmp_path / "wt"
    git("worktree", "add", "-q", "-b", "wt_branch", str(worktree))
    result = run_cli(*REWRITE, "--name", "Worktree Run", "HEAD", cwd=worktree)
    assert result.returncode == 0, result.stderr
    assert git("-C", str(worktree), "show", "-s", "--format=%an", "HEAD") == "Worktree Run"
    assert run_cli("--install-hook", cwd=worktree).returncode == 0
    assert os.access(repo / ".git/hooks/post-commit", os.X_OK)


def test_filter_repo_cache_cleared_from_subdir(repo):
    marker = Path(git("rev-parse", "--absolute-git-dir")) / "filter-repo" / "stale_marker"
    marker.parent.mkdir(parents=True)
    marker.touch()
    (repo / "subdir").mkdir()
    result = run_cli("--dry-run", "HEAD", env=PAGER_CAT, cwd=repo / "subdir")
    assert result.returncode == 0, result.stderr
    assert not marker.exists()


def test_annotated_tag_target_rewritten(repo):
    git("tag", "-a", "-m", "Annotated tag", "annotated", "HEAD")
    result = run_cli(*REWRITE, "--name", "Tag Target", "annotated")
    assert result.returncode == 0, result.stderr
    assert git("show", "-s", "--format=%an", "HEAD") == "Tag Target"


@pytest.mark.skipif(shutil.which("ssh-keygen") is None, reason="ssh-keygen not installed")
def test_dry_run_keeps_signed_commit_hash(tmp_path, monkeypatch):
    path = new_repo(tmp_path / "signed")
    monkeypatch.chdir(path)
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", "signing_key"], check=True)
    git("config", "--local", "gpg.format", "ssh")
    git("config", "--local", "user.signingkey", str(path / "signing_key"))
    with open(".git/info/exclude", "a") as fh:
        fh.write("signing_key*\n")
    git("commit", "-q", "-S", "--allow-empty", "-m", "Signed commit")
    before = head()
    result = run_cli("--no-confirm", "--dry-run", "HEAD", env=PAGER_CAT)
    assert result.returncode == 0, result.stderr
    assert head() == before


def test_dry_run_handles_non_utf8_metadata(tmp_path, monkeypatch):
    path = new_repo(tmp_path / "non_utf8")
    monkeypatch.chdir(path)
    checkout_raw_commit(
        f"tree {EMPTY_TREE}\n".encode()
        + b"author Bad \xff Name <bad@example.com> 1700000000 +0000\n"
        b"committer Bad \xff Name <bad@example.com> 1700000000 +0000\n\nMessage \xfe\n"
    )
    result = run_cli("--dry-run", "HEAD", env=PAGER_CAT)
    assert result.returncode == 0, result.stderr
    assert "AuthorDate:" in result.stdout


@pytest.mark.parametrize(
    "args",
    [["--dry-run"], ["--keep-year", *REWRITE], ["--keep-date", "--strip-timezone", *REWRITE]],
)
def test_bogus_timezone_offset_rewrites_without_crash(repo, args):
    checkout_raw_commit(
        f"tree {EMPTY_TREE}\nparent {head()}\n"
        "author A <a@b> 1700000000 +9999\ncommitter A <a@b> 1700000000 +9999\n\nbad tz\n".encode()
    )
    result = run_cli(*args, "HEAD", env=PAGER_CAT)
    assert result.returncode == 0, result.stderr


def test_dry_run_escapes_terminal_control_chars(repo):
    git("commit", "-q", "--allow-empty", "-m", "evil \x1b]0;pwned\x07 title\n\n\tbody")
    result = run_cli("--dry-run", "HEAD", env=PAGER_CAT)
    assert result.returncode == 0, result.stderr
    assert "\x1b" not in result.stdout
    assert "\x07" not in result.stdout
    assert "evil \\x1b]0;pwned\\x07 title\n\n\tbody" in result.stdout


def test_consecutive_runs_avoid_filter_repo_cache_bug(repo):
    assert run_cli(*REWRITE, "--name", "First Run", "HEAD").returncode == 0
    result = run_cli(*REWRITE, "--name", "Second Run", "HEAD")
    assert result.returncode == 0, result.stderr
    assert git("show", "-s", "--format=%an", "HEAD") == "Second Run"


@pytest.mark.parametrize(
    "flag, fmt, prefix, suffix",
    [
        ("--email", "%ae", "evil", "@example.com"),
        ("--name", "%an", "Evil", ""),
    ],
)
def test_shell_metacharacters_not_executed(repo, tmp_path, flag, fmt, prefix, suffix):
    marker = tmp_path / "injection_marker"
    payload = f"{prefix}'\"; touch {marker}; `touch {marker}`; $(touch {marker}) #{suffix}"
    result = run_cli(*REWRITE, flag, payload, "HEAD")
    assert result.returncode == 0, result.stderr
    assert git("show", "-s", f"--format={fmt}", "HEAD") == payload
    assert not marker.exists()


def test_filter_repo_failure_reports_log(repo, head_before, monkeypatch, capfd):
    # A commit missing from the random-date table aborts the rewrite with a
    # clear message, not a traceback.
    monkeypatch.setattr(random_dates, "compute_random_dates", lambda *args, **kwargs: {})
    with pytest.raises(SystemExit) as exc:
        run([*REWRITE, "--random-day", "HEAD"])
    assert exc.value.code == 1
    stderr = capfd.readouterr().err
    assert "Error: git filter-repo failed:" in stderr
    assert "no precomputed random date" in stderr
    assert head() == head_before


def test_no_scratch_files_left_behind(repo, tmp_path):
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    result = run_cli(
        "--dry-run",
        "--random-day",
        "--entire-history",
        env={"PAGER": "cat", "TMPDIR": str(scratch)},
    )
    assert result.returncode == 0, result.stderr
    assert list(scratch.iterdir()) == []


def test_filter_repo_bare_exit_code_not_printed(repo, monkeypatch, capfd):
    def exit_with_code(*_args, **_kwargs):
        raise SystemExit(3)

    monkeypatch.setattr(fr.RepoFilter, "run", exit_with_code)
    with pytest.raises(SystemExit) as exc:
        run([*REWRITE, "HEAD"])
    assert exc.value.code == 1
    stderr = capfd.readouterr().err
    assert stderr.rstrip().endswith("Error: git filter-repo failed:")


def test_ctrl_c_reports_interrupt_not_traceback(repo, monkeypatch, capsys):
    def interrupt(_opts):
        raise KeyboardInterrupt

    monkeypatch.setattr(cli, "confirm", interrupt)
    with pytest.raises(SystemExit) as exc:
        main(["HEAD"])
    assert exc.value.code == 1
    assert "Interrupted" in capsys.readouterr().err


@pytest.mark.parametrize("stderr", ["fatal: boom\n", b"fatal: boom\n"])
def test_git_failure_reports_command_not_traceback(repo, monkeypatch, capsys, stderr):
    def git_fails():
        raise subprocess.CalledProcessError(128, ["git", "rev-parse"], stderr=stderr)

    monkeypatch.setattr(cli, "safety_checks", git_fails)
    with pytest.raises(SystemExit) as exc:
        main(["HEAD"])
    assert exc.value.code == 1
    assert capsys.readouterr().err == "Error: git rev-parse failed: fatal: boom\n"


def test_non_utf8_name_written_as_given_bytes(repo):
    result = subprocess.run([*CLI, *REWRITE, "--name", b"Jos\xe9", "HEAD"], capture_output=True)
    assert result.returncode == 0, result.stderr
    author = subprocess.run(
        ["git", "show", "-s", "--format=%an", "HEAD"], capture_output=True, check=True
    ).stdout
    assert author == b"Jos\xe9\n"


def test_failed_random_dates_leave_no_branch(repo):
    # A timestamp past year 9999 makes the random-date pass raise.
    checkout_raw_commit(
        f"tree {EMPTY_TREE}\nparent {head()}\n"
        "author A <a@b> 300000000000 +0000\ncommitter A <a@b> 300000000000 +0000\n\nfar\n".encode()
    )
    branches_before = branch_count()
    result = run_cli("--no-confirm", "--random-time", "HEAD")
    assert result.returncode == 1
    assert UNSUPPORTED_DATE_ERROR in result.stderr
    assert branch_count() == branches_before


FAR_DATE = "253402300800 +0000"
UNSUPPORTED_DATE_ERROR = "malformed or out-of-range date"


def checkout_far_commit(date=FAR_DATE):
    checkout_raw_commit(
        f"tree {EMPTY_TREE}\nparent {head()}\n"
        f"author A <a@b> {date}\ncommitter A <a@b> {FAR_DATE}\n\nfar\n".encode(),
        literally=True,
    )


@pytest.mark.parametrize("args", [["--dry-run"], ["--keep-year", *REWRITE], [*REWRITE]])
def test_year_10000_target_rejected_without_traceback(repo, args):
    checkout_far_commit()
    head_before = head()
    result = run_cli(*args, "HEAD", env=PAGER_CAT)
    assert result.returncode == 1
    assert f'{UNSUPPORTED_DATE_ERROR} "{FAR_DATE}" (years 1..9999 only)' in result.stderr
    assert "Traceback" not in result.stderr
    assert head() == head_before


# `%ad` shows these as empty or "0 +0000"; fast-export passes the raw bytes.
@pytest.mark.parametrize(
    "date", ["99999999999999999999 +0000", "abc +0000", "1700000000", "1700000000 +00\x1b[31m"]
)
def test_malformed_or_overflowing_date_rejected(repo, date):
    checkout_far_commit(date)
    head_before = head()
    result = run_cli("--keep-year", *REWRITE, "HEAD")
    assert result.returncode == 1
    assert UNSUPPORTED_DATE_ERROR in result.stderr
    assert "Traceback" not in result.stderr
    assert "\x1b" not in result.stderr
    assert head() == head_before


def test_year_10000_rejected_in_entire_history(repo):
    checkout_far_commit()
    git("commit", "-q", "--allow-empty", "-m", "child")
    result = run_cli("--entire-history", "--keep-year", *REWRITE)
    assert result.returncode == 1
    assert UNSUPPORTED_DATE_ERROR in result.stderr


def test_year_10000_random_anchor_rejected(repo):
    checkout_far_commit()
    git("commit", "-q", "--allow-empty", "-m", "child")
    result = run_cli("--dry-run", "--random-time", "HEAD", env=PAGER_CAT)
    assert result.returncode == 1
    assert UNSUPPORTED_DATE_ERROR in result.stderr


def test_year_10000_untouched_commit_ignored(repo):
    checkout_far_commit()
    git("commit", "-q", "--allow-empty", "-m", "child")
    result = run_cli(*REWRITE, "--keep-year", "HEAD")
    assert result.returncode == 0, result.stderr


def test_missing_git_reports_error_not_traceback(repo, tmp_path):
    result = run_cli("--dry-run", "HEAD", env={"PATH": str(tmp_path)})
    assert result.returncode == 1
    assert result.stderr == "Error: git not found on $PATH; anon-git needs it.\n"


def test_filter_repo_cache_symlink_removed_not_followed(repo, tmp_path):
    target = tmp_path / "outside"
    target.mkdir()
    (target / "keep").touch()
    cache = Path(git("rev-parse", "--absolute-git-dir")) / "filter-repo"
    cache.symlink_to(target)
    result = run_cli("--dry-run", "HEAD", env=PAGER_CAT)
    assert result.returncode == 0, result.stderr
    assert not cache.is_symlink()
    assert (target / "keep").exists()


@pytest.mark.parametrize("date", ["abc +0000", "1700000000", "99999999999999999999 +0000"])
def test_malformed_random_target_rejected_without_traceback(repo, date):
    checkout_far_commit(date)
    result = run_cli("--dry-run", "--random-time", "HEAD", env=PAGER_CAT)
    assert result.returncode == 1
    assert UNSUPPORTED_DATE_ERROR in result.stderr
    assert "Traceback" not in result.stderr


# Wall clock 9999-12-31 23:00 -0200, real instant in year 10000.
def test_year_10000_instant_random_anchor_rejected(repo):
    date = "253402304400 -0200"
    checkout_raw_commit(
        f"tree {EMPTY_TREE}\nparent {head()}\n"
        f"author A <a@b> {date}\ncommitter A <a@b> {date}\n\nfar\n".encode(),
        literally=True,
    )
    git("commit", "-q", "--allow-empty", "-m", "child")
    result = run_cli("--dry-run", "--random-time", "HEAD", env=PAGER_CAT)
    assert result.returncode == 1
    assert f'{UNSUPPORTED_DATE_ERROR} "{date}"' in result.stderr
