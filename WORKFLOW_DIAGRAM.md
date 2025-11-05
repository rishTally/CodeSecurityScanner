# Application Workflow Diagram

## Visual Flow of the Security Scanner

```
┌─────────────────────────────────────────────────────────────────────┐
│                         USER INTERACTION                            │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STEP 1: UPLOAD PAGE (index.html)                                  │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  • Drag & Drop Zone                                           │ │
│  │  • File Validation (ZIP only)                                 │ │
│  │  • File Size Check (< 500MB)                                  │ │
│  │  • Display selected file info                                 │ │
│  └───────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                     Click "Start Security Scan"
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STEP 2: BACKEND PROCESSING (app.py)                               │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  upload_file() endpoint                                       │ │
│  │  ├─ Generate unique scan_id (UUID)                            │ │
│  │  ├─ Create temp directories                                   │ │
│  │  ├─ Save uploaded ZIP                                         │ │
│  │  ├─ Extract ZIP contents                                      │ │
│  │  └─ Start background thread                                   │ │
│  └───────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STEP 3: SCANNING PHASE (Background Thread)                        │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  run_all_scans() function                                     │ │
│  │                                                                │ │
│  │  ┌────────────────────────────────────────────────┐          │ │
│  │  │ [Progress: 0-25%] SEMGREP                      │          │ │
│  │  │  • Run: semgrep scan --config=p/cwe-top-25    │          │ │
│  │  │  • Parse: parse_semgrep_results()             │          │ │
│  │  │  • Extract: CWE, severity, descriptions       │          │ │
│  │  └────────────────────────────────────────────────┘          │ │
│  │                      ↓                                        │ │
│  │  ┌────────────────────────────────────────────────┐          │ │
│  │  │ [Progress: 25-50%] TRIVY                       │          │ │
│  │  │  • Run: trivy fs --format json                │          │ │
│  │  │  • Parse: parse_trivy_results()               │          │ │
│  │  │  • Extract: CVEs, secrets, misconfigs         │          │ │
│  │  └────────────────────────────────────────────────┘          │ │
│  │                      ↓                                        │ │
│  │  ┌────────────────────────────────────────────────┐          │ │
│  │  │ [Progress: 50-75%] OSV SCANNER                 │          │ │
│  │  │  • Run: dotnet restore --use-lock-file        │          │ │
│  │  │  • Run: osv-scanner --lockfile                │          │ │
│  │  │  • Parse: parse_osv_results()                 │          │ │
│  │  └────────────────────────────────────────────────┘          │ │
│  │                      ↓                                        │ │
│  │  ┌────────────────────────────────────────────────┐          │ │
│  │  │ [Progress: 75-100%] OWASP DEPENDENCY-CHECK     │          │ │
│  │  │  • Run: dependency-check --scan               │          │ │
│  │  │  • Parse: parse_dependency_check_results()    │          │ │
│  │  │  • Extract: CVEs, CVSS scores                 │          │ │
│  │  └────────────────────────────────────────────────┘          │ │
│  │                      ↓                                        │ │
│  │  ┌────────────────────────────────────────────────┐          │ │
│  │  │ AGGREGATION                                    │          │ │
│  │  │  • Combine all results                        │          │ │
│  │  │  • Normalize data structure                   │          │ │
│  │  │  • Generate summary statistics                │          │ │
│  │  └────────────────────────────────────────────────┘          │ │
│  └───────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                   Status updates via polling
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STEP 4: PROGRESS TRACKING (AJAX Polling)                          │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  Frontend polls: /status/<scan_id> every 2 seconds           │ │
│  │  ├─ Receives: progress %, current tool, errors               │ │
│  │  ├─ Updates: progress bar, status text                       │ │
│  │  └─ When complete: Redirect to results page                  │ │
│  └───────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                    Scan completes (status: "completed")
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STEP 5: RESULTS PAGE (results.html)                               │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  SUMMARY DASHBOARD                                            │ │
│  │  ┌────────┬────────┬────────┬────────┬────────┬────────┐    │ │
│  │  │ Total  │Critical│  High  │ Medium │  Low   │ Files  │    │ │
│  │  │  95    │   15   │   23   │   45   │   12   │   47   │    │ │
│  │  └────────┴────────┴────────┴────────┴────────┴────────┘    │ │
│  │                                                                │ │
│  │  FILTERS & SEARCH                                             │ │
│  │  ┌──────────────────────────────────────────────────────────┐│ │
│  │  │ [Search box: SQL injection____________]                  ││ │
│  │  │ Severity: [All] [Critical] [High] [Medium] [Low]        ││ │
│  │  │ Tool: [All] [Semgrep] [Trivy] [OSV] [Dependency-Check] ││ │
│  │  └──────────────────────────────────────────────────────────┘│ │
│  │                                                                │ │
│  │  RESULTS TABLE                                                │ │
│  │  ┌──────────────────────────────────────────────────────────┐│ │
│  │  │Tool │Severity│Type    │Description    │File   │Line│CWE ││ │
│  │  ├─────┼────────┼────────┼───────────────┼───────┼────┼────┤│ │
│  │  │Semgr│HIGH    │sql-inj │SQL injection  │User.cs│45  │89  ││ │
│  │  │Trivy│CRITICAL│CVE-2024│Vuln package   │pkg.cfg│N/A │798 ││ │
│  │  │OSV  │HIGH    │GHSA-..│Open source vul│lock.js│N/A │N/A ││ │
│  │  └──────────────────────────────────────────────────────────┘│ │
│  │  • Click headers to sort                                     │ │
│  │  • Filter in real-time                                       │ │
│  │  • Search across all fields                                  │ │
│  └───────────────────────────────────────────────────────────────┘ │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  EXPORT OPTIONS                                               │ │
│  │  [📥 Export JSON] [📊 Export CSV] [🖨️ Print Report]         │ │
│  └───────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                       User actions: filter, sort, export
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│  EXPORT OPTIONS                                                     │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  • JSON: Full results with metadata                           │ │
│  │  • CSV: Spreadsheet-compatible format                         │ │
│  │  • Print: Clean, formatted report                             │ │
│  └───────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
```

## Data Flow Diagram

```
┌────────────┐
│ ZIP Upload │
└──────┬─────┘
       │
       ▼
┌────────────────┐
│ Extract Files  │
└──────┬─────────┘
       │
       ├─────────────┐
       │             │
       ▼             ▼
┌──────────┐   ┌──────────┐
│ Semgrep  │   │  Trivy   │
│ (JSON)   │   │  (JSON)  │
└────┬─────┘   └────┬─────┘
     │              │
     │   ┌──────────┴─────────┐
     │   │                    │
     │   ▼                    ▼
     │ ┌──────────┐     ┌──────────────┐
     │ │   OSV    │     │ Dependency-  │
     │ │ Scanner  │     │    Check     │
     │ │ (JSON)   │     │   (JSON)     │
     │ └────┬─────┘     └──────┬───────┘
     │      │                  │
     └──────┴──────┬───────────┘
                   │
                   ▼
         ┌─────────────────┐
         │ Parse & Combine │
         └────────┬─────────┘
                  │
                  ▼
         ┌─────────────────┐
         │ Normalize Data  │
         └────────┬─────────┘
                  │
                  ▼
         ┌─────────────────┐
         │ Generate Summary│
         └────────┬─────────┘
                  │
                  ▼
         ┌─────────────────┐
         │ Store Results   │
         └────────┬─────────┘
                  │
                  ▼
         ┌─────────────────┐
         │ Display to User │
         └─────────────────┘
```

## File System Layout During Scan

```
/tmp/security_scans/
└── <scan_id>/
    ├── upload.zip                    # Original uploaded file
    ├── project/                      # Extracted project files
    │   ├── ProjectName.csproj
    │   ├── Controllers/
    │   ├── Models/
    │   └── ...
    └── results/                      # Scanner outputs
        ├── semgrep.json
        ├── trivy.json
        ├── dep_osv.json
        └── dependency_check.json
```

## API Endpoints Flow

```
POST /upload
    ↓
    Returns: {"scan_id": "uuid"}
    ↓
GET /status/<scan_id> (polling every 2s)
    ↓
    Returns: {
        "status": "running",
        "progress": 75,
        "current_tool": "Trivy",
        "errors": []
    }
    ↓
    (When complete)
    ↓
GET /results/<scan_id>
    ↓
    Returns: HTML page with results
    ↓
GET /api/results/<scan_id>
    ↓
    Returns: JSON data
    ↓
GET /export/<scan_id>
    ↓
    Returns: JSON file download
```

## Component Interaction

```
┌──────────────┐
│   Browser    │
│  (Frontend)  │
└──────┬───────┘
       │ HTTP
       ▼
┌──────────────┐
│    Flask     │
│  (Backend)   │
└──────┬───────┘
       │ subprocess
       ▼
┌──────────────────────────────┐
│   Security Scanning Tools    │
│  ┌────────┐  ┌────────┐     │
│  │Semgrep │  │ Trivy  │     │
│  └────────┘  └────────┘     │
│  ┌────────┐  ┌────────────┐ │
│  │  OSV   │  │ Dep-Check  │ │
│  └────────┘  └────────────┘ │
└──────────────────────────────┘
       │ JSON output
       ▼
┌──────────────┐
│   Parser     │
│  Functions   │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│   Results    │
│   Storage    │
│ (In-Memory)  │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│    User      │
│  Interface   │
└──────────────┘
```

## Summary

This visual guide shows:
1. **User Journey**: From upload to results
2. **Data Flow**: How information moves through the system
3. **Component Interaction**: How parts communicate
4. **File Organization**: Where files are stored
5. **API Flow**: Request/response patterns

Each step is designed to provide real-time feedback and comprehensive results analysis.
