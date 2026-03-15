# 📦 Digital Employees MVP - v1.0.0-demo

**Intelligent GIS & Business Management Platform**  
🇸🇦 **Saudi Arabia - Ministry of Municipal Affairs**

[![Version](https://img.shields.io/badge/version-1.0.0--demo-purple)](VERSION_FREEZE_v1.0.0-demo.md)
[![Status](https://img.shields.io/badge/status-frozen-red)](VERSION_FREEZE_v1.0.0-demo.md)
[![License](https://img.shields.io/badge/license-proprietary-gray)]()

---

## 🎯 Overview

**Digital Employees** is a next-generation municipal management platform that uses GIS, AI, and real-time data to empower decision-makers at all levels (CXO, Ministry, Analyst).

**v1.0.0-demo** is the official frozen demo version for stakeholder presentations (Feb-Mar 2026).

---

## ✨ Key Features

### 🗺️ MapViewPage
- **Interactive map** with alert markers (priority-based colors)
- **Detail panel** (slide-in) with impact assessment
- **Acknowledge actions** with toast notifications
- **Real-time scenario switching** (Fire, Normal, Multi-Crisis)

### 📊 ExecutiveDashboardPage
- **Health score cards** (Operational, Financial, Risk)
- **Action approval workflow** with AI recommendations
- **Yesterday summary** (highlights, metrics)
- **Loading skeletons** for better UX

### 🏛️ MinistryDashboardPage
- **Regional map** (Eastern Province) with municipality circles
- **Entity ranking table** (12 municipalities, sortable)
- **Budget comparison** with progress bars
- **Critical alerts** (emergency intervention required)

### 🎮 Demo Controls (Dev Mode)
- **Scenario switching**: Normal, Fire, Multi-Crisis
- **Time travel**: Simulate historical/future data
- **Mode toggle**: Demo data vs. Live API
- **Reset demo**: Clear localStorage, reload app

### 🛡️ Error Handling (NEW - Phase 23)
- **ErrorBoundary**: Catches React crashes, shows fallback UI
- **Toast notifications**: Success/Error/Warning/Info (replaces `alert()`)
- **Loading states**: Spinners + skeletons (card/table/chart)
- **Empty states**: No data, no search results, no alerts
- **Network status**: Online/offline detection banner

---

## 🚀 Quick Start

### Prerequisites
- Docker Desktop installed
- 8GB RAM, 10GB disk space
- Ports available: 80, 8000, 5432

### 3-Step Setup
```bash
# 1. Clone & Configure
git clone <repo-url> digital_employees
cd digital_employees
cp .env.example .env

# 2. Build & Start
docker-compose build
docker-compose up -d

# 3. Access
# http://localhost
# Login: demo@example.com / demo123
```

**Health Check:**
```bash
curl http://localhost/health          # Frontend
curl http://localhost:8000/health     # Backend
```

📖 **Full Guide:** [QUICK_START.md](QUICK_START.md)

---

## 📚 Documentation

| Document | Purpose |
|----------|---------|
| [QUICK_START.md](QUICK_START.md) | 3-step beginner setup |
| [DEPLOYMENT_RUNBOOK.md](DEPLOYMENT_RUNBOOK.md) | Complete deployment guide (60+ sections) |
| [PRE_DEMO_CHECKLIST.md](PRE_DEMO_CHECKLIST.md) | Pre-presentation validation (50+ items) |
| [CHANGELOG.md](CHANGELOG.md) | Complete version history |
| [VERSION_FREEZE_v1.0.0-demo.md](VERSION_FREEZE_v1.0.0-demo.md) | Freeze policy & procedures |
| [UX_CONSISTENCY_AUDIT_v1.0.0-demo.md](UX_CONSISTENCY_AUDIT_v1.0.0-demo.md) | UX audit report (92% A-) |

---

## 🛠️ Tech Stack

### Frontend
- **React 18.3** + **TypeScript** + **Vite**
- **React Router 6.22** (navigation)
- **Leaflet 1.9.4** + React-Leaflet (maps)
- **TanStack Query 5.28** (data fetching)
- **Zustand 4.5** (state management)
- **Tailwind CSS 3.4** (styling)
- **Lucide React** (icons)

### Backend
- **FastAPI 0.115** (API framework)
- **Uvicorn 0.31** (ASGI server)
- **PostgreSQL 15** (database)
- **SQLAlchemy 2.0** (ORM)
- **Pydantic 2.9** (validation)

### Deployment
- **Docker Compose 3.8** (orchestration)
- **Nginx** (reverse proxy, static asset serving)
- **Multi-stage builds** (optimized images)

---

## 📂 Project Structure

```
digital_employees/
├── frontend/               # React application
│   ├── src/
│   │   ├── components/     # Reusable components (15 files)
│   │   ├── pages/          # Main pages (4 files)
│   │   ├── data/           # Demo data (demoData.ts)
│   │   ├── types/          # TypeScript types
│   │   ├── lib/            # Utilities
│   │   ├── main.tsx        # Entry point (ErrorBoundary + ToastProvider)
│   │   └── App.tsx         # Root component (NetworkStatus + DemoControls)
│   ├── Dockerfile          # Multi-stage build (Node → Nginx)
│   ├── nginx.conf          # Reverse proxy config
│   └── package.json        # Dependencies (v1.0.0-demo)
│
├── backend/                # FastAPI application
│   ├── main.py             # Entry point (v1.0.0-demo)
│   ├── routers/            # API routers (modular)
│   ├── utils/              # Helpers
│   ├── Dockerfile          # Python 3.11 image
│   └── requirements.txt    # Dependencies
│
├── docker-compose.yml      # 3 services (postgres, backend, frontend)
├── .env.example            # Environment variables template
├── QUICK_START.md          # Quick setup guide
├── DEPLOYMENT_RUNBOOK.md   # Full deployment guide
├── PRE_DEMO_CHECKLIST.md   # Pre-demo validation
├── CHANGELOG.md            # Version history
├── VERSION_FREEZE_v1.0.0-demo.md  # Freeze document
└── UX_CONSISTENCY_AUDIT_v1.0.0-demo.md  # UX audit
```

---

## 🎬 Demo Scenarios

### 1. Al-Khobar Fire (Default) 🔥
- **Location:** Al-Khobar, Eastern Province (26.2928°N, 50.2081°E)
- **Date:** Feb 27, 2026, 3:45 PM
- **Severity:** Critical (Priority 1)
- **Affected Assets:** 3 (schools, hospital, stadium)
- **Recommended Actions:** Deploy fire brigade, evacuate 2km radius, alert hospitals

### 2. Normal Day ✅
- **No critical emergencies**
- **Routine operations** (250 work orders)
- **All health scores:** Green (>85%)
- **Budget utilization:** On track

### 3. Multi-Crisis ⚠️ (Future Phase 24)
- **3 simultaneous emergencies:** Fire + Flood + Power outage
- **Demonstrates:** System handling multiple events
- **Status:** Mockup data prepared (not yet implemented)

---

## 🔐 Demo Credentials

**Username:** `demo@example.com`  
**Password:** `demo123`

**Note:** Authentication is placeholder (frontend only, no backend validation in demo mode).

---

## 🎮 Enable Demo Controls

**In browser console (F12):**
```javascript
localStorage.setItem('enable-demo-controls', 'true')
location.reload()
```

**Purple button** (⚙️) appears in bottom-left corner.

**Features:**
- Switch scenarios (Fire, Normal, Crisis)
- Toggle demo/live mode
- Time travel (simulate date/time)
- Reset demo (clear localStorage)

---

## 🔒 Version Freeze Status

**Version:** 1.0.0-demo  
**Freeze Date:** February 28, 2026  
**Status:** 🔴 **FROZEN** (No changes allowed)

### Allowed During Freeze:
- ✅ **Hotfixes** (P0 crashes only)
- ✅ **Documentation** (typo fixes)

### Not Allowed:
- ❌ **New features**
- ❌ **Architecture changes**
- ❌ **Dependency updates**

**Unfreeze:** March 15, 2026 (post-demo review)

📄 **Policy:** [VERSION_FREEZE_v1.0.0-demo.md](VERSION_FREEZE_v1.0.0-demo.md)

---

## 🐛 Known Limitations (Demo Version)

### Data
- ✅ **Static demo data** only (no live API)
- ✅ **289 municipalities** (Saudi Arabia) - hardcoded
- ✅ **5 demo alerts** (Al-Khobar fire scenario)
- ✅ **12 ministry entities** (Eastern Province)

### Features
- ⏳ **No backend integration** (frontend uses demoData.ts)
- ⏳ **No authentication** (demo login bypasses backend)
- ⏳ **No database** (all data in memory)
- ⏳ **No real-time updates** (no WebSocket)
- ⏳ **No search/filters** (Phase 24)
- ⏳ **No exports** (buttons show toast only)

**Roadmap:** Phase 24 (v1.1.0) will add live API integration & CRUD operations.

---

## 📊 Statistics

| Metric | Value |
|--------|-------|
| **Total Files** | 42 TypeScript/TSX, 15 Python |
| **Total Lines** | ~8,500 (frontend: 5,200, backend: 3,300) |
| **Components** | 15 React components |
| **Pages** | 4 main pages (Login, MapView, Executive, Ministry) |
| **Docker Images** | 3 (PostgreSQL, FastAPI, React/Nginx) |
| **Build Time** | ~10 min (first build), ~2 min (subsequent) |
| **Bundle Size** | ~850KB (gzipped) |
| **Dependencies** | 23 frontend, 18 backend |
| **UX Score** | 92% (A-) |

---

## 🚦 Health Check

### Manual Check
```bash
# All services
docker-compose ps

# Frontend
curl http://localhost/health
# Expected: "healthy"

# Backend
curl http://localhost:8000/health
# Expected: {"status":"healthy","database":"connected"}

# Database
docker-compose exec postgres psql -U digital -d digital_employees -c "SELECT 1;"
# Expected: 1 row returned
```

### Automated Script
```bash
# Health check script (from DEPLOYMENT_RUNBOOK.md)
./check_health.sh
```

---

## 🔄 Unfreeze Process (Post-Demo)

**Date:** March 15, 2026 (approx.)

**Steps:**
1. **Stakeholder Review:** Collect feedback from all presentations
2. **Retrospective:** Document lessons learned
3. **Phase 24 Planning:** Create backlog (live API, CRUD, search)
4. **Branch Strategy:** Create `develop` from `v1.0.0-demo` tag
5. **Version Bump:** Start work on `v1.1.0` (production-ready)

---

## 📞 Support & Contacts

**Email:** support@digitalemployees.sa  
**Documentation:** See files above  
**Emergency:** Tech Lead (see VERSION_FREEZE document)

---

## 🏆 Credits

**Team:** Digital Employees Engineering  
**Client:** Saudi Ministry of Municipal Affairs  
**Platform:** D-Me.ly  

**Contributors:**
- Backend Team (FastAPI, PostgreSQL, GIS)
- Frontend Team (React, TypeScript, UX)
- DevOps Team (Docker, deployment)
- QA Team (testing, checklist validation)

---

## 📜 License

**Proprietary** - Saudi Ministry of Municipal Affairs  
All rights reserved.

---

**🎯 Ready for Demo! Open http://localhost and explore.**

**Questions?** See [QUICK_START.md](QUICK_START.md) or [DEPLOYMENT_RUNBOOK.md](DEPLOYMENT_RUNBOOK.md)

---

**Last Updated:** February 28, 2026  
**Version:** 1.0.0-demo 🔒
