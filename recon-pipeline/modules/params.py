"""
params.py — parameter extraction and vulnerability pattern matching
"""

import re
import subprocess
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from modules.utils import verbose_print

# ── GF-compatible patterns ────────────────────────────────────────────────────
PATTERNS = {
    "xss": [
        r"[?&](q|s|search|query|keyword|term|name|input|text|comment|message|data|value|content|html|src|href)=",
    ],
    "sqli": [
        r"[?&](id|user|username|uid|pid|cid|tid|rid|ref|page|cat|category|sort|order|limit|offset|num|number|year|month|day|item|product|article|post|table|field|col|column|select|where|from|join|update|insert|delete|drop)=",
    ],
    "ssrf": [
        r"[?&](url|uri|path|dest|destination|redirect|next|return|return_to|redir|location|target|host|proxy|callback|load|fetch|remote|link|href|src|source|file|document|domain)=",
    ],
    "redirect": [
        r"[?&](redirect|redir|return|return_to|next|url|link|goto|target|location|forward|dest|destination|continue|r|to|from)=",
    ],
    "lfi": [
        r"[?&](file|document|folder|root|path|pg|style|pdf|template|php_path|doc|page|name|cat|dir|action|board|date|detail|download|prefix|include|inc|locate|show|site|type|view|content|layout|mod|conf)=",
    ],
    "rce": [
        r"[?&](cmd|exec|command|execute|ping|query|jump|code|reg|do|func|arg|option|load|process|step|read|function|req|feature|exe|module|payload|run|print)=",
    ],
    "upload": [
        r"[?&](file|upload|image|img|photo|attachment|doc|document|media|avatar|picture)=",
        r"\.(php|asp|aspx|jsp|cfm|cgi|pl|py|rb|sh|bash|exe|dll)\b",
    ],
    "interesting_ext": [
        r"\.(json|xml|yaml|yml|bak|backup|old|orig|swp|log|sql|db|conf|config|env|ini|cfg)(\?|$)",
    ],
    "api_keys": [
        r"[?&](api_key|apikey|api_token|access_token|auth_token|token|secret|key|client_id|client_secret|app_key|app_secret)=",
    ],
}


def _extract_params_from_url(url: str) -> dict:
    """Extract all query parameters from a URL."""
    try:
        parsed = urlparse(url)
        params = parse_qs(parsed.query)
        return {k: v[0] if len(v) == 1 else v for k, v in params.items()}
    except Exception:
        return {}


def _match_patterns(url: str) -> dict:
    """Match a URL against all vulnerability patterns."""
    matched = {}
    for category, patterns in PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, url, re.IGNORECASE):
                matched.setdefault(category, []).append(url)
                break  # one match per category per URL is enough
    return matched


def _run_gf(endpoints_file: Path, pattern: str, verbose: bool) -> list:
    """Run gf tool for pattern matching."""
    try:
        result = subprocess.run(
            ["gf", pattern],
            stdin=open(endpoints_file),
            capture_output=True, text=True, timeout=30
        )
        lines = [l.strip() for l in result.stdout.splitlines() if l.strip()]
        verbose_print(f"gf {pattern}: {len(lines)} matches", verbose)
        return lines
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return []


def extract_params(
    endpoints: list,
    tools: dict,
    out_dir: Path,
    verbose: bool,
) -> dict:
    """
    Classify endpoints by vulnerability pattern.
    Returns dict: {category: [urls]}
    """
    categorized = {cat: [] for cat in PATTERNS}
    categorized["all_params"] = []

    for url in endpoints:
        # extract raw params
        params = _extract_params_from_url(url)
        if params:
            categorized["all_params"].append(url)

        # pattern match
        matches = _match_patterns(url)
        for cat, urls in matches.items():
            categorized.setdefault(cat, []).extend(urls)

    # deduplicate
    for cat in categorized:
        categorized[cat] = sorted(set(categorized[cat]))

    # optionally enhance with gf tool
    if tools.get("gf"):
        endpoints_file = out_dir / "endpoints.txt"
        if endpoints_file.exists():
            for pattern in ["xss", "sqli", "ssrf", "redirect", "lfi"]:
                gf_results = _run_gf(endpoints_file, pattern, verbose)
                existing = set(categorized.get(pattern, []))
                existing.update(gf_results)
                categorized[pattern] = sorted(existing)

    # write per-category files
    params_dir = out_dir / "params"
    params_dir.mkdir(exist_ok=True)

    for cat, urls in categorized.items():
        if urls:
            out_file = params_dir / f"{cat}.txt"
            out_file.write_text("\n".join(urls) + "\n")

    # write master params.txt
    all_flagged = sorted(set(u for urls in categorized.values() for u in urls))
    (out_dir / "params.txt").write_text("\n".join(all_flagged) + "\n")

    # summary by category
    summary_lines = []
    for cat, urls in categorized.items():
        if urls:
            summary_lines.append(f"  {cat:<20} {len(urls)} URLs")
    if summary_lines:
        verbose_print("parameter categories:\n" + "\n".join(summary_lines), verbose)

    return categorized
