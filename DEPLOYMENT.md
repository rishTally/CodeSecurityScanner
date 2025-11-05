# Production Deployment Guide

This guide covers deploying the Security Scanner web application to production.

## Prerequisites

- Linux server (Ubuntu 20.04+ recommended)
- Python 3.8+
- All scanning tools installed
- Domain name (optional)
- SSL certificate (recommended)

## Option 1: Gunicorn + Nginx (Recommended)

### 1. Install System Dependencies

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python and tools
sudo apt install python3 python3-pip python3-venv nginx -y

# Install scanning tools
pip3 install semgrep
sudo snap install trivy
# ... install other tools
```

### 2. Setup Application

```bash
# Create application directory
sudo mkdir -p /opt/security-scanner
cd /opt/security-scanner

# Copy application files
sudo cp -r /path/to/your/app/* .

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install gunicorn
```

### 3. Create Systemd Service

```bash
sudo nano /etc/systemd/system/security-scanner.service
```

Add:

```ini
[Unit]
Description=Security Scanner Web Application
After=network.target

[Service]
Type=notify
User=www-data
Group=www-data
WorkingDirectory=/opt/security-scanner
Environment="PATH=/opt/security-scanner/venv/bin"
ExecStart=/opt/security-scanner/venv/bin/gunicorn \
    --workers 4 \
    --bind unix:/opt/security-scanner/security-scanner.sock \
    --timeout 600 \
    --log-level info \
    --access-logfile /var/log/security-scanner/access.log \
    --error-logfile /var/log/security-scanner/error.log \
    app:app

[Install]
WantedBy=multi-user.target
```

### 4. Configure Nginx

```bash
sudo nano /etc/nginx/sites-available/security-scanner
```

Add:

```nginx
upstream security_scanner {
    server unix:/opt/security-scanner/security-scanner.sock fail_timeout=0;
}

server {
    listen 80;
    server_name scanner.yourdomain.com;  # Change this

    # Redirect HTTP to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name scanner.yourdomain.com;  # Change this

    # SSL Configuration
    ssl_certificate /etc/ssl/certs/your-cert.crt;
    ssl_certificate_key /etc/ssl/private/your-key.key;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    # Upload size limit
    client_max_body_size 500M;

    # Timeouts for long-running scans
    proxy_read_timeout 600s;
    proxy_connect_timeout 600s;
    proxy_send_timeout 600s;

    location / {
        proxy_pass http://security_scanner;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Static files (if you add any)
    location /static {
        alias /opt/security-scanner/static;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
}
```

### 5. Enable and Start Services

```bash
# Create log directory
sudo mkdir -p /var/log/security-scanner
sudo chown www-data:www-data /var/log/security-scanner

# Enable Nginx site
sudo ln -s /etc/nginx/sites-available/security-scanner /etc/nginx/sites-enabled/
sudo nginx -t  # Test configuration
sudo systemctl restart nginx

# Enable and start application
sudo systemctl enable security-scanner
sudo systemctl start security-scanner
sudo systemctl status security-scanner
```

## Option 2: Docker Deployment

### 1. Create Dockerfile

```dockerfile
FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    wget \
    curl \
    gnupg \
    && rm -rf /var/lib/apt/lists/*

# Install scanning tools
RUN pip install semgrep
RUN wget -qO - https://aquasecurity.github.io/trivy-repo/deb/public.key | apt-key add - && \
    echo "deb https://aquasecurity.github.io/trivy-repo/deb $(lsb_release -sc) main" | tee -a /etc/apt/sources.list.d/trivy.list && \
    apt-get update && apt-get install trivy -y

# Install .NET SDK
RUN wget https://dot.net/v1/dotnet-install.sh -O dotnet-install.sh && \
    chmod +x dotnet-install.sh && \
    ./dotnet-install.sh --channel 8.0

# Set working directory
WORKDIR /app

# Copy application
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install gunicorn

COPY . .

# Create upload directory
RUN mkdir -p /tmp/security_scans

# Expose port
EXPOSE 5000

# Run application
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "--timeout", "600", "app:app"]
```

### 2. Create docker-compose.yml

```yaml
version: '3.8'

services:
  scanner:
    build: .
    ports:
      - "5000:5000"
    volumes:
      - ./scans:/tmp/security_scans
    environment:
      - NVD_API_KEY=${NVD_API_KEY}
    restart: unless-stopped
    
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/conf.d/default.conf
      - ./certs:/etc/nginx/certs
    depends_on:
      - scanner
    restart: unless-stopped
```

### 3. Build and Run

```bash
# Build image
docker-compose build

# Start services
docker-compose up -d

# View logs
docker-compose logs -f scanner
```

## Security Hardening

### 1. Add Authentication

Install Flask-Login:

```bash
pip install Flask-Login
```

Update `app.py` to add basic auth:

```python
from flask_login import LoginManager, login_required

login_manager = LoginManager()
login_manager.init_app(app)

@app.route('/upload', methods=['POST'])
@login_required
def upload_file():
    # ... existing code
```

### 2. Rate Limiting

```bash
pip install Flask-Limiter
```

```python
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(
    app,
    key_func=get_remote_address,
    default_limits=["10 per minute"]
)
```

### 3. Input Validation

Add file validation:

```python
def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() == 'zip'

def validate_zip(zip_path):
    try:
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            # Check for zip bombs
            total_size = sum(info.file_size for info in zip_ref.filelist)
            if total_size > 1_000_000_000:  # 1GB limit
                return False
        return True
    except:
        return False
```

### 4. Environment Variables

Use python-dotenv:

```bash
pip install python-dotenv
```

Create `.env`:

```
NVD_API_KEY=your-key-here
SECRET_KEY=your-secret-key
DATABASE_URL=postgresql://...
```

Update `app.py`:

```python
from dotenv load_dotenv
load_dotenv()

NVD_API_KEY = os.getenv('NVD_API_KEY')
```

## Monitoring

### Setup Logging

```python
import logging
from logging.handlers import RotatingFileHandler

handler = RotatingFileHandler(
    'scanner.log',
    maxBytes=10000000,
    backupCount=5
)
handler.setLevel(logging.INFO)
app.logger.addHandler(handler)
```

### Health Check Endpoint

```python
@app.route('/health')
def health_check():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat()
    })
```

## Backup Strategy

### Database Backups (if using persistent storage)

```bash
# Daily backup cron job
0 2 * * * pg_dump scanner_db > /backups/scanner_$(date +\%Y\%m\%d).sql
```

### Application Backups

```bash
# Backup script
#!/bin/bash
tar -czf /backups/app_$(date +%Y%m%d).tar.gz /opt/security-scanner
```

## Performance Optimization

### 1. Use Redis for Session Storage

```bash
pip install redis flask-session
```

```python
from flask_session import Session
import redis

app.config['SESSION_TYPE'] = 'redis'
app.config['SESSION_REDIS'] = redis.from_url('redis://localhost:6379')
Session(app)
```

### 2. Implement Queue System

Use Celery for background tasks:

```bash
pip install celery redis
```

```python
from celery import Celery

celery = Celery('scanner', broker='redis://localhost:6379')

@celery.task
def scan_project(scan_id, project_path, output_dir):
    # ... scanning logic
```

### 3. Cache Results

```python
from flask_caching import Cache

cache = Cache(app, config={
    'CACHE_TYPE': 'redis',
    'CACHE_REDIS_URL': 'redis://localhost:6379'
})

@cache.memoize(timeout=3600)
def get_scan_results(scan_id):
    # ... fetch results
```

## Troubleshooting

### View Logs

```bash
# Application logs
sudo journalctl -u security-scanner -f

# Nginx logs
sudo tail -f /var/log/nginx/error.log
```

### Restart Services

```bash
sudo systemctl restart security-scanner
sudo systemctl restart nginx
```

### Check Service Status

```bash
sudo systemctl status security-scanner
sudo netstat -tulpn | grep 5000
```

## Scaling

For high-traffic deployments:

1. **Load Balancer**: Use HAProxy or AWS ELB
2. **Multiple Workers**: Increase Gunicorn workers
3. **Horizontal Scaling**: Deploy multiple instances
4. **Queue System**: Implement Celery with Redis
5. **Database**: Use PostgreSQL or MongoDB for persistence

---

**Remember**: Always test deployments in a staging environment first!
