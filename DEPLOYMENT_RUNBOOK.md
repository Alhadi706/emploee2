# 📘 Deployment Runbook - Digital Employees MVP
## دليل النشر والتشغيل - موظف رقمي

**Version:** 1.0  
**Last Updated:** Feb 2026  
**Environment:** Production Demo

---

## 📋 Pre-Deployment Checklist

### ✅ Prerequisites
- [ ] Docker installed (v20.10+)
- [ ] Docker Compose installed (v2.0+)
- [ ] Git installed
- [ ] 4GB+ RAM available
- [ ] 10GB+ disk space available
- [ ] Ports available: 80 (frontend), 8000 (backend), 5432 (postgres)

### ✅ Pre-Flight Checks
- [ ] Code pushed to repository (latest commit)
- [ ] `.env` file configured (copy from `.env.example`)
- [ ] Database credentials secure (changed from defaults)
- [ ] JWT secret key set (min 32 chars)
- [ ] Demo data prepared (backend/demo_data.json)

---

## 🚀 Deployment Steps

### Step 1: Clone & Prepare
```bash
# Clone repository
git clone <repository-url> digital_employees
cd digital_employees

# Copy environment file
cp .env.example .env

# Edit .env with secure credentials
nano .env  # or vim/code
```

**Required Changes in `.env`:**
```bash
POSTGRES_PASSWORD=<strong-password-here>
JWT_SECRET_KEY=<random-32-char-string>
```

### Step 2: Build Images
```bash
# Build all Docker images (takes 5-10 minutes first time)
docker-compose build

# Expected output:
# [+] Building 234.5s (frontend: 120s, backend: 45s, postgres: instant)
```

**🔍 Troubleshooting Build Errors:**
- **Error:** `npm ERR! code ELIFECYCLE`
  - **Fix:** Check frontend/package.json syntax, run `npm install` locally first
- **Error:** `pip install failed`
  - **Fix:** Check backend/requirements.txt, verify Python 3.11 compatible packages

### Step 3: Start Services
```bash
# Start all services (detached mode)
docker-compose up -d

# Check status
docker-compose ps

# Expected output:
# NAME                          STATUS          PORTS
# digital_employees_db          Up (healthy)    5432/tcp
# digital_employees_backend     Up (healthy)    8000/tcp
# digital_employees_frontend    Up (healthy)    80/tcp
```

### Step 4: Verify Health
```bash
# Check logs (all services)
docker-compose logs

# Check specific service
docker-compose logs backend

# Test health endpoints
curl http://localhost/health          # Frontend (should return "healthy")
curl http://localhost:8000/health     # Backend (should return JSON)

# Test database connection
docker-compose exec postgres psql -U digital -d digital_employees -c "SELECT 1;"
```

**Expected Backend Health Response:**
```json
{
  "status": "healthy",
  "database": "connected",
  "timestamp": "2026-02-27T15:45:00Z"
}
```

### Step 5: Initialize Demo Data
```bash
# Run database migrations (if any)
docker-compose exec backend alembic upgrade head

# Load demo data
docker-compose exec backend python load_demo_data.py

# Verify data loaded
docker-compose exec postgres psql -U digital -d digital_employees -c "SELECT COUNT(*) FROM municipalities;"
# Expected: 289 (Saudi municipalities)
```

### Step 6: Access Application
```bash
# Open browser
http://localhost

# Login credentials (demo)
# Username: demo@example.com
# Password: demo123
```

**Expected Landing Page:**
- ✅ Login form appears
- ✅ Arabic RTL layout
- ✅ No console errors (F12 Developer Tools)

---

## 🔧 Post-Deployment Configuration

### Enable Demo Controls (Production)
```bash
# In browser console (F12)
localStorage.setItem('enable-demo-controls', 'true')

# Reload page
location.reload()

# Purple "Demo Controls" button should appear (bottom-left)
```

### Switch Scenarios
1. Click **Demo Controls** button (⚙️ purple, bottom-left)
2. Select scenario:
   - ✅ **يوم عادي** (Normal day) - No emergencies
   - 🔥 **حريق الخبر** (Al-Khobar fire) - Default scenario
   - ⚠️ **أزمة متعددة** (Multi-crisis) - 3 simultaneous emergencies
3. Panel auto-closes, data reloads

### Time Travel (Simulate Historical Date)
1. Open **Demo Controls**
2. Scroll to **السفر عبر الزمن** section
3. Enter date/time (e.g., `2026-02-27 15:45`)
4. Click **تطبيق**
5. Toast notification confirms time change

---

## 📊 Monitoring & Logs

### View Logs
```bash
# All services (follow)
docker-compose logs -f

# Specific service (last 100 lines)
docker-compose logs --tail=100 backend

# Search logs
docker-compose logs backend | grep ERROR
```

### Resource Usage
```bash
# Container stats (CPU, memory)
docker stats

# Disk usage
docker system df

# Network inspect
docker network inspect digital_employees_network
```

### Health Checks
```bash
# Check all health statuses
docker-compose ps

# Manual health check
docker-compose exec backend python -c "import requests; print(requests.get('http://localhost:8000/health').json())"
```

---

## 🛑 Shutdown & Cleanup

### Graceful Shutdown
```bash
# Stop all services (preserves data)
docker-compose down

# Verify stopped
docker-compose ps
```

### Full Cleanup (⚠️ Deletes Data)
```bash
# Stop and remove volumes (DATABASE WILL BE DELETED)
docker-compose down -v

# Remove images
docker-compose down --rmi all

# Verify cleanup
docker ps -a
docker volume ls
```

---

## 🔥 Troubleshooting Guide

### Issue 1: Frontend Not Loading
**Symptoms:** White screen, "Connection refused" error

**Diagnosis:**
```bash
# Check container status
docker-compose ps frontend

# Check logs
docker-compose logs frontend

# Check port binding
netstat -tuln | grep 80
```

**Solutions:**
1. Port 80 already in use:
   ```bash
   # Edit docker-compose.yml, change port mapping
   ports:
     - "8080:80"  # Use port 8080 instead
   ```
2. Build failed:
   ```bash
   docker-compose build --no-cache frontend
   docker-compose up -d frontend
   ```

### Issue 2: Backend API Errors
**Symptoms:** 500 Internal Server Error, "Database connection failed"

**Diagnosis:**
```bash
# Check backend logs
docker-compose logs backend | tail -50

# Test database connection
docker-compose exec backend python -c "from sqlalchemy import create_engine; engine = create_engine('postgresql://digital:DigitalPass2026!@postgres:5432/digital_employees'); conn = engine.connect(); print('Connected!')"
```

**Solutions:**
1. Database not ready:
   ```bash
   # Wait for postgres healthcheck
   docker-compose up -d postgres
   sleep 10
   docker-compose up -d backend
   ```
2. Wrong credentials:
   ```bash
   # Check .env file
   cat .env | grep POSTGRES_
   ```

### Issue 3: Database Connection Refused
**Symptoms:** `psql: error: connection to server at "postgres" (172.x.x.x), port 5432 failed`

**Diagnosis:**
```bash
# Check postgres status
docker-compose ps postgres

# Check postgres logs
docker-compose logs postgres | tail -30
```

**Solutions:**
1. Postgres not healthy:
   ```bash
   docker-compose restart postgres
   docker-compose exec postgres pg_isready -U digital
   ```
2. Network issue:
   ```bash
   docker network inspect digital_employees_network
   ```

### Issue 4: Demo Data Not Loading
**Symptoms:** Empty tables, "No municipalities found"

**Solution:**
```bash
# Re-run data loader
docker-compose exec backend python load_demo_data.py --force

# Verify
docker-compose exec postgres psql -U digital -d digital_employees -c "SELECT COUNT(*) FROM municipalities;"
```

---

## 🔄 Update & Rollback

### Update to New Version
```bash
# Pull latest code
git pull origin main

# Rebuild changed services
docker-compose build

# Restart with zero downtime (rolling update)
docker-compose up -d --no-deps --build backend frontend

# Verify health
docker-compose ps
```

### Rollback to Previous Version
```bash
# Stop services
docker-compose down

# Checkout previous commit
git log --oneline  # Find commit hash
git checkout <commit-hash>

# Rebuild and restart
docker-compose build
docker-compose up -d

# Verify
docker-compose logs -f
```

---

## 📞 Support & Escalation

### Quick Diagnostics Script
```bash
#!/bin/bash
# Save as check_health.sh

echo "=== Digital Employees Health Check ==="
echo ""
echo "1. Container Status:"
docker-compose ps
echo ""
echo "2. Frontend Health:"
curl -s http://localhost/health
echo ""
echo "3. Backend Health:"
curl -s http://localhost:8000/health | jq
echo ""
echo "4. Database Connection:"
docker-compose exec -T postgres psql -U digital -d digital_employees -c "SELECT 1;" 2>&1
echo ""
echo "5. Resource Usage:"
docker stats --no-stream
echo ""
echo "6. Recent Errors (Backend):"
docker-compose logs backend | grep -i error | tail -5
echo ""
echo "=== End Health Check ==="
```

**Run:**
```bash
chmod +x check_health.sh
./check_health.sh > health_report.txt
```

### Emergency Contacts
- **Technical Lead:** [Your Name] - [Email]
- **DevOps:** [Team Email]
- **On-Call:** [Phone Number]

---

## 📅 Maintenance Schedule

### Daily Tasks
- [ ] Check health endpoints (automated monitoring recommended)
- [ ] Review error logs (`docker-compose logs | grep ERROR`)
- [ ] Verify disk space (`df -h`)

### Weekly Tasks
- [ ] Backup database (`docker-compose exec postgres pg_dump -U digital digital_employees > backup.sql`)
- [ ] Update Docker images (`docker-compose pull`)
- [ ] Review resource usage trends

### Monthly Tasks
- [ ] Security updates (rebuild images with latest base images)
- [ ] Rotate logs (`docker-compose logs > archive.log && docker-compose restart`)
- [ ] Performance audit

---

## 🔐 Security Notes

### Production Hardening Checklist
- [ ] Change default passwords (POSTGRES_PASSWORD)
- [ ] Generate strong JWT secret (32+ chars, random)
- [ ] Enable HTTPS (add reverse proxy with SSL)
- [ ] Set up firewall rules (only allow 80/443)
- [ ] Enable rate limiting (nginx)
- [ ] Regular security patches (weekly)
- [ ] Backup encryption (at rest)

### Sensitive Files (Do Not Commit)
- `.env` (contains passwords)
- `*.log` (may contain sensitive info)
- `backup.sql` (database dump)

**Add to `.gitignore`:**
```bash
.env
*.log
backup.sql
```

---

## 📖 Additional Resources

- **Docker Compose Docs:** https://docs.docker.com/compose/
- **FastAPI Deployment:** https://fastapi.tiangolo.com/deployment/docker/
- **Nginx Configuration:** https://nginx.org/en/docs/

---

**🎯 End of Runbook**  
*For questions, contact: support@digitalemployees.sa*
