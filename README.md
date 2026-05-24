<div align="center">

# 🔍 recon-pipeline

**Automated reconnaissance pipeline for bug bounty and penetration testing**

![Python](https://img.shields.io/badge/Python-3.10+-blue?style=flat-square&logo=python&logoColor=white)
![Shell](https://img.shields.io/badge/Shell-Bash-green?style=flat-square&logo=gnu-bash&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)
![Status](https://img.shields.io/badge/Status-Active-brightgreen?style=flat-square)

*Takes a target domain → outputs subdomains, live hosts, endpoints, and parameters — ready to test.*

</div>

---

## what it does

A modular recon pipeline that automates the passive and active reconnaissance phase of a bug bounty or pentest engagement.

```
target.com
    │
    ├── subdomain enumeration     → subdomains.txt
    ├── live host checking        → live_hosts.txt
    ├── endpoint discovery        → endpoints.txt
    ├── parameter extraction      → params.txt
    └── final report              → summary.txt
```

**Built for:** bug bounty hunters, penetration testers, and security researchers working on authorized targets only.

---

## features

- subdomain enumeration via `amass`, `subfinder`, `crt.sh`, and DNS brute-force
- live host filtering with `httpx` (checks HTTP/HTTPS, captures status codes and titles)
- historical endpoint discovery via Wayback CDX API, `waybackurls`, and `gau`
- parameter extraction with 9 vulnerability categories: `xss`, `sqli`, `ssrf`, `lfi`, `rce`, `redirect`, `upload`, `api_keys`, `interesting_ext`
- graceful fallback — works even without external tools installed (uses API sources)
- structured output per target with timestamp
- single command execution — just pass the domain

---

## demo

```bash
$ python3 recon.py -d hackerone.com

  [*] enumerating subdomains...        → 47 found
  [+] subdomains found: 47  [12.3s]
  [*] checking live hosts...
  [+] live hosts: 31  [8.1s]
  [*] discovering endpoints...
  [+] endpoints collected: 412  [22.4s]
  [*] extracting parameters...
  [+] parameters flagged: 89  [1.2s]
  [*] generating report...
  [+] report saved → reports/report_hackerone_com_2025-05-17/summary.txt

  [+] done in 4m 32s
```

---

## installation

```bash
# clone the repo
git clone https://github.com/Mubin2758/recon-pipeline.git
cd recon-pipeline

# install python dependencies
pip install -r requirements.txt

# install required external tools
chmod +x install_tools.sh
./install_tools.sh
```

> **note:** `install_tools.sh` installs amass, subfinder, httpx, waybackurls, gau, and gf automatically on Debian/Ubuntu/Kali systems.

---

## usage

```bash
# basic scan
python3 recon.py -d target.com

# with custom wordlist
python3 recon.py -d target.com -w wordlists/custom.txt

# passive only (no active brute-force)
python3 recon.py -d target.com --passive

# output to specific folder
python3 recon.py -d target.com -o ./my_reports

# verbose mode
python3 recon.py -d target.com -v

# skip specific phases
python3 recon.py -d target.com --skip-subdomains --skip-probe
```

### flags

| flag | description | default |
|------|-------------|---------|
| `-d` | target domain (required) | — |
| `-w` | custom subdomain wordlist | `wordlists/common.txt` |
| `--passive` | passive recon only (no brute-force) | off |
| `-o` | output directory | `./reports/` |
| `-t` | threads for httpx | 50 |
| `--skip-subdomains` | skip subdomain enumeration | off |
| `--skip-probe` | skip live host probing | off |
| `--skip-endpoints` | skip endpoint discovery | off |
| `--skip-params` | skip parameter extraction | off |
| `-v` | verbose output | off |

---

## output structure

```
reports/
└── report_target_com_2025-05-17/
    ├── subdomains.txt        # all discovered subdomains
    ├── live_hosts.txt        # alive hosts with status codes
    ├── endpoints.txt         # all collected URLs
    ├── params.txt            # all flagged URLs
    ├── params/
    │   ├── xss.txt           # XSS candidates
    │   ├── sqli.txt          # SQLi candidates
    │   ├── ssrf.txt          # SSRF candidates
    │   ├── lfi.txt           # LFI candidates
    │   ├── rce.txt           # RCE candidates
    │   ├── redirect.txt      # open redirect candidates
    │   ├── upload.txt        # file upload endpoints
    │   ├── api_keys.txt      # exposed API key parameters
    │   └── interesting_ext.txt  # backup/config files
    └── summary.txt           # full run summary + next steps
```

---

## tool dependencies

| tool | purpose | install |
|------|---------|---------|
| [amass](https://github.com/owasp-amass/amass) | subdomain enumeration | `apt install amass` |
| [subfinder](https://github.com/projectdiscovery/subfinder) | passive subdomain discovery | `go install` |
| [httpx](https://github.com/projectdiscovery/httpx) | live host probing | `go install` |
| [waybackurls](https://github.com/tomnomnom/waybackurls) | historical URL discovery | `go install` |
| [gau](https://github.com/lc/gau) | URL fetching (multiple sources) | `go install` |
| [gf](https://github.com/tomnomnom/gf) | parameter pattern matching | `go install` |

> all tools are installed automatically by `./install_tools.sh`

---

## project structure

```
recon-pipeline/
├── recon.py              # main entry point
├── modules/
│   ├── subdomain.py      # subdomain enumeration logic
│   ├── probe.py          # live host checking
│   ├── endpoints.py      # URL collection
│   ├── params.py         # parameter extraction & pattern matching
│   ├── report.py         # report generation
│   └── utils.py          # shared helpers, colors, banner
├── wordlists/
│   └── common.txt        # 200+ subdomain wordlist
├── install_tools.sh      # dependency installer
├── requirements.txt      # python dependencies
└── README.md
```

---

## legal disclaimer

> this tool is built for **authorized security testing only**. only run against targets you have explicit permission to test — such as your own systems, lab environments, or programs where you are an authorized participant (bug bounty programs, CTFs, pentest engagements with signed scope).
>
> unauthorized use against systems you do not have permission to test is illegal and unethical. the author takes no responsibility for misuse.

---

## author

**Mubin Mujawar**
- cybersecurity student · B.E. engineering (Sem 2)
- diploma in cybersecurity with AI — ASD Academy (ASDN Cybernetics Inc)
- 📍 Satara, Maharashtra

[![GitHub](https://img.shields.io/badge/GitHub-Mubin2758-black?style=flat-square&logo=github)](https://github.com/Mubin2758)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-connect-blue?style=flat-square&logo=linkedin)](https://linkedin.com/in/mubinmujawar)

---

<div align="center">
<sub>built for learning, bug bounty, and the community. use responsibly.</sub>
</div>
