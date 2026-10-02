"""Terminal I/O: single-key prompt, pager."""

import os
import subprocess
import sys
import termios
import tty

from anon_git.constants import DEFAULT_PAGER, TERMINAL_DEVICE


# Asks on the controlling terminal, not stdin: under xargs stdin is
# /dev/null. Returns the key as bytes; raises OSError without a terminal.
def read_terminal_key(prompt):
    with open(TERMINAL_DEVICE, "r+b", buffering=0) as terminal:
        terminal.write(prompt.encode())
        saved = termios.tcgetattr(terminal)
        single_key = list(saved)
        single_key[tty.LFLAG] &= ~termios.ICANON
        termios.tcsetattr(terminal, termios.TCSANOW, single_key)
        try:
            return terminal.read(1)
        finally:
            termios.tcsetattr(terminal, termios.TCSANOW, saved)


# Through sh, like git, so PAGER may carry arguments ("less -R").
def show_in_pager(text):
    sys.stdout.flush()
    subprocess.run(["sh", "-c", os.environ.get("PAGER") or DEFAULT_PAGER], input=text, text=True)
