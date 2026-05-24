"""
report.py — generate a structured text summary of the recon run
"""

from datetime import datetime
from pathlib import Path


def generate_report(results: dict, out_dir: Path) -> Path:
    """Write a human-readable summary report."""

    domain = results["domain"]
    start = results.get("start_time", "unknown")
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    subdomains = results.get("subdomains", [])
    live_hosts = results.get("live_hosts", [])
    endpoints = results.get("endpoints", [])
    params = results.get("params", {})

    total_params = sum(len(v) for v in params.values())

    separator = "─" * 60

    lines = [
        "=" * 60,
        "  RECON-PIPELINE — SCAN REPORT",
        "=" * 60,
        f"  Target       : {domain}",
        f"  Scan started : {start}",
        f"  Report time  : {now}",
        f"  Output dir   : {out_dir}",
        "",
        separator,
        "  SUMMARY",
        separator,
        f"  Subdomains discovered  : {len(subdomains)}",
        f"  Live hosts             : {len(live_hosts)}",
        f"  Endpoints collected    : {len(endpoints)}",
        f"  Parameters flagged     : {total_params}",
        "",
    ]

    # parameter breakdown
    if params:
        lines.append(separator)
        lines.append("  PARAMETER CATEGORIES")
        lines.append(separator)
        for cat, urls in params.items():
            if urls:
                lines.append(f"  {cat:<22} {len(urls):>5} URLs")
        lines.append("")

    # subdomains section
    if subdomains:
        lines.append(separator)
        lines.append(f"  SUBDOMAINS ({len(subdomains)})")
        lines.append(separator)
        for s in sorted(subdomains):
            lines.append(f"  {s}")
        lines.append("")

    # live hosts section
    if live_hosts:
        lines.append(separator)
        lines.append(f"  LIVE HOSTS ({len(live_hosts)})")
        lines.append(separator)
        for h in live_hosts:
            lines.append(f"  {h}")
        lines.append("")

    # top endpoints (first 50)
    if endpoints:
        lines.append(separator)
        lines.append(f"  ENDPOINTS (top 50 of {len(endpoints)})")
        lines.append(separator)
        for e in endpoints[:50]:
            lines.append(f"  {e}")
        if len(endpoints) > 50:
            lines.append(f"  ... and {len(endpoints) - 50} more — see endpoints.txt")
        lines.append("")

    # interesting findings
    interesting = []
    for cat in ("ssrf", "rce", "lfi", "upload", "api_keys"):
        for url in params.get(cat, [])[:5]:
            interesting.append(f"  [{cat.upper()}] {url}")

    if interesting:
        lines.append(separator)
        lines.append("  HIGH-INTEREST FINDINGS")
        lines.append(separator)
        lines.extend(interesting)
        lines.append("")

    # next steps
    lines += [
        separator,
        "  RECOMMENDED NEXT STEPS",
        separator,
        "  1. Review live_hosts.txt for interesting services",
        "  2. Test XSS candidates in params/xss.txt",
        "  3. Test SQLi candidates in params/sqli.txt",
        "  4. Manually verify SSRF / LFI / RCE parameters",
        "  5. Check interesting extensions (json, bak, sql, env)",
        "  6. Look for exposed API endpoints and keys",
        "",
        separator,
        "  built with recon-pipeline — authorized testing only",
        "=" * 60,
        "",
    ]

    report_path = out_dir / "summary.txt"
    report_path.write_text("\n".join(lines))
    return report_path
