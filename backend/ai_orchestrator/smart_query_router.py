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
    
    Features:
    - Zero LLM overhead for data queries
    - Direct SQL execution on workspace schema  
    - Supports Arabic and English queries
    - Detailed logging for debugging
    """
    
    def __init__(self, db_pool):
        self.db_pool = db_pool
        logger.info("🎯 Smart Query Router initialized")
    
    async def route_query(
        self, 
        question: str, 
        entities: Dict[str, Any],
        intent_type: str = "query"
    ) -> Dict[str, Any]:
        """
        توجيه الاستعلام مباشرة إلى SQL
        
        Args:
            question: السؤال الأصلي
            entities: الكيانات المستخرجة من Intent Detection
            intent_type: نوع النية
        
        Returns:
            نتيجة الاستعلام مع البيانات
        """
        target = entities.get("target", "").lower()
        query_type = entities.get("query_type", "")
        
        logger.info(f"🎯 [SMART_ROUTER] Target: {target}, Type: {query_type}")
        
        # Route to specific handler
        if target == "projects":
            return await self._query_projects(entities, query_type)
        elif target == "assets":
            return await self._query_assets(entities, query_type)
        elif target == "employees":
            return await self._query_employees(entities, query_type)
        elif target == "maintenance":
            return await self._query_maintenance(entities, query_type)
        else:
            # FALLBACK: Use LLM to generate SQL (NEW)
            return await self._handle_generic_sql_query(question)
    
    async def _handle_generic_sql_query(self, question: str) -> Dict[str, Any]:
        """
        Fallback: Generate SQL using LLM for unmatched patterns
        
        Uses sql_prompt_template.py for safe SQL generation
        """
        try:
            from .sql_prompt_template import get_sql_prompt, validate_sql, extract_sql_from_llm_response
            from ai_model_router import TaskType
            import os
            
            # Get LLM router (if available)
            llm_router = None
            try:
                from ai_model_router import AIModelRouter
                llm_router = AIModelRouter()
            except:
                logger.warning("⚠️ LLM router not available for SQL generation")
                return {
                    "success": False,
                    "error": "Cannot generate SQL without LLM",
                    "data": [],
                    "count": 0
                }
            
            # Generate SQL prompt
            prompt = get_sql_prompt(question)
            
            logger.info(f"🧠 [SQL_GENERATION] Generating SQL for: {question}")
            
            # Call LLM
            llm_response = await llm_router.generate(
                prompt=prompt,
                task_type=TaskType.NATURAL_LANGUAGE,
                max_tokens=500
            )
            
            # Extract SQL
            sql = extract_sql_from_llm_response(llm_response.get("response", ""))
            
            # Validate SQL
            is_valid, error_msg = validate_sql(sql)
            if not is_valid:
                logger.error(f"❌ [SQL_VALIDATION] Invalid SQL: {error_msg}")
                return {
                    "success": False,
                    "error": f"SQL validation failed: {error_msg}",
                    "data": [],
                    "count": 0
                }
            
            logger.info(f"✅ [SQL_GENERATION] Generated: {sql[:100]}...")
            
            # Execute SQL
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch(sql)
                result = [dict(r) for r in rows]
                
                return {
                    "success": True,
                    "data": result,
                    "count": len(result),
                    "sql": sql,
                    "method": "llm_generated_sql",
                    "message": f"تم تنفيذ الاستعلام بنجاح"
                }
                
        except Exception as e:
            logger.error(f"❌ [SQL_GENERATION] Error: {e}")
            return {
                "success": False,
                "error": str(e),
                "data": [],
                "count": 0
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
                return await self._query_statistics()
            
            else:
                raise ValueError(f"Unknown target: {target}")
        
        except Exception as e:
            logger.error(f"❌ [SMART_ROUTER_ERROR] {e}")
            raise  # Re-raise for LLM fallback
    
    # ═══════════════════════════════════════════════════════════════
    # TOOL HANDLERS - Direct Tool Invocation
    # ═══════════════════════════════════════════════════════════════
    
    async def get_all_projects(self, limit: int = 20, offset: int = 0) -> Dict[str, Any]:
        """
        أداة: الحصول على جميع المشاريع
        
        Returns structured data with count
        """
        try:
            sql = """
                SELECT id, name, status, budget, created_at,
                       latitude, longitude, location_name
                FROM workspace.projects
                ORDER BY created_at DESC
                LIMIT $1 OFFSET $2
            """
            logger.info(f"🔍 [TOOL:get_all_projects] Fetching {limit} projects (offset: {offset})")
            
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch(sql, limit, offset)
                projects = [dict(r) for r in rows]
                
                # Get total count
                count_sql = "SELECT COUNT(*) as total FROM workspace.projects"
                count_row = await conn.fetchrow(count_sql)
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
    
    async def get_active_projects(self, limit: int = 20) -> Dict[str, Any]:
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
                WHERE status = 'active'
                ORDER BY created_at DESC
                LIMIT $1
            """
            logger.info(f"🔍 [TOOL:get_active_projects] Fetching {limit} active projects")
            
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch(sql, limit)
                projects = [dict(r) for r in rows]
                
                # Get total active count
                count_sql = "SELECT COUNT(*) as total FROM workspace.projects WHERE status = 'active'"
                count_row = await conn.fetchrow(count_sql)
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
    
    async def get_all_employees(self, limit: int = 50, offset: int = 0) -> Dict[str, Any]:
        """HR Tool"""
        try:
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch("SELECT * FROM workspace.employees ORDER BY created_at DESC LIMIT $1 OFFSET $2", limit, offset)
                total = await conn.fetchval("SELECT COUNT(*) FROM workspace.employees")
                return {"success": True, "count": len(rows), "total": total, "data": [dict(r) for r in rows]}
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
    
    async def query_employees(self, params: Dict) -> Dict[str, Any]:
        """HR Tool"""
        try:
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch("SELECT * FROM workspace.employees LIMIT 20")
                return {"success": True, "count": len(rows), "data": [dict(r) for r in rows]}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # ═══════════════════════════════════════════════════════════════
    # PROJECTS QUERIES
    # ═══════════════════════════════════════════════════════════════
    
    async def _query_projects(self, entities: Dict[str, Any], query_type: str
    ) -> Dict[str, Any]:
        """استعلامات المشاريع"""
        
        status = entities.get("status")
        
        # COUNT queries
        if query_type == "count":
            if status:
                # عد المشاريع حسب الحالة
                sql = """
                    SELECT COUNT(*) as count, status
                    FROM workspace.projects
                    WHERE status = $1
                    GROUP BY status
                """
                logger.info(f"🔍 [SQL] Counting projects with status={status}")
                async with self.db_pool.acquire() as conn:
                    row = await conn.fetchrow(sql, status)
                    count = row['count'] if row else 0
                    
                    return {
                        "success": True,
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
                sql = "SELECT COUNT(*) as count FROM workspace.projects"
                logger.info(f"🔍 [SQL] Counting all projects")
                async with self.db_pool.acquire() as conn:
                    row = await conn.fetchrow(sql)
                    count = row['count']
                    
                    return {
                        "success": True,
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
                sql = """
                    SELECT id, name, status, budget, start_date, end_date
                    FROM workspace.projects
                    WHERE status = $1
                    ORDER BY start_date DESC
                    LIMIT 10
                """
                logger.info(f"🔍 [SQL] Listing projects with status={status}")
                async with self.db_pool.acquire() as conn:
                    rows = await conn.fetch(sql, status)
                    projects = [dict(r) for r in rows]
                    
                    return {
                        "success": True,
                        "data": {
                            "projects": projects,
                            "count": len(projects),
                            "status": status
                        },
                        "sql_executed": sql,
                        "method": "direct_sql"
                    }
            else:
                sql = """
                    SELECT id, name, status, budget, start_date, end_date
                    FROM workspace.projects
                    ORDER BY start_date DESC
                    LIMIT 10
                """
                logger.info(f"🔍 [SQL] Listing all projects")
                async with self.db_pool.acquire() as conn:
                    rows = await conn.fetch(sql)
                    projects = [dict(r) for r in rows]
                    
                    return {
                        "success": True,
                        "data": {
                            "projects": projects,
                            "count": len(projects)
                        },
                        "sql_executed": sql,
                        "method": "direct_sql"
                    }
    
    # ═══════════════════════════════════════════════════════════════
    # ASSETS QUERIES
    # ═══════════════════════════════════════════════════════════════
    
    async def _query_assets(
        self, 
        entities: Dict[str, Any], 
        query_type: str
    ) -> Dict[str, Any]:
        """استعلامات الأصول"""
        
        condition = entities.get("condition")
        
        # COUNT queries
        if query_type == "count":
            if condition:
                # عد الأصول حسب الحالة
                sql = """
                    SELECT COUNT(*) as count, condition
                    FROM workspace.assets
                    WHERE condition = $1
                    GROUP BY condition
                """
                logger.info(f"🔍 [SQL] Counting assets with condition={condition}")
                async with self.db_pool.acquire() as conn:
                    row = await conn.fetchrow(sql, condition)
                    count = row['count'] if row else 0
                    
                    return {
                        "success": True,
                        "data": {
                            "count": count,
                            "condition": condition,
                            "message": f"يوجد {count} أصل في حالة {condition}"
                        },
                        "sql_executed": sql,
                        "method": "direct_sql"
                    }
            else:
                # عد جميع الأصول
                sql = "SELECT COUNT(*) as count FROM workspace.assets"
                logger.info(f"🔍 [SQL] Counting all assets")
                async with self.db_pool.acquire() as conn:
                    row = await conn.fetchrow(sql)
                    count = row['count']
                    
                    return {
                        "success": True,
                        "data": {
                            "count": count,
                            "message": f"يوجد {count} أصل في النظام"
                        },
                        "sql_executed": sql,
                        "method": "direct_sql"
                    }
        
        # LIST queries
        elif query_type == "list":
            if condition:
                sql = """
                    SELECT id, name, type, condition, latitude, longitude, installation_date
                    FROM workspace.assets
                    WHERE condition = $1
                    ORDER BY installation_date DESC
                    LIMIT 20
                """
                logger.info(f"🔍 [SQL] Listing assets with condition={condition}")
                async with self.db_pool.acquire() as conn:
                    rows = await conn.fetch(sql, condition)
                    assets = [dict(r) for r in rows]
                    
                    return {
                        "success": True,
                        "data": {
                            "assets": assets,
                            "count": len(assets),
                            "condition": condition
                        },
                        "sql_executed": sql,
                        "method": "direct_sql"
                    }
            else:
                sql = """
                    SELECT id, name, type, condition, latitude, longitude
                    FROM workspace.assets
                    ORDER BY installation_date DESC
                    LIMIT 20
                """
                logger.info(f"🔍 [SQL] Listing all assets")
                async with self.db_pool.acquire() as conn:
                    rows = await conn.fetch(sql)
                    assets = [dict(r) for r in rows]
                    
                    return {
                        "success": True,
                        "data": {
                            "assets": assets,
                            "count": len(assets)
                        },
                        "sql_executed": sql,
                        "method": "direct_sql"
                    }
    
    # ═══════════════════════════════════════════════════════════════
    # EMPLOYEES QUERIES
    # ═══════════════════════════════════════════════════════════════
    
    async def _query_employees(
        self, 
        entities: Dict[str, Any], 
        query_type: str
    ) -> Dict[str, Any]:
        """استعلامات الموظفين"""
        
        department = entities.get("department")
        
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
                logger.info(f"🔍 [SQL] Counting all employees")
                async with self.db_pool.acquire() as conn:
                    row = await conn.fetchrow(sql)
                    count = row['count']
                    
                    return {
                        "success": True,
                        "data": {
                            "count": count,
                            "message": f"يوجد {count} موظف في النظام"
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
        query_type: str
    ) -> Dict[str, Any]:
        """استعلامات الصيانة"""
        
        sql = "SELECT COUNT(*) as count FROM workspace.maintenance_records"
        logger.info(f"🔍 [SQL] Counting maintenance records")
        
        async with self.db_pool.acquire() as conn:
            row = await conn.fetchrow(sql)
            count = row['count']
            
            return {
                "success": True,
                "data": {
                    "count": count,
                    "message": f"يوجد {count} سجل صيانة"
                },
                "sql_executed": sql,
                "method": "direct_sql"
            }
    
    # ═══════════════════════════════════════════════════════════════
    # STATISTICS QUERIES
    # ═══════════════════════════════════════════════════════════════
    
    async def _query_statistics(self) -> Dict[str, Any]:
        """إحصائيات النظام الشاملة"""
        
        sql = """
            SELECT 
                (SELECT COUNT(*) FROM workspace.projects) as total_projects,
                (SELECT COUNT(*) FROM workspace.projects WHERE status='active') as active_projects,
                (SELECT COUNT(*) FROM workspace.assets) as total_assets,
                (SELECT COUNT(*) FROM workspace.assets WHERE condition='critical') as critical_assets,
                (SELECT COUNT(*) FROM workspace.employees) as total_employees,
                (SELECT COUNT(*) FROM workspace.maintenance_records) as maintenance_records,
                (SELECT COUNT(*) FROM workspace.risk_alerts) as risk_alerts
        """
        
        logger.info(f"🔍 [SQL] Getting system statistics")
        
        async with self.db_pool.acquire() as conn:
            row = await conn.fetchrow(sql)
            
            stats = {
                "total_projects": row['total_projects'],
                "active_projects": row['active_projects'],
                "total_assets": row['total_assets'],
                "critical_assets": row['critical_assets'],
                "total_employees": row['total_employees'],
                "maintenance_records": row['maintenance_records'],
                "risk_alerts": row['risk_alerts']
            }
            
            return {
                "success": True,
                "data": {
                    "statistics": stats,
                    "message": f"إحصائيات النظام: {stats['total_projects']} مشروع، {stats['total_assets']} أصل، {stats['total_employees']} موظف"
                },
                "sql_executed": sql,
                "method": "direct_sql"
            }


# ═══════════════════════════════════════════════════════════════════
# FACTORY FUNCTION
# ═══════════════════════════════════════════════════════════════════

def get_smart_query_router(db_pool) -> SmartQueryRouter:
    """Get Smart Query Router instance"""
    return SmartQueryRouter(db_pool)
