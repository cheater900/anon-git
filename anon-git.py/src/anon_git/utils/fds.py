"""File-descriptor redirection that also catches child-process output."""

import os
import sys
from contextlib import contextmanager

from anon_git.constants import FDS_STANDARD_OUTPUT


# Points fds 1/2 at target for the block, so subprocesses spawned inside it
# write there too (sys.stdout swapping would miss them).
@contextmanager
def standard_output_redirected_to(target):
    sys.stdout.flush()
    sys.stderr.flush()
    saved = [os.dup(fd) for fd in FDS_STANDARD_OUTPUT]
    for fd in FDS_STANDARD_OUTPUT:
        os.dup2(target.fileno(), fd)
    try:
        yield
    finally:
        sys.stdout.flush()
        sys.stderr.flush()
        for fd, saved_fd in zip(FDS_STANDARD_OUTPUT, saved, strict=True):
            os.dup2(saved_fd, fd)
            os.close(saved_fd)
