"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
ROUTER LOADER - MODULAR ROUTER MANAGEMENT SYSTEM
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose: Centralized router import and mounting system
Benefits:
  - Reduces main.py from ~1,373 lines to under 300 lines
  - Organized router registry by category
  - Safe import with error handling
  - Automatic mounting with custom configuration
  - Comprehensive logging

Router Registry Structure:
  {
    "category_name": [
      {
        "name": "Display Name",
        "import_path": "module.path",
        "router_var": "variable_name",
        "prefix": "/optional-prefix",  # Optional
        "tags": ["Tag1", "Tag2"],      # Optional
        "description": "Router purpose"
      }
    ]
  }

Usage:
  from core.router_loader import load_routers
  
  app = FastAPI()
  load_routers(app)  # Automatically imports and mounts all routers
"""

from fastapi import FastAPI
from typing import Dict, List, Optional, Any


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ROUTER REGISTRY - ORGANIZED BY CATEGORY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

ROUTER_REGISTRY: Dict[str, List[Dict[str, Any]]] = {
    
    # ━━━ CORE SYSTEM ROUTERS ━━━
    "Core System": [
        {
            "name": "Core Router",
            "import_path": "routers.core_router",
            "router_var": "router",
            "description": "Essential root endpoints (/health, /)"
        },
        {
            "name": "Admin Router",
            "import_path": "routers.admin_router",
            "router_var": "router",
            "description": "System administration (health, debug, gateway, smart_answer)"
        },
        {
            "name": "System Health Router",
            "import_path": "routers.system_router",
            "router_var": "router",
            "description": "Database status, pool stats, health checks"
        },
        {
            "name": "Authentication System",
            "import_path": "auth",
            "router_var": "router",
            "description": "User authentication and authorization"
        },
        {
            "name": "Production Authentication",
            "import_path": "auth_endpoints_production",
            "router_var": "router",
            "description": "Production-grade authentication endpoints"
        },
    ],
    
    # ━━━ GIS & SPATIAL INTELLIGENCE ━━━
    "GIS & Spatial": [
        {
            "name": "Engineering Workspace Router",
            "import_path": "routers.engineering_workspace_router",
            "router_var": "router",
            "description": "Spatial mapping & OpenLayers Backend"
        },

        {
            "name": "GIS Router",
            "import_path": "routers.gis_router",
            "router_var": "router",
            "description": "GIS data upload, reports, projects, municipalities (10 endpoints)"
        },
        {
            "name": "GIS Assistant Router",
            "import_path": "routers.gis_assistant_router",
            "router_var": "router",
            "description": "Phase 13 - Intelligent GIS assistance"
        },
        {
            "name": "GIS Decision Router",
            "import_path": "routers.gis_decision_router",
            "router_var": "router",
            "tags": ["GIS Decision Layer"],
            "description": "GIS decision support layer"
        },
        {
            "name": "Layer Management Router",
            "import_path": "routers.layer_management",
            "router_var": "router",
            "description": "GIS layer management"
        },
        {
            "name": "GIS Satellite Intelligence",
            "import_path": "gis_satellite.api",
            "router_var": "satellite_router",
            "prefix": "/api/v1",
            "description": "Phase 6 - Satellite imagery and analysis"
        },
        {
            "name": "Satellite Intelligence Domain (S2)",
            "import_path": "gis_satellite.domain_api",
            "router_var": "domain_router",
            "prefix": "/api/v1",
            "description": "Phase S2 - Canonical satellite_intelligence domain foundation"
        },
        {
            "name": "Satellite Intelligence Generalization (S3)",
            "import_path": "gis_satellite.intelligence_api",
            "router_var": "intelligence_router",
            "prefix": "/api/v1",
            "description": "Phase S3 - Generic indicators, comparisons, intelligence outputs"
        },
        {
            "name": "Satellite Operational Workflows (S4)",
            "import_path": "gis_satellite.ops_api",
            "router_var": "ops_router",
            "prefix": "/api/v1",
            "description": "Phase S4 - Orchestrated operational intelligence workflows"
        },
        {
            "name": "Satellite Intelligence Contracts (S5)",
            "import_path": "gis_satellite.summary_api",
            "router_var": "summary_router",
            "prefix": "/api/v1",
            "description": "Phase S5 - Canonical consumer contracts with confidence, validity, and semantics"
        },
        {
            "name": "Satellite Area Report (S11)",
            "import_path": "gis_satellite.area_report_api",
            "router_var": "area_report_router",
            "prefix": "/api/v1",
            "description": "Phase S11 - Human Arabic spatial report: buildings, trees, roads, environment"
        },
        {
            "name": "Smart Areas (S12)",
            "import_path": "gis_satellite.smart_area_api",
            "router_var": "smart_area_router",
            "prefix": "",
            "description": "Phase S12 - Save/load named areas for reuse and simulation"
        },
        {
            "name": "Temporal Analysis (S12)",
            "import_path": "gis_satellite.temporal_api",
            "router_var": "temporal_router",
            "prefix": "",
            "description": "Phase S12 - Year comparison and time-series trend analysis"
        },
        {
            "name": "Future Simulation (S12)",
            "import_path": "gis_satellite.simulation_api",
            "router_var": "simulation_router",
            "prefix": "",
            "description": "Phase S12 - Future state prediction and decision tracking"
        },
        {
            "name": "Multi-Source Satellite Engine (S13)",
            "import_path": "gis_satellite.multi_source_api",
            "router_var": "multi_source_router",
            "prefix": "",
            "description": "Phase SIC-S13 - Free multi-source satellite integration: S1/S2/Landsat/NISAR"
        },
        {
            "name": "GIS Analysis Routes",
            "import_path": "gis.analysis_routes",
            "router_var": "router",
            "description": "Phase B - Spatial operations and analysis"
        },
        {
            "name": "GIS Decision Routes",
            "import_path": "gis.decision_routes",
            "router_var": "router",
            "description": "Phase C - Decision engine"
        },
        {
            "name": "GIS Asset Bridge",
            "import_path": "gis.asset_bridge_routes",
            "router_var": "router",
            "description": "Spatial-Financial integration bridge"
        },
        {
            "name": "GIS Upload Routes",
            "import_path": "gis.upload_routes",
            "router_var": "router",
            "description": "Legacy GIS upload system"
        },
        {
            "name": "Spatial Conflict Intelligence",
            "import_path": "routers.spatial_conflict_router",
            "router_var": "router",
            "description": "Conflict detection and spatial analysis"
        },
    ],
    
    # ━━━ INFRASTRUCTURE & OPERATIONS ━━━
    "Infrastructure": [
        {
            "name": "Maintenance Router",
            "import_path": "routers.maintenance_router",
            "router_var": "router",
            "description": "Asset analysis, predictions, alerts (3 endpoints)"
        },
        {
            "name": "Operations Router",
            "import_path": "routers.operations_router",
            "router_var": "router",
            "prefix": "/operations",
            "tags": ["Operations Management"],
            "description": "Phase 7.3 - Asset, Inventory & Maintenance operations"
        },
        {
            "name": "Digital Twin Engine",
            "import_path": "routers.digital_twin_router",
            "router_var": "router",
            "description": "Infrastructure simulation, impact prediction, state tracking"
        },
        {
            "name": "IoT Sensor Engine",
            "import_path": "routers.iot_router",
            "router_var": "router",
            "description": "Phase 18 - Real-time monitoring, sensor registry, anomaly detection"
        },
        {
            "name": "Infrastructure Forecasting",
            "import_path": "routers.forecasting_router",
            "router_var": "router",
            "description": "Long-term risk prediction and forecasting"
        },
        {
            "name": "Site Suitability Intelligence",
            "import_path": "routers.site_suitability_router",
            "router_var": "router",
            "description": "Pre-construction location analysis"
        },
        {
            "name": "Feasibility Intelligence",
            "import_path": "routers.feasibility_router",
            "router_var": "router",
            "description": "Automated preliminary feasibility studies"
        },
        {
            "name": "Urban Environment Intelligence",
            "import_path": "routers.urban_environment_router",
            "router_var": "router",
            "description": "Environmental and services analysis"
        },
        {
            "name": "Strategic Planning Engine",
            "import_path": "routers.strategic_planning_router",
            "router_var": "router",
            "description": "Long-term investment and budget planning"
        },
        {
            "name": "National Infrastructure Layer",
            "import_path": "routers.national_infrastructure_router",
            "router_var": "router",
            "description": "Multi-region aggregation and national analysis"
        },
        {
            "name": "Infrastructure Ontology Engine",
            "import_path": "routers.ontology_router",
            "router_var": "router",
            "description": "Entity relationships and impact analysis"
        },
    ],
    
    # ━━━ EXECUTIVE & INTELLIGENCE ━━━
    "Executive Intelligence": [
        {
            "name": "Executive Dashboard Router",
            "import_path": "routers.executive_dashboard_router",
            "router_var": "router",
            "description": "Overview, top-risk analysis, distribution, geo-risk (4 endpoints)"
        },
        {
            "name": "Executive Command Center",
            "import_path": "routers.executive_router",
            "router_var": "router",
            "description": "Real-time operational intelligence dashboards"
        },
        {
            "name": "Command Center Dashboard",
            "import_path": "routers.command_center_router",
            "router_var": "router",
            "description": "Executive command and control center"
        },
        {
            "name": "Dashboard Router",
            "import_path": "routers.dashboard_router",
            "router_var": "router",
            "prefix": "/dashboards",
            "tags": ["Dashboards"],
            "description": "General dashboard endpoints"
        },
        {
            "name": "Early Warning & Budget Intelligence",
            "import_path": "routers.early_warning_router",
            "router_var": "router",
            "description": "Budget intelligence and early warning system"
        },
        {
            "name": "Data Lake & Analytics Engine",
            "import_path": "routers.analytics_router",
            "router_var": "router",
            "description": "Phase 17 - City performance, infrastructure usage, operational insights"
        },
        {
            "name": "Strategic Advisor Engine",
            "import_path": "routers.strategic_router",
            "router_var": "router",
            "description": "Phase 19 - AI-powered strategic recommendations and executive decision support"
        },
        {
            "name": "Scenario Simulation Engine",
            "import_path": "routers.scenario_simulation_router",
            "router_var": "router",
            "description": "Phase 20 - Government scenario planning (infrastructure, population, budget, services)"
        },
        {
            "name": "Backup & Recovery Engine",
            "import_path": "routers.backup_router",
            "router_var": "router",
            "description": "Phase 21 - Platform data backup, restore, and disaster recovery"
        },
        {
            "name": "Blockchain Integrity Engine",
            "import_path": "routers.blockchain_router",
            "router_var": "router",
            "description": "Phase 22 - Blockchain-based data integrity verification and tamper detection"
        },
        {
            "name": "Security Intelligence Engine",
            "import_path": "routers.security_router",
            "router_var": "router",
            "description": "Phase 23 - Security threat detection, anomaly detection, and automated response"
        },
        {
            "name": "Disaster Recovery Engine",
            "import_path": "routers.recovery_router",
            "router_var": "router",
            "description": "Phase 24 - Automated disaster recovery, failover management, and system health monitoring"
        },
        {
            "name": "Executive Reporting Engine",
            "import_path": "routers.executive_reports_router",
            "router_var": "router",
            "description": "Phase 25 - Executive report generation, scheduling, and analytics"
        },
        {
            "name": "Platform Update Engine",
            "import_path": "routers.platform_update_router",
            "router_var": "router",
            "description": "Phase 26 - System updates, module upgrades, and zero-downtime deployments"
        },
        {
            "name": "AI Decision Intelligence Engine",
            "import_path": "routers.ai_decision_router",
            "router_var": "router",
            "description": "Phase 27 - AI-powered strategic recommendations for infrastructure planning and city management"
        },
        {
            "name": "Distributed Storage Engine",
            "import_path": "routers.distributed_storage_router",
            "router_var": "router",
            "description": "Phase 28 - Decentralized backup network with automatic device discovery and intelligent chunk distribution"
        },
        {
            "name": "Autonomous Operations Engine",
            "import_path": "routers.autonomous_operations_router",
            "router_var": "router",
            "description": "Phase 29 - Automatically trigger operational actions based on analytics, alerts, and AI recommendations"
        },
        {
            "name": "Platform Health Intelligence Engine",
            "import_path": "routers.platform_health_router",
            "router_var": "router",
            "description": "Phase 30 - Continuously monitor, analyze, and diagnose operational health of all platform components"
        },
        {
            "name": "Smart Deployment and Scaling Engine",
            "import_path": "routers.deployment_router",
            "router_var": "router",
            "description": "Phase 31 - Manage large-scale deployment, automatic scaling, and environment orchestration"
        },
        {
            "name": "Strategic Simulation and Policy Engine",
            "import_path": "routers.strategic_simulation_router",
            "router_var": "router",
            "description": "Phase 32 - Simulate long-term city strategies, policy decisions, and infrastructure investments"
        },
        {
            "name": "City Economy Intelligence Engine",
            "import_path": "routers.city_economy_router",
            "router_var": "router",
            "description": "Phase 33 - Analyze urban economic activity, investment patterns, and economic impact of infrastructure decisions"
        },
        {
            "name": "Anti-Corruption Analytics Engine",
            "import_path": "routers.anti_corruption_router",
            "router_var": "router",
            "description": "Phase 34 - Detect financial irregularities, procurement anomalies, and suspicious patterns in government contracts"
        },
        {
            "name": "Advanced Digital Twin Simulation Engine",
            "import_path": "routers.advanced_twin_router",
            "router_var": "router",
            "description": "Phase 35 - High-fidelity infrastructure simulation and real-time city behavior modeling"
        },
    ],
    
    # ━━━ AI & INTELLIGENCE ENGINES ━━━
    "AI & Intelligence": [
        {
            "name": "AI/Chat Router",
            "import_path": "routers.ai_router",
            "router_var": "router",
            "description": "AI-powered chat and natural language processing"
        },
        {
            "name": "Digital Assistant Router",
            "import_path": "routers.assistant_router",
            "router_var": "router",
            "description": "Phase 6 - Human-in-the-loop digital assistant"
        },
        {
            "name": "Conversational Operations",
            "import_path": "routers.conversation_router",
            "router_var": "router",
            "prefix": "/api/v1/conversation",
            "description": "Natural language interface for citizens and officials"
        },
        {
            "name": "Knowledge Memory Engine",
            "import_path": "routers.knowledge_router",
            "router_var": "router",
            "description": "AI learning, FAQ detection, response improvement"
        },
        {
            "name": "Institutional Policy Memory",
            "import_path": "routers.policy_router",
            "router_var": "router",
            "description": "PHASE POLICY-MEM — approved procedures, versioned policy answers, usage reporting"
        },
        {
            "name": "AI Memory System",
            "import_path": "memory_api",
            "router_var": "router",
            "description": "AI memory and context management"
        },
        {
            "name": "Validated Knowledge Authority",
            "import_path": "memory.validated_knowledge.api",
            "router_var": "memory_router",
            "alias": "validated_knowledge_router",
            "description": "Phase 3 - Validated knowledge base"
        },
    ],
    
    # ━━━ WORKFLOW & AUTOMATION ━━━
    "Workflow & Automation": [
        {
            "name": "Workflow Automation Engine",
            "import_path": "routers.workflow_router",
            "router_var": "router",
            "description": "Institutional processes, task management, escalations"
        },
        {
            "name": "Smart Ticketing API",
            "import_path": "api.tickets_api",
            "router_var": "router",
            "description": "Phase 4+ - Smart ticketing system"
        },
        {
            "name": "Notification System",
            "import_path": "notification_api",
            "router_var": "router",
            "description": "System notifications and alerts"
        },
    ],
    
    # ━━━ PROJECTS & COLLABORATION ━━━
    "Projects": [
        {
            "name": "Project Deletion (Sovereign)",
            "import_path": "routers.project_deletion_router",
            "router_var": "router",
            "description": "4-phase sovereign deletion: request → approve → snapshot → soft-delete → restore"
        },
        {
            "name": "Unified Projects Router",
            "import_path": "routers.projects_router",
            "router_var": "router",
            "description": "CRUD operations and system linkage"
        },
        {
            "name": "Simulation Router",
            "import_path": "routers.simulation_router",
            "router_var": "router",
            "description": "Phase 9 - Project scenario simulation"
        },
        {
            "name": "Layers Router",
            "import_path": "projects_routes",
            "router_var": "layers_router",
            "description": "Project layers management"
        },
        {
            "name": "Review Task Routes",
            "import_path": "review_routes",
            "router_var": "router",
            "description": "Task review and approval workflows"
        },
    ],
    
    # ━━━ ENTERPRISE & ADMINISTRATION ━━━
    "Enterprise Admin": [
        {
            "name": "HR Core & Financial Rules",
            "import_path": "routers.hr_router",
            "router_var": "router",
            "description": "Phase 7.1 - HR and financial rules engine"
        },
        {
            "name": "HR Module",
            "import_path": "hr",
            "router_var": "hr_router",
            "description": "Human resources management"
        },
        {
            "name": "Correspondence & Admin Structure",
            "import_path": "routers.correspondence_router",
            "router_var": "router",
            "prefix": "/api/v1/correspondence",
            "tags": ["Correspondence & Admin Structure"],
            "description": "Phase 7.2 - Administrative correspondence system"
        },
        {
            "name": "Finance Router",
            "import_path": "routers.finance_router",
            "router_var": "router",
            "prefix": "/api/v1/finance",
            "description": "Financial management and accounting"
        },
        {
            "name": "Sovereign Admin Core",
            "import_path": "sovereign_admin_lite",
            "router_var": "router",
            "description": "Sovereign administration core (ERPNext replacement)"
        },
        {
            "name": "Admin Routes",
            "import_path": "admin_routes",
            "router_var": "router",
            "description": "Administrative routes and utilities"
        },
    ],
    
    # ━━━ MULTI-TENANT & IDENTITY ━━━
    "Multi-Tenant": [
        {
            "name": "Multi-Tenant Architecture",
            "import_path": "routers.tenant_router",
            "router_var": "router",
            "description": "Tenant management and isolation"
        },
        {
            "name": "Identity and Role Engine",
            "import_path": "routers.identity_router",
            "router_var": "router",
            "description": "Users, roles, permissions, RBAC"
        },
        {
            "name": "Tenant Configuration Engine",
            "import_path": "routers.tenant_config_router",
            "router_var": "router",
            "description": "Module activation, organization hierarchy"
        },
        {
            "name": "Subscription Engine",
            "import_path": "routers.subscription_router",
            "router_var": "router",
            "description": "License management, billing, usage quotas, module access control"
        },
        {
            "name": "Department Catalog & Activation",
            "import_path": "routers.catalog_router",
            "router_var": "router",
            "description": "Platform department catalog, applicability rules, tenant activation"
        },
    ],
    
    # ━━━ GOVERNANCE & INTEGRATION ━━━
    "Governance": [
        {
            "name": "Governance & Audit Router",
            "import_path": "routers.governance_router",
            "router_var": "router",
            "description": "Phase 4 - Audit trail and governance"
        },
        {
            "name": "Data Ingestion Router",
            "import_path": "routers.ingestion_router",
            "router_var": "router",
            "description": "Phase 5 - Data ingestion pipeline"
        },
        {
            "name": "Government Operations Layer",
            "import_path": "routers.government_operations_router",
            "router_var": "router",
            "description": "Government entity management and infrastructure operations"
        },
        {
            "name": "Environmental Data Router",
            "import_path": "routers.environmental_router",
            "router_var": "router",
            "description": "Phase 14 - NASA environmental data integration"
        },
    ],
    
    # ━━━ SYSTEM RESILIENCE & MONITORING ━━━
    "Monitoring": [
        {
            "name": "Observability & Monitoring",
            "import_path": "routers.monitoring_router",
            "router_var": "router",
            "description": "Metrics, alerts, health checks"
        },
        {
            "name": "Resilience Engine",
            "import_path": "routers.resilience_router",
            "router_var": "router",
            "description": "Rate limiting, event deduplication, retry queue, overload protection"
        },
    ],
    
    # ━━━ COMMUNICATION CHANNELS ━━━
    "Communication": [
        {
            "name": "Multi-Channel Interaction Gateway",
            "import_path": "routers.channels_router",
            "router_var": "router",
            "description": "Telegram, WhatsApp, WebChat, Mobile, Voice, SMS"
        },
    ],
    
    # ━━━ DATA & CLIENT MANAGEMENT ━━━
    "Data Management": [
        {
            "name": "Multi-Client API",
            "import_path": "clients_api",
            "router_var": "router",
            "description": "Multi-client data and resource management"
        },
        {
            "name": "Data Upload Center",
            "import_path": "data_upload_api",
            "router_var": "router",
            "description": "Centralized data upload and processing"
        },
    ],
    
    # ━━━ DIGITAL BRAIN & EXECUTION ━━━
    "Digital Brain": [
        {
            "name": "API Gateway (Digital Brain)",
            "import_path": "gateway",
            "router_var": "router",
            "description": "Central API gateway and request orchestration"
        },
        {
            "name": "Confirmation Protocol",
            "import_path": "brain",
            "router_var": "confirmation_router",
            "description": "Phase 2 - User confirmation workflows"
        },
        {
            "name": "Execution Module",
            "import_path": "execution.api",
            "router_var": "execution_router",
            "description": "Phase 4 - Human-in-the-loop execution"
        },
    ],
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ROUTER LOADING FUNCTION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def load_routers(app: FastAPI) -> Dict[str, Any]:
    """
    Load and mount all routers from the registry.
    
    Args:
        app: FastAPI application instance
        
    Returns:
        Dictionary with loading statistics:
        {
            "total_routers": int,
            "loaded": int,
            "failed": int,
            "categories": {category_name: count}
        }
    """
    print("\n" + "="*60)
    print("📡 Loading API Routers from Registry...")
    print("="*60 + "\n")
    
    stats = {
        "total_routers": 0,
        "loaded": 0,
        "failed": 0,
        "categories": {},
        "loaded_routers": [],
        "failed_routers": []
    }
    
    # Iterate through all categories
    for category, routers in ROUTER_REGISTRY.items():
        print(f"━━━ {category} ━━━")
        category_loaded = 0
        
        for router_config in routers:
            stats["total_routers"] += 1
            router_name = router_config["name"]
            import_path = router_config["import_path"]
            router_var = router_config["router_var"]
            
            try:
                # Dynamic import
                module = __import__(import_path, fromlist=[router_var])
                router = getattr(module, router_var)
                
                # Check if router is None (optional routers)
                if router is None:
                    print(f"  ⏭️  {router_name} (not available)")
                    stats["failed"] += 1
                    stats["failed_routers"].append(router_name)
                    continue
                
                # Mount router with optional configuration
                mount_kwargs = {}
                if "prefix" in router_config:
                    mount_kwargs["prefix"] = router_config["prefix"]
                if "tags" in router_config:
                    mount_kwargs["tags"] = router_config["tags"]
                
                app.include_router(router, **mount_kwargs)
                
                # Log successful mount
                description = router_config.get("description", "")
                if description:
                    print(f"  ✓ {router_name} ({description})")
                else:
                    print(f"  ✓ {router_name}")
                
                stats["loaded"] += 1
                stats["loaded_routers"].append(router_name)
                category_loaded += 1
                
            except ImportError as e:
                print(f"  ⚠️ {router_name} - Import failed: {e}")
                stats["failed"] += 1
                stats["failed_routers"].append(router_name)
            except AttributeError as e:
                print(f"  ⚠️ {router_name} - Router not found: {e}")
                stats["failed"] += 1
                stats["failed_routers"].append(router_name)
            except Exception as e:
                print(f"  ⚠️ {router_name} - Unexpected error: {e}")
                stats["failed"] += 1
                stats["failed_routers"].append(router_name)
        
        stats["categories"][category] = category_loaded
        print()  # Blank line between categories
    
    # Print summary
    print("="*60)
    print(f"✅ Router Loading Complete")
    print(f"   Total: {stats['total_routers']} routers")
    print(f"   Loaded: {stats['loaded']} ✓")
    print(f"   Failed: {stats['failed']} ⚠️")
    print("="*60 + "\n")
    
    return stats


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# UTILITY FUNCTIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def get_router_count() -> int:
    """Get total number of routers in the registry."""
    return sum(len(routers) for routers in ROUTER_REGISTRY.values())


def get_categories() -> List[str]:
    """Get list of all router categories."""
    return list(ROUTER_REGISTRY.keys())


def get_routers_by_category(category: str) -> List[Dict[str, Any]]:
    """Get all routers for a specific category."""
    return ROUTER_REGISTRY.get(category, [])


def print_registry_summary():
    """Print a summary of the router registry."""
    print("\n" + "="*60)
    print("ROUTER REGISTRY SUMMARY")
    print("="*60)
    
    for category, routers in ROUTER_REGISTRY.items():
        print(f"\n{category}: {len(routers)} routers")
        for router in routers:
            print(f"  - {router['name']}")
    
    print(f"\nTotal Routers: {get_router_count()}")
    print("="*60 + "\n")


# For debugging and introspection
if __name__ == "__main__":
    print_registry_summary()
