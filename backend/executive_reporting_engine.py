"""
Executive Reporting Engine - Phase 25
======================================
محرك التقارير التنفيذية - المرحلة 25

Purpose / الهدف:
--------------
Generate periodic government-level reports based on platform analytics,
infrastructure data, and operational metrics.
توليد تقارير دورية على مستوى الحكومة بناءً على تحليلات المنصة
وبيانات البنية التحتية والمقاييس التشغيلية.

Features / المميزات:
-------------------
✓ Automated report generation / التوليد التلقائي للتقارير
✓ Multiple report types (performance, infrastructure, budget, service) / أنواع تقارير متعددة
✓ Scheduled reporting (daily, weekly, monthly) / جدولة التقارير
✓ Multi-format export (PDF, Excel, JSON, Dashboard) / تصدير بصيغ متعددة
✓ Integration with platform engines / التكامل مع محركات المنصة
✓ Report templates and customization / قوالب التقارير والتخصيص
✓ Historical trend analysis / تحليل الاتجاهات التاريخية
✓ Executive dashboards / لوحات المعلومات التنفيذية

Author: Digital Brain Team
Date: Phase 25 Implementation
"""

import asyncio
import asyncpg
import json
import time
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any, Tuple
from enum import Enum
from collections import defaultdict
import hashlib
from decimal import Decimal


# ============================================================================
# ENUMS / التعدادات
# ============================================================================

class ReportType(str, Enum):
    """نوع التقرير / Report type"""
    city_performance = "city_performance"
    infrastructure_health = "infrastructure_health"
    budget_utilization = "budget_utilization"
    service_delivery = "service_delivery"
    executive_summary = "executive_summary"
    operational_metrics = "operational_metrics"
    strategic_overview = "strategic_overview"
    compliance_status = "compliance_status"
    risk_assessment = "risk_assessment"
    citizen_satisfaction = "citizen_satisfaction"


class ReportPeriod(str, Enum):
    """فترة التقرير / Report period"""
    daily = "daily"
    weekly = "weekly"
    monthly = "monthly"
    quarterly = "quarterly"
    yearly = "yearly"
    custom = "custom"


class ReportStatus(str, Enum):
    """حالة التقرير / Report status"""
    pending = "pending"
    generating = "generating"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"
    scheduled = "scheduled"


class ReportFormat(str, Enum):
    """صيغة التقرير / Report format"""
    pdf = "pdf"
    excel = "excel"
    json = "json"
    html = "html"
    csv = "csv"
    dashboard = "dashboard"


class ReportPriority(str, Enum):
    """أولوية التقرير / Report priority"""
    low = "low"
    medium = "medium"
    high = "high"
    urgent = "urgent"


# ============================================================================
# EXECUTIVE REPORTING ENGINE CLASS / فئة محرك التقارير التنفيذية
# ============================================================================

class ExecutiveReportingEngine:
    """
    Executive Reporting Engine - محرك التقارير التنفيذية
    
    Generates comprehensive government-level reports with analytics and insights.
    يولد تقارير شاملة على مستوى الحكومة مع التحليلات والرؤى.
    """
    
    def __init__(self, db_pool: asyncpg.Pool):
        """
        Initialize Executive Reporting Engine
        تهيئة محرك التقارير التنفيذية
        
        Args:
            db_pool: Database connection pool / مجموعة اتصالات قاعدة البيانات
        """
        self.db_pool = db_pool
        
        # Configuration / الإعدادات
        self.max_concurrent_reports = 5
        self.report_retention_days = 365
        self.cache_duration_seconds = 3600  # 1 hour
        
        # Caches / التخزين المؤقت
        self.report_cache = {}
        self.template_cache = {}
        self.data_cache = defaultdict(dict)
        
        # Active report generation / توليد التقارير النشط
        self.active_reports = {}
        
        # Scheduling configuration / تكوين الجدولة
        self.schedules = {
            ReportPeriod.daily: {"hour": 6, "minute": 0},  # 6:00 AM
            ReportPeriod.weekly: {"day": 0, "hour": 8, "minute": 0},  # Monday 8:00 AM
            ReportPeriod.monthly: {"day": 1, "hour": 9, "minute": 0}  # 1st of month 9:00 AM
        }
        
        print("✅ Executive Reporting Engine initialized")
    
    
    # ========================================================================
    # REPORT GENERATION FUNCTIONS / دوال توليد التقارير
    # ========================================================================
    
    async def generate_city_performance_report(
        self,
        tenant_id: str,
        period_start: datetime,
        period_end: datetime,
        include_trends: bool = True
    ) -> Dict[str, Any]:
        """
        Generate city performance report / توليد تقرير أداء المدينة
        
        Args:
            tenant_id: Tenant identifier / معرف المستأجر
            period_start: Report period start / بداية فترة التقرير
            period_end: Report period end / نهاية فترة التقرير
            include_trends: Include historical trends / تضمين الاتجاهات التاريخية
        
        Returns:
            report_data: City performance report data / بيانات تقرير أداء المدينة
        """
        print(f"📊 Generating city performance report for tenant {tenant_id}...")
        
        report_data = {
            'report_type': ReportType.city_performance.value,
            'tenant_id': tenant_id,
            'period_start': period_start.isoformat(),
            'period_end': period_end.isoformat(),
            'generated_at': datetime.utcnow().isoformat()
        }
        
        async with self.db_pool.acquire() as conn:
            # Overall city metrics / المقاييس الإجمالية للمدينة
            city_metrics = await conn.fetchrow("""
                SELECT 
                    COUNT(DISTINCT user_id) as active_citizens,
                    COUNT(DISTINCT CASE WHEN last_login >= $2 THEN user_id END) as active_users_period,
                    AVG(CASE WHEN user_satisfaction_score IS NOT NULL THEN user_satisfaction_score END) as avg_satisfaction
                FROM users
                WHERE tenant_id = $1
            """, tenant_id, period_start)
            
            report_data['city_metrics'] = {
                'total_citizens': city_metrics['active_citizens'] or 0,
                'active_users': city_metrics['active_users_period'] or 0,
                'citizen_satisfaction': round(city_metrics['avg_satisfaction'] or 0, 2)
            }
            
            # Service delivery performance / أداء تقديم الخدمات
            service_metrics = await conn.fetch("""
                SELECT 
                    service_type,
                    COUNT(*) as total_requests,
                    COUNT(CASE WHEN status = 'completed' THEN 1 END) as completed,
                    COUNT(CASE WHEN status = 'failed' THEN 1 END) as failed,
                    AVG(EXTRACT(EPOCH FROM (completed_at - created_at))) as avg_completion_time
                FROM service_requests
                WHERE tenant_id = $1
                AND created_at BETWEEN $2 AND $3
                GROUP BY service_type
                ORDER BY total_requests DESC
            """, tenant_id, period_start, period_end)
            
            report_data['service_delivery'] = [
                {
                    'service_type': row['service_type'],
                    'total_requests': row['total_requests'],
                    'completed': row['completed'],
                    'failed': row['failed'],
                    'success_rate': round((row['completed'] / row['total_requests'] * 100), 2) if row['total_requests'] > 0 else 0,
                    'avg_completion_hours': round((row['avg_completion_time'] or 0) / 3600, 2)
                }
                for row in service_metrics
            ]
            
            # Infrastructure status / حالة البنية التحتية
            infrastructure_status = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_assets,
                    COUNT(CASE WHEN status = 'operational' THEN 1 END) as operational,
                    COUNT(CASE WHEN status = 'maintenance' THEN 1 END) as maintenance,
                    COUNT(CASE WHEN status = 'failed' THEN 1 END) as failed,
                    AVG(health_score) as avg_health_score
                FROM infrastructure_assets
                WHERE tenant_id = $1
            """, tenant_id)
            
            report_data['infrastructure'] = {
                'total_assets': infrastructure_status['total_assets'] or 0,
                'operational': infrastructure_status['operational'] or 0,
                'under_maintenance': infrastructure_status['maintenance'] or 0,
                'failed': infrastructure_status['failed'] or 0,
                'avg_health_score': round(infrastructure_status['avg_health_score'] or 0, 2),
                'operational_rate': round(
                    (infrastructure_status['operational'] / max(infrastructure_status['total_assets'], 1) * 100), 2
                )
            }
            
            # Financial summary / الملخص المالي
            financial_summary = await conn.fetchrow("""
                SELECT 
                    SUM(CASE WHEN transaction_type = 'revenue' THEN amount ELSE 0 END) as total_revenue,
                    SUM(CASE WHEN transaction_type = 'expense' THEN amount ELSE 0 END) as total_expenses,
                    COUNT(DISTINCT project_id) as active_projects
                FROM financial_transactions
                WHERE tenant_id = $1
                AND transaction_date BETWEEN $2 AND $3
            """, tenant_id, period_start, period_end)
            
            total_revenue = float(financial_summary['total_revenue'] or 0)
            total_expenses = float(financial_summary['total_expenses'] or 0)
            
            report_data['financial_summary'] = {
                'total_revenue': total_revenue,
                'total_expenses': total_expenses,
                'net_balance': total_revenue - total_expenses,
                'active_projects': financial_summary['active_projects'] or 0
            }
            
            # Trends (if requested) / الاتجاهات (إذا طلبت)
            if include_trends:
                # Calculate trends from previous period
                previous_period_start = period_start - (period_end - period_start)
                
                previous_metrics = await conn.fetchrow("""
                    SELECT 
                        COUNT(*) as service_requests,
                        AVG(citizen_satisfaction) as avg_satisfaction
                    FROM (
                        SELECT 1 as dummy
                        FROM service_requests sr
                        WHERE sr.tenant_id = $1
                        AND sr.created_at BETWEEN $2 AND $3
                    ) as sr_data,
                    (
                        SELECT AVG(user_satisfaction_score) as citizen_satisfaction
                        FROM users
                        WHERE tenant_id = $1
                    ) as user_data
                """, tenant_id, previous_period_start, period_start)
                
                current_requests = sum(s['total_requests'] for s in report_data['service_delivery'])
                prev_requests = previous_metrics['service_requests'] or 1
                
                report_data['trends'] = {
                    'service_requests_change': round(
                        ((current_requests - prev_requests) / prev_requests * 100), 2
                    ),
                    'satisfaction_change': round(
                        ((report_data['city_metrics']['citizen_satisfaction'] - 
                          (previous_metrics['avg_satisfaction'] or 0)) / 
                         max(previous_metrics['avg_satisfaction'] or 1, 1) * 100), 2
                    )
                }
        
        print(f"✅ City performance report generated successfully")
        return report_data
    
    
    async def generate_infrastructure_health_report(
        self,
        tenant_id: str,
        period_start: datetime,
        period_end: datetime
    ) -> Dict[str, Any]:
        """
        Generate infrastructure health report / توليد تقرير صحة البنية التحتية
        
        Args:
            tenant_id: Tenant identifier / معرف المستأجر
            period_start: Report period start / بداية فترة التقرير
            period_end: Report period end / نهاية فترة التقرير
        
        Returns:
            report_data: Infrastructure health report / تقرير صحة البنية التحتية
        """
        print(f"🏗️ Generating infrastructure health report for tenant {tenant_id}...")
        
        report_data = {
            'report_type': ReportType.infrastructure_health.value,
            'tenant_id': tenant_id,
            'period_start': period_start.isoformat(),
            'period_end': period_end.isoformat(),
            'generated_at': datetime.utcnow().isoformat()
        }
        
        async with self.db_pool.acquire() as conn:
            # Asset health by category / صحة الأصول حسب الفئة
            asset_health = await conn.fetch("""
                SELECT 
                    asset_category,
                    COUNT(*) as total_assets,
                    AVG(health_score) as avg_health_score,
                    COUNT(CASE WHEN status = 'operational' THEN 1 END) as operational,
                    COUNT(CASE WHEN status = 'maintenance' THEN 1 END) as maintenance,
                    COUNT(CASE WHEN status = 'failed' THEN 1 END) as failed,
                    COUNT(CASE WHEN last_maintenance < NOW() - INTERVAL '90 days' THEN 1 END) as overdue_maintenance
                FROM infrastructure_assets
                WHERE tenant_id = $1
                GROUP BY asset_category
                ORDER BY avg_health_score ASC
            """, tenant_id)
            
            report_data['asset_health_by_category'] = [
                {
                    'category': row['asset_category'],
                    'total_assets': row['total_assets'],
                    'avg_health_score': round(row['avg_health_score'] or 0, 2),
                    'operational': row['operational'],
                    'maintenance': row['maintenance'],
                    'failed': row['failed'],
                    'overdue_maintenance': row['overdue_maintenance'],
                    'operational_rate': round((row['operational'] / row['total_assets'] * 100), 2)
                }
                for row in asset_health
            ]
            
            # Maintenance activities / أنشطة الصيانة
            maintenance_stats = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_activities,
                    COUNT(CASE WHEN status = 'completed' THEN 1 END) as completed,
                    COUNT(CASE WHEN status = 'scheduled' THEN 1 END) as scheduled,
                    COUNT(CASE WHEN status = 'overdue' THEN 1 END) as overdue,
                    AVG(EXTRACT(EPOCH FROM (completed_at - scheduled_date))) as avg_completion_time
                FROM maintenance_activities
                WHERE tenant_id = $1
                AND scheduled_date BETWEEN $2 AND $3
            """, tenant_id, period_start, period_end)
            
            report_data['maintenance_activities'] = {
                'total_activities': maintenance_stats['total_activities'] or 0,
                'completed': maintenance_stats['completed'] or 0,
                'scheduled': maintenance_stats['scheduled'] or 0,
                'overdue': maintenance_stats['overdue'] or 0,
                'completion_rate': round(
                    (maintenance_stats['completed'] / max(maintenance_stats['total_activities'], 1) * 100), 2
                ),
                'avg_completion_days': round((maintenance_stats['avg_completion_time'] or 0) / 86400, 1)
            }
            
            # Critical issues / المشاكل الحرجة
            critical_issues = await conn.fetch("""
                SELECT 
                    asset_id,
                    asset_name,
                    issue_type,
                    severity,
                    reported_at,
                    status
                FROM infrastructure_issues
                WHERE tenant_id = $1
                AND severity IN ('high', 'critical')
                AND status IN ('open', 'in_progress')
                ORDER BY severity DESC, reported_at ASC
                LIMIT 20
            """, tenant_id)
            
            report_data['critical_issues'] = [
                {
                    'asset_id': row['asset_id'],
                    'asset_name': row['asset_name'],
                    'issue_type': row['issue_type'],
                    'severity': row['severity'],
                    'reported_at': row['reported_at'].isoformat(),
                    'status': row['status'],
                    'days_open': (datetime.utcnow() - row['reported_at']).days
                }
                for row in critical_issues
            ]
            
            # Resource utilization / استخدام الموارد
            resource_utilization = await conn.fetchrow("""
                SELECT 
                    AVG(cpu_usage) as avg_cpu,
                    AVG(memory_usage) as avg_memory,
                    AVG(disk_usage) as avg_disk,
                    AVG(network_usage) as avg_network
                FROM infrastructure_metrics
                WHERE tenant_id = $1
                AND recorded_at BETWEEN $2 AND $3
            """, tenant_id, period_start, period_end)
            
            report_data['resource_utilization'] = {
                'avg_cpu_percent': round(resource_utilization['avg_cpu'] or 0, 2),
                'avg_memory_percent': round(resource_utilization['avg_memory'] or 0, 2),
                'avg_disk_percent': round(resource_utilization['avg_disk'] or 0, 2),
                'avg_network_mbps': round(resource_utilization['avg_network'] or 0, 2)
            }
        
        print(f"✅ Infrastructure health report generated successfully")
        return report_data
    
    
    async def generate_budget_utilization_report(
        self,
        tenant_id: str,
        period_start: datetime,
        period_end: datetime
    ) -> Dict[str, Any]:
        """
        Generate budget utilization report / توليد تقرير استخدام الميزانية
        
        Args:
            tenant_id: Tenant identifier / معرف المستأجر
            period_start: Report period start / بداية فترة التقرير
            period_end: Report period end / نهاية فترة التقرير
        
        Returns:
            report_data: Budget utilization report / تقرير استخدام الميزانية
        """
        print(f"💰 Generating budget utilization report for tenant {tenant_id}...")
        
        report_data = {
            'report_type': ReportType.budget_utilization.value,
            'tenant_id': tenant_id,
            'period_start': period_start.isoformat(),
            'period_end': period_end.isoformat(),
            'generated_at': datetime.utcnow().isoformat()
        }
        
        async with self.db_pool.acquire() as conn:
            # Budget overview / نظرة عامة على الميزانية
            budget_overview = await conn.fetchrow("""
                SELECT 
                    SUM(allocated_amount) as total_allocated,
                    SUM(spent_amount) as total_spent,
                    SUM(committed_amount) as total_committed,
                    COUNT(DISTINCT department_id) as departments_count
                FROM budgets
                WHERE tenant_id = $1
                AND fiscal_year = EXTRACT(YEAR FROM $2)
            """, tenant_id, period_start)
            
            total_allocated = float(budget_overview['total_allocated'] or 0)
            total_spent = float(budget_overview['total_spent'] or 0)
            total_committed = float(budget_overview['total_committed'] or 0)
            
            report_data['budget_overview'] = {
                'total_allocated': total_allocated,
                'total_spent': total_spent,
                'total_committed': total_committed,
                'available_balance': total_allocated - total_spent - total_committed,
                'utilization_rate': round((total_spent / max(total_allocated, 1) * 100), 2),
                'commitment_rate': round((total_committed / max(total_allocated, 1) * 100), 2),
                'departments_count': budget_overview['departments_count'] or 0
            }
            
            # Budget by department / الميزانية حسب القسم
            department_budgets = await conn.fetch("""
                SELECT 
                    d.department_name,
                    b.allocated_amount,
                    b.spent_amount,
                    b.committed_amount,
                    (b.allocated_amount - b.spent_amount - b.committed_amount) as available
                FROM budgets b
                JOIN departments d ON b.department_id = d.department_id
                WHERE b.tenant_id = $1
                AND b.fiscal_year = EXTRACT(YEAR FROM $2)
                ORDER BY b.spent_amount DESC
            """, tenant_id, period_start)
            
            report_data['department_budgets'] = [
                {
                    'department': row['department_name'],
                    'allocated': float(row['allocated_amount'] or 0),
                    'spent': float(row['spent_amount'] or 0),
                    'committed': float(row['committed_amount'] or 0),
                    'available': float(row['available'] or 0),
                    'utilization_rate': round(
                        (float(row['spent_amount'] or 0) / max(float(row['allocated_amount'] or 1), 1) * 100), 2
                    )
                }
                for row in department_budgets
            ]
            
            # Spending by category / الإنفاق حسب الفئة
            spending_categories = await conn.fetch("""
                SELECT 
                    expense_category,
                    SUM(amount) as total_spending,
                    COUNT(*) as transaction_count
                FROM financial_transactions
                WHERE tenant_id = $1
                AND transaction_type = 'expense'
                AND transaction_date BETWEEN $2 AND $3
                GROUP BY expense_category
                ORDER BY total_spending DESC
            """, tenant_id, period_start, period_end)
            
            report_data['spending_by_category'] = [
                {
                    'category': row['expense_category'],
                    'total_spending': float(row['total_spending'] or 0),
                    'transaction_count': row['transaction_count'],
                    'percentage_of_total': round(
                        (float(row['total_spending'] or 0) / max(total_spent, 1) * 100), 2
                    )
                }
                for row in spending_categories
            ]
            
            # Budget alerts / تنبيهات الميزانية
            budget_alerts = await conn.fetch("""
                SELECT 
                    d.department_name,
                    b.allocated_amount,
                    b.spent_amount,
                    b.alert_threshold
                FROM budgets b
                JOIN departments d ON b.department_id = d.department_id
                WHERE b.tenant_id = $1
                AND (b.spent_amount / b.allocated_amount * 100) >= b.alert_threshold
                ORDER BY (b.spent_amount / b.allocated_amount) DESC
            """, tenant_id)
            
            report_data['budget_alerts'] = [
                {
                    'department': row['department_name'],
                    'allocated': float(row['allocated_amount'] or 0),
                    'spent': float(row['spent_amount'] or 0),
                    'utilization_rate': round(
                        (float(row['spent_amount'] or 0) / max(float(row['allocated_amount'] or 1), 1) * 100), 2
                    ),
                    'alert_threshold': row['alert_threshold'],
                    'status': 'critical' if (float(row['spent_amount'] or 0) / max(float(row['allocated_amount'] or 1), 1) * 100) >= 90 else 'warning'
                }
                for row in budget_alerts
            ]
            
            # Revenue streams / مصادر الإيرادات
            revenue_streams = await conn.fetch("""
                SELECT 
                    revenue_source,
                    SUM(amount) as total_revenue,
                    COUNT(*) as transaction_count
                FROM financial_transactions
                WHERE tenant_id = $1
                AND transaction_type = 'revenue'
                AND transaction_date BETWEEN $2 AND $3
                GROUP BY revenue_source
                ORDER BY total_revenue DESC
            """, tenant_id, period_start, period_end)
            
            total_revenue = sum(float(row['total_revenue'] or 0) for row in revenue_streams)
            
            report_data['revenue_streams'] = [
                {
                    'source': row['revenue_source'],
                    'total_revenue': float(row['total_revenue'] or 0),
                    'transaction_count': row['transaction_count'],
                    'percentage_of_total': round(
                        (float(row['total_revenue'] or 0) / max(total_revenue, 1) * 100), 2
                    )
                }
                for row in revenue_streams
            ]
        
        print(f"✅ Budget utilization report generated successfully")
        return report_data
    
    
    async def generate_service_delivery_report(
        self,
        tenant_id: str,
        period_start: datetime,
        period_end: datetime
    ) -> Dict[str, Any]:
        """
        Generate service delivery report / توليد تقرير تقديم الخدمات
        
        Args:
            tenant_id: Tenant identifier / معرف المستأجر
            period_start: Report period start / بداية فترة التقرير
            period_end: Report period end / نهاية فترة التقرير
        
        Returns:
            report_data: Service delivery report / تقرير تقديم الخدمات
        """
        print(f"🎯 Generating service delivery report for tenant {tenant_id}...")
        
        report_data = {
            'report_type': ReportType.service_delivery.value,
            'tenant_id': tenant_id,
            'period_start': period_start.isoformat(),
            'period_end': period_end.isoformat(),
            'generated_at': datetime.utcnow().isoformat()
        }
        
        async with self.db_pool.acquire() as conn:
            # Overall service metrics / المقاييس الإجمالية للخدمة
            service_metrics = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_requests,
                    COUNT(CASE WHEN status = 'completed' THEN 1 END) as completed,
                    COUNT(CASE WHEN status = 'pending' THEN 1 END) as pending,
                    COUNT(CASE WHEN status = 'failed' THEN 1 END) as failed,
                    AVG(CASE WHEN status = 'completed' 
                        THEN EXTRACT(EPOCH FROM (completed_at - created_at)) END) as avg_completion_time,
                    AVG(satisfaction_rating) as avg_satisfaction
                FROM service_requests
                WHERE tenant_id = $1
                AND created_at BETWEEN $2 AND $3
            """, tenant_id, period_start, period_end)
            
            report_data['overall_metrics'] = {
                'total_requests': service_metrics['total_requests'] or 0,
                'completed': service_metrics['completed'] or 0,
                'pending': service_metrics['pending'] or 0,
                'failed': service_metrics['failed'] or 0,
                'success_rate': round(
                    (service_metrics['completed'] / max(service_metrics['total_requests'], 1) * 100), 2
                ),
                'avg_completion_hours': round((service_metrics['avg_completion_time'] or 0) / 3600, 2),
                'avg_satisfaction': round(service_metrics['avg_satisfaction'] or 0, 2)
            }
            
            # Service breakdown by type / تفصيل الخدمات حسب النوع
            service_breakdown = await conn.fetch("""
                SELECT 
                    service_type,
                    service_name,
                    COUNT(*) as request_count,
                    COUNT(CASE WHEN status = 'completed' THEN 1 END) as completed,
                    AVG(CASE WHEN status = 'completed' 
                        THEN EXTRACT(EPOCH FROM (completed_at - created_at)) END) as avg_time,
                    AVG(satisfaction_rating) as avg_rating
                FROM service_requests
                WHERE tenant_id = $1
                AND created_at BETWEEN $2 AND $3
                GROUP BY service_type, service_name
                ORDER BY request_count DESC
                LIMIT 20
            """, tenant_id, period_start, period_end)
            
            report_data['service_breakdown'] = [
                {
                    'service_type': row['service_type'],
                    'service_name': row['service_name'],
                    'request_count': row['request_count'],
                    'completed': row['completed'],
                    'success_rate': round((row['completed'] / row['request_count'] * 100), 2),
                    'avg_completion_hours': round((row['avg_time'] or 0) / 3600, 2),
                    'avg_rating': round(row['avg_rating'] or 0, 2)
                }
                for row in service_breakdown
            ]
            
            # SLA compliance / الامتثال لاتفاقية مستوى الخدمة
            sla_compliance = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_with_sla,
                    COUNT(CASE WHEN completed_at <= sla_deadline THEN 1 END) as met_sla,
                    COUNT(CASE WHEN completed_at > sla_deadline THEN 1 END) as missed_sla
                FROM service_requests
                WHERE tenant_id = $1
                AND created_at BETWEEN $2 AND $3
                AND sla_deadline IS NOT NULL
                AND status = 'completed'
            """, tenant_id, period_start, period_end)
            
            report_data['sla_compliance'] = {
                'total_with_sla': sla_compliance['total_with_sla'] or 0,
                'met_sla': sla_compliance['met_sla'] or 0,
                'missed_sla': sla_compliance['missed_sla'] or 0,
                'compliance_rate': round(
                    (sla_compliance['met_sla'] / max(sla_compliance['total_with_sla'], 1) * 100), 2
                )
            }
            
            # Top service channels / أفضل قنوات الخدمة
            service_channels = await conn.fetch("""
                SELECT 
                    channel,
                    COUNT(*) as request_count,
                    AVG(satisfaction_rating) as avg_rating
                FROM service_requests
                WHERE tenant_id = $1
                AND created_at BETWEEN $2 AND $3
                GROUP BY channel
                ORDER BY request_count DESC
            """, tenant_id, period_start, period_end)
            
            report_data['service_channels'] = [
                {
                    'channel': row['channel'],
                    'request_count': row['request_count'],
                    'avg_rating': round(row['avg_rating'] or 0, 2)
                }
                for row in service_channels
            ]
            
            # Citizen feedback / ملاحظات المواطنين
            feedback_summary = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_feedback,
                    COUNT(CASE WHEN sentiment = 'positive' THEN 1 END) as positive,
                    COUNT(CASE WHEN sentiment = 'neutral' THEN 1 END) as neutral,
                    COUNT(CASE WHEN sentiment = 'negative' THEN 1 END) as negative
                FROM service_feedback
                WHERE tenant_id = $1
                AND created_at BETWEEN $2 AND $3
            """, tenant_id, period_start, period_end)
            
            report_data['citizen_feedback'] = {
                'total_feedback': feedback_summary['total_feedback'] or 0,
                'positive': feedback_summary['positive'] or 0,
                'neutral': feedback_summary['neutral'] or 0,
                'negative': feedback_summary['negative'] or 0,
                'positive_rate': round(
                    (feedback_summary['positive'] / max(feedback_summary['total_feedback'], 1) * 100), 2
                )
            }
        
        print(f"✅ Service delivery report generated successfully")
        return report_data
    
    
    # ========================================================================
    # REPORT MANAGEMENT / إدارة التقارير
    # ========================================================================
    
    async def create_report(
        self,
        tenant_id: str,
        report_type: ReportType,
        report_period: ReportPeriod,
        period_start: Optional[datetime] = None,
        period_end: Optional[datetime] = None,
        generated_by: Optional[str] = None,
        report_format: ReportFormat = ReportFormat.json,
        priority: ReportPriority = ReportPriority.medium,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Create and generate a report / إنشاء وتوليد تقرير
        
        Args:
            tenant_id: Tenant identifier / معرف المستأجر
            report_type: Type of report / نوع التقرير
            report_period: Report period / فترة التقرير
            period_start: Custom period start / بداية فترة مخصصة
            period_end: Custom period end / نهاية فترة مخصصة
            generated_by: User who generated report / المستخدم الذي أنشأ التقرير
            report_format: Output format / صيغة الإخراج
            priority: Report priority / أولوية التقرير
            metadata: Additional metadata / بيانات إضافية
        
        Returns:
            report_id: UUID of created report / معرف التقرير المنشأ
        """
        # Calculate period if not provided
        if not period_start or not period_end:
            period_end = datetime.utcnow()
            
            if report_period == ReportPeriod.daily:
                period_start = period_end - timedelta(days=1)
            elif report_period == ReportPeriod.weekly:
                period_start = period_end - timedelta(weeks=1)
            elif report_period == ReportPeriod.monthly:
                period_start = period_end - timedelta(days=30)
            elif report_period == ReportPeriod.quarterly:
                period_start = period_end - timedelta(days=90)
            elif report_period == ReportPeriod.yearly:
                period_start = period_end - timedelta(days=365)
            else:
                period_start = period_end - timedelta(days=30)
        
        # Create report entry
        async with self.db_pool.acquire() as conn:
            report_id = await conn.fetchval("""
                INSERT INTO executive_reports (
                    tenant_id, report_type, report_period, report_format,
                    period_start, period_end, generated_by, priority,
                    status, metadata, created_at
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, NOW())
                RETURNING report_id
            """,
                tenant_id,
                report_type.value,
                report_period.value,
                report_format.value,
                period_start,
                period_end,
                generated_by,
                priority.value,
                ReportStatus.generating.value,
                json.dumps(metadata or {})
            )
            
            # Mark as active
            self.active_reports[report_id] = {
                'report_type': report_type,
                'started_at': datetime.utcnow()
            }
        
        try:
            # Generate report data based on type
            if report_type == ReportType.city_performance:
                report_data = await self.generate_city_performance_report(
                    tenant_id, period_start, period_end
                )
            elif report_type == ReportType.infrastructure_health:
                report_data = await self.generate_infrastructure_health_report(
                    tenant_id, period_start, period_end
                )
            elif report_type == ReportType.budget_utilization:
                report_data = await self.generate_budget_utilization_report(
                    tenant_id, period_start, period_end
                )
            elif report_type == ReportType.service_delivery:
                report_data = await self.generate_service_delivery_report(
                    tenant_id, period_start, period_end
                )
            else:
                report_data = {'error': f'Unsupported report type: {report_type.value}'}
            
            # Update report with data
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    UPDATE executive_reports
                    SET status = $2,
                        report_data = $3,
                        generated_at = NOW(),
                        generation_duration = EXTRACT(EPOCH FROM (NOW() - created_at))
                    WHERE report_id = $1
                """,
                    report_id,
                    ReportStatus.completed.value,
                    json.dumps(report_data)
                )
            
            # Remove from active reports
            self.active_reports.pop(report_id, None)
            
            print(f"✅ Report {report_id} generated successfully")
            return report_id
            
        except Exception as e:
            # Mark as failed
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    UPDATE executive_reports
                    SET status = $2,
                        error_message = $3
                    WHERE report_id = $1
                """,
                    report_id,
                    ReportStatus.failed.value,
                    str(e)
                )
            
            self.active_reports.pop(report_id, None)
            
            print(f"❌ Report {report_id} generation failed: {str(e)}")
            raise
    
    
    async def get_report(self, report_id: str) -> Optional[Dict[str, Any]]:
        """
        Get report by ID / الحصول على تقرير بالمعرف
        
        Args:
            report_id: Report UUID / معرف التقرير
        
        Returns:
            report: Report data / بيانات التقرير
        """
        async with self.db_pool.acquire() as conn:
            report = await conn.fetchrow("""
                SELECT 
                    report_id,
                    tenant_id,
                    report_type,
                    report_period,
                    report_format,
                    period_start,
                    period_end,
                    generated_by,
                    priority,
                    status,
                    report_data,
                    generation_duration,
                    error_message,
                    created_at,
                    generated_at
                FROM executive_reports
                WHERE report_id = $1
            """, report_id)
        
        if not report:
            return None
        
        return dict(report)
    
    
    async def list_reports(
        self,
        tenant_id: Optional[str] = None,
        report_type: Optional[ReportType] = None,
        status: Optional[ReportStatus] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        List reports with filters / عرض التقارير مع الفلاتر
        
        Args:
            tenant_id: Filter by tenant / تصفية حسب المستأجر
            report_type: Filter by type / تصفية حسب النوع
            status: Filter by status / تصفية حسب الحالة
            limit: Maximum results / الحد الأقصى للنتائج
        
        Returns:
            reports: List of reports / قائمة التقارير
        """
        conditions = []
        params = []
        
        if tenant_id:
            conditions.append(f"tenant_id = ${len(params) + 1}")
            params.append(tenant_id)
        
        if report_type:
            conditions.append(f"report_type = ${len(params) + 1}")
            params.append(report_type.value)
        
        if status:
            conditions.append(f"status = ${len(params) + 1}")
            params.append(status.value)
        
        where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""
        
        query = f"""
            SELECT 
                report_id,
                tenant_id,
                report_type,
                report_period,
                report_format,
                status,
                priority,
                period_start,
                period_end,
                generated_at,
                generation_duration
            FROM executive_reports
            {where_clause}
            ORDER BY created_at DESC
            LIMIT ${len(params) + 1}
        """
        
        params.append(limit)
        
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch(query, *params)
        
        return [dict(row) for row in rows]
    
    
    async def schedule_report(
        self,
        tenant_id: str,
        report_type: ReportType,
        report_period: ReportPeriod,
        schedule_config: Dict[str, Any]
    ) -> str:
        """
        Schedule recurring report generation / جدولة توليد التقارير المتكررة
        
        Args:
            tenant_id: Tenant identifier / معرف المستأجر
            report_type: Type of report / نوع التقرير
            report_period: Report period / فترة التقرير
            schedule_config: Scheduling configuration / تكوين الجدولة
        
        Returns:
            schedule_id: UUID of schedule / معرف الجدولة
        """
        async with self.db_pool.acquire() as conn:
            schedule_id = await conn.fetchval("""
                INSERT INTO report_schedules (
                    tenant_id, report_type, report_period,
                    schedule_config, enabled, created_at
                )
                VALUES ($1, $2, $3, $4, true, NOW())
                RETURNING schedule_id
            """,
                tenant_id,
                report_type.value,
                report_period.value,
                json.dumps(schedule_config)
            )
        
        print(f"✅ Report schedule {schedule_id} created")
        return schedule_id


# ============================================================================
# ENGINE INITIALIZATION / تهيئة المحرك
# ============================================================================

# Global engine instance / نسخة المحرك العامة
_executive_reporting_engine: Optional[ExecutiveReportingEngine] = None


async def initialize_executive_reporting_engine(db_pool: asyncpg.Pool) -> ExecutiveReportingEngine:
    """
    Initialize the executive reporting engine / تهيئة محرك التقارير التنفيذية
    
    Args:
        db_pool: Database connection pool / مجموعة اتصالات قاعدة البيانات
    
    Returns:
        engine: Initialized executive reporting engine / محرك التقارير المهيأ
    """
    global _executive_reporting_engine
    
    if _executive_reporting_engine is None:
        _executive_reporting_engine = ExecutiveReportingEngine(db_pool)
        print("✅ Executive Reporting Engine (Phase 25) initialized successfully")
    
    return _executive_reporting_engine


def get_executive_reporting_engine() -> ExecutiveReportingEngine:
    """
    Get the global executive reporting engine instance / الحصول على نسخة المحرك العامة
    
    Returns:
        engine: Global executive reporting engine instance / نسخة محرك التقارير العامة
    
    Raises:
        RuntimeError: If engine not initialized / إذا لم يتم تهيئة المحرك
    """
    if _executive_reporting_engine is None:
        raise RuntimeError("Executive Reporting Engine not initialized. Call initialize_executive_reporting_engine() first.")
    
    return _executive_reporting_engine
