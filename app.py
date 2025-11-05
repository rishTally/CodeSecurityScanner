from flask import Flask, render_template, request, jsonify, send_file
import os
import json
import subprocess
import uuid
import shutil
import zipfile
from pathlib import Path
from datetime import datetime
import threading

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = '/tmp/security_scans'
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max file size

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Store scan results in memory (in production, use a database)
scan_results = {}

NVD_API_KEY = "66e59a90-5e13-4a36-b4af-c687efecae78"


def extract_zip(zip_path, extract_to):
    """Extract zip file to specified directory"""
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall(extract_to)


def run_semgrep(project_path, output_dir):
    """Run Semgrep scan"""
    output_file = os.path.join(output_dir, 'semgrep.json')
    try:
        cmd = [
            'semgrep', 'scan',
            '--config=p/cwe-top-25',
            '--config=p/owasp-top-ten',
            '--metrics=off',
            '--json',
            '--output', output_file,
            project_path
        ]
        subprocess.run(cmd, check=True, capture_output=True, timeout=300)
        return True, output_file
    except subprocess.TimeoutExpired:
        return False, "Semgrep scan timed out"
    except subprocess.CalledProcessError as e:
        return False, f"Semgrep error: {e.stderr.decode()}"
    except Exception as e:
        return False, str(e)


def run_trivy(project_path, output_dir):
    """Run Trivy scan"""
    output_file = os.path.join(output_dir, 'trivy.json')
    try:
        cmd = [
            'trivy', 'fs', project_path,
            '--format', 'json',
            '--output', output_file,
            '--scanners', 'vuln,secret,misconfig'
        ]
        subprocess.run(cmd, check=True, capture_output=True, timeout=300)
        return True, output_file
    except subprocess.TimeoutExpired:
        return False, "Trivy scan timed out"
    except subprocess.CalledProcessError as e:
        return False, f"Trivy error: {e.stderr.decode()}"
    except Exception as e:
        return False, str(e)


def run_dependency_check(project_path, output_dir):
    """Run OWASP Dependency Check"""
    output_file = os.path.join(output_dir, 'dependency_check.json')
    try:
        cmd = [
            'dependency-check',
            '--scan', project_path,
            '--format', 'JSON',
            '--out', output_dir,
            '--nvdApiKey', NVD_API_KEY,
            '--prettyPrint',
            '--enableExperimental',  # Enable experimental analyzers
            '--disableAssembly',     # Skip .NET assembly analysis (can cause issues)
            '--failOnCVSS', '11'     # Don't fail on findings
        ]
        result = subprocess.run(cmd, check=False, capture_output=True, timeout=600, text=True)
        
        # Even if there's an error, try to find and use the report
        dep_report = os.path.join(output_dir, 'dependency-check-report.json')
        if os.path.exists(dep_report):
            shutil.move(dep_report, output_file)
            return True, output_file
        
        # If no report but command succeeded
        if result.returncode == 0:
            if os.path.exists(dep_report):
                shutil.move(dep_report, output_file)
                return True, output_file
        
        # Command failed - create empty results file
        error_msg = result.stderr if result.stderr else "Unknown error"
        print(f"Dependency-Check warning: {error_msg}")
        
        # Create minimal valid JSON for empty results
        with open(output_file, 'w') as f:
            json.dump({
                "reportSchema": "1.1",
                "scanInfo": {"engineVersion": "unknown"},
                "projectInfo": {"name": "scan"},
                "dependencies": []
            }, f)
        
        return True, output_file  # Return success with empty results
        
    except subprocess.TimeoutExpired:
        # Create empty results on timeout
        with open(output_file, 'w') as f:
            json.dump({"dependencies": []}, f)
        return False, "Dependency-Check scan timed out"
    except Exception as e:
        # Create empty results on any error
        with open(output_file, 'w') as f:
            json.dump({"dependencies": []}, f)
        return False, f"Dependency-Check error: {str(e)}"


def run_osv_scanner(project_path, output_dir):
    """Run OSV Scanner"""
    output_file = os.path.join(output_dir, 'dep_osv.json')
    
    # First, ensure lock files exist
    try:
        for csproj in Path(project_path).rglob('*.csproj'):
            subprocess.run(
                ['dotnet', 'restore', str(csproj), '--use-lock-file'],
                capture_output=True,
                timeout=120
            )
    except Exception as e:
        print(f"Warning: Failed to restore packages: {e}")
    
    # Find lock files
    lock_files = list(Path(project_path).rglob('packages.lock.json'))
    
    if not lock_files:
        # No lock files found
        with open(output_file, 'w') as f:
            json.dump({"results": []}, f)
        return True, output_file
    
    # Run OSV scanner
    try:
        cmd = ['osv-scanner']
        for lock_file in lock_files:
            cmd.extend(['--lockfile', str(lock_file)])
        cmd.extend(['--format', 'json', '--output', output_file])
        
        subprocess.run(cmd, capture_output=True, timeout=300)
        return True, output_file
    except subprocess.TimeoutExpired:
        return False, "OSV scan timed out"
    except Exception as e:
        # OSV scanner might return non-zero on findings, still create file
        if os.path.exists(output_file):
            return True, output_file
        with open(output_file, 'w') as f:
            json.dump({"results": []}, f)
        return True, output_file


def parse_semgrep_results(json_path):
    """Parse Semgrep JSON results"""
    try:
        with open(json_path, 'r') as f:
            data = json.load(f)
        
        results = []
        for result in data.get('results', []):
            file_path = result.get('path', 'Unknown')
            line_start = result.get('start', {}).get('line', 'N/A')
            line_end = result.get('end', {}).get('line', line_start)
            
            # Format line number display
            if line_start != 'N/A' and line_end != line_start:
                line_display = f"{line_start}-{line_end}"
            else:
                line_display = str(line_start)
            
            results.append({
                'tool': 'Semgrep',
                'severity': result.get('extra', {}).get('severity', 'UNKNOWN').upper(),
                'type': result.get('check_id', 'Unknown'),
                'description': result.get('extra', {}).get('message', 'No description'),
                'file': file_path,
                'line': line_display,
                'cwe': extract_cwe_from_semgrep(result),
                'cvss': 'N/A',
                'code_snippet': result.get('extra', {}).get('lines', '')
            })
        
        return results
    except Exception as e:
        print(f"Error parsing Semgrep results: {e}")
        return []


def extract_cwe_from_semgrep(result):
    """Extract CWE from Semgrep result"""
    metadata = result.get('extra', {}).get('metadata', {})
    cwe = metadata.get('cwe', [])
    if cwe and isinstance(cwe, list):
        return ', '.join([f"CWE-{c.replace('CWE-', '')}" for c in cwe])
    return 'N/A'


def parse_trivy_results(json_path):
    """Parse Trivy JSON results"""
    try:
        with open(json_path, 'r') as f:
            data = json.load(f)
        
        results = []
        for result in data.get('Results', []):
            target = result.get('Target', 'Unknown')
            
            # Vulnerabilities
            for vuln in result.get('Vulnerabilities', []):
                results.append({
                    'tool': 'Trivy',
                    'severity': vuln.get('Severity', 'UNKNOWN').upper(),
                    'type': vuln.get('VulnerabilityID', 'Unknown'),
                    'description': vuln.get('Title', 'No description'),
                    'file': f"{target} → {vuln.get('PkgName', 'Package')}",
                    'line': 'N/A',
                    'cwe': format_cwe_list(vuln.get('CweIDs', [])),
                    'cvss': vuln.get('CVSS', {}).get('nvd', {}).get('V3Score', 'N/A'),
                    'code_snippet': ''
                })
            
            # Secrets
            for secret in result.get('Secrets', []):
                line_num = secret.get('StartLine', 'N/A')
                line_end = secret.get('EndLine', line_num)
                
                if line_num != 'N/A' and line_end != line_num:
                    line_display = f"{line_num}-{line_end}"
                else:
                    line_display = str(line_num)
                
                results.append({
                    'tool': 'Trivy',
                    'severity': secret.get('Severity', 'UNKNOWN').upper(),
                    'type': 'Secret Detection',
                    'description': secret.get('Title', 'Secret found'),
                    'file': target,
                    'line': line_display,
                    'cwe': 'CWE-798',
                    'cvss': 'N/A',
                    'code_snippet': secret.get('Match', '')[:100]
                })
            
            # Misconfigurations
            for misconfig in result.get('Misconfigurations', []):
                results.append({
                    'tool': 'Trivy',
                    'severity': misconfig.get('Severity', 'UNKNOWN').upper(),
                    'type': misconfig.get('ID', 'Misconfiguration'),
                    'description': misconfig.get('Title', 'Configuration issue'),
                    'file': target,
                    'line': 'N/A',
                    'cwe': 'N/A',
                    'cvss': 'N/A',
                    'code_snippet': ''
                })
        
        return results
    except Exception as e:
        print(f"Error parsing Trivy results: {e}")
        return []


def format_cwe_list(cwe_list):
    """Format CWE list"""
    if not cwe_list:
        return 'N/A'
    return ', '.join(cwe_list)


def parse_dependency_check_results(json_path):
    """Parse OWASP Dependency-Check JSON results"""
    try:
        if not os.path.exists(json_path):
            print(f"Dependency-Check results file not found: {json_path}")
            return []
            
        with open(json_path, 'r') as f:
            data = json.load(f)
        
        # Check if we have dependencies
        dependencies = data.get('dependencies', [])
        if not dependencies:
            print("Dependency-Check: No dependencies found in report")
            return []
        
        results = []
        for dependency in dependencies:
            vulnerabilities = dependency.get('vulnerabilities', [])
            if not vulnerabilities:
                continue
                
            for vuln in vulnerabilities:
                # Get file name
                file_name = dependency.get('fileName', 'Unknown')
                
                # Extract CVE name
                cve_name = vuln.get('name', 'Unknown')
                
                # Get description (truncate if too long)
                description = vuln.get('description', 'No description')
                if len(description) > 200:
                    description = description[:200] + '...'
                
                # Get severity
                severity = vuln.get('severity', 'UNKNOWN').upper()
                
                # Get CWE
                cwes = vuln.get('cwes', [])
                if cwes and isinstance(cwes, list) and len(cwes) > 0:
                    cwe = cwes[0] if isinstance(cwes[0], str) else 'N/A'
                else:
                    cwe = 'N/A'
                
                # Get CVSS score (try v3 first, then v2)
                cvss = 'N/A'
                if 'cvssv3' in vuln and vuln['cvssv3']:
                    cvss = vuln['cvssv3'].get('baseScore', 'N/A')
                elif 'cvssv2' in vuln and vuln['cvssv2']:
                    cvss = vuln['cvssv2'].get('score', 'N/A')
                
                results.append({
                    'tool': 'Dependency-Check',
                    'severity': severity,
                    'type': cve_name,
                    'description': description,
                    'file': file_name,
                    'line': 'N/A',
                    'cwe': cwe,
                    'cvss': cvss,
                    'code_snippet': ''
                })
        
        return results
    except json.JSONDecodeError as e:
        print(f"Error parsing Dependency-Check JSON: {e}")
        return []
    except Exception as e:
        print(f"Error parsing Dependency-Check results: {e}")
        import traceback
        traceback.print_exc()
        return []


def parse_osv_results(json_path):
    """Parse OSV Scanner JSON results"""
    try:
        with open(json_path, 'r') as f:
            data = json.load(f)
        
        results = []
        for result in data.get('results', []):
            source_path = result.get('source', {}).get('path', 'Unknown')
            
            for package in result.get('packages', []):
                package_info = package.get('package', {})
                package_name = package_info.get('name', 'Unknown')
                package_version = package_info.get('version', 'Unknown')
                
                for vuln in package.get('vulnerabilities', []):
                    # Extract CVE IDs from aliases
                    cve_ids = []
                    aliases = vuln.get('aliases', [])
                    for alias in aliases:
                        if alias.startswith('CVE-'):
                            cve_ids.append(alias)
                    
                    # Get the vulnerability ID (could be GHSA or CVE)
                    vuln_id = vuln.get('id', 'Unknown')
                    
                    # If we have CVE IDs, prefer those
                    if cve_ids:
                        vuln_type = ', '.join(cve_ids)
                    else:
                        vuln_type = vuln_id
                    
                    # Extract CVSS score
                    cvss_score = 'N/A'
                    severity_info = vuln.get('severity', [])
                    if severity_info and len(severity_info) > 0:
                        cvss_string = severity_info[0].get('score', '')
                        # Extract numeric score from CVSS string
                        # Example: "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"
                        if cvss_string:
                            # The score is typically calculated, but we can get from max_severity
                            pass
                    
                    # Get max_severity from groups (this is the CVSS score)
                    groups = package.get('groups', [])
                    if groups and len(groups) > 0:
                        cvss_score = groups[0].get('max_severity', 'N/A')
                    
                    # Determine severity level from CVSS score or database_specific
                    severity = 'UNKNOWN'
                    db_specific = vuln.get('database_specific', {})
                    if 'severity' in db_specific:
                        severity = db_specific['severity'].upper()
                    elif cvss_score != 'N/A':
                        try:
                            score = float(cvss_score)
                            if score >= 9.0:
                                severity = 'CRITICAL'
                            elif score >= 7.0:
                                severity = 'HIGH'
                            elif score >= 4.0:
                                severity = 'MEDIUM'
                            else:
                                severity = 'LOW'
                        except ValueError:
                            severity = 'UNKNOWN'
                    
                    # Extract CWE from database_specific
                    cwe_list = db_specific.get('cwe_ids', [])
                    if cwe_list:
                        cwe = ', '.join(cwe_list)
                    else:
                        cwe = 'N/A'
                    
                    # Get description/summary
                    description = vuln.get('summary', vuln.get('details', 'No description'))
                    # Truncate if too long
                    if len(description) > 200:
                        description = description[:200] + '...'
                    
                    results.append({
                        'tool': 'OSV Scanner',
                        'severity': severity,
                        'type': vuln_type,
                        'description': description,
                        'file': f"{source_path} → {package_name} {package_version}",
                        'line': 'N/A',
                        'cwe': cwe,
                        'cvss': cvss_score,
                        'code_snippet': ''
                    })
        
        return results
    except Exception as e:
        print(f"Error parsing OSV results: {e}")
        import traceback
        traceback.print_exc()
        return []


def run_all_scans(scan_id, project_path, output_dir):
    """Run all security scans"""
    scan_results[scan_id] = {
        'status': 'running',
        'progress': 0,
        'results': [],
        'summary': {},
        'errors': []
    }
    
    all_results = []
    
    # Run Semgrep
    scan_results[scan_id]['progress'] = 10
    scan_results[scan_id]['current_tool'] = 'Semgrep'
    success, result = run_semgrep(project_path, output_dir)
    if success:
        all_results.extend(parse_semgrep_results(result))
    else:
        scan_results[scan_id]['errors'].append(f"Semgrep: {result}")
    
    # Run Trivy
    scan_results[scan_id]['progress'] = 35
    scan_results[scan_id]['current_tool'] = 'Trivy'
    success, result = run_trivy(project_path, output_dir)
    if success:
        all_results.extend(parse_trivy_results(result))
    else:
        scan_results[scan_id]['errors'].append(f"Trivy: {result}")
    
    # Run OSV Scanner
    scan_results[scan_id]['progress'] = 60
    scan_results[scan_id]['current_tool'] = 'OSV Scanner'
    success, result = run_osv_scanner(project_path, output_dir)
    if success:
        all_results.extend(parse_osv_results(result))
    else:
        scan_results[scan_id]['errors'].append(f"OSV Scanner: {result}")
    
    # Run Dependency-Check
    scan_results[scan_id]['progress'] = 80
    scan_results[scan_id]['current_tool'] = 'Dependency-Check'
    success, result = run_dependency_check(project_path, output_dir)
    if success:
        all_results.extend(parse_dependency_check_results(result))
    else:
        scan_results[scan_id]['errors'].append(f"Dependency-Check: {result}")
    
    # Generate summary
    summary = generate_summary(all_results)
    
    scan_results[scan_id] = {
        'status': 'completed',
        'progress': 100,
        'results': all_results,
        'summary': summary,
        'errors': scan_results[scan_id]['errors'],
        'timestamp': datetime.now().isoformat()
    }


def generate_summary(results):
    """Generate summary statistics"""
    summary = {
        'total': len(results),
        'by_severity': {'CRITICAL': 0, 'HIGH': 0, 'MEDIUM': 0, 'LOW': 0, 'UNKNOWN': 0},
        'by_tool': {},
        'unique_cwe': set(),
        'files_affected': set()
    }
    
    for result in results:
        # Count by severity
        severity = result['severity']
        if severity in summary['by_severity']:
            summary['by_severity'][severity] += 1
        else:
            summary['by_severity']['UNKNOWN'] += 1
        
        # Count by tool
        tool = result['tool']
        summary['by_tool'][tool] = summary['by_tool'].get(tool, 0) + 1
        
        # Track unique CWEs
        if result['cwe'] != 'N/A':
            summary['unique_cwe'].add(result['cwe'])
        
        # Track affected files
        if result['file'] != 'Unknown':
            summary['files_affected'].add(result['file'])
    
    summary['unique_cwe'] = list(summary['unique_cwe'])
    summary['files_affected'] = len(summary['files_affected'])
    
    return summary


@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not file.filename.endswith('.zip'):
        return jsonify({'error': 'Only ZIP files are allowed'}), 400
    
    # Create unique scan ID
    scan_id = str(uuid.uuid4())
    scan_dir = os.path.join(app.config['UPLOAD_FOLDER'], scan_id)
    project_dir = os.path.join(scan_dir, 'project')
    output_dir = os.path.join(scan_dir, 'results')
    
    os.makedirs(project_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)
    
    # Save and extract zip file
    zip_path = os.path.join(scan_dir, 'upload.zip')
    file.save(zip_path)
    
    try:
        extract_zip(zip_path, project_dir)
    except Exception as e:
        return jsonify({'error': f'Failed to extract ZIP: {str(e)}'}), 400
    
    # Start scanning in background
    thread = threading.Thread(
        target=run_all_scans,
        args=(scan_id, project_dir, output_dir)
    )
    thread.start()
    
    return jsonify({'scan_id': scan_id}), 200


@app.route('/status/<scan_id>')
def get_status(scan_id):
    """Get scan status"""
    if scan_id not in scan_results:
        return jsonify({'error': 'Scan not found'}), 404
    
    result = scan_results[scan_id]
    return jsonify({
        'status': result['status'],
        'progress': result.get('progress', 0),
        'current_tool': result.get('current_tool', ''),
        'errors': result.get('errors', [])
    })


@app.route('/results/<scan_id>')
def get_results(scan_id):
    """Get scan results"""
    if scan_id not in scan_results:
        return jsonify({'error': 'Scan not found'}), 404
    
    result = scan_results[scan_id]
    if result['status'] != 'completed':
        return jsonify({'error': 'Scan not completed'}), 400
    
    return render_template('results.html', 
                         scan_id=scan_id,
                         results=result['results'],
                         summary=result['summary'],
                         errors=result['errors'])


@app.route('/api/results/<scan_id>')
def get_results_json(scan_id):
    """Get scan results as JSON"""
    if scan_id not in scan_results:
        return jsonify({'error': 'Scan not found'}), 404
    
    return jsonify(scan_results[scan_id])


@app.route('/export/<scan_id>')
def export_results(scan_id):
    """Export results as JSON"""
    if scan_id not in scan_results:
        return jsonify({'error': 'Scan not found'}), 404
    
    result = scan_results[scan_id]
    export_path = f'/tmp/scan_results_{scan_id}.json'
    
    with open(export_path, 'w') as f:
        json.dump(result, f, indent=2)
    
    return send_file(export_path, as_attachment=True, 
                    download_name=f'security_scan_{scan_id}.json')


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=8080)
