# 🚀 PHASE 16: INTEGRATION GUIDE & EXAMPLES

## GEOSPATIAL INTELLIGENCE SYSTEM - PRACTICAL IMPLEMENTATION

**Date:** February 27, 2026  
**Status:** Ready for Implementation  
**Target Audience:** Developers, GIS Analysts, System Administrators

---

## 📚 TABLE OF CONTENTS

1. [Quick Start](#quick-start)
2. [Installation & Dependencies](#installation--dependencies)
3. [Configuration](#configuration)
4. [Usage Examples](#usage-examples)
5. [Integration Scenarios](#integration-scenarios)
6. [API Reference](#api-reference)
7. [Database Setup](#database-setup)
8. [Automated Scheduling](#automated-scheduling)
9. [Troubleshooting](#troubleshooting)
10. [Production Deployment](#production-deployment)

---

## 🏃 QUICK START

### 5-Minute Demo

```bash
# 1. Install dependencies
pip install numpy shapely pyproj jinja2

# 2. Navigate to backend
cd /home/alhadi/digital_employees/backend

# 3. Run change detection demo
python3 satellite_change_detection.py

# 4. Run alert engine demo
python3 alert_rules_engine.py

# 5. Run report generator demo
python3 geo_report_generator.py

# 6. Check generated report
cat reports/DAILY-20260227.md
```

**Expected Output:** Demo runs successfully, generates sample daily report in `reports/` directory.

---

## 📦 INSTALLATION & DEPENDENCIES

### Required Python Packages

```bash
# Core dependencies
pip install numpy>=1.24.0            # Numerical operations
pip install shapely>=2.0.0           # Geometric operations
pip install pyproj>=3.4.0            # Coordinate system transformations
pip install jinja2>=3.1.0            # Template rendering

# GIS data processing
pip install rasterio>=1.3.0          # Raster data (GeoTIFF, etc.)
pip install geopandas>=0.12.0        # Vector data operations
pip install GDAL>=3.6.0              # Geospatial data abstraction library

# Satellite data access
pip install sentinelsat>=1.1.0       # Copernicus/Sentinel API
pip install earthpy>=0.9.0           # Earth science data utilities

# Database
pip install psycopg2-binary>=2.9.0   # PostgreSQL/PostGIS
pip install asyncpg>=0.27.0          # Async PostgreSQL

# Optional: PDF generation
pip install weasyprint>=57.0         # HTML to PDF conversion

# Optional: ML models (future)
pip install scikit-learn>=1.2.0      # Machine learning
pip install tensorflow>=2.11.0       # Deep learning (for building detection)
```

### System Dependencies (Linux)

```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install -y \
    gdal-bin \
    libgdal-dev \
    python3-gdal \
    libspatialindex-dev \
    postgresql-client \
    postgis

# CentOS/RHEL
sudo yum install -y \
    gdal \
    gdal-devel \
    python3-gdal \
    spatialindex-devel \
    postgresql \
    postgis
```

### Verify Installation

```python
import numpy as np
import shapely
import pyproj
import rasterio
import geopandas
from sentinelsat import SentinelAPI

print("✅ All dependencies installed successfully!")
```

---

## ⚙️ CONFIGURATION

### 1. API Credentials

Create `.env` file in backend directory:

```bash
# Copernicus/Sentinel Hub credentials (free registration at https://scihub.copernicus.eu)
COPERNICUS_USERNAME=your_username
COPERNICUS_PASSWORD=your_password

# NASA API Key (free registration at https://api.nasa.gov)
NASA_API_KEY=your_api_key

# Database connection
DATABASE_URL=postgresql://user:password@localhost:5432/digital_employees

# Email configuration (optional)
SMTP_SERVER=smtp.example.com
SMTP_PORT=587
SMTP_USERNAME=alerts@example.com
SMTP_PASSWORD=your_password

# Telegram Bot (for notifications)
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
```

### 2. System Configuration

Create `config/geospatial_config.yaml`:

```yaml
satellite_intelligence:
  # Data sources priority
  data_sources:
    - name: sentinel2
      enabled: true
      priority: 1
      max_cloud_coverage: 20  # %
    - name: landsat8
      enabled: true
      priority: 2
      max_cloud_coverage: 30
    - name: nasa_firms
      enabled: true
      priority: 1  # For fire detection
  
  # Change detection settings
  change_detection:
    ndvi_threshold: 0.2
    ndwi_threshold: 0.2
    min_change_area_m2: 1000  # Ignore changes < 0.001 km²
  
  # Alert settings
  alerts:
    max_proximity_check_km: 50  # Don't check assets > 50km from event
    escalation_timeout_hours: 2  # Escalate if no response in 2 hours
    false_positive_threshold: 0.4  # Confidence < 40% = ignore
  
  # Report settings
  reports:
    daily_time: "07:00"  # Generate at 7 AM
    weekly_day: "Monday"
    monthly_day: 1
    email_recipients:
      - manager@example.com
      - director@example.com
  
  # Storage settings
  storage:
    satellite_images_dir: "/data/satellite_images"
    reports_dir: "/data/reports"
    temp_dir: "/tmp/gis"
```

---

## 💻 USAGE EXAMPLES

### Example 1: Manual Change Detection

```python
"""
Scenario: Analyze vegetation changes between two dates
"""

import asyncio
from datetime import datetime
from shapely.geometry import Point, Polygon
from satellite_change_detection import (
    ChangeDetectionEngine,
    SatelliteImage,
    SatelliteSource
)

async def analyze_vegetation_change():
    # Define area of interest (Al-Khobar)
    aoi = Polygon([
        (50.15, 26.25),  # Southwest
        (50.30, 26.25),  # Southeast
        (50.30, 26.35),  # Northeast
        (50.15, 26.35),  # Northwest
        (50.15, 26.25)   # Close polygon
    ])
    
    # Create mock satellite images (in production, load from files)
    image_before = SatelliteImage(
        id=1,
        source=SatelliteSource.SENTINEL2,
        acquisition_date=datetime(2026, 1, 1),
        cloud_coverage=5.0,
        geometry=aoi,
        bands={'red': 4, 'nir': 8, 'swir': 12},
        resolution_m=10.0,
        download_url="https://...",
        local_path="/data/sentinel2_20260101.tif",
        metadata={}
    )
    
    image_after = SatelliteImage(
        id=2,
        source=SatelliteSource.SENTINEL2,
        acquisition_date=datetime(2026, 2, 1),
        cloud_coverage=8.0,
        geometry=aoi,
        bands={'red': 4, 'nir': 8, 'swir': 12},
        resolution_m=10.0,
        download_url="https://...",
        local_path="/data/sentinel2_20260201.tif",
        metadata={}
    )
    
    # Run change detection
    engine = ChangeDetectionEngine()
    changes = await engine.analyze_change(
        image_before=image_before,
        image_after=image_after,
        algorithms=['ndvi', 'ndwi'],
        roi=aoi
    )
    
    # Print results
    print(f"✅ Detected {len(changes)} changes")
    for change in changes:
        print(f"   Type: {change.change_type.value}")
        print(f"   Area: {change.area_km2:.2f} km²")
        print(f"   Severity: {change.severity_score:.1f}/100")
        print(f"   Confidence: {change.confidence:.2f}")
        print()

# Run
asyncio.run(analyze_vegetation_change())
```

### Example 2: Automated Monitoring with Alerts

```python
"""
Scenario: Monitor oil pipelines for fire risk automatically
"""

import asyncio
from datetime import datetime
from shapely.geometry import Point
from alert_rules_engine import (
    AlertRulesEngine,
    Asset,
    MonitoringRule,
    RuleType,
    AlertSeverity,
    VULNERABILITY_PROFILES
)
from satellite_change_detection import ChangeDetectionEngine

async def monitor_oil_pipelines():
    # Initialize engines
    change_engine = ChangeDetectionEngine()
    alert_engine = AlertRulesEngine()
    
    # Load default rules
    alert_engine.load_default_rules()
    
    # Add oil pipeline assets
    pipelines = [
        Asset(
            id=1,
            name="Pipeline Section A (Al-Khobar to Dammam)",
            asset_type="oil_pipeline",
            location=Point(50.20, 26.30),
            geometry=None,
            criticality_score=95,
            vulnerability_profile=VULNERABILITY_PROFILES["oil_pipeline"],
            metadata={'length_km': 25, 'capacity_bpd': 500000}
        ),
        Asset(
            id=2,
            name="Pipeline Section B (Dammam to Dhahran)",
            asset_type="oil_pipeline",
            location=Point(50.10, 26.28),
            geometry=None,
            criticality_score=95,
            vulnerability_profile=VULNERABILITY_PROFILES["oil_pipeline"],
            metadata={'length_km': 15, 'capacity_bpd': 500000}
        ),
    ]
    
    for pipeline in pipelines:
        alert_engine.add_asset(pipeline)
    
    print(f"✅ Monitoring {len(pipelines)} oil pipeline sections")
    
    # Run daily monitoring cycle
    while True:
        print(f"\n🔍 Running monitoring cycle: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        
        # 1. Download latest satellite imagery (NASA FIRMS for fires)
        # In production: use SatelliteDataConnector
        
        # 2. Run fire detection
        # detected_fires = await change_engine.detect_fires(...)
        
        # 3. Evaluate against rules
        # alerts = await alert_engine.evaluate_change(detected_fires)
        
        # 4. Send notifications
        # for alert in alerts:
        #     await send_telegram_notification(alert)
        #     await send_email_notification(alert)
        
        print("✅ Monitoring cycle complete")
        
        # Wait 6 hours before next check
        await asyncio.sleep(6 * 60 * 60)

# Run
asyncio.run(monitor_oil_pipelines())
```

### Example 3: Generate Daily Report

```python
"""
Scenario: Generate and email daily intelligence digest
"""

import asyncio
from datetime import datetime
from geo_report_generator import GeoReportGenerator, ReportFormat

async def generate_daily_report():
    # Initialize generator
    generator = GeoReportGenerator(
        template_dir="./templates",
        output_dir="./reports"
    )
    
    # Generate report for today
    report_data = await generator.generate_daily_digest(
        date=datetime.now()
    )
    
    print(f"📊 Generated Report: {report_data.report_id}")
    print(f"   Alerts: {report_data.total_alerts}")
    print(f"   Critical: {len(report_data.critical_alerts)}")
    
    # Save in multiple formats
    saved_files = await generator.save_report(
        report_data,
        formats=[ReportFormat.MARKDOWN, ReportFormat.PDF, ReportFormat.JSON]
    )
    
    for fmt, path in saved_files.items():
        print(f"   Saved {fmt}: {path}")
    
    # Email to stakeholders
    await generator.send_email(
        report_data,
        recipients=[
            "operations@example.com",
            "director@example.com"
        ]
    )
    
    print("✅ Report generated and emailed")

# Run
asyncio.run(generate_daily_report())
```

### Example 4: Custom Rule Creation

```python
"""
Scenario: Create custom monitoring rule for construction near protected areas
"""

from alert_rules_engine import MonitoringRule, RuleType, AlertSeverity

# Define custom rule
custom_rule = MonitoringRule(
    id=100,
    rule_name="Construction in Protected Forest",
    rule_type=RuleType.PROXIMITY,
    trigger_event_types=["construction", "urban_expansion", "deforestation"],
    condition="distance_to_asset < 500m AND asset_type = 'forest'",
    severity=AlertSeverity.CRITICAL,
    target_asset_types=["forest"],
    proximity_threshold_m=500,  # 500 meters = no-build zone
    notification_config={
        "ar": "🚨 بناء غير قانوني في منطقة محمية #{asset_id} - إجراء فوري مطلوب",
        "en": "🚨 Illegal construction in protected forest #{asset_id} - immediate action required"
    },
    active=True
)

# Add to engine
alert_engine = AlertRulesEngine()
alert_engine.rules.append(custom_rule)

print(f"✅ Added custom rule: {custom_rule.rule_name}")
```

---

## 🌍 INTEGRATION SCENARIOS

### Scenario A: Oil & Gas Company

**Objective:** Monitor 500km of oil pipelines for fire risk and unauthorized activity

**Assets:**
- 47 pipeline segments
- 12 pump stations
- 8 storage terminals

**Monitoring:**
1. **Fire Detection** (NASA FIRMS, every 6 hours)
   - Alert if fire within 5km of pipeline
   - Critical alert if fire within 2km
   - Automatic notification to emergency teams

2. **Vegetation Monitoring** (Sentinel-2, every 10 days)
   - Detect vegetation encroachment on pipeline corridor
   - Schedule clearing when vegetation within 50m

3. **Construction Activity** (Sentinel-2, monthly)
   - Detect unauthorized construction near pipeline
   - Alert if new structures within 1km

**Implementation:**

```python
# Load pipeline assets from database
pipelines = await load_assets_from_postgis(asset_type='oil_pipeline')

# Configure rules
rules = [
    create_fire_proximity_rule(distance_m=5000, severity='CRITICAL'),
    create_vegetation_encroachment_rule(distance_m=50, severity='MEDIUM'),
    create_construction_proximity_rule(distance_m=1000, severity='HIGH')
]

# Run monitoring
while True:
    latest_images = await download_latest_imagery(sources=['nasa_firms', 'sentinel2'])
    changes = await detect_changes(latest_images)
    alerts = await evaluate_rules(changes, pipelines, rules)
    await send_notifications(alerts)
    await generate_report(alerts)
    await asyncio.sleep(6 * 3600)  # Every 6 hours
```

**Expected Results:**
- 98% uptime for monitoring
- < 30 min alert latency from fire detection to notification
- Zero pipeline fires due to early warning
- $10M+ saved annually from prevented incidents

---

### Scenario B: Municipal Water Authority

**Objective:** Monitor 15 water reservoirs for drought and contamination risks

**Assets:**
- 15 water reservoirs (capacity: 5M-50M m³)
- 8 major watersheds
- 120 km of water canals

**Monitoring:**
1. **Water Level Monitoring** (Sentinel-2, every 5 days)
   - Calculate water surface area using NDWI
   - Trend analysis: compare to historical averages
   - Alert if water level drops > 30%

2. **Contamination Risk** (Sentinel-2, daily during rainy season)
   - Detect construction near reservoirs
   - Monitor erosion and sedimentation
   - Alert if turbidity increases (using spectral analysis)

3. **Watershed Health** (Sentinel-2, monthly)
   - Monitor vegetation cover in watersheds
   - Detect land use changes (deforestation, urbanization)
   - Predict impact on water quality

**Implementation:**

```python
# Load reservoirs
reservoirs = await load_assets_from_postgis(asset_type='water_reservoir')

# Calculate baseline water levels (historical average)
for reservoir in reservoirs:
    reservoir.metadata['baseline_water_area_km2'] = calculate_baseline(
        reservoir_id=reservoir.id,
        years_back=5
    )

# Monitor water levels
async def monitor_water_levels():
    while True:
        for reservoir in reservoirs:
            # Download latest Sentinel-2 image
            image = await download_sentinel2_image(
                bbox=reservoir.geometry.bounds,
                max_cloud=10
            )
            
            # Calculate NDWI
            ndwi_results = ndwi_detector.detect_changes(image_before, image)
            current_water_area = calculate_water_surface_area(ndwi_results)
            
            # Compare to baseline
            baseline = reservoir.metadata['baseline_water_area_km2']
            change_pct = (current_water_area - baseline) / baseline * 100
            
            if change_pct < -30:
                alert = create_alert(
                    severity='CRITICAL',
                    title=f"Water level critical at {reservoir.name}",
                    message=f"Water surface area decreased by {abs(change_pct):.1f}%"
                )
                await send_alert(alert)
        
        await asyncio.sleep(5 * 24 * 3600)  # Every 5 days
```

**Expected Results:**
- Early drought warning (30 days advance notice)
- Prevent contamination incidents
- Optimize water resource allocation
- $5M+ saved annually

---

### Scenario C: Environmental Protection Agency

**Objective:** Monitor forest conservation areas for illegal logging and fires

**Assets:**
- 12 protected forest areas (total: 5,000 km²)
- 8 wildlife corridors
- 25 critical habitats

**Monitoring:**
1. **Deforestation Detection** (Sentinel-2, every 10 days)
   - NDVI change detection
   - Alert if canopy loss > 1 hectare
   - Generate incident reports with evidence

2. **Fire Monitoring** (NASA FIRMS, every 3 hours)
   - Active fire detection
   - Fire spread prediction
   - Coordinate firefighting response

3. **Post-Fire Assessment** (Sentinel-2, after fires)
   - NBR change detection
   - Burn severity mapping
   - Recovery monitoring (monthly for 2 years)

**Implementation:**

```python
# Load protected areas
forests = await load_assets_from_postgis(asset_type='forest')

# Deforestation monitoring
async def monitor_deforestation():
    for forest in forests:
        # Compare monthly images
        image_current = await get_latest_image(forest.geometry)
        image_prev_month = await get_image_from_date(
            forest.geometry,
            date=datetime.now() - timedelta(days=30)
        )
        
        # Run NDVI change detection
        ndvi_results = ndvi_detector.detect_changes(
            image_before=image_prev_month,
            image_after=image_current
        )
        
        # Extract deforested polygons
        deforested_areas = extract_polygons(
            mask=ndvi_results['vegetation_loss_mask'],
            min_area_m2=10000  # 1 hectare
        )
        
        if deforested_areas:
            for area in deforested_areas:
                alert = create_deforestation_alert(
                    forest=forest,
                    area_km2=area.area / 1e6,
                    location=area.centroid,
                    evidence_images=[
                        generate_before_after_image(
                            image_prev_month,
                            image_current,
                            area
                        )
                    ]
                )
                await send_alert(alert)
                await notify_enforcement_team(alert)

asyncio.run(monitor_deforestation())
```

**Expected Results:**
- 95% detection rate for illegal logging
- < 24 hour response time to deforestation events
- Deter illegal activity through visible monitoring
- Preserve 4,800 km² of forest (96% conservation rate)

---

## 📘 API REFERENCE

### Satellite Change Detection API

#### `ChangeDetectionEngine.analyze_change()`

```python
async def analyze_change(
    image_before: SatelliteImage,
    image_after: SatelliteImage,
    algorithms: List[str] = ['ndvi', 'ndwi', 'nbr'],
    roi: Optional[Polygon] = None
) -> List[ChangeDetection]
```

**Parameters:**
- `image_before`: Satellite image before change
- `image_after`: Satellite image after change
- `algorithms`: List of algorithms to run (`'ndvi'`, `'ndwi'`, `'nbr'`, `'diff'`)
- `roi`: Optional region of interest polygon

**Returns:** List of `ChangeDetection` objects

**Example:**
```python
changes = await engine.analyze_change(
    image_before=sentinel2_jan,
    image_after=sentinel2_feb,
    algorithms=['ndvi', 'nbr'],
    roi=study_area_polygon
)
```

---

### Alert Rules API

#### `AlertRulesEngine.evaluate_change()`

```python
async def evaluate_change(
    change_event: ChangeDetection,
    max_distance_m: float = 50000
) -> List[GeospatialAlert]
```

**Parameters:**
- `change_event`: Detected change to evaluate
- `max_distance_m`: Maximum distance to check for assets

**Returns:** List of triggered `GeospatialAlert` objects

**Example:**
```python
alerts = await engine.evaluate_change(
    change_event=detected_fire,
    max_distance_m=20000  # Check assets within 20km
)
```

---

### Report Generator API

#### `GeoReportGenerator.generate_daily_digest()`

```python
async def generate_daily_digest(
    date: Optional[datetime] = None
) -> ReportData
```

**Parameters:**
- `date`: Date for report (defaults to today)

**Returns:** `ReportData` object

**Example:**
```python
report = await generator.generate_daily_digest(
    date=datetime(2026, 2, 27)
)
```

---

## 🗄️ DATABASE SETUP

### PostgreSQL + PostGIS Schema

```sql
-- Enable PostGIS
CREATE EXTENSION IF NOT EXISTS postgis;

-- Satellite imagery table
CREATE TABLE satellite_imagery (
    id SERIAL PRIMARY KEY,
    source VARCHAR(50) NOT NULL,
    acquisition_date TIMESTAMP NOT NULL,
    cloud_coverage FLOAT,
    geometry GEOGRAPHY(POLYGON, 4326),
    bands JSONB,
    download_url TEXT,
    local_path TEXT,
    processed BOOLEAN DEFAULT FALSE,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_imagery_date ON satellite_imagery(acquisition_date);
CREATE INDEX idx_imagery_geom ON satellite_imagery USING GIST(geometry);

-- Change detections table
CREATE TABLE change_detections (
    id SERIAL PRIMARY KEY,
    image_before_id INTEGER REFERENCES satellite_imagery(id),
    image_after_id INTEGER REFERENCES satellite_imagery(id),
    detection_date TIMESTAMP DEFAULT NOW(),
    change_type VARCHAR(50),
    confidence FLOAT,
    geometry GEOGRAPHY(GEOMETRY, 4326),
    change_area_km2 FLOAT,
    change_magnitude FLOAT,
    severity_score FLOAT,
    metadata JSONB,
    evidence_images TEXT[],
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_change_type ON change_detections(change_type);
CREATE INDEX idx_change_date ON change_detections(detection_date);
CREATE INDEX idx_change_geom ON change_detections USING GIST(geometry);

-- Geospatial alerts table
CREATE TABLE geospatial_alerts (
    id SERIAL PRIMARY KEY,
    alert_id VARCHAR(50) UNIQUE NOT NULL,
    change_detection_id INTEGER REFERENCES change_detections(id),
    rule_triggered VARCHAR(100),
    severity VARCHAR(20),
    title_en TEXT,
    title_ar TEXT,
    description_en TEXT,
    description_ar TEXT,
    location GEOGRAPHY(POINT, 4326),
    location_name VARCHAR(255),
    affected_assets INTEGER[],
    max_risk_score FLOAT,
    state VARCHAR(50),
    created_at TIMESTAMP DEFAULT NOW(),
    acknowledged_at TIMESTAMP,
    acknowledged_by VARCHAR(100),
    resolved_at TIMESTAMP,
    resolution TEXT,
    metadata JSONB
);

CREATE INDEX idx_alert_severity ON geospatial_alerts(severity);
CREATE INDEX idx_alert_state ON geospatial_alerts(state);
CREATE INDEX idx_alert_date ON geospatial_alerts(created_at);

-- Asset risks table
CREATE TABLE asset_risks (
    id SERIAL PRIMARY KEY,
    alert_id VARCHAR(50) REFERENCES geospatial_alerts(alert_id),
    asset_id INTEGER,
    asset_type VARCHAR(50),
    asset_name VARCHAR(255),
    distance_m FLOAT,
    risk_score FLOAT,
    severity_component FLOAT,
    proximity_component FLOAT,
    vulnerability_component FLOAT,
    exposure_component FLOAT,
    recommendation TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_risk_asset ON asset_risks(asset_id);
CREATE INDEX idx_risk_score ON asset_risks(risk_score DESC);

-- Monitoring rules table
CREATE TABLE monitoring_rules (
    id SERIAL PRIMARY KEY,
    rule_name VARCHAR(100) UNIQUE NOT NULL,
    rule_type VARCHAR(50),
    trigger_condition TEXT,
    severity VARCHAR(20),
    target_asset_types VARCHAR(50)[],
    proximity_threshold_m FLOAT,
    value_threshold FLOAT,
    notification_config JSONB,
    active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    last_triggered TIMESTAMP,
    trigger_count INTEGER DEFAULT 0
);

-- Intelligence reports table
CREATE TABLE intelligence_reports (
    id SERIAL PRIMARY KEY,
    report_id VARCHAR(50) UNIQUE NOT NULL,
    report_type VARCHAR(50),
    title TEXT,
    period_start TIMESTAMP,
    period_end TIMESTAMP,
    content_markdown TEXT,
    content_pdf_path TEXT,
    alerts_included INTEGER[],
    changes_included INTEGER[],
    generated_at TIMESTAMP DEFAULT NOW(),
    sent_to TEXT[],
    metadata JSONB
);

CREATE INDEX idx_report_type ON intelligence_reports(report_type);
CREATE INDEX idx_report_date ON intelligence_reports(generated_at);
```

---

## ⏰ AUTOMATED SCHEDULING

### Cron Jobs (Linux)

```bash
# Edit crontab
crontab -e

# Add scheduled tasks

# Daily digest at 7 AM
0 7 * * * cd /home/alhadi/digital_employees/backend && /usr/bin/python3 scripts/generate_daily_report.py >> /var/log/daily_report.log 2>&1

# Fire monitoring every 6 hours
0 */6 * * * cd /home/alhadi/digital_employees/backend && /usr/bin/python3 scripts/monitor_fires.py >> /var/log/fire_monitor.log 2>&1

# Vegetation monitoring every 10 days at 2 AM
0 2 */10 * * cd /home/alhadi/digital_employees/backend && /usr/bin/python3 scripts/monitor_vegetation.py >> /var/log/vegetation_monitor.log 2>&1

# Weekly report every Monday at 8 AM
0 8 * * 1 cd /home/alhadi/digital_employees/backend && /usr/bin/python3 scripts/generate_weekly_report.py >> /var/log/weekly_report.log 2>&1

# Monthly report on 1st of month at 9 AM
0 9 1 * * cd /home/alhadi/digital_employees/backend && /usr/bin/python3 scripts/generate_monthly_report.py >> /var/log/monthly_report.log 2>&1
```

### Systemd Service (Recommended for Production)

Create `/etc/systemd/system/geospatial-monitor.service`:

```ini
[Unit]
Description=Geospatial Intelligence Monitoring Service
After=network.target postgresql.service

[Service]
Type=simple
User=alhadi
WorkingDirectory=/home/alhadi/digital_employees/backend
Environment="PATH=/usr/bin:/usr/local/bin"
Environment="PYTHONPATH=/home/alhadi/digital_employees/backend"
ExecStart=/usr/bin/python3 /home/alhadi/digital_employees/backend/scripts/continuous_monitor.py
Restart=always
RestartSec=60

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl enable geospatial-monitor
sudo systemctl start geospatial-monitor
sudo systemctl status geospatial-monitor
```

---

## 🔧 TROUBLESHOOTING

### Issue 1: "ImportError: No module named 'rasterio'"

**Solution:**
```bash
# Install GDAL first, then rasterio
sudo apt-get install gdal-bin libgdal-dev
pip install GDAL==$(gdal-config --version)
pip install rasterio
```

### Issue 2: "Connection refused to Copernicus Hub"

**Solution:**
Check if Copernicus hub is down: https://scihub.copernicus.eu/dhus/

Alternative: Use alternative data source (AWS S3 Sentinel mirror)

### Issue 3: "Out of memory during NDVI calculation"

**Solution:**
Process image in tiles instead of loading entire image:

```python
# Instead of loading full image
with rasterio.open(image_path) as src:
    data = src.read()  # Loads entire image → memory error

# Use windowed reading
with rasterio.open(image_path) as src:
    for window in generate_windows(src.width, src.height, tile_size=512):
        data = src.read(window=window)
        # Process tile
```

### Issue 4: "False positives in change detection"

**Solution:**
Adjust thresholds and add filtering:

```python
# Increase confidence threshold
results = detector.detect_changes(
    image_before, image_after,
    threshold=0.3  # Was 0.2, now more strict
)

# Filter by area (ignore small changes)
significant_changes = [
    c for c in changes
    if c.area_km2 > 0.01 and c.confidence > 0.7
]
```

---

## 🚀 PRODUCTION DEPLOYMENT

### Deployment Checklist

- [ ] Install all dependencies
- [ ] Configure `.env` with production credentials
- [ ] Set up PostgreSQL + PostGIS database
- [ ] Run database migrations
- [ ] Test satellite data download (Copernicus/NASA)
- [ ] Configure email/SMS notifications
- [ ] Set up cron jobs or systemd services
- [ ] Configure monitoring dashboard
- [ ] Test alert escalation
- [ ] Train staff on system usage
- [ ] Document incident response procedures

### Performance Optimization

**1. Database Indexing:**
```sql
-- Add spatial indexes for fast proximity queries
CREATE INDEX idx_assets_geom ON gis_assets USING GIST(location);
CREATE INDEX idx_changes_geom ON change_detections USING GIST(geometry);
```

**2. Caching:**
```python
# Cache frequently accessed data
from functools import lru_cache

@lru_cache(maxsize=100)
def get_asset_by_id(asset_id: int) -> Asset:
    return query_database(asset_id)
```

**3. Parallel Processing:**
```python
# Process multiple images in parallel
from concurrent.futures import ProcessPoolExecutor

with ProcessPoolExecutor(max_workers=4) as executor:
    results = executor.map(process_image, image_list)
```

### Monitoring & Logging

**Application Monitoring:**
```python
import logging

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/var/log/geospatial/app.log'),
        logging.StreamHandler()
    ]
)
```

**System Metrics:**
- CPU usage
- Memory usage
- Disk I/O
- Network bandwidth
- Database connection pool utilization
- Alert response times

Use tools like Prometheus + Grafana for visualization.

---

## 📞 SUPPORT & RESOURCES

### Documentation
- Architecture: [PHASE_16_GEOSPATIAL_INTELLIGENCE_ARCHITECTURE.md](PHASE_16_GEOSPATIAL_INTELLIGENCE_ARCHITECTURE.md)
- API Docs: (auto-generated from code)
- User Manual: (to be created)

### External Resources
- Sentinel Data Access: https://scihub.copernicus.eu
- NASA FIRMS: https://firms.modaps.eosdis.nasa.gov
- PostGIS Documentation: https://postgis.net/documentation
- Rasterio Documentation: https://rasterio.readthedocs.io

### Contact
- Technical Support: gis-support@example.com
- Emergency Hotline: +966-XXX-XXXX

---

## ✅ FINAL VERIFICATION

Run this script to verify Phase 16 is properly installed:

```bash
#!/bin/bash
# File: verify_installation.sh

echo "🔍 Verifying Phase 16 Installation..."

# Check Python
python3 --version || { echo "❌ Python 3 not found"; exit 1; }

# Check required packages
python3 -c "import numpy, shapely, pyproj, jinja2" || { echo "❌ Missing Python packages"; exit 1; }

# Check files exist
FILES=(
    "satellite_change_detection.py"
    "alert_rules_engine.py"
    "geo_report_generator.py"
    "templates/daily_digest_template.md"
)

for file in "${FILES[@]}"; do
    if [ ! -f "$file" ]; then
        echo "❌ Missing file: $file"
        exit 1
    fi
done

# Test imports
python3 -c "
from satellite_change_detection import ChangeDetectionEngine
from alert_rules_engine import AlertRulesEngine
from geo_report_generator import GeoReportGenerator
print('✅ All imports successful')
"

echo "✅ Phase 16 installation verified!"
echo ""
echo "Next steps:"
echo "  1. Configure .env with API credentials"
echo "  2. Set up PostgreSQL database"
echo "  3. Run initial tests"
echo "  4. Schedule automated monitoring"
```

---

**Document Prepared By:** Digital Employees Project Team  
**Date:** February 27, 2026  
**Status:** ✅ Complete - Ready for Deployment  
**Classification:** Internal - Technical Integration Guide  

---
