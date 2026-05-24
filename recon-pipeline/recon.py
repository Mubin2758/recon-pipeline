#!/usr/bin/env python3
"""
recon-pipeline — Automated reconnaissance for bug bounty & pentesting
Author: Mubin Mujawar
"""

import argparse
import os
import sys
import time
from datetime import datetime
from pathlib import Path

from modules.subdomain import enumerate_subdomains
from modules.probe import check_live_hosts
from modules.endpoints import collect_endpoints
from modules.params import extract_params
from modules.report import generate_report
from modules.utils import banner, status, success, error, info, elapsed


def parse_args():
    parser = argparse.ArgumentParser(
        description="recon-pipeline: automated recon for bug bounty & pentest",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("-d", "--domain", required=True, help="Target domain (e.g. target.com)")
    parser.add_argument("-w", "--wordlist", default="wordlists/common.txt", help="Subdomain wordlist (default: wordlists/common.txt)")
    parser.add_argument("--passive", action="store_true", help="Passive recon only — no brute-force")
    parser.add_argument("-o", "--output", default="./reports", help="Output directory (default: ./reports)")
    parser.add_argument("-t", "--threads", type=int, default=50, help="Threads for httpx (default: 50)")
    parser.add_argument("--skip-subdomains", action="store_true", help="Skip subdomain enumeration")
    parser.add_argument("--skip-probe", action="store_true", help="Skip live host probing")
    parser.add_argument("--skip-endpoints", action="store_true", help="Skip endpoint discovery")
    parser.add_argument("--skip-params", action="store_true", help="Skip parameter extraction")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    return parser.parse_args()


def check_tools():
    """Check which tools are available."""
    import shutil
    tools = {
        "amass": False,
        "subfinder": False,
        "httpx": False,
        "waybackurls": False,
        "gau": False,
        "gf": False,
    }
    for tool in tools:
        tools[tool] = shutil.which(tool) is not None
    return tools


def setup_output_dir(domain: str, output_base: str) -> Path:
    """Create timestamped output directory for this target."""
    safe_domain = domain.replace(".", "_").replace("*", "wildcard")
    date_str = datetime.now().strftime("%Y-%m-%d")
    run_dir = Path(output_base) / f"report_{safe_domain}_{date_str}"
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir


def main():
    banner()
    args = parse_args()

    domain = args.domain.strip().lower().removeprefix("http://").removeprefix("https://").rstrip("/")

    print(f"\n  target  : \033[1;32m{domain}\033[0m")
    print(f"  mode    : {'passive only' if args.passive else 'passive + active'}")
    print(f"  threads : {args.threads}")
    print(f"  output  : {args.output}\n")

    # check tool availability
    available_tools = check_tools()
    missing = [t for t, ok in available_tools.items() if not ok]
    if missing:
        info(f"missing tools (will use fallbacks): {', '.join(missing)}")
        info("run ./install_tools.sh to install all dependencies\n")

    run_start = time.time()
    out_dir = setup_output_dir(domain, args.output)

    results = {
        "domain": domain,
        "start_time": datetime.now().isoformat(),
        "output_dir": str(out_dir),
        "subdomains": [],
        "live_hosts": [],
        "endpoints": [],
        "params": {},
    }

    # ── SUBDOMAIN ENUMERATION ─────────────────────────────────────────────────
    if not args.skip_subdomains:
        step_start = time.time()
        status("enumerating subdomains...")
        subdomains = enumerate_subdomains(
            domain=domain,
            wordlist=args.wordlist,
            passive=args.passive,
            tools=available_tools,
            out_dir=out_dir,
            verbose=args.verbose,
        )
        results["subdomains"] = subdomains
        success(f"subdomains found: {len(subdomains)}  [{elapsed(step_start)}]")
    else:
        sub_file = out_dir / "subdomains.txt"
        if sub_file.exists():
            results["subdomains"] = sub_file.read_text().splitlines()
            info(f"loaded {len(results['subdomains'])} subdomains from existing file")

    # ── LIVE HOST PROBING ─────────────────────────────────────────────────────
    if not args.skip_probe and results["subdomains"]:
        step_start = time.time()
        status("checking live hosts...")
        live = check_live_hosts(
            hosts=results["subdomains"],
            threads=args.threads,
            tools=available_tools,
            out_dir=out_dir,
            verbose=args.verbose,
        )
        results["live_hosts"] = live
        success(f"live hosts: {len(live)}  [{elapsed(step_start)}]")
    elif not results["subdomains"]:
        info("no subdomains to probe — skipping live host check")

    # ── ENDPOINT DISCOVERY ────────────────────────────────────────────────────
    if not args.skip_endpoints:
        step_start = time.time()
        status("discovering endpoints...")
        targets = results["live_hosts"] if results["live_hosts"] else [domain]
        endpoints = collect_endpoints(
            domain=domain,
            hosts=targets,
            tools=available_tools,
            out_dir=out_dir,
            verbose=args.verbose,
        )
        results["endpoints"] = endpoints
        success(f"endpoints collected: {len(endpoints)}  [{elapsed(step_start)}]")

    # ── PARAMETER EXTRACTION ──────────────────────────────────────────────────
    if not args.skip_params and results["endpoints"]:
        step_start = time.time()
        status("extracting parameters...")
        params = extract_params(
            endpoints=results["endpoints"],
            tools=available_tools,
            out_dir=out_dir,
            verbose=args.verbose,
        )
        results["params"] = params
        total_params = sum(len(v) for v in params.values())
        success(f"parameters flagged: {total_params}  [{elapsed(step_start)}]")

    # ── REPORT GENERATION ─────────────────────────────────────────────────────
    status("generating report...")
    report_path = generate_report(results=results, out_dir=out_dir)
    success(f"report saved → {report_path}")

    total_time = elapsed(run_start)
    print(f"\n\033[1;32m[+] done in {total_time}\033[0m\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        error("interrupted by user")
        sys.exit(1)
