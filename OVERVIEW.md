# Security Code Scanner - Project Overview

## 📋 Project Summary

A comprehensive web-based security scanning platform built with Flask that analyzes C# projects for vulnerabilities using multiple industry-standard tools.

## 🎯 Purpose

This application was designed to:
1. Accept C# project code (as ZIP files)
2. Run multiple security scanners automatically
3. Aggregate and analyze results from different tools
4. Present findings in an easy-to-understand, interactive format
5. Enable filtering, searching, and exporting of results

## 🛠️ Technology Stack

### Backend
- **Python 3.8+**
- **Flask 3.0** - Web framework
- **subprocess** - Running security tools
- **threading** - Async scan execution
- **json** - Results parsing

### Frontend
- **HTML5/CSS3** - Modern, responsive UI
- **Vanilla JavaScript** - No dependencies
- **Flexbox/Grid** - Responsive layout

### Security Tools Integration
1. **Semgrep** - Static analysis (CWE Top 25, OWASP Top 10)
2. **Trivy** - Vulnerability, secret, and misconfiguration scanner
3. **OSV Scanner** - Open source vulnerability database
4. **OWASP Dependency-Check** - CVE database scanner

## 📊 Architecture

```
┌─────────────┐
│   Browser   │
└──────┬──────┘
       │ HTTP
       ▼
┌─────────────────────────────────────┐
│         Flask Application           │
│  ┌─────────────────────────────┐  │
│  │  Upload Handler             │  │
│  │  - File validation          │  │
│  │  - ZIP extraction           │  │
│  └─────────────────────────────┘  │
│                                     │
│  ┌─────────────────────────────┐  │
│  │  Scan Manager (Threading)   │  │
│  │  - Progress tracking        │  │
│  │  - Tool orchestration       │  │
│  └─────────────────────────────┘  │
│                                     │
│  ┌─────────────────────────────┐  │
│  │  Scanner Executors          │  │
│  │  - run_semgrep()            │  │
│  │  - run_trivy()              │  │
│  │  - run_osv_scanner()        │  │
│  │  - run_dependency_check()   │  │
│  └─────────────────────────────┘  │
│                                     │
│  ┌─────────────────────────────┐  │
│  │  Results Parsers            │  │
│  │  - Parse JSON outputs       │  │
│  │  - Normalize data           │  │
│  │  - Generate summaries       │  │
│  └─────────────────────────────┘  │
│                                     │
│  ┌─────────────────────────────┐  │
│  │  API Endpoints              │  │
│  │  - /upload                  │  │
│  │  - /status/<scan_id>        │  │
│  │  - /results/<scan_id>       │  │
│  │  - /export/<scan_id>        │  │
│  └─────────────────────────────┘  │
└─────────────────────────────────────┘
              │
              │ subprocess calls
              ▼
┌─────────────────────────────────────┐
│     Security Scanning Tools         │
│  ┌─────────┬─────────┬─────────┐  │
│  │Semgrep  │ Trivy   │   OSV   │  │
│  └─────────┴─────────┴─────────┘  │
│  ┌─────────────────────────────┐  │
│  │   OWASP Dependency-Check    │  │
│  └─────────────────────────────┘  │
└─────────────────────────────────────┘
```

## 🔄 Workflow

### 1. Upload Phase
```
User uploads ZIP → Validate file → Extract to temp directory → Generate scan ID
```

### 2. Scanning Phase
```
Start background thread → Run each scanner sequentially:
  ├─ Semgrep (10-35%)
  ├─ Trivy (35-60%)
  ├─ OSV Scanner (60-80%)
  └─ Dependency-Check (80-100%)
```

### 3. Results Phase
```
Parse tool outputs → Normalize data structure → Generate summary statistics → Display in table
```

## 📁 Data Flow

### Input
```
ZIP File (C# Project)
  └─ .csproj files
  └─ .cs source files
  └─ packages.config / packages.lock.json
```

### Processing
```json
{
  "scan_id": "uuid",
  "status": "running|completed",
  "progress": 75,
  "current_tool": "Trivy",
  "results": [...]
}
```

### Output
```json
{
  "tool": "Semgrep",
  "severity": "HIGH",
  "type": "sql-injection",
  "description": "SQL injection vulnerability",
  "file": "Controllers/UserController.cs",
  "line": 45,
  "cwe": "CWE-89",
  "cvss": "N/A"
}
```

## 🎨 UI Components

### 1. Upload Page (`index.html`)
- Drag & drop zone
- File validation
- Progress bar
- Real-time status updates

### 2. Results Page (`results.html`)
- Summary cards (statistics)
- Filter controls (severity, tool)
- Search functionality
- Sortable data table
- Export buttons

## 🔧 Key Functions

### Backend (`app.py`)

| Function | Purpose |
|----------|---------|
| `upload_file()` | Handle ZIP upload, extract, initiate scan |
| `run_all_scans()` | Orchestrate all scanners in background |
| `run_semgrep()` | Execute Semgrep scanner |
| `run_trivy()` | Execute Trivy scanner |
| `run_osv_scanner()` | Execute OSV scanner |
| `run_dependency_check()` | Execute OWASP Dependency-Check |
| `parse_*_results()` | Parse scanner JSON outputs |
| `generate_summary()` | Create statistics from results |
| `get_status()` | Return scan progress |
| `get_results()` | Render results page |

### Frontend (JavaScript)

| Function | Purpose |
|----------|---------|
| `handleFile()` | Process file selection |
| `pollStatus()` | Check scan progress via AJAX |
| `applyFilters()` | Filter table rows |
| `sortTable()` | Sort table by column |
| `exportToJSON()` | Download results as JSON |
| `exportToCSV()` | Download results as CSV |

## 📊 Data Structure

### Normalized Result Object
```python
{
    'tool': str,          # Scanner name
    'severity': str,      # CRITICAL|HIGH|MEDIUM|LOW
    'type': str,          # CVE-ID, CWE-ID, or rule ID
    'description': str,   # Human-readable description
    'file': str,          # Source file path
    'line': str|int,      # Line number or 'N/A'
    'cwe': str,           # CWE identifier(s)
    'cvss': str|float     # CVSS score or 'N/A'
}
```

### Summary Object
```python
{
    'total': int,
    'by_severity': {
        'CRITICAL': int,
        'HIGH': int,
        'MEDIUM': int,
        'LOW': int
    },
    'by_tool': {
        'Semgrep': int,
        'Trivy': int,
        'OSV Scanner': int,
        'Dependency-Check': int
    },
    'unique_cwe': list,
    'files_affected': int
}
```

## 🔐 Security Features

1. **File Validation**: Only ZIP files accepted
2. **Size Limits**: 500MB max upload
3. **Isolated Execution**: Each scan in separate directory
4. **Timeout Protection**: Prevents hung processes
5. **Input Sanitization**: Path traversal prevention
6. **Temporary Storage**: Auto-cleanup (configurable)

## 🚀 Performance Considerations

### Optimization Strategies
- Parallel scanning (can be implemented)
- Result caching
- Database storage for persistence
- Queue system for high load (Celery)
- Connection pooling

### Current Limitations
- Sequential scanning (for stability)
- In-memory result storage
- Single-threaded per scan
- No result persistence between restarts

## 📈 Scalability

### Vertical Scaling
- Increase worker processes
- Add more memory
- Faster disk I/O

### Horizontal Scaling
- Load balancer
- Multiple app instances
- Shared Redis/database
- Message queue (RabbitMQ/Redis)

## 🔄 Future Enhancements

### Potential Features
1. **User Authentication** - Multi-user support
2. **Scan History** - Track scans over time
3. **Comparison Mode** - Compare two scan results
4. **CI/CD Integration** - API endpoints for automation
5. **More Scanners** - CodeQL, Bandit, etc.
6. **Custom Rules** - User-defined scan rules
7. **Remediation Advice** - Fix suggestions
8. **PDF Reports** - Professional report generation
9. **Scheduled Scans** - Automated recurring scans
10. **Webhooks** - Notifications on completion

## 📝 Development Notes

### Adding New Scanners
1. Create `run_scanner_name()` function
2. Create `parse_scanner_name_results()` function
3. Add to `run_all_scans()` workflow
4. Update progress percentages
5. Update UI if needed

### Customizing Results Format
Edit the normalized result structure in parser functions to include additional fields.

### Changing UI Theme
Modify CSS variables in template files for colors, fonts, and styling.

## 🧪 Testing Recommendations

### Unit Tests
- File upload validation
- Result parsing functions
- Summary generation

### Integration Tests
- Full scan workflow
- API endpoint responses
- Error handling

### Load Tests
- Concurrent uploads
- Large file handling
- Memory usage monitoring

## 📚 Documentation Files

| File | Purpose |
|------|---------|
| `README.md` | Complete documentation |
| `QUICKSTART.md` | Quick start guide |
| `DEPLOYMENT.md` | Production deployment |
| `OVERVIEW.md` | This file - architecture overview |

## 🎓 Learning Resources

To understand the codebase:
1. Start with `QUICKSTART.md` for setup
2. Review `app.py` main workflow
3. Examine template files for UI
4. Test with sample projects
5. Read scanner documentation:
   - https://semgrep.dev/docs/
   - https://trivy.dev/
   - https://osv.dev/
   - https://jeremylong.github.io/DependencyCheck/

---

**Version**: 1.0  
**Last Updated**: 2025  
**Author**: Security Research Project  
**License**: Educational Use
