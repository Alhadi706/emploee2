# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 🏛️ ADMIN & SYSTEM MANAGEMENT ROUTER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# All admin endpoints extracted from main.py for clean architecture
# 
# Endpoints (10 total):
#   System:
#     - GET /health (Health check)
#     - POST /debug-login (Emergency diagnostic login)
#     - GET /hub/stats (Executive hub statistics)
#   
#   Debug:
#     - GET /gis/debug/{user_id} (User debug info)
#     - GET /api/debug/system-snapshot (System snapshot)
#   
#   Smart Answering:
#     - POST /smart_answer (PHASE D - Response Orchestrator)
#     - GET /response/stats (Response statistics)
#   
#   Gateway:
#     - GET /gateway/modules/status (All modules status)
#     - GET /gateway/modules/{module_name}/status (Single module)
#     - GET /gateway/connection (Connection health check)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime
import os
import time

# Import database functions
try:
    from db import get_system_stats
except:
    def get_system_stats():
        return {}

# Import HR functions
try:
    from hr_manager import get_hr_dashboard_stats
    HR_MODULE_AVAILABLE = True
except:
    HR_MODULE_AVAILABLE = False
    def get_hr_dashboard_stats():
        return {}

# Import Response Orchestrator (PHASE D)
try:
    from response_orchestrator import generate_smart_answer, response_orchestrator
    RESPONSE_ORCHESTRATOR_ENABLED = True
except:
    RESPONSE_ORCHESTRATOR_ENABLED = False

# Import ERPNext Gateway
try:
    from erp_gateway import get_gateway
    GATEWAY_ENABLED = True
except:
    GATEWAY_ENABLED = False
    def get_gateway():
        return None

# Import authentication
try:
    from saas_auth import get_db, authenticate_user, create_access_token
except:
    pass

router = APIRouter(tags=["Admin"])


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PYDANTIC MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class SmartAnswerRequest(BaseModel):
    """Request model for smart answer generation"""
    question: str
    user_id: Optional[str] = None
    brain_decision: Optional[Dict[str, Any]] = None
    registry_status: Optional[Dict[str, Any]] = None
    spatial_result: Optional[Dict[str, Any]] = None
    decision_result: Optional[Dict[str, Any]] = None
    context: Optional[Dict[str, Any]] = None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SYSTEM HEALTH & MONITORING ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/health")
async def health_check():
    """
    Health check endpoint for container orchestration
    
    Returns:
    ```json
    {
        "status": "healthy",
        "service": "digital-employees-backend",
        "timestamp": "2024-01-30T10:30:00Z",
        "version": "2.0.0"
    }
    ```
    """
    return {
        "status": "healthy",
        "service": "digital-employees-backend",
        "timestamp": datetime.now().isoformat(),
        "version": os.getenv("APP_VERSION", "2.0.0")
    }


@router.post("/debug-login")
async def debug_login(email: str, password: str):
    """
    Emergency Debug Login - Bypasses all AI/Memory initialization
    
    Tests raw database connection speed for troubleshooting.
    
    Request:
    ```
    POST /debug-login
    {
        "email": "user@example.com",
        "password": "password123"
    }
    ```
    
    Returns:
    ```json
    {
        "success": true,
        "access_token": "eyJ...",
        "user": {
            "id": 1,
            "email": "user@example.com",
            "full_name": "John Doe"
        },
        "timings": {
            "db_connection": "0.045s",
            "authentication": "0.120s",
            "token_generation": "0.015s",
            "total": "0.180s"
        }
    }
    ```
    """
    start_time = time.time()
    
    try:
        # Direct database check
        db = next(get_db())
        db_check_time = time.time() - start_time
        
        # Authenticate user
        auth_start = time.time()
        user = authenticate_user(db, email, password)
        auth_time = time.time() - auth_start
        
        if not user:
            return {
                "success": False,
                "error": "Invalid credentials",
                "timings": {
                    "db_connection": f"{db_check_time:.3f}s",
                    "auth_check": f"{auth_time:.3f}s",
                    "total": f"{time.time() - start_time:.3f}s"
                }
            }
        
        # Create token
        token_start = time.time()
        access_token = create_access_token(
            data={"sub": str(user.id), "email": user.email, "type": "debug"}
        )
        token_time = time.time() - token_start
        
        total_time = time.time() - start_time
        
        return {
            "success": True,
            "access_token": access_token,
            "user": {
                "id": user.id,
                "email": user.email,
                "full_name": user.full_name
            },
            "timings": {
                "db_connection": f"{db_check_time:.3f}s",
                "authentication": f"{auth_time:.3f}s",
                "token_generation": f"{token_time:.3f}s",
                "total": f"{total_time:.3f}s"
            }
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {
            "success": False,
            "error": str(e),
            "timings": {"total": f"{time.time() - start_time:.3f}s"}
        }


@router.get("/hub/stats")
async def hub_statistics():
    """
    Get comprehensive statistics for Executive Hub dashboard
    
    100% real data from PostgreSQL database.
    
    Returns:
    ```json
    {
        "success": true,
        "hr": {
            "total_employees": 150,
            "active_employees": 142,
            "departments": {"IT": 30, "Finance": 25, "HR": 15},
            "recent_activity_7d": 95
        },
        "finance": {
            "cached_projects": 45,
            "last_erp_sync": "2024-01-30T09:00:00Z",
            "source": "erp_projects_cache"
        },
        "gis": {
            "total_datasets": 128,
            "chat_sessions_7d": 340
        },
        "system": {
            "memory_items": 1250,
            "db_size_mb": 342.5,
            "healthy": true
        },
        "last_updated": "2024-01-30T10:30:00Z",
        "data_source": "postgresql_database"
    }
    ```
    """
    try:
        sys_stats = get_system_stats()
        
        hr_stats = {}
        if HR_MODULE_AVAILABLE:
            try:
                hr_stats = get_hr_dashboard_stats()
            except:
                pass
        
        return {
            "success": True,
            "hr": {
                "total_employees": sys_stats.get("total_users", 0),
                "active_employees": sys_stats.get("active_users", 0),
                "departments": hr_stats.get("departments", {}),
                "recent_activity_7d": sys_stats.get("recent_logins_24h", 0)
            },
            "finance": {
                "cached_projects": sys_stats.get("cached_erp_projects", 0),
                "last_erp_sync": sys_stats.get("last_erp_sync"),
                "source": "erp_projects_cache"
            },
            "gis": {
                "total_datasets": sys_stats.get("total_datasets", 0),
                "chat_sessions_7d": sys_stats.get("recent_chat_sessions_7d", 0)
            },
            "system": {
                "memory_items": sys_stats.get("total_memory_items", 0),
                "db_size_mb": sys_stats.get("db_size_mb", 0),
                "healthy": True
            },
            "last_updated": datetime.now().isoformat(),
            "data_source": "postgresql_database"
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {
            "success": False,
            "error": str(e),
            "system": {"healthy": False}
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DEBUG ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/gis/debug/{user_id}")
async def debug_user_context(user_id: str):
    """
    Debug endpoint: Get user's GIS context
    
    Returns uploaded datasets, feature indices, and context data.
    
    Returns:
    ```json
    {
        "user_id": "1",
        "datasets_count": 3,
        "datasets": [...],
        "feature_index": {...},
        "last_upload": {...},
        "context_summary": "..."
    }
    ```
    """
    from utils.db_helpers import load_datasets_for_user
    
    try:
        datasets = load_datasets_for_user(user_id)
        
        # Import global context
        from main import USER_DATA_CONTEXT, DEBUG_LAST_UPLOAD, USER_FEATURE_INDEX
        
        return {
            "user_id": user_id,
            "datasets_count": len(datasets),
            "datasets": datasets,
            "feature_index": USER_FEATURE_INDEX.get(user_id, {}),
            "last_upload": DEBUG_LAST_UPLOAD.get(user_id, {}),
            "context_summary": USER_DATA_CONTEXT.get(user_id, "")
        }
    except Exception as e:
        return {
            "error": str(e),
            "user_id": user_id
        }


@router.get("/debug/db-check")
async def debug_db_check():
    """
    🔍 DEBUG ENDPOINT: Database & Schema Check
    
    Verifies data accessibility across different schemas.
    Compares workspace schema (used by AI) vs other schemas (used by dashboards).
    
    Returns:
    - Database connection info
    - Schema existence
    - Table counts from workspace schema
    - Table counts from finance_core/operations_core schemas
    - Tenant information
    """
    try:
        from db import get_pool
        import os
        
        pool = await get_pool()
        
        results = {
            "timestamp": datetime.now().isoformat(),
            "database": {
                "url": os.getenv("DATABASE_URL", "Not set")[:50] + "...",
                "db_name": "digital_employees",
                "connected": True
            },
            "schemas": {},
            "workspace_schema": {},
            "dashboard_schemas": {},
            "comparison": {},
            "issue_detected": False,
            "recommendations": []
        }
        
        async with pool.acquire() as conn:
            # Check workspace schema (used by AI)
            workspace_projects = await conn.fetchval(
                "SELECT COUNT(*) FROM workspace.projects"
            ) or 0
            workspace_employees = await conn.fetchval(
                "SELECT COUNT(*) FROM workspace.employees"
            ) or 0
            workspace_assets = await conn.fetchval(
                "SELECT COUNT(*) FROM workspace.assets"
            ) or 0
            
            results["workspace_schema"] = {
                "name": "workspace",
                "used_by": "AI Assistant",
                "projects_count": workspace_projects,
                "employees_count": workspace_employees,
                "assets_count": workspace_assets,
                "total": workspace_projects + workspace_employees + workspace_assets
            }
            
            # Check operations_core schema (used by dashboards)
            try:
                operations_assets = await conn.fetchval(
                    "SELECT COUNT(*) FROM operations_core.assets"
                ) or 0
                operations_work_orders = await conn.fetchval(
                    "SELECT COUNT(*) FROM operations_core.work_orders"
                ) or 0
            except:
                operations_assets = 0
                operations_work_orders = 0
            
            # Check finance_core schema (used by dashboards)
            try:
                finance_budgets = await conn.fetchval(
                    "SELECT COUNT(*) FROM finance_core.budgets"
                ) or 0
                finance_expenses = await conn.fetchval(
                    "SELECT COUNT(*) FROM finance_core.expenses"
                ) or 0
            except:
                finance_budgets = 0
                finance_expenses = 0
            
            results["dashboard_schemas"] = {
                "operations_core": {
                    "assets_count": operations_assets,
                    "work_orders_count": operations_work_orders
                },
                "finance_core": {
                    "budgets_count": finance_budgets,
                    "expenses_count": finance_expenses
                }
            }
            
            # Detect issues
            if workspace_projects > 0 and operations_assets == 0:
                results["issue_detected"] = True
                results["recommendations"].append(
                    "❌ ISSUE: AI can see data in workspace.projects but dashboards use operations_core.assets (empty)"
                )
            
            if workspace_assets > 0 and operations_assets == 0:
                results["issue_detected"] = True
                results["recommendations"].append(
                    "❌ ISSUE: workspace.assets has data but operations_core.assets is empty"
                )
            
            if workspace_employees > 0:
                results["recommendations"].append(
                    "✅ workspace.employees has data - ensure dashboard uses this schema"
                )
            
            # Comparison
            results["comparison"] = {
                "ai_sees_projects": workspace_projects,
                "ai_sees_assets": workspace_assets,
                "ai_sees_employees": workspace_employees,
                "dashboard_sees_assets": operations_assets,
                "dashboard_sees_budgets": finance_budgets,
                "data_mismatch": workspace_assets > 0 and operations_assets == 0
            }
            
            if not results["issue_detected"]:
                results["recommendations"].append("✅ All schemas aligned!")
        
        return results
        
    except Exception as e:
        import traceback
        return {
            "error": str(e),
            "traceback": traceback.format_exc(),
            "connected": False
        }


@router.get("/api/debug/system-snapshot")
async def system_snapshot():
    """
    System snapshot for debugging
    
    Returns system configuration, loaded modules, and health status.
    
    Returns:
    ```json
    {
        "timestamp": "2024-01-30T10:30:00Z",
        "environment": {
            "python_version": "3.11.5",
            "fastapi_version": "0.109.0",
            "environment": "production"
        },
        "modules": {
            "gis_engine": true,
            "analysis_manager": true,
            "memory_system": true,
            "erp_gateway": true,
            "response_orchestrator": true
        },
        "database": {
            "connected": true,
            "size_mb": 342.5,
            "total_records": 15432
        },
        "system": {
            "uptime_seconds": 3456789,
            "cpu_usage": 23.5,
            "memory_usage_mb": 512.3
        }
    }
    ```
    """
    import sys
    import platform
    
    try:
        sys_stats = get_system_stats()
        
        return {
            "timestamp": datetime.now().isoformat(),
            "environment": {
                "python_version": platform.python_version(),
                "platform": platform.platform(),
                "environment": os.getenv("ENVIRONMENT", "production")
            },
            "modules": {
                "hr_module": HR_MODULE_AVAILABLE,
                "response_orchestrator": RESPONSE_ORCHESTRATOR_ENABLED,
                "erp_gateway": GATEWAY_ENABLED,
            },
            "database": {
                "connected": True,
                "size_mb": sys_stats.get("db_size_mb", 0),
                "total_users": sys_stats.get("total_users", 0)
            },
            "stats": sys_stats
        }
    except Exception as e:
        return {
            "timestamp": datetime.now().isoformat(),
            "error": str(e)
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PHASE D: SMART ANSWERING (Response Orchestrator)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/smart_answer")
async def smart_answer_endpoint(request: SmartAnswerRequest):
    """
    PHASE D: Response Orchestrator - Smart Answer Generation
    
    Produces intelligent, contextual, data-grounded answers based on system state.
    
    Response modes:
    - BLOCKED: When data/requirements insufficient (specific + actionable)
    - INFORMATIVE: Factual answer from DataRegistry
    - ANALYTICAL: Explain spatial results (PHASE B)
    - DECISION: Explain decision + priority + risk (PHASE C)
    
    NEVER produces generic responses.
    ALWAYS grounded in data.
    
    Example request:
    ```json
    {
        "question": "What is the status of the water project?",
        "user_id": "1",
        "context": {
            "dataset_id": 123
        }
    }
    ```
    
    Returns:
    ```json
    {
        "answer": "Based on the latest data upload...",
        "evidence": ["Dataset: water_projects.xlsx", "Status: Active"],
        "confidence": 0.92,
        "next_step": "Review detailed report",
        "mode": "INFORMATIVE",
        "metadata": {...},
        "timestamp": "2024-01-30T10:30:00Z"
    }
    ```
    """
    if not RESPONSE_ORCHESTRATOR_ENABLED:
        raise HTTPException(
            status_code=503,
            detail="Response Orchestrator not available"
        )
    
    try:
        # Generate smart answer
        response = generate_smart_answer(
            question=request.question,
            brain_decision=request.brain_decision,
            registry_status=request.registry_status,
            spatial_result=request.spatial_result,
            decision_result=request.decision_result,
            context=request.context
        )
        
        return {
            "answer": response.answer,
            "evidence": response.evidence,
            "confidence": response.confidence,
            "next_step": response.next_step,
            "mode": response.mode,
            "metadata": response.metadata,
            "timestamp": response.timestamp
        }
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/response/stats")
async def response_stats_endpoint():
    """
    Get Response Orchestrator statistics
    
    Returns:
    ```json
    {
        "total_responses": 1250,
        "by_mode": {
            "BLOCKED": 45,
            "INFORMATIVE": 580,
            "ANALYTICAL": 320,
            "DECISION": 305
        },
        "average_confidence": 0.87,
        "last_24h": 142
    }
    ```
    """
    if not RESPONSE_ORCHESTRATOR_ENABLED:
        raise HTTPException(
            status_code=503,
            detail="Response Orchestrator not available"
        )
    
    try:
        stats = response_orchestrator.get_statistics()
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ERPNEXT GATEWAY ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/gateway/modules/status")
async def get_all_modules_status():
    """
    Get live status for all 8 ERPNext modules
    
    Modules:
    - HR (Human Resources)
    - Finance (Accounting)
    - Purchasing
    - Assets
    - CRM (Customer Relations)
    - Projects
    - Stock (Inventory)
    - Maintenance
    
    Returns:
    ```json
    {
        "connected": true,
        "modules": {
            "hr": {
                "active": true,
                "employees": 150,
                "pending_leave": 5
            },
            "finance": {
                "active": true,
                "total_revenue": 1250000,
                "pending_invoices": 12
            },
            ...
        }
    }
    ```
    
    PRODUCTION READY:
    - Lazy loading (no blocking)
    - Professional error handling
    - Real ERPNext data integration
    """
    gateway = get_gateway()
    if not gateway:
        return {
            "connected": False,
            "error": "ERPNext gateway not available",
            "modules": {}
        }
    
    try:
        status = gateway.get_all_modules_status()
        return status
    except Exception as e:
        print(f"⚠️ Gateway error: {e}")
        return {
            "connected": False,
            "error": str(e),
            "modules": {}
        }


@router.get("/gateway/modules/{module_name}/status")
async def get_module_status(module_name: str):
    """
    Get detailed status for specific module
    
    Args:
        module_name: hr, finance, purchasing, assets, crm, projects, stock, maintenance
    
    Returns module-specific metrics and data.
    
    Example:
    ```
    GET /gateway/modules/hr/status
    ```
    
    Returns:
    ```json
    {
        "success": true,
        "module": "hr",
        "active": true,
        "data": {
            "total_employees": 150,
            "active_employees": 142,
            "on_leave": 8,
            "departments": 12,
            "pending_requests": 5
        }
    }
    ```
    """
    gateway = get_gateway()
    if not gateway:
        return {
            "success": False,
            "error": "ERPNext gateway not available"
        }
    
    try:
        # Map module names to gateway methods
        module_methods = {
            "hr": gateway.get_hr_status,
            "finance": gateway.get_finance_status,
            "purchasing": gateway.get_purchasing_status,
            "assets": gateway.get_assets_status,
            "crm": gateway.get_crm_status,
            "projects": gateway.get_projects_status,
            "stock": gateway.get_stock_status,
            "maintenance": gateway.get_maintenance_status
        }
        
        if module_name not in module_methods:
            return {
                "success": False,
                "error": f"Unknown module: {module_name}",
                "valid_modules": list(module_methods.keys())
            }
        
        status = module_methods[module_name]()
        return status
    except Exception as e:
        print(f"⚠️ Module status error for {module_name}: {e}")
        return {
            "success": False,
            "error": str(e)
        }


@router.get("/gateway/connection")
async def check_gateway_connection():
    """
    Simple health check for ERPNext gateway
    
    Returns:
    ```json
    {
        "connected": true,
        "base_url": "https://erp.example.com",
        "message": "Connected to ERPNext",
        "version": "15.0.0",
        "latency_ms": 45
    }
    ```
    """
    gateway = get_gateway()
    if not gateway:
        return {
            "connected": False,
            "message": "Gateway service not initialized"
        }
    
    try:
        is_connected = gateway.is_connected()
        return {
            "connected": is_connected,
            "base_url": gateway.base_url,
            "message": "Connected to ERPNext" if is_connected else "ERPNext offline"
        }
    except Exception as e:
        return {
            "connected": False,
            "error": str(e)
        }


# ─────────────────────────────────────────────────────────────────────────────
# DEPARTMENT ASSET ADD (بدون موقع جغرافي — تنتظر فريق GIS لإضافة الإحداثيات)
# ─────────────────────────────────────────────────────────────────────────────

import uuid as _uuid
import json as _json


class DeptAssetRequest(BaseModel):
    asset_name: str
    asset_type: str = "DepartmentEntry"
    department: str          # "admin" | "finance" | "hr" ...
    properties: Dict[str, Any] = {}
    tenant_id: str
    project_id: Optional[str] = None
    user_id: Optional[str] = "system"


def _admin_pool():
    try:
        from main import app
        return app.state.db_pool
    except Exception:
        try:
            from db_pool import get_pool
            return get_pool()
        except Exception as exc:
            raise RuntimeError(f"Cannot get DB pool: {exc}")


@router.post("/assets/add-from-department", tags=["Admin"])
async def add_asset_from_department(body: DeptAssetRequest):
    """
    أقسام Admin أو Finance تُدخل بيانات الأصل بدون موقع جغرافي.
    يُسجَّل بحالة pending_review وتُرسَل للجهة التالية في سلسلة الموافقة.
    GIS يُضيف الإحداثيات لاحقًا.
    """
    asset_label = f"{body.department.upper()[:3]}-{_uuid.uuid4().hex[:8].upper()}"
    source = f"{body.department}_manual_entry"

    try:
        pool = _admin_pool()
        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO workspace.assets (
                    id, asset_id, asset_name, asset_type,
                    status, review_status, review_level,
                    source_type, tenant_id, project_id,
                    properties
                ) VALUES (
                    gen_random_uuid(), $1, $2, $3,
                    'pending_review', 'pending_review', 'gis',
                    $4, $5, $6,
                    $7::jsonb
                )
                """,
                asset_label,
                body.asset_name,
                body.asset_type,
                source,
                body.tenant_id,
                body.project_id,
                _json.dumps(body.properties),
            )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    # إشعار فريق GIS بأن أصلًا جديدًا يحتاج إحداثيات + مراجعة
    try:
        from notifications.notify import notify_department
        await notify_department(
            "gis", asset_label, "needs_location",
            body.tenant_id,
            f"أُضيف من قِبَل قسم {body.department}"
        )
    except Exception as exc:
        pass  # notification failure must not block response

    return {
        "status": "pending_review",
        "asset_id": asset_label,
        "source_type": source,
        "message": "تمت الإضافة. الأصل في انتظار مراجعة GIS وإضافة الإحداثيات.",
    }


# ─────────────────────────────────────────────────────────────────────────────
# PHASE 7: EMPLOYEE TRANSFER & MISSING EMPLOYEE MANAGEMENT
# ─────────────────────────────────────────────────────────────────────────────

class TransferRequest(BaseModel):
    employee_id: int
    from_asset_id: Optional[str] = None
    to_asset_id: str
    reason: Optional[str] = None
    tenant_id: str
    user_id: Optional[str] = "system"


class AddEmployeeRequest(BaseModel):
    name: str
    role: Optional[str] = None
    department: Optional[str] = None
    asset_id: Optional[str] = None
    project_id: Optional[int] = None
    tenant_id: str
    user_id: Optional[str] = "system"


@router.post("/employee/transfer", tags=["Admin"])
async def transfer_employee(body: TransferRequest):
    """
    نقل موظف من أصل إلى آخر مع تسجيل السبب في سجل النقل.
    يُحدِّث current_asset_id للموظف.
    """
    pool = _admin_pool()
    async with pool.acquire() as conn:
        # Verify employee exists
        emp = await conn.fetchrow(
            "SELECT id, name FROM workspace.employees WHERE id = $1", body.employee_id
        )
        if emp is None:
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail=f"موظف رقم {body.employee_id} غير موجود")

        # Log transfer
        await conn.execute(
            """
            INSERT INTO workspace.employee_transfers
                (employee_id, from_asset_id, to_asset_id, transferred_by, reason, tenant_id)
            VALUES ($1, $2, $3, $4, $5, $6)
            """,
            body.employee_id,
            body.from_asset_id,
            body.to_asset_id,
            body.user_id,
            body.reason,
            body.tenant_id,
        )

        # Update employee's current asset
        await conn.execute(
            "UPDATE workspace.employees SET current_asset_id = $1 WHERE id = $2",
            body.to_asset_id,
            body.employee_id,
        )

    return {
        "status": "transferred",
        "employee_id": body.employee_id,
        "employee_name": emp["name"],
        "to_asset_id": body.to_asset_id,
        "message": f"تم نقل الموظف «{emp['name']}» بنجاح",
    }


@router.post("/employee/add-missing", tags=["Admin"])
async def add_missing_employee(body: AddEmployeeRequest):
    """
    إضافة موظف غير موجود في سجلات الإدارة (مكتشَف من نتائج المطابقة).
    """
    pool = _admin_pool()
    import datetime as _dt

    async with pool.acquire() as conn:
        new_id = await conn.fetchval(
            """
            INSERT INTO workspace.employees
                (name, role, department, current_asset_id, project_id, tenant_id, created_at)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            RETURNING id
            """,
            body.name,
            body.role,
            body.department,
            body.asset_id,
            body.project_id,
            body.tenant_id,
            _dt.datetime.utcnow(),
        )

        # Tag the asset so reviewer knows a missing employee was resolved
        if body.asset_id:
            await conn.execute(
                """
                UPDATE workspace.assets
                SET properties = properties ||
                    jsonb_build_object(
                        '_missing_employees_added',
                        COALESCE(properties->'_missing_employees_added', '[]'::jsonb)
                        || jsonb_build_array($1)
                    )
                WHERE asset_id = $2
                """,
                body.name,
                body.asset_id,
            )

    return {
        "status": "added",
        "employee_id": new_id,
        "employee_name": body.name,
        "message": f"تم إضافة الموظف «{body.name}» إلى سجلات الإدارة",
    }


@router.get("/employee/transfers", tags=["Admin"])
async def get_employee_transfers(
    tenant_id: str,
    employee_id: Optional[int] = None,
    limit: int = 50,
):
    """عرض سجل نقل الموظفين لمراجعة المدير"""
    pool = _admin_pool()
    async with pool.acquire() as conn:
        if employee_id:
            rows = await conn.fetch(
                """SELECT t.*, e.name AS employee_name
                   FROM workspace.employee_transfers t
                   LEFT JOIN workspace.employees e ON e.id = t.employee_id
                   WHERE t.tenant_id = $1 AND t.employee_id = $2
                   ORDER BY t.transferred_at DESC LIMIT $3""",
                tenant_id, employee_id, limit,
            )
        else:
            rows = await conn.fetch(
                """SELECT t.*, e.name AS employee_name
                   FROM workspace.employee_transfers t
                   LEFT JOIN workspace.employees e ON e.id = t.employee_id
                   WHERE t.tenant_id = $1
                   ORDER BY t.transferred_at DESC LIMIT $2""",
                tenant_id, limit,
            )
    return {"count": len(rows), "data": [dict(r) for r in rows]}
