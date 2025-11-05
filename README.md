# 🔒 Security Code Scanner Web Application

A Flask-based web application that performs comprehensive security scanning on C# projects using multiple industry-standard tools.

## 📋 Features

- **Web-based Interface**: Simple drag-and-drop file upload
- **Multiple Scanners**: 
  - Semgrep (CWE Top 25 & OWASP Top 10)
  - Trivy (Vulnerabilities, Secrets, Misconfigurations)
  - OSV Scanner (Open Source Vulnerabilities)
  - OWASP Dependency-Check (CVE Database)
- **Interactive Results**: Filterable, sortable table with real-time search
- **Export Options**: JSON, CSV, and Print-friendly reports
- **Real-time Progress**: Live scan progress updates
- **Summary Dashboard**: Severity breakdown and statistics

## 🛠️ Prerequisites

### Required Tools

Install the following security scanning tools:

```bash
# 1. Semgrep
pip3 install semgrep

# 2. Trivy
brew install aquasecurity/trivy/trivy

# 3. OSV Scanner
brew install osv-scanner

# 4. OWASP Dependency-Check
brew install dependency-check

# 5. .NET SDK (for restoring packages)
brew install dotnet
```

### Verify Installations

```bash
semgrep --version
trivy --version
osv-scanner --version
dependency-check --version
dotnet --version
```

## 📦 Installation

### 1. Clone or Download the Project

```bash
# Create project directory
mkdir security-scanner
cd security-scanner
```

### 2. Install Python Dependencies

```bash
pip3 install -r requirements.txt
```

### 3. Configure NVD API Key (Optional but Recommended)

The application uses an NVD API key for faster dependency scanning. You can:

**Option A**: Use the default key in the code (may be rate-limited)

**Option B**: Get your own free API key:
1. Visit: https://nvd.nist.gov/developers/request-an-api-key
2. Update the key in `app.py`:

```python
NVD_API_KEY = "your-api-key-here"
```

## 🚀 Usage

### 1. Start the Application

```bash
python3 app.py
```

The application will start on `http://localhost:5000`

### 2. Upload a Project

1. Open your browser to `http://localhost:5000`
2. Drag and drop (or click to browse) a ZIP file containing your C# project
3. Click "Start Security Scan"

### 3. View Results

- The scan runs all four security tools automatically
- Progress updates in real-time
- Results display in an interactive table with:
  - Filtering by severity and tool
  - Search functionality
  - Sortable columns
  - Export options (JSON, CSV)

## 📊 Understanding Results

### Severity Levels

- **CRITICAL**: Immediate attention required, exploitable vulnerabilities
- **HIGH**: Serious issues that should be fixed soon
- **MEDIUM**: Important issues to address
- **LOW**: Minor issues or best practice violations

### Columns Explained

| Column | Description |
|--------|-------------|
| **Tool** | Which scanner found the issue |
| **Severity** | Risk level (Critical, High, Medium, Low) |
| **Type/ID** | Vulnerability identifier (CVE, CWE, or rule ID) |
| **Description** | What the issue is |
| **File** | Source file containing the vulnerability |
| **Line** | Line number (if available) |
| **CWE** | Common Weakness Enumeration ID |
| **CVSS** | Common Vulnerability Scoring System score |

## 🔧 Configuration

### Scan Timeout

Modify timeouts in `app.py`:

```python
subprocess.run(cmd, check=True, capture_output=True, timeout=300)  # 5 minutes
```

### Upload Size Limit

Change max file size in `app.py`:

```python
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB
```

### Custom Scan Rules

For Semgrep, modify the config in the `run_semgrep()` function:

```python
cmd = [
    'semgrep', 'scan',
    '--config=p/cwe-top-25',
    '--config=p/owasp-top-ten',
    '--config=p/security-audit',  # Add more configs
    ...
]
```

## 📁 Project Structure

```
security-scanner/
├── app.py                 # Main Flask application
├── templates/
│   ├── index.html        # Upload page
│   └── results.html      # Results display
├── requirements.txt      # Python dependencies
└── README.md            # This file
```

## 🐛 Troubleshooting

### "Command not found" errors

Make sure all scanning tools are installed and in your PATH:

```bash
which semgrep
which trivy
which osv-scanner
which dependency-check
```

### Scan timeout errors

Increase timeout values in `app.py` for large projects:

```python
timeout=600  # 10 minutes
```

### Permission errors

Ensure the `/tmp/security_scans` directory is writable:

```bash
sudo chmod 777 /tmp/security_scans
```

### No results from OSV Scanner

OSV Scanner requires `packages.lock.json` files. The app automatically runs:

```bash
dotnet restore --use-lock-file
```

If issues persist, manually create lock files:

```bash
cd your-project
dotnet restore --use-lock-file
```

## 🔐 Security Considerations

### Production Deployment

For production use:

1. **Disable Debug Mode**:
   ```python
   app.run(debug=False, host='0.0.0.0', port=5000)
   ```

2. **Use Production Server**:
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:5000 app:app
   ```

3. **Add Authentication**: Implement user authentication
4. **Use HTTPS**: Deploy behind a reverse proxy (nginx/Apache)
5. **Limit File Uploads**: Validate file types and sizes
6. **Use Database**: Replace in-memory storage with Redis/PostgreSQL
7. **Cleanup Jobs**: Implement automatic cleanup of old scan files

### API Key Security

Never commit API keys to version control. Use environment variables:

```python
import os
NVD_API_KEY = os.getenv('NVD_API_KEY', 'default-key')
```

## 📈 API Endpoints

### Upload File
```
POST /upload
Content-Type: multipart/form-data
Body: file (ZIP)

Response: {"scan_id": "uuid"}
```

### Check Status
```
GET /status/<scan_id>

Response: {
  "status": "running|completed",
  "progress": 75,
  "current_tool": "Semgrep",
  "errors": []
}
```

### Get Results (JSON)
```
GET /api/results/<scan_id>

Response: {
  "status": "completed",
  "results": [...],
  "summary": {...}
}
```

### Export Results
```
GET /export/<scan_id>

Response: JSON file download
```

## 🤝 Contributing

Suggestions for improvement:

1. Add more scanning tools (CodeQL, Bandit, etc.)
2. Implement user authentication
3. Add historical scan comparison
4. Create vulnerability remediation suggestions
5. Add CI/CD integration endpoints

## 📄 License

This project is provided as-is for educational and research purposes.

## 🙏 Acknowledgments

Built using:
- [Semgrep](https://semgrep.dev/)
- [Trivy](https://trivy.dev/)
- [OSV Scanner](https://osv.dev/)
- [OWASP Dependency-Check](https://jeremylong.github.io/DependencyCheck/)
- [Flask](https://flask.palletsprojects.com/)

## 📞 Support

For issues or questions:
1. Check the Troubleshooting section
2. Verify all prerequisites are installed
3. Check scan logs in `/tmp/security_scans/<scan_id>/`

---

**Made with 🔒 for secure code analysis**
