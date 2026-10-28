"""The filter-repo commit callback and the in-process rewrite."""

import os
import shutil
import sys
import tempfile

import git_filter_repo as fr

from anon_git.constants import (
    COMMIT_FIELDS,
    COMMIT_FIELDS_DATE,
    COMMIT_FIELDS_EMAIL,
    COMMIT_FIELDS_NAME,
    KEPT_DAY,
    KEPT_MONTH,
    KEPT_YEAR,
)
from anon_git.preview import preview_entry
from anon_git.utils.dates import (
    as_utc_epoch,
    calendar_unit_start,
    git_date,
    parse_git_date,
    parse_target_date,
    utc_git_date,
)
from anon_git.utils.fds import standard_output_redirected_to
from anon_git.utils.git import git


# git-filter-repo caches metadata in .git/filter-repo/; reusing it after
# certain repo state changes hits a known assertion bug in the tool. A
# symlink is removed itself, never followed (like `rm -rf` in anon-git.sh).
def clean_cache():
    cache = os.path.join(git("rev-parse", "--git-dir"), "filter-repo")
    if os.path.islink(cache):
        os.remove(cache)
    elif os.path.isdir(cache):
        shutil.rmtree(cache)


def kept_date_unit(opts):
    if opts.keepyear:
        return KEPT_YEAR
    if opts.keepmonth:
        return KEPT_MONTH
    if opts.keepday:
        return KEPT_DAY
    return None


def target_date_bytes(opts, commit, random_dates):
    if random_dates is not None:
        epoch = random_dates.get(commit.original_id.decode())
        if epoch is None:
            raise SystemExit(
                f"anon-git: no precomputed random date for commit {commit.original_id.decode()}"
            )
        return utc_git_date(epoch)
    kept_unit = kept_date_unit(opts)
    if kept_unit is not None:
        # Calendar date as seen, re-anchored to midnight UTC, so no time/tz leaks.
        dt = calendar_unit_start(parse_git_date(commit.author_date), kept_unit)
        return utc_git_date(as_utc_epoch(dt))
    dt = parse_target_date(opts.date)
    if opts.striptimezone:
        return utc_git_date(as_utc_epoch(dt))
    return git_date(dt)


# Returns the filter-repo commit callback. Under --dry-run it appends a
# preview entry to `preview` instead of changing the commit.
def make_commit_callback(opts, random_dates, preview):
    targets = {commit.encode() for commit in opts.commits}

    def callback(commit, _metadata):
        if not opts.entirehistory and commit.original_id not in targets:
            return
        new = {field: getattr(commit, field) for field in COMMIT_FIELDS}
        if not opts.keepuser:
            # fsencode: argv bytes that aren't UTF-8 (e.g. a Latin-1 terminal)
            # arrive as surrogates, which .encode() rejects mid-rewrite.
            new.update(dict.fromkeys(COMMIT_FIELDS_NAME, os.fsencode(opts.name)))
            new.update(dict.fromkeys(COMMIT_FIELDS_EMAIL, os.fsencode(opts.email)))
        if not opts.keepdate:
            new.update(
                dict.fromkeys(COMMIT_FIELDS_DATE, target_date_bytes(opts, commit, random_dates))
            )
        elif opts.striptimezone:
            # Digits untouched, each offset relabeled to +0000 independently
            # (author and committer can differ, e.g. after a rebase).
            for field in COMMIT_FIELDS_DATE:
                new[field] = utc_git_date(as_utc_epoch(parse_git_date(getattr(commit, field))))
        if opts.dryrun:
            preview.append(preview_entry(commit, new))
            return
        for field, value in new.items():
            setattr(commit, field, value)

    return callback


# Runs filter-repo in-process. Its output, and that of the fast-export/
# fast-import children it spawns, goes to an unnamed temp file (fds 1/2
# redirected), shown only on failure. --dry-run is forwarded: without it
# filter-repo still rewrites history even when the callback changes nothing
# (e.g. signed commits lose their signature).
def run_filter_repo(opts, callback):
    filter_args = fr.FilteringOptions.parse_args(
        ["--force", "--refs", "HEAD", *(["--dry-run"] if opts.dryrun else [])]
    )
    with tempfile.TemporaryFile() as log:
        error = None
        with standard_output_redirected_to(log):
            try:
                fr.RepoFilter(filter_args, commit_callback=callback).run()
            except SystemExit as exc:
                error = exc
        if error is None or error.code in (None, 0):
            return
        log.seek(0)
        print("Error: git filter-repo failed:", file=sys.stderr)
        sys.stderr.write(log.read().decode(errors="replace"))
        # filter-repo exits with either a message or a bare status code.
        if isinstance(error.code, str):
            print(error.code, file=sys.stderr)
        sys.exit(1)
