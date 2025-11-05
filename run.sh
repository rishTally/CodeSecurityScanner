#!/bin/bash

# Security Scanner Web App - Quick Setup Script

echo "╔════════════════════════════════════════════════════════╗"
echo "║  Security Code Scanner - Setup & Run                  ║"
echo "╚════════════════════════════════════════════════════════╝"
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if running on macOS
if [[ "$OSTYPE" != "darwin"* ]]; then
    echo -e "${YELLOW}⚠️  This script is optimized for macOS. Adjust package managers for your OS.${NC}"
fi

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check Python
echo "🔍 Checking Python..."
if command_exists python3; then
    echo -e "${GREEN}✅ Python found: $(python3 --version)${NC}"
else
    echo -e "${RED}❌ Python 3 not found. Please install Python 3.8+${NC}"
    exit 1
fi

# Check/Install pip packages
echo ""
echo "📦 Installing Python dependencies..."
pip3 install -r requirements.txt

# Check scanning tools
echo ""
echo "🔍 Checking security scanning tools..."

MISSING_TOOLS=()

if command_exists semgrep; then
    echo -e "${GREEN}✅ Semgrep found${NC}"
else
    echo -e "${YELLOW}⚠️  Semgrep not found${NC}"
    MISSING_TOOLS+=("semgrep")
fi

if command_exists trivy; then
    echo -e "${GREEN}✅ Trivy found${NC}"
else
    echo -e "${YELLOW}⚠️  Trivy not found${NC}"
    MISSING_TOOLS+=("trivy")
fi

if command_exists osv-scanner; then
    echo -e "${GREEN}✅ OSV Scanner found${NC}"
else
    echo -e "${YELLOW}⚠️  OSV Scanner not found${NC}"
    MISSING_TOOLS+=("osv-scanner")
fi

if command_exists dependency-check; then
    echo -e "${GREEN}✅ OWASP Dependency-Check found${NC}"
else
    echo -e "${YELLOW}⚠️  Dependency-Check not found${NC}"
    MISSING_TOOLS+=("dependency-check")
fi

if command_exists dotnet; then
    echo -e "${GREEN}✅ .NET SDK found${NC}"
else
    echo -e "${YELLOW}⚠️  .NET SDK not found${NC}"
    MISSING_TOOLS+=("dotnet")
fi

# Install missing tools
if [ ${#MISSING_TOOLS[@]} -gt 0 ]; then
    echo ""
    echo -e "${YELLOW}📥 Missing tools detected. Install them?${NC}"
    echo "Required commands:"
    
    for tool in "${MISSING_TOOLS[@]}"; do
        case $tool in
            "semgrep")
                echo "  pip3 install semgrep"
                ;;
            "trivy")
                echo "  brew install aquasecurity/trivy/trivy"
                ;;
            "osv-scanner")
                echo "  brew install osv-scanner"
                ;;
            "dependency-check")
                echo "  brew install dependency-check"
                ;;
            "dotnet")
                echo "  brew install dotnet"
                ;;
        esac
    done
    
    echo ""
    read -p "Install missing tools automatically? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        for tool in "${MISSING_TOOLS[@]}"; do
            case $tool in
                "semgrep")
                    echo "Installing Semgrep..."
                    pip3 install semgrep
                    ;;
                "trivy")
                    echo "Installing Trivy..."
                    brew install aquasecurity/trivy/trivy
                    ;;
                "osv-scanner")
                    echo "Installing OSV Scanner..."
                    brew install osv-scanner
                    ;;
                "dependency-check")
                    echo "Installing Dependency-Check..."
                    brew install dependency-check
                    ;;
                "dotnet")
                    echo "Installing .NET SDK..."
                    brew install dotnet
                    ;;
            esac
        done
    else
        echo -e "${RED}⚠️  Some tools are missing. The scanner may not work properly.${NC}"
        echo "Press any key to continue anyway..."
        read -n 1 -s
    fi
fi

# Create temp directory
echo ""
echo "📁 Creating temporary directories..."
mkdir -p /tmp/security_scans
echo -e "${GREEN}✅ Directories created${NC}"

# Check if NVD API key is configured
echo ""
echo "🔑 Checking NVD API Key configuration..."
if grep -q "66e59a90-5e13-4a36-b4af-c687efecae78" app.py; then
    echo -e "${YELLOW}⚠️  Using default NVD API key (may be rate-limited)${NC}"
    echo "   Get your own free key at: https://nvd.nist.gov/developers/request-an-api-key"
else
    echo -e "${GREEN}✅ Custom NVD API key configured${NC}"
fi

# All checks complete
echo ""
echo "╔════════════════════════════════════════════════════════╗"
echo "║  ✅ Setup Complete!                                    ║"
echo "╚════════════════════════════════════════════════════════╝"
echo ""
echo -e "${GREEN}🚀 Starting Security Scanner Web Application...${NC}"
echo ""
echo "Access the application at: http://localhost:5000"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Start Flask app
python3 app.py
