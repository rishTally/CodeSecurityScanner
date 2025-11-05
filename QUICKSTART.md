# 🚀 Quick Start Guide

## What You Have

A complete Flask web application that:
- Accepts ZIP files containing C# projects
- Runs 4 security scanners automatically (Semgrep, Trivy, OSV Scanner, OWASP Dependency-Check)
- Displays results in an interactive, filterable table
- Provides export options (JSON, CSV)
- Shows real-time scan progress

## Files Included

```
security-scanner/
├── app.py                  # Main Flask application (backend)
├── templates/
│   ├── index.html         # Upload page (frontend)
│   └── results.html       # Results display (frontend)
├── requirements.txt       # Python dependencies
├── config.py             # Configuration options
├── run.sh                # Quick setup and run script
├── README.md             # Full documentation
├── DEPLOYMENT.md         # Production deployment guide
└── QUICKSTART.md         # This file
```

## Installation (3 Steps)

### Step 1: Install Scanning Tools

```bash
# Install all required scanners
pip3 install semgrep
brew install aquasecurity/trivy/trivy
brew install osv-scanner
brew install dependency-check
brew install dotnet
```

### Step 2: Install Python Dependencies

```bash
pip3 install -r requirements.txt
```

### Step 3: Run the Application

```bash
# Quick way (uses setup script)
./run.sh

# Or manually
python3 app.py
```

Access at: **http://localhost:5000**

## Usage

1. **Upload**: Drag & drop (or click to browse) a ZIP file containing your C# project
2. **Scan**: Click "Start Security Scan" and wait (typically 2-10 minutes)
3. **Analyze**: View results in the interactive table
4. **Filter**: Use severity/tool filters and search
5. **Export**: Download results as JSON or CSV

## Key Features

### Summary Dashboard
- Total issues found
- Breakdown by severity (Critical, High, Medium, Low)
- Files affected count

### Interactive Table
- **Sort**: Click column headers to sort
- **Filter**: By severity (Critical/High/Medium/Low) or tool
- **Search**: Real-time search across all fields
- **Export**: JSON, CSV, or print-friendly format

### Security Scanners

| Scanner | What It Finds |
|---------|--------------|
| **Semgrep** | CWE Top 25, OWASP Top 10 code issues |
| **Trivy** | CVEs, secrets, misconfigurations |
| **OSV Scanner** | Open source vulnerabilities |
| **Dependency-Check** | Known CVEs in dependencies |

## Configuration

### Change NVD API Key

Edit `app.py` line 21:
```python
NVD_API_KEY = "your-api-key-here"
```

Get free key: https://nvd.nist.gov/developers/request-an-api-key

### Adjust Timeouts

Edit timeout values in `app.py` if scans timeout:
```python
subprocess.run(cmd, timeout=600)  # 10 minutes
```

### Upload Size Limit

Edit `app.py` line 13:
```python
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB
```

## Troubleshooting

### "Command not found" errors
- Make sure all scanners are installed
- Check they're in your PATH: `which semgrep`

### Scans timing out
- Increase timeout in `app.py`
- Large projects may take 10+ minutes

### No OSV results
- Requires `packages.lock.json` files
- App auto-generates them with `dotnet restore`

### Permission errors
```bash
sudo chmod 777 /tmp/security_scans
```

## Example Project Structure

Your ZIP file should contain a C# project:

```
project.zip
├── ProjectName.csproj
├── Controllers/
│   └── UserController.cs
├── Models/
│   └── User.cs
└── Program.cs
```

## Sample Output

The results table shows:

| Tool | Severity | Type/ID | Description | File | Line | CWE | CVSS |
|------|----------|---------|-------------|------|------|-----|------|
| Semgrep | HIGH | sql-injection | SQL query using string concatenation | UserController.cs | 45 | CWE-89 | N/A |
| Trivy | CRITICAL | CVE-2024-12345 | Vulnerable package version | packages.config | N/A | CWE-798 | 9.8 |

## What's Next?

1. **Test with sample project**: Upload a C# project ZIP
2. **Review results**: Check for vulnerabilities
3. **Customize**: Adjust scanners in `app.py`
4. **Deploy**: See `DEPLOYMENT.md` for production setup

## Need Help?

1. Check `README.md` for detailed docs
2. Review `DEPLOYMENT.md` for production setup
3. Verify all tools are installed: `./run.sh`

---

**Ready to scan?** Just run: `./run.sh`

Open browser to: **http://localhost:5000**

Happy scanning! 🔒
