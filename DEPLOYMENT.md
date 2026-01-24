# Deployment Guide - Credit Approval System

## Development Environment Setup

### Prerequisites
- Python 3.11+
- PostgreSQL 12+
- Redis 6+
- Docker & Docker Compose (for containerized setup)

### Local Development (Without Docker)

1. **Clone Repository**
   ```bash
   git clone <repository-url>
   cd credit-approval-system
   ```

2. **Create Virtual Environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure Database**
   - Install PostgreSQL locally
   - Create database and user:
   ```sql
   CREATE USER credit_user WITH PASSWORD 'credit_password';
   CREATE DATABASE credit_approval_db OWNER credit_user;
   ```

5. **Set Environment Variables**
   ```bash
   cp .env.example .env
   # Edit .env with your local settings
   ```

6. **Run Migrations**
   ```bash
   cd backend
   python manage.py makemigrations
   python manage.py migrate
   ```

7. **Create Superuser**
   ```bash
   python manage.py createsuperuser
   ```

8. **Start Development Server**
   ```bash
   python manage.py runserver
   ```

9. **Start Celery Worker** (in another terminal)
   ```bash
   celery -A config worker -l info
   ```

---

## Docker Deployment

### Quick Start (Recommended)
```bash
docker-compose up --build
```

This starts all services:
- PostgreSQL database
- Redis server
- Django web server (port 8000)
- Celery worker
- Celery Beat scheduler

### After First Start
```bash
# Initialize data
docker-compose exec web python backend/manage.py ingest_data

# Create admin user
docker-compose exec web python backend/manage.py createsuperuser
```

### Stopping Services
```bash
docker-compose down          # Stop containers
docker-compose down -v       # Stop and remove volumes
```

---

## Production Deployment

### 1. Server Setup

#### Option A: AWS EC2
```bash
# Launch EC2 instance (Ubuntu 22.04 LTS)
# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

#### Option B: Heroku
```bash
# Install Heroku CLI
# Login to Heroku
heroku login

# Create app
heroku create credit-approval-system

# Add PostgreSQL addon
heroku addons:create heroku-postgresql:standard-0

# Add Redis addon
heroku addons:create heroku-redis:premium-0

# Deploy
git push heroku main
```

### 2. Environment Configuration

Create `.env.prod`:
```env
DEBUG=False
DJANGO_SETTINGS_MODULE=config.settings.prod
SECRET_KEY=<generate-random-secret-key>
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com

# Database
DATABASE_ENGINE=django.db.backends.postgresql
DATABASE_NAME=credit_approval_prod
DATABASE_USER=credit_prod_user
DATABASE_PASSWORD=<strong-password>
DATABASE_HOST=db
DATABASE_PORT=5432

# Redis
REDIS_URL=redis://redis:6379/0

# Security
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True

# Email (for notifications)
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=<your-email>
EMAIL_HOST_PASSWORD=<app-password>
```

### 3. Update Production Settings

Edit `backend/config/settings/prod.py`:
```python
from .base import *
import os

DEBUG = False
ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', '').split(',')

# Security Settings
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Logging
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'ERROR',
            'class': 'logging.FileHandler',
            'filename': '/var/log/django/error.log',
        },
        'console': {
            'level': 'INFO',
            'class': 'logging.StreamHandler',
        },
    },
    'root': {
        'handlers': ['file', 'console'],
        'level': 'INFO',
    },
}

# Cache
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': os.getenv('REDIS_URL', 'redis://127.0.0.1:6379/1'),
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        }
    }
}
```

### 4. Production Docker Compose

Create `docker-compose.prod.yml`:
```yaml
version: '3.8'

services:
  db:
    image: postgres:15-alpine
    container_name: credit_approval_db_prod
    environment:
      POSTGRES_DB: credit_approval_prod
      POSTGRES_USER: credit_prod_user
      POSTGRES_PASSWORD: ${DATABASE_PASSWORD}
    volumes:
      - postgres_data_prod:/var/lib/postgresql/data
    restart: always
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U credit_prod_user"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    container_name: credit_approval_redis_prod
    volumes:
      - redis_data_prod:/data
    restart: always
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  web:
    build: .
    container_name: credit_approval_web_prod
    command: >
      sh -c "cd backend &&
             gunicorn --bind 0.0.0.0:8000 --workers 4 --timeout 120 config.wsgi:application"
    environment:
      DEBUG: "False"
      DJANGO_SETTINGS_MODULE: config.settings.prod
    volumes:
      - static_volume:/app/staticfiles
      - media_volume:/app/media
    ports:
      - "8000:8000"
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy
    restart: always

  celery:
    build: .
    container_name: credit_approval_celery_prod
    command: >
      sh -c "cd backend &&
             celery -A config worker -l info --concurrency=4"
    environment:
      DEBUG: "False"
      DJANGO_SETTINGS_MODULE: config.settings.prod
    depends_on:
      - db
      - redis
    restart: always

  celery-beat:
    build: .
    container_name: credit_approval_celery_beat_prod
    command: >
      sh -c "cd backend &&
             celery -A config beat -l info"
    environment:
      DEBUG: "False"
      DJANGO_SETTINGS_MODULE: config.settings.prod
    depends_on:
      - db
      - redis
    restart: always

  nginx:
    image: nginx:alpine
    container_name: credit_approval_nginx
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - static_volume:/app/staticfiles:ro
    ports:
      - "80:80"
      - "443:443"
    depends_on:
      - web
    restart: always

volumes:
  postgres_data_prod:
  redis_data_prod:
  static_volume:
  media_volume:
```

### 5. Nginx Configuration

Create `nginx.conf`:
```nginx
upstream django {
    server web:8000;
}

server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;

    location / {
        proxy_pass http://django;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /static/ {
        alias /app/staticfiles/;
    }

    location /media/ {
        alias /app/media/;
    }
}
```

### 6. Database Backups

#### Automated Backup Script
```bash
#!/bin/bash
# backup.sh

BACKUP_DIR="/backups/postgres"
DATE=$(date +%Y%m%d_%H%M%S)
DB_NAME="credit_approval_prod"
DB_USER="credit_prod_user"

# Create backup
docker-compose exec -T db pg_dump -U $DB_USER $DB_NAME | gzip > $BACKUP_DIR/backup_$DATE.sql.gz

# Keep only last 30 backups
find $BACKUP_DIR -name "backup_*.sql.gz" -mtime +30 -delete

echo "Backup completed: $BACKUP_DIR/backup_$DATE.sql.gz"
```

Schedule with crontab:
```bash
0 2 * * * /path/to/backup.sh  # Daily at 2 AM
```

### 7. Monitoring & Logging

#### Using Sentry for Error Tracking
```python
# In settings/prod.py
import sentry_sdk
from sentry_sdk.integrations.django import DjangoIntegration

sentry_sdk.init(
    dsn=os.getenv('SENTRY_DSN'),
    integrations=[DjangoIntegration()],
    traces_sample_rate=0.1,
    send_default_pii=False
)
```

#### Using Prometheus for Metrics
```bash
pip install django-prometheus
```

Update settings:
```python
INSTALLED_APPS += ['django_prometheus']

MIDDLEWARE = ['django_prometheus.middleware.PrometheusMiddleware'] + MIDDLEWARE
```

### 8. SSL/TLS Certificate

Using Let's Encrypt with Certbot:
```bash
docker run -it --rm \
  -v /etc/letsencrypt:/etc/letsencrypt \
  certbot/certbot certonly \
  --standalone \
  -d yourdomain.com \
  -d www.yourdomain.com
```

### 9. Health Checks

Add health check endpoint:
```python
# apps/common/views.py
from rest_framework.decorators import api_view
from rest_framework.response import Response

@api_view(['GET'])
def health_check(request):
    return Response({'status': 'healthy'})

# In urls.py
path('health/', health_check, name='health-check'),
```

### 10. Deployment Steps

```bash
# 1. Pull latest code
git pull origin main

# 2. Build new images
docker-compose -f docker-compose.prod.yml build

# 3. Run migrations
docker-compose -f docker-compose.prod.yml exec web python backend/manage.py migrate

# 4. Collect static files
docker-compose -f docker-compose.prod.yml exec web python backend/manage.py collectstatic --noinput

# 5. Start services
docker-compose -f docker-compose.prod.yml up -d

# 6. Verify
curl https://yourdomain.com/health/
```

### 11. Performance Optimization

#### Database
```sql
-- Create indexes
CREATE INDEX idx_loan_customer ON loans(customer_id);
CREATE INDEX idx_loan_created ON loans(created_at);
CREATE INDEX idx_customer_phone ON customers(phone_number);
```

#### Caching
```python
# Cache credit score
from django.core.cache import cache

@cache.cached(timeout=3600)
def get_customer_credit_score(customer_id):
    return CreditScoreService.calculate_credit_score(customer_id)
```

#### Rate Limiting
```python
pip install djangorestframework-simplejwt
```

### 12. Security Checklist

- [ ] Change default SECRET_KEY
- [ ] Set DEBUG=False
- [ ] Update ALLOWED_HOSTS
- [ ] Enable HTTPS
- [ ] Configure CORS properly
- [ ] Implement rate limiting
- [ ] Use strong database password
- [ ] Enable database encryption
- [ ] Set up WAF (Web Application Firewall)
- [ ] Regular security updates
- [ ] Monitor logs for suspicious activity
- [ ] Implement API key authentication
- [ ] Use environment variables for secrets

---

## Monitoring & Maintenance

### System Metrics
```bash
# Check Docker resource usage
docker stats

# View logs
docker-compose logs -f web
docker-compose logs -f celery
docker-compose logs -f db
```

### Database Maintenance
```bash
# Connect to database
docker-compose exec db psql -U credit_user -d credit_approval_db

# Run analysis
ANALYZE;

# Check table size
SELECT schemaname, tablename, 
       pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables 
WHERE schemaname NOT IN ('pg_catalog', 'information_schema');
```

### Performance Tuning
```sql
-- Analyze slow queries
EXPLAIN ANALYZE SELECT ...;

-- Update statistics
VACUUM ANALYZE;
```

---

## Troubleshooting

### High Memory Usage
```bash
# Identify memory-heavy processes
docker stats

# Reduce Celery workers
# In docker-compose.prod.yml, change:
# --concurrency=4  to  --concurrency=2
```

### Database Connection Pool
```python
# In settings/prod.py
DATABASES = {
    'default': {
        ...
        'CONN_MAX_AGE': 600,
        'OPTIONS': {
            'connect_timeout': 10,
        }
    }
}
```

### Slow API Responses
1. Enable query logging
2. Check database indexes
3. Implement caching
4. Use CDN for static files
5. Scale horizontally

---

## Rollback Procedure

```bash
# If new deployment has issues
docker-compose -f docker-compose.prod.yml down

# Restore previous version
git checkout <previous-commit>
docker-compose -f docker-compose.prod.yml up -d

# Restore database backup
docker-compose exec db psql -U credit_prod_user credit_approval_prod < backup_20240123_020000.sql
```

---

**Last Updated**: January 23, 2026
**Deployment Version**: 1.0.0
