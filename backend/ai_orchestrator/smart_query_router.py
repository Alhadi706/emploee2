"""
Smart Query Router - موجه الاستعلامات الذكي
==========================================

Maps natural language queries directly to SQL queries.
NO LLM interpretation - direct database access for speed and accuracy.

Enhanced for Tripoli Smart City dataset in workspace schema.
"""

import logging
import asyncpg
from typing import Dict, Any, Optional, List

logger = logging.getLogger(__name__)


class SmartQueryRouter:
    """
    موجه استعلامات مباشر من اللغة الطبيعية إلى SQL

    Employee naming contract (canonical for routing decisions):
    - HR Identity Registry: hr_core.employees
    - Workspace Assignment Registry: workspace.employees
    - Unified read-only directory: public.v_employee_directory

    Features:
    - Zero LLM overhead for data queries
    - Direct SQL execution on workspace schema
    - Supports Arabic and English queries
    - Detailed logging for debugging
    """

    EMPLOYEE_SOURCE_HR = "hr"
    EMPLOYEE_SOURCE_UNIFIED = "unified"
    EMPLOYEE_SOURCE_WORKSPACE = "workspace"

    EMPLOYEE_ROLE_HR = "hr"
    EMPLOYEE_ROLE_ADMIN = "admin"
    EMPLOYEE_ROLE_EXECUTIVE = "executive"

    HR_IDENTITY_REGISTRY_TABLE = "hr_core.employees"
    WORKSPACE_ASSIGNMENT_REGISTRY_TABLE = "workspace.employees"
    EMPLOYEE_DIRECTORY_VIEW = "public.v_employee_directory"

    def __init__(self, db_pool):
        self.db_pool = db_pool
        logger.info("🎯 Smart Query Router initialized")

    def _require_tenant_id(self, source: Dict[str, Any]) -> Optional[str]:
        """Phase 8.5: tenant_id is mandatory for all tenant-scoped queries."""
        tenant_id = source.get("tenant_id") if source else None
        if tenant_id is None:
            return None
        tenant_id = str(tenant_id).strip()
        return tenant_id or None

    async def _discover_imported_properties(
        self, tenant_id: str, project_id: Optional[str] = None
    ) -> List[str]:
        """
        يكتشف جميع مفاتيح properties المتاحة في workspace.assets (ImportedPoint).
        يُستخدم عندما الأعمدة المشفّرة لا تعطي نتائج (ملف بأعمدة مختلفة أو عربية).
        """
        try:
            async with self.db_pool.acquire() as conn:
                if project_id:
                    rows = await conn.fetch("""
                        SELECT DISTINCT jsonb_object_keys(properties) as key
                        FROM workspace.assets
                        WHERE asset_type = 'ImportedPoint'
                          AND deleted_at IS NULL
                          AND project_id = $1
                          AND tenant_id = $2
                          AND jsonb_typeof(properties) = 'object'
                    """, project_id, tenant_id)
                else:
                    rows = await conn.fetch("""
                        SELECT DISTINCT jsonb_object_keys(properties) as key
                        FROM workspace.assets
                        WHERE asset_type = 'ImportedPoint'
                          AND deleted_at IS NULL
                          AND tenant_id = $1
                          AND jsonb_typeof(properties) = 'object'
                    """, tenant_id)
                skip = {'layerId', 'source', '_original_lat', '_original_lon', 'asset_type', 'type'}
                return [r['key'] for r in rows if r['key'] not in skip]
        except Exception as e:
            logger.warning(f"⚠️ _discover_imported_properties failed: {e}")
            return []

    # Arabic → possible English column name variants (for dynamic fallback)
    _ARABIC_COLUMN_HINTS: Dict[str, List[str]] = {
        "أسرة": ["Capacity_Beds", "beds", "capacity_beds", "Beds", "عدد_الأسرة"],
        "أسرّة": ["Capacity_Beds", "beds", "capacity_beds"],
        "سرير": ["Capacity_Beds", "beds"],
        "طاقة": ["Capacity_Beds", "Capacity", "capacity"],
        "موظف": ["Staff_Total", "staff_total", "Staff", "employees", "عدد_الموظفين"],
        "طاقم": ["Staff_Total", "staff_total"],
        "كادر": ["Staff_Total", "staff_total"],
        "مريض": ["Monthly_Patients", "patients", "monthly_patients", "عدد_المرضى"],
        "تخصص": ["Departments", "departments", "specialties", "التخصصات"],
        "قسم": ["Departments", "departments"],
        "حالة": ["Status", "status", "الحالة"],
    }

    def _resolve_column(self, arabic_hint: str, available_keys: List[str]) -> Optional[str]:
        """يجد أول عمود متاح يطابق التلميح العربي."""
        candidates = self._ARABIC_COLUMN_HINTS.get(arabic_hint, [])
        for c in candidates:
            if c in available_keys:
                return c
            # Case-insensitive check
            for k in available_keys:
                if k.lower() == c.lower():
                    return k
        return None

    def _resolve_user_role(self, context: Optional[Dict[str, Any]] = None) -> str:
        """Extract normalized role label from context payload."""
        context = context or {}
        role = context.get("user_role") or context.get("role")
        if role is None and isinstance(context.get("current_user"), dict):
            role = context.get("current_user", {}).get("role")
        return str(role or "").strip().lower()

    def _resolve_context_employee_domain(self, context: Optional[Dict[str, Any]] = None) -> str:
        """Resolve requested employee source from context only."""
        context = context or {}
        module = str(context.get("module", "")).strip().lower()
        mode = str(context.get("active_mode", "")).strip().lower()

        if module == "hr" or mode == "employees":
            return self.EMPLOYEE_SOURCE_HR
        if mode in ("admin", "executive"):
            return self.EMPLOYEE_SOURCE_UNIFIED
        return self.EMPLOYEE_SOURCE_WORKSPACE

    def _resolve_employee_domain(self, context: Optional[Dict[str, Any]] = None) -> str:
        """Resolve final employee source using role policy + context intent."""
        requested_source = self._resolve_context_employee_domain(context)
        user_role = self._resolve_user_role(context)

        # Policy first
        if user_role in (self.EMPLOYEE_ROLE_ADMIN, self.EMPLOYEE_ROLE_EXECUTIVE):
            return self.EMPLOYEE_SOURCE_UNIFIED
        if user_role == self.EMPLOYEE_ROLE_HR:
            return self.EMPLOYEE_SOURCE_HR

        # Non-privileged roles cannot escalate to HR or unified.
        if requested_source in (self.EMPLOYEE_SOURCE_HR, self.EMPLOYEE_SOURCE_UNIFIED):
            logger.info(
                f"🔒 [EMPLOYEE_POLICY] Downgraded source {requested_source} to workspace for role={user_role or 'unknown'}"
            )
        return self.EMPLOYEE_SOURCE_WORKSPACE
    
    # ──────────────────────────────────────────────────────────────
    # Sprint 1: role-aware column policy
    # Roles that may see financial / budget data
    _FINANCE_ROLES = frozenset({
        "admin", "administrator", "superadmin",
        "finance", "finance_manager", "financial",
        "executive", "manager", "director",
    })

    def _role_can_see_budget(self, role: str) -> bool:
        """True when the caller's role is allowed to receive budget figures."""
        return str(role or "").strip().lower() in self._FINANCE_ROLES

    async def route_query(
        self,
        question: str,
        entities: Dict[str, Any],
        intent_type: str = "query",
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        توجيه الاستعلام مباشرة إلى SQL

        Sprint 1: يقبل الآن `context` الكامل (tenant_id + role).
        يحقن tenant_id و role في entities إذا لم يكونا موجودَين،
        ثم يمررهما إلى جميع معالجات الاستعلام.

        Args:
            question:    السؤال الأصلي
            entities:    الكيانات المستخرجة من Intent Detection
            intent_type: نوع النية
            context:     السياق الكامل من brain_gateway_internal (tenant_id, role, ...)
        """
        context = context or {}

        # ── Sprint 1: enforce tenant_id from context if not already in entities ──
        if not entities.get("tenant_id") and context.get("tenant_id"):
            entities["tenant_id"] = str(context["tenant_id"])

        # ── Sprint 1: inject caller role so handlers can apply column policy ────
        if not entities.get("role"):
            role_raw = (
                context.get("user_role")
                or context.get("role")
                or "unknown"
            )
            entities["role"] = str(role_raw).strip().lower()

        # Inject question into entities so sub-handlers can detect keywords
        entities.setdefault("question", question)

        target = entities.get("target", "").lower()
        query_type = entities.get("query_type", "")

        logger.info(
            f"🎯 [SMART_ROUTER] Target: {target}, Type: {query_type}, "
            f"tenant={entities.get('tenant_id','—')}, role={entities.get('role','—')}"
        )

        # Route to specific handler — pass context for role-aware filtering
        if target == "projects":
            return await self._query_projects(entities, query_type, context=context)
        elif target == "assets":
            return await self._query_assets(entities, query_type)
        elif target == "employees":
            return await self._query_employees(entities, query_type)
        elif target == "maintenance":
            return await self._query_maintenance(entities, query_type, context=context)
        else:
            # Phase 14D: LLM SQL generation is DISABLED — safe fallback only
            return await self._handle_generic_sql_query(question)
    
    async def _handle_generic_sql_query(self, question: str) -> Dict[str, Any]:
        """
        Phase 14D — LLM SQL generation is PERMANENTLY DISABLED.

        القانون: LLM لا يُولّد SQL في مسار التنفيذ أبداً.
        بدلاً من ذلك، يُعيد grounded=False ويترك للـ synthesizer
        تلخيص "no_matching_pattern" للمستخدم.

        محظوظ للمستقبل: يمكن تفعيل توليد SQL عبر LLM
        في بيئة تجريبية معزولة فقط بعد مراجعة أمنية كاملة.
        """
        logger.info(
            f"🔒 [SMART_ROUTER] no_matching_pattern for: {question[:60]} "
            f"(LLM SQL generation disabled — Phase 14D)"
        )
        return {
            "success": False,
            "grounded": False,
            "no_data": True,
            "data": [],
            "count": 0,
            "error": "no_matching_pattern",
            "message": "لا يوجد نمط محدد لهذا الاستعلام في الوقت الحالي.",
            "method": "no_matching_pattern",
        }
        query_type = entities.get("query_type", "count")
        
        logger.info(f"📊 [SMART_ROUTER] Target: {target}, Type: {query_type}")
        logger.info(f"📊 [SMART_ROUTER] Entities: {entities}")
        
        try:
            # ═══════════════════════════════════════════════════
            # PROJECTS QUERIES
            # ═══════════════════════════════════════════════════
            if target == "projects":
                return await self._query_projects(entities, query_type)
            
            # ═══════════════════════════════════════════════════
            # ASSETS QUERIES
            # ═══════════════════════════════════════════════════
            elif target == "assets":
                return await self._query_assets(entities, query_type)
            
            # ═══════════════════════════════════════════════════
            # EMPLOYEES QUERIES
            # ═══════════════════════════════════════════════════
            elif target == "employees":
                return await self._query_employees(entities, query_type)
            
            # ═══════════════════════════════════════════════════
            # MAINTENANCE QUERIES
            # ═══════════════════════════════════════════════════
            elif target == "maintenance":
                return await self._query_maintenance(entities, query_type)
            
            # ═══════════════════════════════════════════════════
            # STATISTICS QUERIES
            # ═══════════════════════════════════════════════════
            elif target == "statistics":
                return await self._query_statistics(entities)
            
            else:
                raise ValueError(f"Unknown target: {target}")
        
        except Exception as e:
            logger.error(f"❌ [SMART_ROUTER_ERROR] {e}")
            raise  # Re-raise for LLM fallback
    
    # ═══════════════════════════════════════════════════════════════
    # TOOL HANDLERS - Direct Tool Invocation
    # ═══════════════════════════════════════════════════════════════
    
    async def get_all_projects(self, tenant_id: str, limit: int = 20, offset: int = 0) -> Dict[str, Any]:
        """
        أداة: الحصول على جميع المشاريع
        
        Returns structured data with count
        """
        try:
            sql = """
                SELECT id, name, status, budget, created_at,
                       latitude, longitude, location_name
                FROM workspace.projects
                WHERE tenant_id = $1
                ORDER BY created_at DESC
                LIMIT $2 OFFSET $3
            """
            logger.info(f"🔍 [TOOL:get_all_projects] Fetching {limit} projects (tenant={tenant_id}, offset: {offset})")
            
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch(sql, tenant_id, limit, offset)
                projects = [dict(r) for r in rows]
                
                # Get total count
                count_sql = "SELECT COUNT(*) as total FROM workspace.projects WHERE tenant_id = $1"
                count_row = await conn.fetchrow(count_sql, tenant_id)
                total_count = count_row['total']
                
                return {
                    "success": True,
                    "data": projects,
                    "count": len(projects),
                    "total": total_count,
                    "limit": limit,
                    "offset": offset,
                    "message": f"تم العثور على {len(projects)} مشروع من أصل {total_count}",
                    "method": "tool:get_all_projects"
                }
        except Exception as e:
            logger.error(f"❌ [TOOL:get_all_projects] Error: {e}")
            return {
                "success": False,
                "error": str(e),
                "data": [],
                "count": 0
            }
    
    async def get_active_projects(self, tenant_id: str, limit: int = 20) -> Dict[str, Any]:
        """
        أداة: الحصول على المشاريع النشطة فقط
        
        Returns structured data with count
        """
        try:
            sql = """
                SELECT id, name, status, budget, created_at,
                       latitude, longitude, location_name,
                       start_date, end_date, description
                FROM workspace.projects
                WHERE status = 'active' AND tenant_id = $1
                ORDER BY created_at DESC
                LIMIT $2
            """
            logger.info(f"🔍 [TOOL:get_active_projects] Fetching {limit} active projects (tenant={tenant_id})")
            
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch(sql, tenant_id, limit)
                projects = [dict(r) for r in rows]
                
                # Get total active count
                count_sql = "SELECT COUNT(*) as total FROM workspace.projects WHERE status = 'active' AND tenant_id = $1"
                count_row = await conn.fetchrow(count_sql, tenant_id)
                total_active = count_row['total']
                
                return {
                    "success": True,
                    "data": projects,
                    "count": len(projects),
                    "total_active": total_active,
                    "message": f"يوجد {total_active} مشروع نشط، تم عرض {len(projects)}",
                    "method": "tool:get_active_projects"
                }
        except Exception as e:
            logger.error(f"❌ [TOOL:get_active_projects] Error: {e}")
            return {"success": False, "error": str(e), "data": [], "count": 0}
    
    async def get_all_employees(self, limit: int = 50, offset: int = 0, context: Dict = None) -> Dict[str, Any]:
        """HR Tool — context-aware: hr_core / v_employee_directory / workspace"""
        domain = self._resolve_employee_domain(context)

        try:
            async with self.db_pool.acquire() as conn:
                if domain == self.EMPLOYEE_SOURCE_HR:
                    sql = f"""
                        SELECT *,
                               COALESCE(first_name_ar || ' ' || last_name_ar,
                                        first_name || ' ' || last_name) AS display_name,
                               '{self.EMPLOYEE_SOURCE_HR}'::TEXT AS employee_domain
                        FROM {self.HR_IDENTITY_REGISTRY_TABLE}
                        ORDER BY created_at DESC LIMIT $1 OFFSET $2
                    """
                    total_sql = f"SELECT COUNT(*) FROM {self.HR_IDENTITY_REGISTRY_TABLE}"
                elif domain == self.EMPLOYEE_SOURCE_UNIFIED:
                    sql = f"""
                        SELECT *,
                               COALESCE(NULLIF(full_name_ar, ''), NULLIF(full_name, ''), employee_number, user_id, id::text) AS display_name,
                               domain AS employee_domain
                        FROM {self.EMPLOYEE_DIRECTORY_VIEW}
                        ORDER BY id LIMIT $1 OFFSET $2
                    """
                    total_sql = f"SELECT COUNT(*) FROM {self.EMPLOYEE_DIRECTORY_VIEW}"
                else:
                    sql = f"""
                        SELECT *,
                               name AS display_name,
                               '{self.EMPLOYEE_SOURCE_WORKSPACE}'::TEXT AS employee_domain
                        FROM {self.WORKSPACE_ASSIGNMENT_REGISTRY_TABLE}
                        ORDER BY created_at DESC LIMIT $1 OFFSET $2
                    """
                    total_sql = f"SELECT COUNT(*) FROM {self.WORKSPACE_ASSIGNMENT_REGISTRY_TABLE}"

                rows = await conn.fetch(sql, limit, offset)
                total = await conn.fetchval(total_sql)
                return {
                    "success": True,
                    "count": len(rows),
                    "total": total,
                    "employee_domain": domain,
                    "data": [dict(r) for r in rows]
                }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def get_all_departments(self, limit: int = 50) -> Dict[str, Any]:
        """HR Tool"""
        try:
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch("SELECT * FROM workspace.departments WHERE status='active' LIMIT $1", limit)
                total = await conn.fetchval("SELECT COUNT(*) FROM workspace.departments WHERE status='active'")
                return {"success": True, "count": len(rows), "total": total, "data": [dict(r) for r in rows]}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def query_employees(self, params: Dict, context: Dict = None) -> Dict[str, Any]:
        """HR Tool — context-aware: hr_core / v_employee_directory / workspace"""
        domain = self._resolve_employee_domain(context)

        try:
            async with self.db_pool.acquire() as conn:
                if domain == self.EMPLOYEE_SOURCE_HR:
                    sql = f"""
                        SELECT *,
                               COALESCE(first_name_ar || ' ' || last_name_ar,
                                        first_name || ' ' || last_name) AS display_name,
                               '{self.EMPLOYEE_SOURCE_HR}'::TEXT AS employee_domain
                        FROM {self.HR_IDENTITY_REGISTRY_TABLE}
                        LIMIT 20
                    """
                elif domain == self.EMPLOYEE_SOURCE_UNIFIED:
                    sql = f"""
                        SELECT *,
                               COALESCE(NULLIF(full_name_ar, ''), NULLIF(full_name, ''), employee_number, user_id, id::text) AS display_name,
                               domain AS employee_domain
                        FROM {self.EMPLOYEE_DIRECTORY_VIEW}
                        LIMIT 20
                    """
                else:
                    sql = f"""
                        SELECT *,
                               name AS display_name,
                               '{self.EMPLOYEE_SOURCE_WORKSPACE}'::TEXT AS employee_domain
                        FROM {self.WORKSPACE_ASSIGNMENT_REGISTRY_TABLE}
                        LIMIT 20
                    """

                rows = await conn.fetch(sql)
                return {
                    "success": True,
                    "count": len(rows),
                    "employee_domain": domain,
                    "data": [dict(r) for r in rows]
                }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # ═══════════════════════════════════════════════════════════════
    # PROJECTS QUERIES
    # ═══════════════════════════════════════════════════════════════
    
    async def _query_projects(
        self,
        entities: Dict[str, Any],
        query_type: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """استعلامات المشاريع

        Sprint 1: يقبل context للتحقق من الدور.
        الأعمدة المالية (budget) مخفية لغير المخوّلين.
        """
        # ── Sprint 1: resolve caller role for column-level access control ────
        context = context or {}
        role = (
            entities.get("role")
            or context.get("user_role")
            or context.get("role")
            or "unknown"
        )
        show_budget = self._role_can_see_budget(role)
        # Select columns: budget only for authorized roles
        _budget_col = ", budget" if show_budget else ""
        tenant_id = self._require_tenant_id(entities)
        if not tenant_id:
            return {
                "success": False,
                "grounded": False,
                "source": "db",
                "rows_count": 0,
                "data": {"message": "TENANT_ID_REQUIRED: لا يمكن تنفيذ الاستعلام بدون tenant_id"},
                "errors": ["TENANT_ID_REQUIRED"],
                "method": "direct_sql",
            }

        status = entities.get("status")

        # default: if no query_type given, treat as list (overview/نبذة)
        if not query_type:
            query_type = "list"

        # COUNT queries
        if query_type == "count":
            if status:
                # عد المشاريع حسب الحالة
                sql = """
                    SELECT COUNT(*) as count, status
                    FROM workspace.projects
                    WHERE status = $1 AND tenant_id = $2
                    GROUP BY status
                """
                logger.info(f"🔍 [SQL] Counting projects with status={status} (tenant={tenant_id})")
                async with self.db_pool.acquire() as conn:
                    row = await conn.fetchrow(sql, status, tenant_id)
                    count = row['count'] if row else 0
                    
                    return {
                        "success": True,
                        "grounded": True,
                        "source": "db",
                        "rows_count": int(count),
                        "data": {
                            "count": count,
                            "status": status,
                            "message": f"يوجد {count} مشروع {status}"
                        },
                        "sql_executed": sql,
                        "method": "direct_sql"
                    }
            else:
                # عد جميع المشاريع
                sql = "SELECT COUNT(*) as count FROM workspace.projects WHERE tenant_id = $1"
                logger.info(f"🔍 [SQL] Counting all projects (tenant={tenant_id})")
                async with self.db_pool.acquire() as conn:
                    row = await conn.fetchrow(sql, tenant_id)
                    count = row['count']
                    
                    return {
                        "success": True,
                        "grounded": True,
                        "source": "db",
                        "rows_count": int(count),
                        "data": {
                            "count": count,
                            "message": f"يوجد {count} مشروع في النظام"
                        },
                        "sql_executed": sql,
                        "method": "direct_sql"
                    }
        
        # LIST queries
        elif query_type == "list":
            if status:
                # Sprint 1: budget column only for authorized roles
                sql = f"""
                    SELECT id, name, status{_budget_col}, start_date, end_date
                    FROM workspace.projects
                    WHERE status = $1 AND tenant_id = $2
                    ORDER BY start_date DESC
                    LIMIT 10
                """
                logger.info(
                    f"🔍 [SQL] Listing projects status={status} (tenant={tenant_id}, budget_visible={show_budget})"
                )
                async with self.db_pool.acquire() as conn:
                    rows = await conn.fetch(sql, status, tenant_id)
                    projects = [dict(r) for r in rows]

                    return {
                        "success": True,
                        "grounded": True,
                        "source": "db",
                        "rows_count": len(projects),
                        "data": {
                            "projects": projects,
                            "count": len(projects),
                            "status": status,
                        },
                        "sql_executed": sql,
                        "method": "direct_sql",
                    }
            else:
                # Sprint 1: budget column only for authorized roles
                sql = f"""
                    SELECT id, name, status{_budget_col}, start_date, end_date
                    FROM workspace.projects
                    WHERE tenant_id = $1
                    ORDER BY start_date DESC
                    LIMIT 10
                """
                logger.info(
                    f"🔍 [SQL] Listing all projects (tenant={tenant_id}, budget_visible={show_budget})"
                )
                async with self.db_pool.acquire() as conn:
                    rows = await conn.fetch(sql, tenant_id)
                    projects = [dict(r) for r in rows]

                    return {
                        "success": True,
                        "grounded": True,
                        "source": "db",
                        "rows_count": len(projects),
                        "data": {
                            "projects": projects,
                            "count": len(projects),
                        },
                        "sql_executed": sql,
                        "method": "direct_sql",
                    }
    
    # ═══════════════════════════════════════════════════════════════
    # ASSETS QUERIES
    # ═══════════════════════════════════════════════════════════════
    
    async def _query_assets(
        self, 
        entities: Dict[str, Any], 
        query_type: str
    ) -> Dict[str, Any]:
        """
        استعلامات الأصول — Phase 12.4B
        يستخدم الأعمدة الحقيقية في workspace.assets:
          - asset_name, asset_type, status, geometry, properties (JSONB)
        لا يوجد: name, type, condition, latitude, longitude, installation_date
        البيانات الديناميكية (مستشفيات، مدارس، إلخ) داخل properties JSONB
        """
        
        question_raw = entities.get("question", "") or entities.get("query", "") or ""
        q_lower = question_raw.lower()
        
        # Extract project_id for isolation (PHASE 1A)
        project_id = entities.get("project_id")
        # Phase 14D: Extract layer_id — active workspace layer scope
        layer_id = entities.get("layer_id")
        tenant_id = self._require_tenant_id(entities)
        if not tenant_id:
            return {
                "success": False,
                "grounded": False,
                "source": "db",
                "project_id": project_id,
                "rows_count": 0,
                "data": {"message": "TENANT_ID_REQUIRED: لا يمكن تنفيذ الاستعلام بدون tenant_id"},
                "errors": ["TENANT_ID_REQUIRED"],
                "method": "direct_sql",
            }

        # ── Phase 4: Direct lookup by selected_feature_id ──────────────────────
        selected_feature_id = entities.get("selected_feature_id")
        if selected_feature_id:
            return await self._query_asset_by_id(selected_feature_id, project_id, tenant_id)

        # ── Phase 14D: Direct layer query — when layer_id is active context ────
        # User is asking about the currently selected layer → use layer_id to scope SQL
        is_layer_question = any(w in q_lower for w in [
            "هذه الطبقة", "هذا الملف", "هذا الفايل", "الطبقة الحالية", "هذه البيانات",
            "ماذا يوجد", "ما يوجد", "ماذا يحتوي", "محتوى الطبقة", "this layer", "current layer",
        ])
        if layer_id and (is_layer_question or query_type == "count"):
            logger.info(f"🗂️ [LAYER_QUERY] Querying by layer_id={layer_id}, tenant={tenant_id}")
            async with self.db_pool.acquire() as conn:
                count_row = await conn.fetchrow(
                    """SELECT COUNT(*) as total,
                              COUNT(DISTINCT asset_type) as type_count
                       FROM workspace.assets
                       WHERE deleted_at IS NULL
                         AND layer_id = $1::uuid
                         AND tenant_id = $2""",
                    layer_id, tenant_id
                )
                sample_rows = await conn.fetch(
                    """SELECT asset_name, asset_type,
                              COALESCE(properties->>'Name', asset_name) as display_name,
                              COALESCE(properties->>'type', asset_type) as type_label,
                              status
                       FROM workspace.assets
                       WHERE deleted_at IS NULL
                         AND layer_id = $1::uuid
                         AND tenant_id = $2
                       ORDER BY created_at DESC LIMIT 20""",
                    layer_id, tenant_id
                )
            total = int(count_row["total"] or 0)
            assets_list = [dict(r) for r in sample_rows]
            # Summarize by type
            type_summary = {}
            for a in assets_list:
                t = a.get("type_label") or a.get("asset_type") or "غير محدد"
                type_summary[t] = type_summary.get(t, 0) + 1
            type_text = "، ".join(f"{cnt} {tp}" for tp, cnt in type_summary.items()) if type_summary else "أصول متنوعة"
            return {
                "success": True,
                "grounded": True,
                "source": "db",
                "project_id": project_id,
                "rows_count": total,
                "data": {
                    "count": total,
                    "layer_id": layer_id,
                    "assets": assets_list,
                    "type_summary": type_summary,
                    "message": (
                        f"تحتوي الطبقة الحالية على {total} عنصر: {type_text}"
                        if total > 0 else
                        "الطبقة الحالية لا تحتوي على بيانات مخزنة حتى الآن"
                    ),
                },
                "method": "direct_sql_layer",
            }

        # ── Detect hospital/bed queries ────────────────────────────────────────
        is_hospital_query = any(w in q_lower for w in [
            "مستشفى", "مستشفيات", "hospital", "beds", "أسرّة", "أسرة", "اسرة",
            "الاسرة", "سرير", "سرر", "طاقة", "طبية", "capacity", "طواريء", "emergency"
        ]) or query_type in ["hospital_beds", "hospital_list", "hospital_staff", "hospital_patients"]
        is_beds_query = any(w in q_lower for w in [
            "أسرّة", "أسرة", "اسرة", "الاسرة", "سرير", "سرر", "beds", "capacity_beds", "طاقة استيعابية"
        ]) or query_type == "hospital_beds"
        is_staff_query = any(w in q_lower for w in [
            "موظف", "طاقم", "staff", "staff_total", "كادر"
        ])
        is_patients_query = any(w in q_lower for w in [
            "مريض", "مرضى", "patients", "monthly_patients"
        ])
        
        # ── Hospital beds aggregation ──────────────────────────────────────────
        if is_hospital_query and (is_beds_query or query_type in ["hospital_beds", "count"]):
            if project_id:
                sql = """
                    SELECT 
                        COUNT(*) as hospital_count,
                        SUM((properties->>'Capacity_Beds')::int) as total_beds,
                        AVG((properties->>'Capacity_Beds')::int)::int as avg_beds,
                        MAX((properties->>'Capacity_Beds')::int) as max_beds,
                        MIN((properties->>'Capacity_Beds')::int) as min_beds
                    FROM workspace.assets
                    WHERE asset_type = 'ImportedPoint'
                      AND properties->>'Capacity_Beds' IS NOT NULL
                      AND deleted_at IS NULL
                      AND project_id = $1
                      AND tenant_id = $2
                """
                logger.info(f"🔍 [SQL] Hospital beds aggregation (project_id={project_id}, tenant={tenant_id})")
                async with self.db_pool.acquire() as conn:
                    row = await conn.fetchrow(sql, project_id, tenant_id)
                    detail_sql = """
                        SELECT 
                            COALESCE(properties->>'Name', asset_name) as name,
                            (properties->>'Capacity_Beds')::int as beds,
                            COALESCE(properties->>'Status', status) as status
                        FROM workspace.assets
                        WHERE asset_type = 'ImportedPoint'
                          AND properties->>'Capacity_Beds' IS NOT NULL
                          AND deleted_at IS NULL
                          AND project_id = $1
                          AND tenant_id = $2
                        ORDER BY (properties->>'Capacity_Beds')::int DESC
                        LIMIT 20
                    """
                    detail_rows = await conn.fetch(detail_sql, project_id, tenant_id)
                    hospitals = [dict(r) for r in detail_rows]
            else:
                sql = """
                    SELECT 
                        COUNT(*) as hospital_count,
                        SUM((properties->>'Capacity_Beds')::int) as total_beds,
                        AVG((properties->>'Capacity_Beds')::int)::int as avg_beds,
                        MAX((properties->>'Capacity_Beds')::int) as max_beds,
                        MIN((properties->>'Capacity_Beds')::int) as min_beds
                    FROM workspace.assets
                    WHERE asset_type = 'ImportedPoint'
                      AND properties->>'Capacity_Beds' IS NOT NULL
                      AND deleted_at IS NULL
                      AND tenant_id = $1
                """
                logger.info(f"🔍 [SQL] Hospital beds aggregation (tenant={tenant_id})")
                async with self.db_pool.acquire() as conn:
                    row = await conn.fetchrow(sql, tenant_id)
                    detail_sql = """
                        SELECT 
                            COALESCE(properties->>'Name', asset_name) as name,
                            (properties->>'Capacity_Beds')::int as beds,
                            COALESCE(properties->>'Status', status) as status
                        FROM workspace.assets
                        WHERE asset_type = 'ImportedPoint'
                          AND properties->>'Capacity_Beds' IS NOT NULL
                          AND deleted_at IS NULL
                          AND tenant_id = $1
                        ORDER BY (properties->>'Capacity_Beds')::int DESC
                        LIMIT 20
                    """
                    detail_rows = await conn.fetch(detail_sql, tenant_id)
                    hospitals = [dict(r) for r in detail_rows]
            
            # ── Dynamic fallback: if hardcoded column found nothing, discover actual columns ──
            if int(row['hospital_count'] or 0) == 0:
                available_keys = await self._discover_imported_properties(tenant_id, project_id)
                beds_col = None
                for hint in ["أسرة", "أسرّة", "سرير", "طاقة", "beds", "capacity"]:
                    beds_col = self._resolve_column(hint, available_keys)
                    if beds_col:
                        break
                if beds_col and beds_col != "Capacity_Beds":
                    logger.info(f"🔄 [FALLBACK] Retrying with discovered beds column: {beds_col!r}")
                    if project_id:
                        dyn_sql = f"""
                            SELECT
                                COUNT(*) as hospital_count,
                                SUM((properties->>{repr(beds_col)})::numeric)::int as total_beds,
                                AVG((properties->>{repr(beds_col)})::numeric)::int as avg_beds,
                                MAX((properties->>{repr(beds_col)})::numeric)::int as max_beds,
                                MIN((properties->>{repr(beds_col)})::numeric)::int as min_beds
                            FROM workspace.assets
                            WHERE asset_type = 'ImportedPoint'
                              AND properties->>{repr(beds_col)} IS NOT NULL
                              AND deleted_at IS NULL
                              AND project_id = $1
                              AND tenant_id = $2
                        """
                        async with self.db_pool.acquire() as conn:
                            row = await conn.fetchrow(dyn_sql, project_id, tenant_id)
                            det_sql = f"""
                                SELECT
                                    COALESCE(properties->>'Name', asset_name) as name,
                                    (properties->>{repr(beds_col)})::int as beds,
                                    COALESCE(properties->>'Status', status) as status
                                FROM workspace.assets
                                WHERE asset_type = 'ImportedPoint'
                                  AND properties->>{repr(beds_col)} IS NOT NULL
                                  AND deleted_at IS NULL
                                  AND project_id = $1
                                  AND tenant_id = $2
                                ORDER BY (properties->>{repr(beds_col)})::int DESC LIMIT 20
                            """
                            detail_rows = await conn.fetch(det_sql, project_id, tenant_id)
                            hospitals = [dict(r) for r in detail_rows]
                        sql = dyn_sql
                    else:
                        dyn_sql = f"""
                            SELECT
                                COUNT(*) as hospital_count,
                                SUM((properties->>{repr(beds_col)})::numeric)::int as total_beds,
                                AVG((properties->>{repr(beds_col)})::numeric)::int as avg_beds,
                                MAX((properties->>{repr(beds_col)})::numeric)::int as max_beds,
                                MIN((properties->>{repr(beds_col)})::numeric)::int as min_beds
                            FROM workspace.assets
                            WHERE asset_type = 'ImportedPoint'
                              AND properties->>{repr(beds_col)} IS NOT NULL
                              AND deleted_at IS NULL
                              AND tenant_id = $1
                        """
                        async with self.db_pool.acquire() as conn:
                            row = await conn.fetchrow(dyn_sql, tenant_id)
                            det_sql = f"""
                                SELECT
                                    COALESCE(properties->>'Name', asset_name) as name,
                                    (properties->>{repr(beds_col)})::int as beds,
                                    COALESCE(properties->>'Status', status) as status
                                FROM workspace.assets
                                WHERE asset_type = 'ImportedPoint'
                                  AND properties->>{repr(beds_col)} IS NOT NULL
                                  AND deleted_at IS NULL
                                  AND tenant_id = $1
                                ORDER BY (properties->>{repr(beds_col)})::int DESC LIMIT 20
                            """
                            detail_rows = await conn.fetch(det_sql, tenant_id)
                            hospitals = [dict(r) for r in detail_rows]
                        sql = dyn_sql
                elif not beds_col:
                    # No beds column at all — report available columns
                    avail_str = "، ".join(available_keys[:10]) if available_keys else "لا توجد بيانات"
                    return {
                        "success": True,
                        "grounded": True,
                        "source": "db",
                        "project_id": project_id,
                        "rows_count": 0,
                        "data": {
                            "hospital_count": 0,
                            "total_beds": None,
                            "available_columns": available_keys,
                            "message": f"لم يتم العثور على عمود الأسرة. الأعمدة المتاحة: {avail_str}"
                        },
                        "sql_executed": sql,
                        "method": "direct_sql_jsonb_fallback"
                    }

            return {
                "success": True,
                "grounded": True,
                "source": "db",
                "project_id": project_id,
                "rows_count": int(row['hospital_count'] or 0),
                "data": {
                    "hospital_count": row['hospital_count'],
                    "total_beds": row['total_beds'],
                    "avg_beds": row['avg_beds'],
                    "max_beds": row['max_beds'],
                    "min_beds": row['min_beds'],
                    "hospitals": hospitals,
                    "message": f"يوجد {row['hospital_count']} مستشفى بإجمالي {row['total_beds']} سرير"
                },
                "sql_executed": sql,
                "method": "direct_sql_jsonb"
            }
        
        # ── Hospital list / staff / patients ──────────────────────────────────
        if is_hospital_query and (query_type.startswith("hospital") or query_type in ["list"] or is_staff_query or is_patients_query):
            if project_id:
                sql = """
                    SELECT 
                        COALESCE(properties->>'Name', asset_name) as name,
                        (properties->>'Capacity_Beds')::int as beds,
                        (properties->>'Staff_Total')::int as staff,
                        (properties->>'Monthly_Patients')::int as monthly_patients,
                        COALESCE(properties->>'Status', status) as status,
                        COALESCE(properties->>'Departments', '') as departments
                    FROM workspace.assets
                    WHERE asset_type = 'ImportedPoint'
                      AND properties->>'Capacity_Beds' IS NOT NULL
                      AND deleted_at IS NULL
                      AND project_id = $1
                      AND tenant_id = $2
                    ORDER BY (properties->>'Capacity_Beds')::int DESC NULLS LAST
                    LIMIT 20
                """
                logger.info(f"🔍 [SQL] Hospital list query (project_id={project_id}, tenant={tenant_id})")
                async with self.db_pool.acquire() as conn:
                    rows = await conn.fetch(sql, project_id, tenant_id)
            else:
                sql = """
                    SELECT 
                        COALESCE(properties->>'Name', asset_name) as name,
                        (properties->>'Capacity_Beds')::int as beds,
                        (properties->>'Staff_Total')::int as staff,
                        (properties->>'Monthly_Patients')::int as monthly_patients,
                        COALESCE(properties->>'Status', status) as status,
                        COALESCE(properties->>'Departments', '') as departments
                    FROM workspace.assets
                    WHERE asset_type = 'ImportedPoint'
                      AND properties->>'Capacity_Beds' IS NOT NULL
                      AND deleted_at IS NULL
                      AND tenant_id = $1
                    ORDER BY (properties->>'Capacity_Beds')::int DESC NULLS LAST
                    LIMIT 20
                """
                logger.info(f"🔍 [SQL] Hospital list query (tenant={tenant_id})")
                async with self.db_pool.acquire() as conn:
                    rows = await conn.fetch(sql, tenant_id)
            hospitals = [dict(r) for r in rows]
            # ── Dynamic fallback: if Capacity_Beds column had no data, re-query with discovered column ──
            if len(hospitals) == 0:
                available_keys = await self._discover_imported_properties(tenant_id, project_id)
                beds_col = None
                for hint in ["أسرة", "أسرّة", "سرير", "طاقة", "beds", "capacity"]:
                    beds_col = self._resolve_column(hint, available_keys)
                    if beds_col:
                        break
                staff_col = self._resolve_column("موظف", available_keys) or "Staff_Total"
                patients_col = self._resolve_column("مريض", available_keys) or "Monthly_Patients"
                depts_col = self._resolve_column("تخصص", available_keys) or self._resolve_column("قسم", available_keys) or "Departments"
                if beds_col and beds_col != "Capacity_Beds":
                    logger.info(f"🔄 [FALLBACK] Hospital list retry with beds={beds_col!r}, staff={staff_col!r}")
                    dyn_sql = f"""
                        SELECT
                            COALESCE(properties->>'Name', asset_name) as name,
                            (properties->>{repr(beds_col)})::int as beds,
                            (properties->>{repr(staff_col)})::int as staff,
                            (properties->>{repr(patients_col)})::int as monthly_patients,
                            COALESCE(properties->>'Status', status) as status,
                            COALESCE(properties->>{repr(depts_col)}, '') as departments
                        FROM workspace.assets
                        WHERE asset_type = 'ImportedPoint'
                          AND properties->>{repr(beds_col)} IS NOT NULL
                          AND deleted_at IS NULL
                          {"AND project_id = $1 AND tenant_id = $2" if project_id else "AND tenant_id = $1"}
                        ORDER BY (properties->>{repr(beds_col)})::int DESC NULLS LAST
                        LIMIT 20
                    """
                    async with self.db_pool.acquire() as conn:
                        if project_id:
                            dyn_rows = await conn.fetch(dyn_sql, project_id, tenant_id)
                        else:
                            dyn_rows = await conn.fetch(dyn_sql, tenant_id)
                    hospitals = [dict(r) for r in dyn_rows]
                    sql = dyn_sql
            return {
                "success": True,
                "grounded": True,
                "source": "db",
                "project_id": project_id,
                "rows_count": len(hospitals),
                "data": {"hospitals": hospitals, "count": len(hospitals)},
                "sql_executed": sql,
                "method": "direct_sql_jsonb"
            }

        # ── COUNT queries (general assets) ────────────────────────────────────
        if query_type == "count":
            # Phase 3: filter by semantic asset type if injected by context-aware intent
            asset_type_semantic = entities.get("asset_type_semantic")

            # Auto-extract asset type from Arabic question if not explicitly set
            if not asset_type_semantic and q_lower:
                _ASSET_KW = [
                    (["محطات الضخ", "محطة ضخ", "محطات ضخ", "ضخ"], "PumpStation"),
                    (["مدرسة", "مدارس", "مدرس"], "School"),
                    (["صمام", "صمامات", "مانع ارتداد"], "Valve"),
                    (["خزان", "خزانات", "ريزرفوار"], "Reservoir"),
                    (["عداد", "عدادات", "مياه"], "WaterMeter"),
                    (["مستودع", "مستودعات", "depot"], "Depot"),
                    (["استشعار", "حساس", "sensor", "مستشعر"], "Sensor"),
                    (["أنبوب", "أنابيب", "خط أنابيب", "pipeline"], "Pipeline"),
                ]
                for keywords, atype in _ASSET_KW:
                    if any(kw in q_lower for kw in keywords):
                        asset_type_semantic = atype
                        logger.info(f"🔍 [ASSET_TYPE_EXTRACT] Detected '{atype}' from question")
                        break

            if asset_type_semantic:
                # filtered count by asset type keyword (asset_name or properties->>'type')
                filter_pattern = f"%{asset_type_semantic.lower()}%"
                if project_id:
                    sql = """
                        SELECT COUNT(*) as total
                        FROM workspace.assets
                        WHERE deleted_at IS NULL
                          AND project_id = $1
                          AND tenant_id = $2
                          AND (
                            LOWER(asset_name) LIKE $3
                            OR LOWER(COALESCE(asset_type, '')) LIKE $3
                            OR LOWER(COALESCE(properties->>'type', '')) LIKE $3
                            OR LOWER(COALESCE(properties->>'Name', '')) LIKE $3
                          )
                    """
                    logger.info(f"🔍 [SQL] Counting {asset_type_semantic} assets (project_id={project_id}, tenant={tenant_id})")
                    async with self.db_pool.acquire() as conn:
                        row = await conn.fetchrow(sql, project_id, tenant_id, filter_pattern)
                else:
                    sql = """
                        SELECT COUNT(*) as total
                        FROM workspace.assets
                        WHERE deleted_at IS NULL
                          AND tenant_id = $1
                          AND (
                            LOWER(asset_name) LIKE $2
                            OR LOWER(COALESCE(asset_type, '')) LIKE $2
                            OR LOWER(COALESCE(properties->>'type', '')) LIKE $2
                            OR LOWER(COALESCE(properties->>'Name', '')) LIKE $2
                          )
                    """
                    logger.info(f"🔍 [SQL] Counting {asset_type_semantic} assets (tenant={tenant_id})")
                    async with self.db_pool.acquire() as conn:
                        row = await conn.fetchrow(sql, tenant_id, filter_pattern)

                scope = f" في المشروع" if project_id else " في النظام"
                _ARABIC_TYPE = {
                    "PumpStation": "محطة ضخ", "School": "مدرسة", "Valve": "صمام",
                    "Reservoir": "خزان", "WaterMeter": "عداد مياه", "Depot": "مستودع",
                    "Sensor": "جهاز استشعار", "Pipeline": "خط أنابيب",
                }
                type_label = _ARABIC_TYPE.get(asset_type_semantic, asset_type_semantic)
                return {
                    "success": True,
                    "grounded": True,
                    "source": "db",
                    "project_id": project_id,
                    "rows_count": int(row["total"] or 0),
                    "data": {
                        "count": row["total"],
                        "asset_type": asset_type_semantic,
                        "message": f"يوجد {row['total']} {type_label}{scope}",
                    },
                    "sql_executed": sql,
                    "method": "direct_sql_typed_count",
                }

            # generic count (no asset_type filter)
            # Phase 4: Apply site_id filter as an additional contextual scope
            site_id = entities.get("site_id")
            if project_id and site_id:
                sql = """
                    SELECT 
                        COUNT(*) as total,
                        COUNT(*) FILTER (WHERE asset_type = 'ImportedPoint') as points,
                        COUNT(*) FILTER (WHERE asset_type IN ('Route', 'MultiLineString')) as routes
                    FROM workspace.assets
                    WHERE deleted_at IS NULL AND project_id = $1 AND site_id = $2 AND tenant_id = $3
                """
                logger.info(f"🔍 [SQL] Counting assets (project_id={project_id}, site_id={site_id}, tenant={tenant_id})")
                async with self.db_pool.acquire() as conn:
                    row = await conn.fetchrow(sql, project_id, site_id, tenant_id)
            elif project_id:
                sql = """
                    SELECT 
                        COUNT(*) as total,
                        COUNT(*) FILTER (WHERE asset_type = 'ImportedPoint') as points,
                        COUNT(*) FILTER (WHERE asset_type IN ('Route', 'MultiLineString')) as routes
                    FROM workspace.assets
                    WHERE deleted_at IS NULL AND project_id = $1 AND tenant_id = $2
                """
                logger.info(f"🔍 [SQL] Counting assets (project_id={project_id}, tenant={tenant_id})")
                async with self.db_pool.acquire() as conn:
                    row = await conn.fetchrow(sql, project_id, tenant_id)
            else:
                sql = """
                    SELECT 
                        COUNT(*) as total,
                        COUNT(*) FILTER (WHERE asset_type = 'ImportedPoint') as points,
                        COUNT(*) FILTER (WHERE asset_type IN ('Route', 'MultiLineString')) as routes
                    FROM workspace.assets
                    WHERE deleted_at IS NULL AND tenant_id = $1
                """
                logger.info(f"🔍 [SQL] Counting all assets (tenant={tenant_id})")
                async with self.db_pool.acquire() as conn:
                    row = await conn.fetchrow(sql, tenant_id)
            return {
                "success": True,
                "grounded": True,
                "source": "db",
                "project_id": project_id,
                "rows_count": int(row['total'] or 0),
                "data": {
                    "count": row['total'],
                    "points": row['points'],
                    "routes": row['routes'],
                    "message": f"يوجد {row['total']} أصل{' في المشروع' if project_id else ' في النظام'} ({row['points']} نقطة, {row['routes']} مسار)"
                },
                "sql_executed": sql,
                "method": "direct_sql"
            }
        
        # ── LIST queries (general assets) ─────────────────────────────────────
        if project_id:
            sql = """
                SELECT 
                    asset_name,
                    asset_type,
                    status,
                    COALESCE(properties->>'Name', asset_name) as display_name,
                    properties->>'Status' as prop_status
                FROM workspace.assets
                WHERE deleted_at IS NULL AND project_id = $1 AND tenant_id = $2
                ORDER BY created_at DESC
                LIMIT 20
            """
            logger.info(f"🔍 [SQL] Listing assets (project_id={project_id}, tenant={tenant_id})")
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch(sql, project_id, tenant_id)
        else:
            sql = """
                SELECT 
                    asset_name,
                    asset_type,
                    status,
                    COALESCE(properties->>'Name', asset_name) as display_name,
                    properties->>'Status' as prop_status
                FROM workspace.assets
                WHERE deleted_at IS NULL AND tenant_id = $1
                ORDER BY created_at DESC
                LIMIT 20
            """
            logger.info(f"🔍 [SQL] Listing all assets (tenant={tenant_id})")
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch(sql, tenant_id)
        assets = [dict(r) for r in rows]
        return {
            "success": True,
            "grounded": True,
            "source": "db",
            "project_id": project_id,
            "rows_count": len(assets),
            "data": {"assets": assets, "count": len(assets)},
            "sql_executed": sql,
            "method": "direct_sql"
        }
    
    # ═══════════════════════════════════════════════════════════════
    # ASSET BY ID (Phase 4 — selected_feature_id)
    # ═══════════════════════════════════════════════════════════════

    async def _query_asset_by_id(self, asset_id: str, project_id=None, tenant_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Phase 4: Direct lookup of a single asset by its UUID.
        Triggered generically when selected_feature_id is present in entities.
        project_id filter is applied when available to enforce isolation.
        """
        import uuid as _uuid
        try:
            _uuid.UUID(str(asset_id))
        except (ValueError, AttributeError):
            return {
                "success": False,
                "grounded": False,
                "source": "db",
                "rows_count": 0,
                "data": {"message": "معرف الأصل المحدد غير صالح"},
                "errors": ["Invalid UUID for selected_feature_id"],
                "method": "direct_sql_by_id",
            }

        if not tenant_id:
            return {
                "success": False,
                "grounded": False,
                "source": "db",
                "rows_count": 0,
                "data": {"message": "TENANT_ID_REQUIRED: لا يمكن جلب الأصل بدون tenant_id"},
                "errors": ["TENANT_ID_REQUIRED"],
                "method": "direct_sql_by_id",
            }

        if project_id:
            sql = """
                SELECT
                    id, asset_name, asset_type, status, properties, created_at
                FROM workspace.assets
                WHERE id = $1 AND project_id = $2 AND tenant_id = $3 AND deleted_at IS NULL
            """
            logger.info(f"🔍 [SQL] Asset by ID={asset_id} (project_id={project_id}, tenant={tenant_id})")
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow(sql, asset_id, project_id, tenant_id)
        else:
            sql = """
                SELECT
                    id, asset_name, asset_type, status, properties, created_at
                FROM workspace.assets
                WHERE id = $1 AND tenant_id = $2 AND deleted_at IS NULL
            """
            logger.info(f"🔍 [SQL] Asset by ID={asset_id} (tenant={tenant_id})")
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow(sql, asset_id, tenant_id)

        if not row:
            return {
                "success": True,
                "grounded": True,
                "source": "db",
                "project_id": project_id,
                "rows_count": 0,
                "data": {
                    "found": False,
                    "asset_id": asset_id,
                    "message": "الأصل المحدد غير موجود في قاعدة البيانات",
                },
                "sql_executed": sql,
                "method": "direct_sql_by_id",
            }

        asset = dict(row)
        props = asset.get("properties") or {}
        if isinstance(props, str):
            import json
            try:
                props = json.loads(props)
            except Exception:
                props = {}

        display_name = props.get("Name") or asset.get("asset_name", "")
        asset_status = props.get("Status") or asset.get("status", "")

        return {
            "success": True,
            "grounded": True,
            "source": "db",
            "project_id": project_id,
            "rows_count": 1,
            "data": {
                "found": True,
                "asset_id": str(asset["id"]),
                "asset_name": display_name or asset.get("asset_name"),
                "asset_type": asset.get("asset_type"),
                "status": asset_status,
                "properties": props,
                "selected_feature_id": asset_id,
                "message": (
                    f"الأصل المحدد: {display_name or asset.get('asset_name')} "
                    f"— النوع: {asset.get('asset_type')} "
                    f"— الحالة: {asset_status or 'غير محدد'}"
                ),
            },
            "sql_executed": sql,
            "method": "direct_sql_by_id",
        }

    # ═══════════════════════════════════════════════════════════════
    # EMPLOYEES QUERIES
    # ═══════════════════════════════════════════════════════════════
    
    async def _query_employees(
        self, 
        entities: Dict[str, Any], 
        query_type: str
    ) -> Dict[str, Any]:
        """استعلامات الموظفين — مع فصل واضح بين الإداريين وموظفي المستشفيات"""

        department = entities.get("department")
        question   = entities.get("question", "").lower()

        # ── توجيه ذكي: إذا السؤال عن موظفي المستشفيات → حوّل لـ hospital_staff ──
        _HOSPITAL_WORDS = ["مستشفى", "مستشفيات", "hospital", "hospitals", "طبي", "طبية",
                           "صحي", "صحية", "clinic", "عيادة", "medical", "طواقم", "كادر طبي"]
        if any(w in question for w in _HOSPITAL_WORDS):
            logger.info("🔄 [EMPLOYEE→HOSPITAL] Redirecting staff query to hospital_staff path")
            return await self._query_assets(
                {**entities, "target": "assets", "query_type": "hospital_staff"},
                "hospital_staff"
            )
        
        # COUNT queries
        if query_type == "count":
            if department:
                # عد الموظفين حسب القسم
                sql = """
                    SELECT COUNT(*) as count, department
                    FROM workspace.employees
                    WHERE department ILIKE $1
                    GROUP BY department
                """
                logger.info(f"🔍 [SQL] Counting employees in department={department}")
                async with self.db_pool.acquire() as conn:
                    row = await conn.fetchrow(sql, f"%{department}%")
                    count = row['count'] if row else 0
                    
                    return {
                        "success": True,
                        "data": {
                            "count": count,
                            "department": department,
                            "message": f"يوجد {count} موظف في قسم {department}"
                        },
                        "sql_executed": sql,
                        "method": "direct_sql"
                    }
            else:
                # عد جميع الموظفين
                sql = "SELECT COUNT(*) as count FROM workspace.employees"
                logger.info(f"🔍 [SQL] Counting all admin employees")
                async with self.db_pool.acquire() as conn:
                    row = await conn.fetchrow(sql)
                    count = row['count']
                    
                    return {
                        "success": True,
                        "grounded": True,
                        "source": "db",
                        "data": {
                            "count": count,
                            "source_table": "workspace.employees",
                            "message": f"في النظام الإداري {count} موظف. (ملاحظة: هذا غير موظفي المستشفيات المرفوعين — اسأل عن 'موظفي المستشفيات' للحصول على العدد الكامل)"
                        },
                        "sql_executed": sql,
                        "method": "direct_sql"
                    }
        
        # LIST queries
        elif query_type == "list":
            if department:
                sql = """
                    SELECT id, name, role, department, salary, hire_date
                    FROM workspace.employees
                    WHERE department ILIKE $1
                    ORDER BY hire_date DESC
                    LIMIT 15
                """
                logger.info(f"🔍 [SQL] Listing employees in department={department}")
                async with self.db_pool.acquire() as conn:
                    rows = await conn.fetch(sql, f"%{department}%")
                    employees = [dict(r) for r in rows]
                    
                    return {
                        "success": True,
                        "data": {
                            "employees": employees,
                            "count": len(employees),
                            "department": department
                        },
                        "sql_executed": sql,
                        "method": "direct_sql"
                    }
            else:
                sql = """
                    SELECT id, name, role, department, hire_date
                    FROM workspace.employees
                    ORDER BY hire_date DESC
                    LIMIT 15
                """
                logger.info(f"🔍 [SQL] Listing all employees")
                async with self.db_pool.acquire() as conn:
                    rows = await conn.fetch(sql)
                    employees = [dict(r) for r in rows]
                    
                    return {
                        "success": True,
                        "data": {
                            "employees": employees,
                            "count": len(employees)
                        },
                        "sql_executed": sql,
                        "method": "direct_sql"
                    }
    
    # ═══════════════════════════════════════════════════════════════
    # MAINTENANCE QUERIES
    # ═══════════════════════════════════════════════════════════════
    
    async def _query_maintenance(
        self,
        entities: Dict[str, Any],
        query_type: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """استعلامات الصيانة

        Sprint 1: يشترط tenant_id في كل استعلام.
        يدعم: count | list | detail
        """
        context = context or {}
        tenant_id = (
            self._require_tenant_id(entities)
            or str(context.get("tenant_id") or "").strip() or None
        )
        if not tenant_id:
            logger.warning("🔒 [MAINTENANCE] TENANT_ID_REQUIRED — query blocked")
            return {
                "success": False,
                "grounded": False,
                "source": "db",
                "rows_count": 0,
                "data": {"message": "TENANT_ID_REQUIRED: لا يمكن تنفيذ استعلام الصيانة بدون tenant_id"},
                "errors": ["TENANT_ID_REQUIRED"],
                "method": "direct_sql",
            }

        # ── COUNT ─────────────────────────────────────────────────────────────
        if not query_type or query_type == "count":
            sql = "SELECT COUNT(*) as count FROM workspace.maintenance_records WHERE tenant_id = $1"
            logger.info(f"🔍 [SQL] Counting maintenance records (tenant={tenant_id})")
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow(sql, tenant_id)
                count = int(row["count"])
                return {
                    "success": True,
                    "grounded": True,
                    "source": "db",
                    "rows_count": count,
                    "data": {
                        "count": count,
                        "message": f"يوجد {count} سجل صيانة",
                    },
                    "sql_executed": sql,
                    "method": "direct_sql",
                }

        # ── LIST ──────────────────────────────────────────────────────────────
        elif query_type in ("list", "detail", "info"):
            status_filter = entities.get("status")
            if status_filter:
                sql = """
                    SELECT id, title, description, status, priority,
                           asset_id, assigned_to, scheduled_date, completed_date,
                           created_at
                    FROM workspace.maintenance_records
                    WHERE tenant_id = $1 AND status = $2
                    ORDER BY created_at DESC LIMIT 20
                """
                logger.info(f"🔍 [SQL] Listing maintenance status={status_filter} (tenant={tenant_id})")
                async with self.db_pool.acquire() as conn:
                    rows = await conn.fetch(sql, tenant_id, status_filter)
            else:
                sql = """
                    SELECT id, title, description, status, priority,
                           asset_id, assigned_to, scheduled_date, completed_date,
                           created_at
                    FROM workspace.maintenance_records
                    WHERE tenant_id = $1
                    ORDER BY created_at DESC LIMIT 20
                """
                logger.info(f"🔍 [SQL] Listing all maintenance (tenant={tenant_id})")
                async with self.db_pool.acquire() as conn:
                    rows = await conn.fetch(sql, tenant_id)

            records = [dict(r) for r in rows]
            return {
                "success": True,
                "grounded": True,
                "source": "db",
                "rows_count": len(records),
                "data": {
                    "records": records,
                    "count": len(records),
                    "message": f"تم العثور على {len(records)} سجل صيانة",
                },
                "evidence": records,
                "sql_executed": sql,
                "method": "direct_sql",
            }

        # ── fallback → COUNT ──────────────────────────────────────────────────
        else:
            sql = "SELECT COUNT(*) as count FROM workspace.maintenance_records WHERE tenant_id = $1"
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow(sql, tenant_id)
                count = int(row["count"])
                return {
                    "success": True,
                    "grounded": True,
                    "source": "db",
                    "rows_count": count,
                    "data": {
                        "count": count,
                        "message": f"يوجد {count} سجل صيانة",
                    },
                    "sql_executed": sql,
                    "method": "direct_sql",
                }
    
    # ═══════════════════════════════════════════════════════════════
    # STATISTICS QUERIES
    # ═══════════════════════════════════════════════════════════════
    
    async def _query_statistics(self, entities: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """إحصائيات النظام الشاملة

        Sprint 1: كل استعلام يُقيَّد بـ tenant_id — لا إحصائيات مشتركة بين المؤجرين.
        """
        entities = entities or {}
        tenant_id = self._require_tenant_id(entities)
        if not tenant_id:
            logger.warning("🔒 [STATISTICS] TENANT_ID_REQUIRED — query blocked")
            return {
                "success": False,
                "grounded": False,
                "rows_count": 0,
                "data": {"message": "TENANT_ID_REQUIRED: لا يمكن جلب الإحصائيات بدون tenant_id"},
                "errors": ["TENANT_ID_REQUIRED"],
                "method": "direct_sql",
            }

        sql = """
            SELECT
                (SELECT COUNT(*) FROM workspace.projects
                  WHERE tenant_id = $1)                                        AS total_projects,
                (SELECT COUNT(*) FROM workspace.projects
                  WHERE status = 'active' AND tenant_id = $1)                  AS active_projects,
                (SELECT COUNT(*) FROM workspace.assets
                  WHERE tenant_id = $1)                                        AS total_assets,
                (SELECT COUNT(*) FROM workspace.assets
                  WHERE condition = 'critical' AND tenant_id = $1)             AS critical_assets,
                (SELECT COUNT(*) FROM workspace.maintenance_records
                  WHERE tenant_id = $1)                                        AS maintenance_records
        """

        logger.info(f"🔍 [SQL] Getting system statistics (tenant={tenant_id})")

        async with self.db_pool.acquire() as conn:
            row = await conn.fetchrow(sql, tenant_id)

            stats = {
                "total_projects":      row["total_projects"],
                "active_projects":     row["active_projects"],
                "total_assets":        row["total_assets"],
                "critical_assets":     row["critical_assets"],
                "maintenance_records": row["maintenance_records"],
            }

            return {
                "success": True,
                "grounded": True,
                "source": "db",
                "rows_count": 1,
                "data": {
                    "statistics": stats,
                    "message": (
                        f"إحصائيات النظام: {stats['total_projects']} مشروع، "
                        f"{stats['total_assets']} أصل، "
                        f"{stats['maintenance_records']} سجل صيانة"
                    ),
                },
                "sql_executed": sql,
                "method": "direct_sql",
            }


# ═══════════════════════════════════════════════════════════════════
# FACTORY FUNCTION
# ═══════════════════════════════════════════════════════════════════

def get_smart_query_router(db_pool) -> SmartQueryRouter:
    """Get Smart Query Router instance"""
    return SmartQueryRouter(db_pool)
