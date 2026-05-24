"""
probe.py — live host checking via httpx or fallback HTTP requests
"""

import subprocess
import threading
import urllib.request
import urllib.error
from pathlib import Path
from modules.utils import write_lines, verbose_print


def _httpx_probe(hosts: list, threads: int, out_file: Path, verbose: bool) -> list:
    """Use httpx to probe for live hosts."""
    import tempfile, os

    # write hosts to temp input file
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        f.write("\n".join(hosts))
        tmp = f.name

    try:
        result = subprocess.run(
            [
                "httpx", "-l", tmp,
                "-silent",
                "-status-code",
                "-title",
                "-o", str(out_file),
                "-threads", str(threads),
            ],
            capture_output=True, text=True, timeout=300
        )
        if out_file.exists():
            lines = [l.strip() for l in out_file.read_text().splitlines() if l.strip()]
            verbose_print(f"httpx: {len(lines)} live hosts", verbose)
            return lines
    except (subprocess.TimeoutExpired, FileNotFoundError):
        verbose_print("httpx not available — using fallback prober", verbose)
    finally:
        os.unlink(tmp)
    return []


def _fallback_probe(hosts: list, verbose: bool) -> list:
    """Pure-Python HTTP prober fallback when httpx is not installed."""
    live = []
    lock = threading.Lock()

    def probe(host):
        for scheme in ("https", "http"):
            url = f"{scheme}://{host}"
            try:
                req = urllib.request.Request(
                    url,
                    headers={"User-Agent": "Mozilla/5.0 (recon-pipeline)"},
                )
                with urllib.request.urlopen(req, timeout=5) as resp:
                    code = resp.status
                    with lock:
                        live.append(f"{url} [{code}]")
                    return
            except urllib.error.HTTPError as e:
                with lock:
                    live.append(f"{url} [{e.code}]")
                return
            except Exception:
                continue

    threads = []
    for host in hosts:
        t = threading.Thread(target=probe, args=(host,), daemon=True)
        threads.append(t)
        t.start()
        while sum(1 for t in threads if t.is_alive()) >= 80:
            pass

    for t in threads:
        t.join()

    verbose_print(f"fallback prober: {len(live)} live hosts", verbose)
    return live


def check_live_hosts(
    hosts: list,
    threads: int,
    tools: dict,
    out_dir: Path,
    verbose: bool,
) -> list:
    """
    Probe hosts for HTTP/HTTPS. Returns list of live host strings.
    """
    out_file = out_dir / "live_hosts.txt"

    if tools.get("httpx"):
        live = _httpx_probe(hosts, threads, out_file, verbose)
    else:
        live = _fallback_probe(hosts, verbose)
        write_lines(out_file, live)

    return live
