# Infrastructure Ontology Engine - Examples

## Document Information
- **Created**: March 5, 2026
- **System**: Infrastructure Ontology Engine
- **Version**: 1.0
- **Purpose**: Demonstrate entity relationships, dependency analysis, and impact reasoning

---

## Table of Contents
1. [Ontology Overview](#ontology-overview)
2. [Example 1: Building a City Infrastructure Network](#example-1-building-a-city-infrastructure-network)
3. [Example 2: Dependency Analysis](#example-2-dependency-analysis)
4. [Example 3: Impact Analysis for Construction Project](#example-3-impact-analysis-for-construction-project)
5. [Example 4: Service Path Tracing](#example-4-service-path-tracing)
6. [Example 5: Spatial Relationship Detection](#example-5-spatial-relationship-detection)
7. [Infrastructure Relationship Graph Visualization](#infrastructure-relationship-graph-visualization)

---

## Ontology Overview

### Core Concepts

The Infrastructure Ontology Engine models real-world infrastructure as:

**Entities** (Physical infrastructure components):
- Administrative: Cities, Districts, Zones
- Infrastructure: Roads, Bridges, Tunnels, Pipelines
- Facilities: Schools, Hospitals, Parks, Mosques
- Services: Power Stations, Water Treatment, Pumping Stations

**Relationships** (Connections between entities):
- `located_in` / `contains` - Spatial hierarchy
- `serves` / `served_by` - Service provision
- `depends_on` / `supports` - Operational dependencies
- `connected_to` - Physical connections
- `supplies` / `supplied_by` - Resource flow

**Reasoning Capabilities**:
- Dependency chain tracing
- Cascade impact analysis
- Service path finding
- Spatial relationship detection

---

## Example 1: Building a City Infrastructure Network

### Scenario
Building a complete infrastructure network for Riyadh with hierarchical relationships.

### Step 1: Create the City

**Request**:
```bash
curl -X POST https://platform.gov.sa/api/v1/ontology/entities \
  -H "X-Tenant-Code: RIYADH" \
  -H "Content-Type: application/json" \
  -d '{
    "entity_type": "city",
    "name": "Riyadh",
    "geometry_wkt": "POLYGON((46.5 24.5, 46.9 24.5, 46.9 24.9, 46.5 24.9, 46.5 24.5))",
    "description": "Capital city of Saudi Arabia",
    "criticality": "critical",
    "metadata": {
      "population": 7500000,
      "area_sqkm": 1973,
      "established": 1744
    }
  }'
```

**Response**:
```json
{
  "entity_id": "city-riyadh-001",
  "entity_type": "city",
  "name": "Riyadh",
  "criticality": "critical",
  "importance_score": 1.0,
  "status": "active",
  "centroid": {"lon": 46.7, "lat": 24.7}
}
```

### Step 2: Create Districts

**Al-Olaya District**:
```bash
curl -X POST https://platform.gov.sa/api/v1/ontology/entities \
  -H "X-Tenant-Code: RIYADH" \
  -d '{
    "entity_type": "district",
    "name": "Al-Olaya District",
    "parent_entity_id": "city-riyadh-001",
    "geometry_wkt": "POLYGON((46.68 24.68, 46.72 24.68, 46.72 24.72, 46.68 24.72, 46.68 24.68))",
    "criticality": "high",
    "metadata": {
      "population": 50000,
      "district_type": "commercial"
    }
  }'
```

**Response**: `entity_id: district-olaya-001`

### Step 3: Create Core Infrastructure

**Central Power Station**:
```json
{
  "entity_type": "power_station",
  "name": "Riyadh Central Power Station",
  "geometry_wkt": "POINT(46.75 24.65)",
  "criticality": "critical",
  "status": "active",
  "metadata": {
    "capacity_mw": 2500,
    "fuel_type": "natural_gas",
    "population_served": 2000000,
    "commissioned_year": 2015
  }
}
```

**Response**: `entity_id: power-station-central-001`

**Water Treatment Plant**:
```json
{
  "entity_type": "water_treatment",
  "name": "Riyadh North Water Treatment Plant",
  "geometry_wkt": "POINT(46.80 24.85)",
  "criticality": "critical",
  "metadata": {
    "capacity_million_liters_per_day": 500,
    "population_served": 1500000,
    "commissioned_year": 2018
  }
}
```

**Response**: `entity_id: water-treatment-north-001`

### Step 4: Create Facilities

**King Fahd Hospital**:
```json
{
  "entity_type": "hospital",
  "name": "King Fahd Medical City",
  "parent_entity_id": "district-olaya-001",
  "geometry_wkt": "POINT(46.70 24.70)",
  "criticality": "high",
  "metadata": {
    "beds": 1000,
    "emergency_dept": true,
    "specializations": ["cardiology", "oncology", "neurology"],
    "staff_count": 5000
  }
}
```

**Response**: `entity_id: hospital-kingfahd-001`

**King Saud University**:
```json
{
  "entity_type": "school",
  "name": "King Saud University",
  "geometry_wkt": "POINT(46.72 24.73)",
  "criticality": "high",
  "metadata": {
    "type": "university",
    "students": 51000,
    "faculty": 7000,
    "established": 1957
  }
}
```

**Response**: `entity_id: school-ksu-001`

### Step 5: Create Relationships

**Hospital depends on Power Station**:
```bash
curl -X POST https://platform.gov.sa/api/v1/ontology/relationships \
  -H "X-Tenant-Code: RIYADH" \
  -d '{
    "source_entity_id": "hospital-kingfahd-001",
    "target_entity_id": "power-station-central-001",
    "relationship_type": "depends_on",
    "strength": 0.95,
    "confidence": 1.0,
    "notes": "Critical dependency - hospital requires continuous power"
  }'
```

**Power Station serves Hospital**:
```json
{
  "source_entity_id": "power-station-central-001",
  "target_entity_id": "hospital-kingfahd-001",
  "relationship_type": "serves"
}
```

**Hospital located in District**:
```json
{
  "source_entity_id": "hospital-kingfahd-001",
  "target_entity_id": "district-olaya-001",
  "relationship_type": "located_in"
}
```

**District contained in City**:
```json
{
  "source_entity_id": "district-olaya-001",
  "target_entity_id": "city-riyadh-001",
  "relationship_type": "located_in"
}
```

**Hospital depends on Water Treatment**:
```json
{
  "source_entity_id": "hospital-kingfahd-001",
  "target_entity_id": "water-treatment-north-001",
  "relationship_type": "depends_on",
  "strength": 0.90
}
```

**University depends on Power & Water**:
```json
[
  {
    "source_entity_id": "school-ksu-001",
    "target_entity_id": "power-station-central-001",
    "relationship_type": "depends_on"
  },
  {
    "source_entity_id": "school-ksu-001",
    "target_entity_id": "water-treatment-north-001",
    "relationship_type": "depends_on"
  }
]
```

---

## Example 2: Dependency Analysis

### Scenario
Hospital administrator wants to understand all dependencies to plan for emergencies.

### Request: Analyze Hospital Dependencies

```bash
curl -X POST https://platform.gov.sa/api/v1/ontology/analyze-dependencies \
  -H "X-Tenant-Code: RIYADH" \
  -H "Content-Type: application/json" \
  -d '{
    "entity_id": "hospital-kingfahd-001",
    "max_depth": 5
  }'
```

### Response: Dependency Graph

```json
{
  "root_entity_id": "hospital-kingfahd-001",
  "root_entity_name": "King Fahd Medical City",
  "total_dependencies": 8,
  "critical_dependencies": 3,
  "max_depth": 5,
  "dependencies": [
    {
      "entity_id": "power-station-central-001",
      "entity_name": "Riyadh Central Power Station",
      "entity_type": "power_station",
      "dependency_level": 1,
      "relationship_path": "Riyadh Central Power Station",
      "is_critical": true
    },
    {
      "entity_id": "water-treatment-north-001",
      "entity_name": "Riyadh North Water Treatment Plant",
      "entity_type": "water_treatment",
      "dependency_level": 1,
      "relationship_path": "Riyadh North Water Treatment Plant",
      "is_critical": true
    },
    {
      "entity_id": "pipeline-water-main-001",
      "entity_name": "North District Water Main Pipeline",
      "entity_type": "pipeline",
      "dependency_level": 2,
      "relationship_path": "Riyadh North Water Treatment Plant -> North District Water Main Pipeline",
      "is_critical": false
    },
    {
      "entity_id": "power-line-north-001",
      "entity_name": "North Riyadh Power Transmission Line",
      "entity_type": "power_line",
      "dependency_level": 2,
      "relationship_path": "Riyadh Central Power Station -> North Riyadh Power Transmission Line",
      "is_critical": true
    },
    {
      "entity_id": "pumping-station-001",
      "entity_name": "Al-Olaya Pumping Station",
      "entity_type": "pumping_station",
      "dependency_level": 3,
      "relationship_path": "Riyadh North Water Treatment Plant -> North District Water Main Pipeline -> Al-Olaya Pumping Station"
    }
  ]
}
```

### Analysis Visualization

```
King Fahd Medical City (Hospital)
├── Level 1: Direct Dependencies
│   ├── ⚡ Riyadh Central Power Station [CRITICAL]
│   └── 💧 Riyadh North Water Treatment Plant [CRITICAL]
│
├── Level 2: Secondary Dependencies
│   ├── ⚡ North Riyadh Power Transmission Line [CRITICAL]
│   │   └── [Connected to Central Power Station]
│   │
│   └── 💧 North District Water Main Pipeline
│       └── [Connected to Water Treatment Plant]
│
└── Level 3: Tertiary Dependencies
    └── 💧 Al-Olaya Pumping Station
        └── [Supplies water through pipeline]
```

### Insights

- **Total Dependencies**: 8 infrastructure entities
- **Critical Dependencies**: 3 (Power Station, Water Treatment, Power Line)
- **Risk Assessment**: Hospital has HIGH vulnerability due to multiple critical dependencies
- **Recommendation**: Implement backup power (generators) and water storage tanks

---

## Example 3: Impact Analysis for Construction Project

### Scenario
Municipality plans to upgrade the power transmission line. Analyze impact on services.

### Step 1: Create Project Entity

```json
{
  "entity_type": "infrastructure_project",
  "name": "North Riyadh Power Line Upgrade Project",
  "code": "PROJECT-2026-POWER-001",
  "geometry_wkt": "LINESTRING(46.75 24.65, 46.72 24.78)",
  "description": "Upgrade 132kV line to 400kV to increase capacity",
  "status": "planned",
  "metadata": {
    "budget_sar": 150000000,
    "duration_months": 18,
    "expected_downtime_hours": 48,
    "contractor": "Saudi Electricity Company"
  }
}
```

**Response**: `entity_id: project-power-upgrade-001`

### Step 2: Analyze Project Impact

```bash
curl -X POST https://platform.gov.sa/api/v1/ontology/analyze-impact \
  -H "X-Tenant-Code: RIYADH" \
  -d '{
    "entity_id": "project-power-upgrade-001",
    "analysis_depth": 3,
    "use_cache": false
  }'
```

### Response: Impact Analysis

```json
{
  "entity_id": "project-power-upgrade-001",
  "entity_name": "North Riyadh Power Line Upgrade Project",
  "analysis_type": "project_impact",
  "impact_score": 78.5,
  "affected_population": 2500000,
  "affected_area_sqm": 50000000,
  "analysis_depth": 3,
  "affected_entities": [
    {
      "entity_id": "hospital-kingfahd-001",
      "entity_name": "King Fahd Medical City",
      "entity_type": "hospital",
      "impact_level": 1,
      "impact_path": "King Fahd Medical City",
      "criticality": "high"
    },
    {
      "entity_id": "school-ksu-001",
      "entity_name": "King Saud University",
      "entity_type": "school",
      "impact_level": 1,
      "impact_path": "King Saud University",
      "criticality": "high"
    },
    {
      "entity_id": "district-olaya-001",
      "entity_name": "Al-Olaya District",
      "entity_type": "district",
      "impact_level": 1,
      "impact_path": "Al-Olaya District",
      "criticality": "high"
    },
    {
      "entity_id": "hospital-sultan-001",
      "entity_name": "Prince Sultan Medical City",
      "entity_type": "hospital",
      "impact_level": 2,
      "impact_path": "King Fahd Medical City -> Prince Sultan Medical City",
      "criticality": "high"
    }
  ],
  "critical_entities": [
    "hospital-kingfahd-001",
    "school-ksu-001",
    "district-olaya-001",
    "hospital-sultan-001"
  ],
  "recommendations": [
    "⚠️ HIGH IMPACT: Immediate stakeholder consultation required",
    "Develop comprehensive mitigation plan before proceeding",
    "🔴 4 critical infrastructure entities affected",
    "Implement redundancy plans and backup systems",
    "🏥 Healthcare facilities affected - ensure emergency access maintained",
    "🏫 Educational facilities affected - coordinate with academic calendar",
    "⚡ Utility infrastructure affected - notify service providers"
  ],
  "analysis_timestamp": "2026-03-05T15:30:00Z"
}
```

### Impact Visualization

```
PROJECT IMPACT ANALYSIS
Project: North Riyadh Power Line Upgrade
Impact Score: 78.5/100 [HIGH IMPACT]

📊 IMPACT SUMMARY
- Affected Population: 2,500,000 people
- Affected Area: 50 km²
- Critical Entities: 4
- Total Entities Affected: 23

🔴 CRITICAL ENTITIES AFFECTED

Level 1 (Direct Impact):
  🏥 King Fahd Medical City
     └── 1,000 beds | Emergency Care | 5,000 staff
  
  🏫 King Saud University
     └── 51,000 students | 7,000 faculty
  
  🏘️ Al-Olaya District
     └── 50,000 residents | Commercial center

Level 2 (Cascade Impact):
  🏥 Prince Sultan Medical City
     └── Via emergency patient transfer network
  
  🏢 15 Commercial Buildings
     └── Business disruption
  
  🏠 3 Residential Districts
     └── 500,000 residents

⚡ MITIGATION REQUIREMENTS
1. ✅ Backup Power (Diesel Generators)
   - Hospital: 48-hour continuous operation capacity
   - University: Schedule during semester break
   - District: Temporary mobile substations

2. ✅ Communication Plan
   - Notify all affected entities 30 days in advance
   - SMS alerts to 2.5M residents
   - Hotline for emergency inquiries

3. ✅ Phased Implementation
   - Phase 1: Non-critical areas (12 months)
   - Phase 2: Critical areas with backup (6 months)
   - Scheduled downtime: Fridays 3am-6am only

4. ✅ Emergency Coordination
   - Hospital: Ambulance rerouting plans
   - Fire/Police: Alternative response routes
   - IT: Data center backup power verified
```

---

## Example 4: Service Path Tracing

### Scenario
Trace how water flows from treatment plant to end user (hospital).

### Request

```bash
curl -X POST https://platform.gov.sa/api/v1/ontology/trace-service-path \
  -H "X-Tenant-Code: RIYADH" \
  -d '{
    "source_entity_id": "water-treatment-north-001",
    "target_entity_id": "hospital-kingfahd-001"
  }'
```

### Response

```json
{
  "source_entity_id": "water-treatment-north-001",
  "target_entity_id": "hospital-kingfahd-001",
  "path_exists": true,
  "path_entities": [
    "water-treatment-north-001",
    "pipeline-water-main-001",
    "pumping-station-001",
    "pipeline-distribution-olaya-001",
    "hospital-kingfahd-001"
  ],
  "path_names": [
    "Riyadh North Water Treatment Plant",
    "North District Water Main Pipeline",
    "Al-Olaya Pumping Station",
    "Olaya Distribution Pipeline",
    "King Fahd Medical City"
  ],
  "path_length": 4,
  "total_confidence": 0.85
}
```

### Visualization

```
WATER SERVICE PATH
From: Riyadh North Water Treatment Plant
To: King Fahd Medical City

Path (4 hops, 85% confidence):

   💧 Riyadh North Water Treatment Plant
   │  ↓  [500M liters/day capacity]
   │
   🔵 North District Water Main Pipeline
   │  ↓  [36-inch diameter, 15km length]
   │
   ⚙️  Al-Olaya Pumping Station
   │  ↓  [Pressurizes to 8 bar for distribution]
   │
   🔵 Olaya Distribution Pipeline
   │  ↓  [12-inch diameter, 2km length]
   │
   🏥 King Fahd Medical City
      └─ [Final destination: 2,000 m³/day consumption]

INSIGHTS:
- Single point of failure: Al-Olaya Pumping Station
- No redundancy in distribution pipeline
- Vulnerability: HIGH

RECOMMENDATIONS:
- Install backup pipeline from alternative source
- Increase on-site water storage capacity to 48 hours
- Add secondary pumping station for redundancy
```

---

## Example 5: Spatial Relationship Detection

### Scenario
Automatically detect which facilities are within a flood zone.

### Step 1: Create Flood Zone

```json
{
  "entity_type": "flood_zone",
  "name": "Wadi Hanifah Flood Risk Area",
  "geometry_wkt": "POLYGON((46.65 24.60, 46.80 24.60, 46.80 24.75, 46.65 24.75, 46.65 24.60))",
  "criticality": "high",
  "metadata": {
    "flood_probability": "10-year event",
    "risk_level": "moderate",
    "affected_area_sqkm": 45
  }
}
```

**Response**: `entity_id: flood-zone-hanifah-001`

### Step 2: Detect Spatial Relationships

```bash
curl -X POST https://platform.gov.sa/api/v1/ontology/detect-spatial-relationships/flood-zone-hanifah-001 \
  -H "X-Tenant-Code: RIYADH" \
  -d 'auto_create=true'
```

### Response

```json
{
  "entity_id": "flood-zone-hanifah-001",
  "detected_relationships": [
    {
      "related_entity_id": "hospital-kingfahd-001",
      "relationship_type": "contains",
      "confidence": 1.0,
      "is_inferred": true
    },
    {
      "related_entity_id": "power-station-south-001",
      "relationship_type": "intersects",
      "confidence": 0.9,
      "is_inferred": true
    },
    {
      "related_entity_id": "road-king-abdullah-001",
      "relationship_type": "intersects",
      "confidence": 0.95,
      "is_inferred": true
    },
    {
      "related_entity_id": "school-primary-015",
      "relationship_type": "contains",
      "confidence": 1.0,
      "is_inferred": true
    },
    {
      "related_entity_id": "residential-district-south-001",
      "relationship_type": "contains",
      "confidence": 1.0,
      "is_inferred": true
    }
  ],
  "count": 5,
  "auto_created": true
}
```

### Flood Risk Assessment

```
FLOOD ZONE SPATIAL ANALYSIS
Zone: Wadi Hanifah Flood Risk Area

🌊 ENTITIES WITHIN FLOOD ZONE (Fully contained):
- 🏥 King Fahd Medical City [HIGH CRITICALITY]
- 🏫 Primary School #15
- 🏘️ South Residential District (15,000 residents)

⚠️ ENTITIES INTERSECTING FLOOD ZONE (Partially affected):
- ⚡ South Power Substation [CRITICAL]
- 🛣️ King Abdullah Road (Main arterial)

📊 RISK SUMMARY:
- Total entities at risk: 5
- Critical infrastructure: 2 (Hospital, Power Station)
- Population at risk: ~18,000 residents
- Economic assets: 2,500+ buildings

🛡️ MITIGATION REQUIRED:
1. Install flood barriers around power station
2. Elevate hospital critical equipment above flood level
3. Create evacuation plan for residential district
4. Build elevated alternative road bypass
5. Install early warning sensors along Wadi Hanifah
```

---

## Infrastructure Relationship Graph Visualization

### Complete Riyadh Network Graph

```
                         🏙️ RIYADH CITY
                         (7.5M population)
                                │
                ┌───────────────┼───────────────┬─────────────────┐
                │               │               │                 │
           📍 Al-Olaya      📍 Al-Malaz    📍 Al-Naseem    📍 Diplomatic
            District         District        District         Quarter
           (50K pop)        (80K pop)       (120K pop)       (30K pop)
                │               │               │                 │
     ┌──────────┼──────────┐    │               │                 │
     │          │          │    │               │                 │
   🏥 Hospital  🏫 Univ   🏢 Mall │               │                 │
                                │               │                 │
                                │               │                 │
           ┌────────────────────┴───────────────┴─────────────────┘
           │                    │                                 │
           │                    │                                 │
     ⚡ POWER GRID        💧 WATER SYSTEM              🛣️ ROAD NETWORK
           │                    │                                 │
    ┌──────┴──────┐      ┌──────┴──────┐               ┌────────┴────────┐
    │             │      │             │               │                 │
 Central      North   Treatment   Pumping            King Fahd        Ring
 Station     Station    Plant     Station             Road            Road
 (2,500MW)   (1,800MW) (500ML/d)  (8 bar)            (10 lanes)      (Highway)


LEGEND:
├── Contains/Located In
└── Serves/Supplies
─── Connected To
╌╌> Depends On

RELATIONSHIPS:
- Hospital depends_on Central Power Station [strength: 0.95]
- Hospital depends_on Water Treatment Plant [strength: 0.90]
- University depends_on Central Power Station [strength: 0.85]
- Al-Olaya District located_in Riyadh City
- Central Power Station serves 47 entities
- Water Treatment Plant supplies 12 pumping stations
- Ring Road connected_to 9 major arterials
- 127 buildings depend_on power grid
- 89 facilities depend_on water system
```

### Network Statistics

```json
{
  "total_entities": 1247,
  "entity_types": {
    "city": 1,
    "district": 42,
    "road": 287,
    "building": 523,
    "school": 89,
    "hospital": 12,
    "power_station": 8,
    "water_treatment": 4,
    "pipeline": 156,
    "power_line": 78,
    "environmental_zone": 23,
    "infrastructure_project": 24
  },
  "total_relationships": 4893,
  "relationship_types": {
    "located_in": 1100,
    "depends_on": 982,
    "serves": 876,
    "connected_to": 654,
    "intersects": 432,
    "supplies": 391,
    "affects": 234,
    "adjacent_to": 224
  },
  "critical_entities": 87,
  "average_dependencies_per_entity": 3.9,
  "max_dependency_depth": 7,
  "most_connected_entity": {
    "id": "power-station-central-001",
    "name": "Riyadh Central Power Station",
    "outgoing_relationships": 247,
    "incoming_relationships": 12,
    "importance_score": 0.98
  }
}
```

---

## Conclusion

The Infrastructure Ontology Engine provides:

✅ **Entity Modeling** - 21 entity types covering complete urban infrastructure  
✅ **Relationship Mapping** - 16 relationship types for comprehensive connectivity  
✅ **Dependency Analysis** - Recursive tracing of infrastructure dependencies  
✅ **Impact Assessment** - Quantifiable impact scores with actionable recommendations  
✅ **Service Path Tracing** - Track resource flow from source to destination  
✅ **Spatial Analysis** - Automatic detection of geographic relationships  
✅ **Reasoning Capabilities** - AI-powered insights for planning and risk management  

**Use Cases**:
- Infrastructure project planning and impact assessment
- Emergency response coordination
- Service disruption analysis
- Capital investment prioritization
- Smart city digital twin development
- Predictive maintenance scheduling

---

*Document Version: 1.0*  
*Last Updated: March 5, 2026*  
*System: Infrastructure Ontology Engine*
