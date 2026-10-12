"""Fixed values: defaults, option and flag tables, names."""

from datetime import timedelta

VERSION = "0.1.0"


DEFAULT_NAME = "Anon"


DEFAULT_EMAIL = "anon@localhost"


DEFAULT_DATE = "2008-10-31 00:00:00 +0000"


# Options taking a value; each has a --flag, git config and ANON_GIT_* envvar.
VALUE_OPTIONS = ["NAME", "EMAIL", "DATE"]


# Boolean options: each has a flag (KEEPUSER <-> --keep-user, see
# flag_option), an ANON_GIT_<OPT> envvar and a default of "0". CONFIG_BOOLS
# also read git config anon-git.<opt>; the rest would be too destructive as
# a silent repo default.
CONFIG_BOOLS = [
    "KEEPUSER",
    "KEEPDATE",
    "KEEPYEAR",
    "KEEPMONTH",
    "KEEPDAY",
    "RANDOMTIME",
    "RANDOMDAY",
    "RANDOMMONTH",
    "STRIPTIMEZONE",
    "QUIET",
]


BOOLS = [*CONFIG_BOOLS, "ENTIREHISTORY", "CURRENTBRANCH", "DRYRUN"]


# Options that decide the same thing; the highest-priority source setting any
# member owns the whole group (see drop_overridden_sources).
GROUP_IDENTITY = ["NAME", "EMAIL", "KEEPUSER"]


GROUP_DATE = [
    "DATE",
    "KEEPDATE",
    "KEEPYEAR",
    "KEEPMONTH",
    "KEEPDAY",
    "RANDOMTIME",
    "RANDOMDAY",
    "RANDOMMONTH",
]


# Option sources, named like anon-git.sh's arrays.
SOURCE_ARG = "ARG"


SOURCE_GITCONFIG = "GITCONFIG"


SOURCE_ENV = "ANON_GIT"


# Highest priority first: CLI flag, repo git config, ANON_GIT_* envvar.
SOURCES = [SOURCE_ARG, SOURCE_GITCONFIG, SOURCE_ENV]


# Envvar for option OPT: ANON_GIT_OPT.
ENV_PREFIX = "ANON_GIT_"


# Git config key for option OPT: anon-git.opt.
CONFIG_SECTION = "anon-git"


FLAGS_VALUE = ["--date", "--name", "--email"]


# Order matches anon-git.sh's --_list-flags.
FLAGS_BOOL = [
    "--keep-user",
    "--keep-date",
    "--keep-year",
    "--keep-month",
    "--keep-day",
    "--random-time",
    "--random-day",
    "--random-month",
    "--strip-timezone",
    "--no-confirm",
    "--no-backup",
    "--current-branch",
    "--entire-history",
    "--dry-run",
    "--quiet",
    "--verbose",
]


FLAG_INSTALL_HOOK = "--install-hook"


FLAG_UNINSTALL_HOOK = "--uninstall-hook"


FLAGS_HELP = ["-h", "--help"]


FLAGS_VERSION = ["-v", "--version"]


FLAG_PRINT_COMPLETION = "--print-completion"


# Hidden: read by the completion scripts, not listed in --help.
FLAG_LIST_FLAGS = "--_list-flags"


# Value-taking flags end in "=". Single source of truth for --_list-flags.
FLAGS = [
    *FLAGS_HELP,
    *FLAGS_VERSION,
    *(f"{flag}=" for flag in FLAGS_VALUE),
    *FLAGS_BOOL,
    f"{FLAG_PRINT_COMPLETION}=",
    FLAG_INSTALL_HOOK,
    FLAG_UNINSTALL_HOOK,
]


# Shell-version flags that copy the script around; uv owns installs here.
FLAGS_DROPPED = ["--install", "--install-system", "--uninstall"]


# fast-import can't store these in an ident.
IDENT_FORBIDDEN_CHARS = "<>\n"


# Calendar unit a --keep-* or --random-* flag keeps; the finer fields are
# zeroed or randomized.
KEPT_YEAR = "year"


KEPT_MONTH = "month"


KEPT_DAY = "day"


# git_filter_repo Commit attributes the rewrite may replace.
COMMIT_FIELDS_NAME = ("author_name", "committer_name")


COMMIT_FIELDS_EMAIL = ("author_email", "committer_email")


COMMIT_FIELDS_DATE = ("author_date", "committer_date")


COMMIT_FIELDS = (*COMMIT_FIELDS_NAME, *COMMIT_FIELDS_EMAIL, *COMMIT_FIELDS_DATE)


SECONDS_PER_MINUTE = 60


MINUTES_PER_HOUR = 60


SECONDS_PER_HOUR = SECONDS_PER_MINUTE * MINUTES_PER_HOUR


# Added to a day's midnight: that day's 23:59:59.
LAST_SECOND_OF_DAY = timedelta(days=1, seconds=-1)


# New/backup branch names: "<branch><suffix><timestamp>".
BRANCH_SUFFIX_ANONYMIZED = "_anonymized_"


BRANCH_SUFFIX_BACKUP = "_backup_"


# Stands in for "<branch>" on a detached HEAD: "detached-<short hash>".
BRANCH_PREFIX_DETACHED = "detached-"


# Same range as bash's $RANDOM, which anon-git.sh uses for the same suffix.
BRANCH_RANDOM_RANGE = 32768


PREVIEW_SEPARATOR = "-" * 80


# Shows the --dry-run preview when $PAGER is unset or empty.
DEFAULT_PAGER = "cat"


TERMINAL_DEVICE = "/dev/tty"


# stdout and stderr, redirected around the in-process filter-repo run.
FDS_STANDARD_OUTPUT = (1, 2)


CONFIRM_PROMPT = "Continue? (y/N) "


CONFIRM_YES_KEYS = (b"y", b"Y")


# C0/C1 control characters except tab and newline, shown as \xNN: a cloned
# repo's commit metadata must not drive the terminal (escape sequences).
CONTROL_ESCAPES = {
    code: f"\\x{code:02x}" for code in (*range(0x20), *range(0x7F, 0xA0)) if chr(code) not in "\t\n"
}


# Marks hooks this tool generated, so install_hook can refresh them without
# clobbering a hook the user wrote. Same marker as the shell version.
HOOK_MARKER = "# Installed by anon-git --install-hook"


# rwxr-xr-x: git only runs executable hooks.
HOOK_FILE_MODE = 0o755


COMPLETION_FILES = {
    "bash": "anon-git.bash",
    "zsh": "_anon-git",
    "fish": "anon-git.fish",
}


# Printed by verbose_info for each option given as a CLI flag.
VERBOSE_FLAG_MESSAGES = {
    "KEEPUSER": "Not overwriting user/email.",
    "KEEPDATE": "Not overwriting date.",
    "KEEPYEAR": "Using commit date year (anonymizing only month, day, time and tz).",
    "KEEPMONTH": "Using commit date year and month (anonymizing only day, time and tz).",
    "KEEPDAY": "Using commit date year, month and day (anonymizing only time and tz).",
    "RANDOMTIME": "Randomizing time only (keeping commit date year, month and day), "
    "preserving relative commit order.",
    "RANDOMDAY": "Randomizing day and time (keeping commit date year and month), "
    "preserving relative commit order.",
    "RANDOMMONTH": "Randomizing month, day and time (keeping commit date year), "
    "preserving relative commit order.",
    "STRIPTIMEZONE": "Forcing timezone offset to UTC+0000 (date/time digits unchanged).",
}


ERROR_NOT_A_COMMIT = 'Error: Commit "{rev}" does not exist or is not a commit object.'
