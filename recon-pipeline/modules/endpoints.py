"""
endpoints.py — URL/endpoint collection via waybackurls, gau, and common-path crawl
"""

import subprocess
import urllib.request
import urllib.parse
import json
from pathlib import Path
from modules.utils import write_lines, verbose_print

# Common paths to try when no tools are available
COMMON_PATHS = [
    "/", "/robots.txt", "/sitemap.xml", "/sitemap_index.xml",
    "/api", "/api/v1", "/api/v2", "/graphql", "/swagger",
    "/swagger.json", "/openapi.json", "/docs", "/admin",
    "/.well-known/security.txt", "/security.txt",
    "/wp-admin", "/wp-login.php", "/wp-json/wp/v2",
    "/login", "/logout", "/register", "/signup",
    "/dashboard", "/panel", "/console",
    "/config", "/config.json", "/env", "/.env",
    "/backup", "/backup.zip", "/db.sql",
    "/server-status", "/server-info",
    "/phpinfo.php", "/info.php",
    "/health", "/status", "/metrics", "/ping",
    "/api/users", "/api/admin", "/api/config",
    "/assets", "/static", "/js", "/css", "/images",
    "/upload", "/uploads", "/files",
]


def _waybackurls(domain: str, verbose: bool) -> list:
    """Fetch historical URLs from the Wayback Machine CDX API."""
    try:
        url = (
            f"https://web.archive.org/cdx/search/cdx"
            f"?url=*.{domain}/*&output=json&fl=original&collapse=urlkey&limit=5000"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "recon-pipeline"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read())
        # first row is header
        urls = [row[0] for row in data[1:] if row]
        verbose_print(f"wayback CDX: {len(urls)} URLs", verbose)
        return urls
    except Exception as e:
        verbose_print(f"wayback CDX failed: {e}", verbose)
        return []


def _run_waybackurls_tool(domain: str, verbose: bool) -> list:
    """Use the waybackurls CLI tool."""
    try:
        result = subprocess.run(
            ["waybackurls", domain],
            capture_output=True, text=True, timeout=120
        )
        urls = [l.strip() for l in result.stdout.splitlines() if l.strip()]
        verbose_print(f"waybackurls tool: {len(urls)} URLs", verbose)
        return urls
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return []


def _run_gau(domain: str, verbose: bool) -> list:
    """Use the gau CLI tool."""
    try:
        result = subprocess.run(
            ["gau", "--subs", domain],
            capture_output=True, text=True, timeout=120
        )
        urls = [l.strip() for l in result.stdout.splitlines() if l.strip()]
        verbose_print(f"gau: {len(urls)} URLs", verbose)
        return urls
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return []


def _commoncrawl(domain: str, verbose: bool) -> list:
    """Fetch URLs from Common Crawl index."""
    try:
        url = f"https://index.commoncrawl.org/CC-MAIN-2024-10-index?url=*.{domain}&output=json&limit=2000"
        req = urllib.request.Request(url, headers={"User-Agent": "recon-pipeline"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            lines = resp.read().decode().splitlines()
        urls = []
        for line in lines:
            try:
                obj = json.loads(line)
                if "url" in obj:
                    urls.append(obj["url"])
            except json.JSONDecodeError:
                continue
        verbose_print(f"commoncrawl: {len(urls)} URLs", verbose)
        return urls
    except Exception as e:
        verbose_print(f"commoncrawl failed: {e}", verbose)
        return []


def _path_probe(hosts: list, verbose: bool) -> list:
    """Quick probe of common paths on live hosts."""
    import threading
    found = []
    lock = threading.Lock()

    def check(host, path):
        # strip status code part if host came from httpx output
        base = host.split(" ")[0].rstrip("/")
        if not base.startswith("http"):
            base = f"https://{base}"
        url = base + path
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0 (recon-pipeline)"},
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                if resp.status < 404:
                    with lock:
                        found.append(url)
        except urllib.error.HTTPError as e:
            if e.code not in (404, 429):
                with lock:
                    found.append(url)
        except Exception:
            pass

    threads = []
    sample_hosts = hosts[:10]  # limit to first 10 hosts for path probing
    for host in sample_hosts:
        for path in COMMON_PATHS:
            t = threading.Thread(target=check, args=(host, path), daemon=True)
            threads.append(t)
            t.start()
            while sum(1 for t in threads if t.is_alive()) >= 50:
                pass

    for t in threads:
        t.join()

    verbose_print(f"path probe: {len(found)} URLs", verbose)
    return found


def collect_endpoints(
    domain: str,
    hosts: list,
    tools: dict,
    out_dir: Path,
    verbose: bool,
) -> list:
    """
    Collect URLs from multiple sources. Returns deduplicated list.
    """
    all_urls = set()

    # always try Wayback CDX API (no tool needed)
    all_urls.update(_waybackurls(domain, verbose))

    # try commoncrawl
    all_urls.update(_commoncrawl(domain, verbose))

    # tool-based
    if tools.get("waybackurls"):
        all_urls.update(_run_waybackurls_tool(domain, verbose))

    if tools.get("gau"):
        all_urls.update(_run_gau(domain, verbose))

    # path probing on live hosts
    if hosts:
        all_urls.update(_path_probe(hosts, verbose))

    # filter: keep only URLs related to target domain
    cleaned = sorted({
        u.strip() for u in all_urls
        if domain in u and u.startswith("http")
    })

    write_lines(out_dir / "endpoints.txt", cleaned)
    return cleaned
