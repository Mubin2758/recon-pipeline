"""
utils.py — shared helpers: banner, colors, timing
"""

import time

# ── ANSI colors ───────────────────────────────────────────────────────────────
RESET   = "\033[0m"
BOLD    = "\033[1m"
RED     = "\033[0;31m"
GREEN   = "\033[0;32m"
YELLOW  = "\033[0;33m"
CYAN    = "\033[0;36m"
GRAY    = "\033[0;90m"
BLUE    = "\033[0;34m"


def banner():
    print(f"""
{CYAN}{BOLD}
  ██████╗ ███████╗ ██████╗ ██████╗ ███╗   ██╗
  ██╔══██╗██╔════╝██╔════╝██╔═══██╗████╗  ██║
  ██████╔╝█████╗  ██║     ██║   ██║██╔██╗ ██║
  ██╔══██╗██╔══╝  ██║     ██║   ██║██║╚██╗██║
  ██║  ██║███████╗╚██████╗╚██████╔╝██║ ╚████║
  ╚═╝  ╚═╝╚══════╝ ╚═════╝ ╚═════╝ ╚═╝  ╚═══╝
  ██████╗ ██╗██████╗ ███████╗██╗     ██╗███╗   ██╗███████╗
  ██╔══██╗██║██╔══██╗██╔════╝██║     ██║████╗  ██║██╔════╝
  ██████╔╝██║██████╔╝█████╗  ██║     ██║██╔██╗ ██║█████╗
  ██╔═══╝ ██║██╔═══╝ ██╔══╝  ██║     ██║██║╚██╗██║██╔══╝
  ██║     ██║██║     ███████╗███████╗██║██║ ╚████║███████╗
  ╚═╝     ╚═╝╚═╝     ╚══════╝╚══════╝╚═╝╚═╝  ╚═══╝╚══════╝{RESET}

  {GRAY}automated recon pipeline | bug bounty & pentest{RESET}
  {GRAY}by Mubin Mujawar — use on authorized targets only{RESET}
""")


def status(msg: str):
    print(f"  {CYAN}[*]{RESET} {msg}")


def success(msg: str):
    print(f"  {GREEN}[+]{RESET} {msg}")


def error(msg: str):
    print(f"  {RED}[!]{RESET} {msg}")


def info(msg: str):
    print(f"  {YELLOW}[~]{RESET} {msg}")


def verbose_print(msg: str, verbose: bool):
    if verbose:
        print(f"  {GRAY}    {msg}{RESET}")


def elapsed(start: float) -> str:
    """Return human-readable elapsed time since start."""
    secs = time.time() - start
    if secs < 60:
        return f"{secs:.1f}s"
    mins = int(secs // 60)
    secs = int(secs % 60)
    return f"{mins}m {secs}s"


def write_lines(path, lines: list):
    """Write a list of strings to a file, one per line."""
    with open(path, "w") as f:
        f.write("\n".join(sorted(set(lines))) + "\n")


def read_lines(path) -> list:
    """Read non-empty lines from a file."""
    try:
        with open(path) as f:
            return [l.strip() for l in f if l.strip()]
    except FileNotFoundError:
        return []
