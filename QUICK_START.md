# 🚀 Quick Start Guide - Digital Employees MVP

**⏱️ Setup Time:** 10-15 minutes  
**Level:** Beginner-friendly

---

## 📦 Prerequisites

- **Docker Desktop** installed ([download](https://www.docker.com/products/docker-desktop))
- **8GB RAM** available (4GB minimum)
- **10GB disk space**

---

## ⚡ 3-Step Setup

### Step 1: Clone & Configure (2 min)

```bash
# Clone repository
git clone <repository-url> digital_employees
cd digital_employees

# Copy environment file
cp .env.example .env

# (Optional) Edit .env for secure passwords
# nano .env
```

### Step 2: Build & Start (5-10 min)

```bash
# Build all containers (first time takes 5-10 min)
docker-compose build

# Start services
docker-compose up -d

# Check status (wait until all show "healthy")
docker-compose ps
```

**Expected Output:**
```
NAME                          STATUS          PORTS
digital_employees_db          Up (healthy)    5432/tcp
digital_employees_backend     Up (healthy)    8000/tcp
digital_employees_frontend    Up (healthy)    80/tcp
```

### Step 3: Access Application (1 min)

```bash
# Open browser
http://localhost
```

**Demo Credentials:**
- Username: `demo@example.com`
- Password: `demo123`

---

## ✅ Verify Installation

### Check Health
```bash
# Frontend health
curl http://localhost/health
# Expected: "healthy"

# Backend health
curl http://localhost:8000/health
# Expected: {"status":"healthy", "database":"connected"}
```

### Test Demo Controls
1. Login to application
2. Press **F12** (open browser console)
3. Run: `localStorage.setItem('enable-demo-controls', 'true')`
4. Reload page (Ctrl+R)
5. Purple **Demo Controls** button should appear (bottom-left)

---

## 🎬 Demo Scenarios

### Scenario 1: Al-Khobar Fire (Default)
- **Location:** Al-Khobar city (Eastern Province)
- **Event:** Critical fire emergency
- **Date:** Feb 27, 2026, 3:45 PM
- **Features:**
  - Red alert marker on map
  - Executive dashboard shows degraded health scores
  - Pending actions for approval

### Scenario 2: Normal Day
1. Open **Demo Controls** (purple button)
2. Click **✅ يوم عادي** card
3. Map shows routine operations only
4. No critical alerts

### Scenario 3: Multi-Crisis
1. Open **Demo Controls**
2. Click **⚠️ أزمة متعددة** card
3. Map shows 3 simultaneous emergencies:
   - Fire
   - Flood
   - Power outage

---

## 🛑 Shutdown

```bash
# Stop services (preserves data)
docker-compose down

# Stop and delete data (fresh start)
docker-compose down -v
```

---

## 🔧 Troubleshooting

### Port Already in Use
```bash
# Check what's using port 80
sudo lsof -i :80

# Edit docker-compose.yml, change port:
ports:
  - "8080:80"  # Use 8080 instead

# Restart
docker-compose up -d
```

### Database Not Ready
```bash
# Wait 10 seconds, then restart backend
docker-compose restart backend

# Check logs
docker-compose logs backend
```

### Frontend White Screen
```bash
# Hard refresh browser (clear cache)
Ctrl + Shift + R  # or Cmd + Shift + R on Mac

# Rebuild frontend
docker-compose build --no-cache frontend
docker-compose up -d frontend
```

---

## 📖 Next Steps

- **Full Documentation:** See [DEPLOYMENT_RUNBOOK.md](DEPLOYMENT_RUNBOOK.md)
- **Pre-Demo Checklist:** [PRE_DEMO_CHECKLIST.md](PRE_DEMO_CHECKLIST.md)
- **API Docs:** http://localhost:8000/docs

---

## 🆘 Support

**Health Check Script:**
```bash
# Check all services at once
docker-compose ps && \
curl -s http://localhost/health && \
curl -s http://localhost:8000/health | jq
```

**Contact:** support@digitalemployees.sa

---

**🎯 You're Ready! Open http://localhost and start exploring.**
