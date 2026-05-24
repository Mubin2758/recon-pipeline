"""
subdomain.py — subdomain enumeration via amass, subfinder, and brute-force
"""

import subprocess
import threading
import socket
from pathlib import Path
from modules.utils import write_lines, verbose_print


def _run_subfinder(domain: str, out_file: Path, verbose: bool) -> list:
    """Run subfinder passive enumeration."""
    try:
        result = subprocess.run(
            ["subfinder", "-d", domain, "-silent", "-o", str(out_file)],
            capture_output=True, text=True, timeout=120
        )
        if out_file.exists():
            lines = [l.strip() for l in out_file.read_text().splitlines() if l.strip()]
            verbose_print(f"subfinder: {len(lines)} subdomains", verbose)
            return lines
    except (subprocess.TimeoutExpired, FileNotFoundError):
        verbose_print("subfinder: not available or timed out", verbose)
    return []


def _run_amass(domain: str, out_file: Path, passive: bool, verbose: bool) -> list:
    """Run amass enumeration."""
    try:
        cmd = ["amass", "enum", "-d", domain, "-o", str(out_file)]
        if passive:
            cmd.append("-passive")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if out_file.exists():
            lines = [l.strip() for l in out_file.read_text().splitlines() if l.strip()]
            verbose_print(f"amass: {len(lines)} subdomains", verbose)
            return lines
    except (subprocess.TimeoutExpired, FileNotFoundError):
        verbose_print("amass: not available or timed out", verbose)
    return []


def _bruteforce(domain: str, wordlist: str, verbose: bool) -> list:
    """DNS brute-force using a wordlist."""
    found = []
    lock = threading.Lock()

    wordlist_path = Path(wordlist)
    if not wordlist_path.exists():
        verbose_print(f"wordlist not found: {wordlist}", verbose)
        return []

    words = wordlist_path.read_text().splitlines()
    verbose_print(f"brute-forcing {len(words)} words against {domain}", verbose)

    def resolve(word):
        candidate = f"{word.strip()}.{domain}"
        try:
            socket.setdefaulttimeout(2)
            socket.gethostbyname(candidate)
            with lock:
                found.append(candidate)
        except (socket.gaierror, socket.timeout):
            pass

    threads = []
    for word in words:
        if not word.strip() or word.startswith("#"):
            continue
        t = threading.Thread(target=resolve, args=(word,), daemon=True)
        threads.append(t)
        t.start()
        # throttle: max 100 threads at once
        while sum(1 for t in threads if t.is_alive()) >= 100:
            pass

    for t in threads:
        t.join()

    verbose_print(f"brute-force: {len(found)} resolved", verbose)
    return found


def _crt_sh(domain: str, verbose: bool) -> list:
    """Query crt.sh for certificate transparency subdomains."""
    try:
        import urllib.request
        import json
        url = f"https://crt.sh/?q=%25.{domain}&output=json"
        req = urllib.request.Request(url, headers={"User-Agent": "recon-pipeline"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read())
        subs = set()
        for entry in data:
            names = entry.get("name_value", "")
            for name in names.splitlines():
                name = name.strip().lstrip("*.")
                if domain in name:
                    subs.add(name.lower())
        verbose_print(f"crt.sh: {len(subs)} subdomains", verbose)
        return list(subs)
    except Exception as e:
        verbose_print(f"crt.sh failed: {e}", verbose)
        return []


def _hackertarget(domain: str, verbose: bool) -> list:
    """Query HackerTarget API for subdomains."""
    try:
        import urllib.request
        url = f"https://api.hackertarget.com/hostsearch/?q={domain}"
        req = urllib.request.Request(url, headers={"User-Agent": "recon-pipeline"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            text = resp.read().decode()
        subs = []
        for line in text.splitlines():
            parts = line.split(",")
            if parts and domain in parts[0]:
                subs.append(parts[0].strip().lower())
        verbose_print(f"hackertarget: {len(subs)} subdomains", verbose)
        return subs
    except Exception as e:
        verbose_print(f"hackertarget failed: {e}", verbose)
        return []


def enumerate_subdomains(
    domain: str,
    wordlist: str,
    passive: bool,
    tools: dict,
    out_dir: Path,
    verbose: bool,
) -> list:
    """
    Run all subdomain enumeration sources and merge results.
    Returns deduplicated list of subdomains.
    """
    all_subs = set()
    all_subs.add(domain)  # always include root

    # passive API sources (no tools needed)
    all_subs.update(_crt_sh(domain, verbose))
    all_subs.update(_hackertarget(domain, verbose))

    # tool-based enumeration
    if tools.get("subfinder"):
        subs = _run_subfinder(domain, out_dir / "_subfinder.txt", verbose)
        all_subs.update(subs)

    if tools.get("amass"):
        subs = _run_amass(domain, out_dir / "_amass.txt", verbose, passive)
        all_subs.update(subs)

    # active brute-force (unless --passive)
    if not passive:
        brute = _bruteforce(domain, wordlist, verbose)
        all_subs.update(brute)

    # filter: only keep entries containing the target domain
    cleaned = sorted({s.strip().lower() for s in all_subs if domain in s and s.strip()})

    # save
    write_lines(out_dir / "subdomains.txt", cleaned)
    return cleaned
