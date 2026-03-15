# Digital Platform - Complete ERP, GIS & Intelligence System

## Repository Overview

This repository contains the complete Digital Employees Platform - an integrated system combining ERP, GIS, and AI Intelligence modules for smart city management.

**Version:** v1.0-stable-platform  
**Last Updated:** March 15, 2026  
**Status:** ✅ Stable and Production-Ready

---

## Repository Structure

```
digital_employees/
├── backend/                 # FastAPI Backend (Python)
│   ├── routers/            # API endpoint routers (68+ routers)
│   ├── services/           # Business logic services
│   ├── core/               # Core configurations
│   ├── brain/              # AI Intelligence modules
│   ├── adapters/           # External system adapters
│   ├── messaging_channels/ # Communication channels
│   ├── migrations/         # Database migrations
│   ├── utils/              # Utility functions
│   ├── workers/            # Background workers
│   └── startup/            # Initialization scripts
│
├── frontend/               # Next.js Frontend (TypeScript/React)
│   ├── app/                # Next.js 14 App Router pages
│   │   ├── dashboard/      # Dashboard pages
│   │   └── page.tsx        # Homepage
│   ├── components/         # Reusable React components
│   │   ├── MapLocationPicker.tsx
│   │   ├── Sidebar.tsx
│   │   └── Header.tsx
│   ├── public/             # Static assets
│   ├── tailwind.config.ts  # Tailwind CSS configuration
│   └── package.json        # Node.js dependencies
│
├── frontend-legacy/        # Legacy frontend (archived)
│
├── .env.example           # Environment variables template
├── .gitignore             # Git ignore rules
├── requirements.txt       # Python dependencies (if exists)
└── README.md              # This file
```

---

## Key Features

### 🏢 ERP System
- **HR Management**: Employee records, payroll, attendance tracking
- **Finance**: Accounting, budgets, invoices, financial reporting
- **Assets**: Asset tracking, maintenance schedules, depreciation
- **Projects**: Project management, tasks, milestones, resource allocation
- **Procurement**: Purchase orders, suppliers, requisitions

### 🗺️ GIS & Spatial Intelligence
- **Engineering Workspace**: Interactive map-based asset management
- **Spatial Sovereignty**: Geographic data analysis and visualization
- **Conflict Detection**: Automated spatial conflict identification
- **Asset Mapping**: Real-time asset location tracking with MapLibre GL
- **Interactive Maps**: Carto Dark Matter tile layers

### 🧠 Platform Intelligence (7 Modules)
1. **Asset Intelligence**: Risk assessment and predictive analytics
2. **Monitoring**: Real-time system health tracking with metrics
3. **Analytics**: City performance scoring (5-dimension analysis)
4. **Scenario Simulation**: Monte Carlo simulations for what-if analysis
5. **Risk Management**: Spatial conflict detection (343 lines)
6. **Spatial Intelligence**: GIS-powered insights (380 lines)
7. **Predictive Analytics**: Infrastructure forecasting (510 lines)

---

## Technology Stack

### Backend (Port 8001)
- **Framework**: FastAPI (Python 3.9+)
- **Database**: PostgreSQL 14+ with PostGIS extension
- **ORM**: SQLAlchemy
- **API Documentation**: OpenAPI/Swagger at `/docs`
- **Authentication**: JWT tokens
- **68+ API Routers** including:
  - Intelligence routers
  - Monitoring routers
  - Analytics routers
  - GIS routers
  - Forecasting routers
  - Spatial conflict routers

### Frontend (Port 3000)
- **Framework**: Next.js 14.1.0 (React 18)
- **Language**: TypeScript
- **Styling**: Tailwind CSS 3.4.19
- **Maps**: MapLibre GL JS with Carto Dark Matter tiles
- **State Management**: React Context/Hooks
- **UI Components**: Custom component library
- **Portal Pattern**: React Portal for modals
- **Build System**: 62 static pages generated

---

## Getting Started

### Prerequisites
- Python 3.9+
- Node.js 18+
- PostgreSQL 14+ with PostGIS
- Redis (optional, for caching)

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp ../.env.example .env
# Edit .env with your configuration

# Run database migrations
alembic upgrade head

# Start the backend server
uvicorn main:app --reload --port 8001
```

Backend will be available at: `http://localhost:8001`  
API Documentation: `http://localhost:8001/docs`

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Set up environment variables
cp .env.example .env.local
# Edit .env.local with your configuration

# Development mode
npm run dev

# Production build
npm run build
npm run start
```

Frontend will be available at: `http://localhost:3000`

---

## API Endpoints (15+ Verified Operational)

### Platform Intelligence
- `POST /api/intelligence/query` - Natural language queries
- `GET /api/intelligence/monitoring/metrics` - System metrics
- `GET /api/intelligence/analytics/performance` - City performance (5-dimension)
- `POST /api/intelligence/scenario-simulation/simulate` - Monte Carlo simulation
- `GET /api/intelligence/forecasting/infrastructure` - Infrastructure forecasts
- `GET /api/intelligence/spatial-conflicts` - Conflict detection
- `GET /api/intelligence/risk-assessment` - Risk evaluation

### GIS & Spatial (10 Endpoints)
- `GET /api/gis/assets` - Get GIS assets
- `POST /api/gis/assets` - Create GIS asset
- `GET /api/gis/conflicts` - Detect spatial conflicts
- `GET /api/gis/heatmap` - Generate heatmap data
- `GET /api/gis/boundaries` - Municipality boundaries
- `GET /api/gis/layers` - Available GIS layers

### ERP Modules
- `/api/hr/*` - HR Management endpoints
- `/api/finance/*` - Finance endpoints
- `/api/assets/*` - Asset management
- `/api/projects/*` - Project management
- `/api/procurement/*` - Procurement endpoints

---

## Database Schema

The platform uses a comprehensive PostgreSQL schema with the following main schemas:
- `core_erp` - Core ERP tables
- `hr_core` - HR management
- `finance_core` - Financial data
- `assets_core` - Asset tracking
- `projects_core` - Project management
- `gis_data` - Geographic data with PostGIS
- `workspace` - User workspace data
- `admin_core` - Administrative functions

---

## Deployment

### Production Deployment

**Current Production URL**: https://dev.d-me.ly

1. **Backend Deployment** (Port 8001)
   ```bash
   cd backend
   gunicorn main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8001
   ```

2. **Frontend Deployment** (Port 3000)
   ```bash
   cd frontend
   rm -rf .next
   npm run build
   npm run start
   ```

3. **Nginx Configuration**
   - Reverse proxy for backend: `proxy_pass http://localhost:8001`
   - Reverse proxy for frontend: `proxy_pass http://localhost:3000`
   - SSL certificates configured

### Latest Build Information
- **Build ID**: 3opbV0BTvRjg8QmUnZ3xb
- **Build Date**: March 15, 2026 09:00 GMT
- **Pages Generated**: 62 static pages
- **CSS Bundle**: f1b61eee68c58d51.css (61KB)

### Environment Variables

Required environment variables (see `.env.example`):
- `DATABASE_URL` - PostgreSQL connection string
- `JWT_SECRET_KEY` - Authentication secret
- `NEXT_PUBLIC_API_URL` - Backend API URL (default: http://localhost:8001)
- `MAPBOX_TOKEN` - Map tile access token (or use Carto public tiles)

---

## Recent Updates (March 15, 2026)

### Layout Fixes
- ✅ Fixed flexbox RTL layout with explicit `flex-row`
- ✅ Sidebar: Changed to `h-screen shrink-0` (prevents compression)
- ✅ Main content: Changed from `h-screen` to `min-h-screen`
- ✅ Added scrollable wrapper: `flex-1 overflow-y-auto`

### Map Integration
- ✅ MapLocationPicker with React Portal pattern
- ✅ Fixed height: `h-[90vh]` for modal, `min-h-[400px]` for map
- ✅ z-index: 9999 for modal overlay
- ✅ Hydration safety with mounted state check

### Platform Intelligence
- ✅ All 7 modules operational with real backend APIs
- ✅ Risk Management: 343 lines implementation
- ✅ Spatial Intelligence: 380 lines implementation
- ✅ Predictive Analytics: 510 lines implementation

### Build & Deployment
- ✅ CSS styling issue resolved (browser caching)
- ✅ Tailwind CSS compiled correctly (61KB bundle)
- ✅ Production deployment successful
- ✅ All configuration files verified

---

## Restore This Version

This repository is tagged as **v1.0-stable-platform** - a known stable state.

To restore this version:
```bash
git checkout v1.0-stable-platform
```

To return to the latest:
```bash
git checkout main
```

---

## Documentation

Comprehensive documentation is available in the repository:
- `ERP_CORE_ARCHITECTURE.md` - ERP system architecture
- `DEPLOYMENT_RUNBOOK.md` - Deployment procedures
- `DIGITAL_TWIN_SIMULATION_EXAMPLES.md` - Simulation examples
- `COMMAND_CENTER_SPATIAL_CONFLICT_GUIDE.md` - GIS conflict detection
- `EARLY_WARNING_API_EXAMPLES.md` - Early warning system
- `ANTI_CORRUPTION_ENGINE_DOCUMENTATION.md` - Anti-corruption features
- `CITY_ECONOMY_ENGINE_DOCUMENTATION.md` - Economic modeling

---

## Testing

### Browser Cache Issue
If styles don't appear after deployment:
- **Hard Refresh**: Ctrl+Shift+R (Windows/Linux) or Cmd+Shift+R (Mac)
- **Or**: Open in Incognito/Private mode
- **Or**: Clear browser cache

### Verify Deployment
```bash
# Check backend
curl http://localhost:8001/docs

# Check frontend
curl http://localhost:3000 | grep "bg-slate-900"

# Check CSS bundle
curl -I http://localhost:3000/_next/static/css/f1b61eee68c58d51.css
```

---

## Contributing

This is a production system. For changes:
1. Create a feature branch from `main`
2. Make your changes
3. Test thoroughly (both backend and frontend)
4. Verify no TypeScript/ESLint errors
5. Submit for review
6. Merge to `main` after approval

---

## License

Proprietary - All Rights Reserved

---

## Support

For issues or questions, contact the development team.

---

**Platform Status:** ✅ Stable and Production-Ready  
**Backend:** 68+ routers, 15+ verified endpoints  
**Frontend:** Next.js 14, 62 pages, Tailwind CSS  
**Database:** PostgreSQL with PostGIS  
**Deployment:** https://dev.d-me.ly  
**Last Verified:** March 15, 2026
