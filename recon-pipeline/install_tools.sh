#!/usr/bin/env bash
# install_tools.sh — install recon-pipeline external dependencies
# Supports Debian/Ubuntu. Tested on Kali Linux, Ubuntu 22.04+

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
CYAN='\033[0;36m'
RESET='\033[0m'

info()    { echo -e "${CYAN}[*]${RESET} $1"; }
success() { echo -e "${GREEN}[+]${RESET} $1"; }
warn()    { echo -e "${YELLOW}[~]${RESET} $1"; }
error()   { echo -e "${RED}[!]${RESET} $1"; }

echo ""
echo -e "${CYAN}  recon-pipeline — tool installer${RESET}"
echo -e "${CYAN}  ================================${RESET}"
echo ""

# ── check OS ──────────────────────────────────────────────────────────────────
if ! command -v apt &>/dev/null; then
    warn "apt not found. This script targets Debian/Ubuntu."
    warn "Please install tools manually: amass, subfinder, httpx, waybackurls, gau, gf"
    exit 1
fi

# ── system packages ───────────────────────────────────────────────────────────
info "updating package index..."
sudo apt-get update -qq

info "installing system dependencies..."
sudo apt-get install -y -qq golang-go python3 python3-pip curl wget unzip git 2>/dev/null || true

# ensure GOPATH is set
export GOPATH="${HOME}/go"
export PATH="${PATH}:${GOPATH}/bin"

if ! grep -q 'GOPATH' ~/.bashrc 2>/dev/null; then
    echo 'export GOPATH="$HOME/go"' >> ~/.bashrc
    echo 'export PATH="$PATH:$GOPATH/bin"' >> ~/.bashrc
fi

# ── amass ─────────────────────────────────────────────────────────────────────
info "installing amass..."
if command -v amass &>/dev/null; then
    success "amass already installed: $(amass -version 2>&1 | head -1)"
else
    sudo apt-get install -y -qq amass 2>/dev/null || {
        warn "apt install failed, trying snap..."
        sudo snap install amass 2>/dev/null || error "amass installation failed — install manually"
    }
    command -v amass &>/dev/null && success "amass installed" || error "amass not found after install"
fi

# ── subfinder ─────────────────────────────────────────────────────────────────
info "installing subfinder..."
if command -v subfinder &>/dev/null; then
    success "subfinder already installed"
else
    go install -v github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest 2>/dev/null && \
        success "subfinder installed" || error "subfinder installation failed"
fi

# ── httpx ─────────────────────────────────────────────────────────────────────
info "installing httpx..."
if command -v httpx &>/dev/null; then
    success "httpx already installed"
else
    go install -v github.com/projectdiscovery/httpx/cmd/httpx@latest 2>/dev/null && \
        success "httpx installed" || error "httpx installation failed"
fi

# ── waybackurls ───────────────────────────────────────────────────────────────
info "installing waybackurls..."
if command -v waybackurls &>/dev/null; then
    success "waybackurls already installed"
else
    go install github.com/tomnomnom/waybackurls@latest 2>/dev/null && \
        success "waybackurls installed" || error "waybackurls installation failed"
fi

# ── gau ───────────────────────────────────────────────────────────────────────
info "installing gau..."
if command -v gau &>/dev/null; then
    success "gau already installed"
else
    go install github.com/lc/gau/v2/cmd/gau@latest 2>/dev/null && \
        success "gau installed" || error "gau installation failed"
fi

# ── gf ────────────────────────────────────────────────────────────────────────
info "installing gf..."
if command -v gf &>/dev/null; then
    success "gf already installed"
else
    go install github.com/tomnomnom/gf@latest 2>/dev/null && \
        success "gf installed" || error "gf installation failed"
fi

# ── gf patterns ───────────────────────────────────────────────────────────────
info "installing gf patterns..."
GF_PATTERNS_DIR="${HOME}/.gf"
mkdir -p "${GF_PATTERNS_DIR}"

if [ ! -d "/tmp/gf-patterns" ]; then
    git clone --quiet https://github.com/1ndianl33t/Gf-Patterns /tmp/gf-patterns 2>/dev/null && \
        cp /tmp/gf-patterns/*.json "${GF_PATTERNS_DIR}/" && \
        success "gf patterns installed" || warn "gf patterns install failed (non-critical)"
fi

# ── Python deps ───────────────────────────────────────────────────────────────
info "installing Python dependencies..."
pip3 install -r requirements.txt --quiet 2>/dev/null && \
    success "Python dependencies installed" || error "pip install failed"

# ── verification ──────────────────────────────────────────────────────────────
echo ""
echo -e "${CYAN}  Tool verification:${RESET}"
for tool in amass subfinder httpx waybackurls gau gf; do
    if command -v "$tool" &>/dev/null; then
        echo -e "  ${GREEN}✓${RESET} $tool"
    else
        echo -e "  ${RED}✗${RESET} $tool (not found — may need: source ~/.bashrc)"
    fi
done

echo ""
success "installation complete!"
echo ""
echo -e "  Run: ${CYAN}source ~/.bashrc${RESET} to update PATH"
echo -e "  Then: ${CYAN}python3 recon.py -d target.com${RESET}"
echo ""
