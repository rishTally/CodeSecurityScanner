# Security Scanner Configuration

# Application Settings
DEBUG = True
HOST = '0.0.0.0'
PORT = 5000

# File Upload Settings
MAX_CONTENT_LENGTH = 500 * 1024 * 1024  # 500MB
ALLOWED_EXTENSIONS = {'.zip'}
UPLOAD_FOLDER = '/tmp/security_scans'

# Scan Timeouts (seconds)
SEMGREP_TIMEOUT = 300       # 5 minutes
TRIVY_TIMEOUT = 300         # 5 minutes
OSV_TIMEOUT = 300           # 5 minutes
DEPENDENCY_CHECK_TIMEOUT = 600  # 10 minutes

# NVD API Configuration
NVD_API_KEY = "66e59a90-5e13-4a36-b4af-c687efecae78"

# Semgrep Configuration
SEMGREP_CONFIGS = [
    'p/cwe-top-25',
    'p/owasp-top-ten',
    # Add more: 'p/security-audit', 'p/secrets', etc.
]

# Trivy Configuration
TRIVY_SCANNERS = ['vuln', 'secret', 'misconfig']
TRIVY_SEVERITY = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']

# Cleanup Settings
AUTO_CLEANUP_ENABLED = False
CLEANUP_AFTER_HOURS = 24  # Delete scan results after X hours

# Results Storage
USE_DATABASE = False  # Set to True to use persistent storage
DATABASE_URL = 'postgresql://user:password@localhost/scanner'

# Security Settings
REQUIRE_AUTH = False
API_RATE_LIMIT = 10  # requests per minute
MAX_CONCURRENT_SCANS = 3

# Logging
LOG_LEVEL = 'INFO'
LOG_FILE = '/tmp/security_scanner.log'
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
