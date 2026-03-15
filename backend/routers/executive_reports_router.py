"""
Executive Reports Router - Phase 25
====================================
موجه التقارير التنفيذية - المرحلة 25

Purpose / الهدف:
--------------
REST API endpoints for executive report generation, management, and export
نقاط نهاية API REST لتوليد وإدارة وتصدير التقارير التنفيذية

Endpoints / نقاط النهاية:
------------------------
✓ GET  /reports              - List reports / عرض التقارير
✓ POST /reports/generate     - Generate new report / توليد تقرير جديد
✓ GET  /reports/{report_id}  - Get specific report / الحصول على تقرير محدد
✓ DELETE /reports/{report_id} - Delete report / حذف تقرير
✓ POST /reports/{report_id}/export - Export report / تصدير تقرير
✓ GET  /reports/{report_id}/insights - Get report insights / الحصول على رؤى التقرير
✓ GET  /schedules            - List schedules / عرض الجداول
✓ POST /schedules            - Create schedule / إنشاء جدولة
✓ PUT  /schedules/{schedule_id} - Update schedule / تحديث جدولة
✓ DELETE /schedules/{schedule_id} - Delete schedule / حذف جدولة
✓ GET  /templates            - List templates / عرض القوالب
✓ POST /templates            - Create template / إنشاء قالب
✓ GET  /dashboard            - Get dashboard data / الحصول على بيانات لوحة المعلومات

Author: Digital Brain Team
Date: Phase 25 Implementation
"""

from fastapi import APIRouter, HTTPException, Query, UploadFile, File
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import asyncpg

from executive_reporting_engine import (
    get_executive_reporting_engine,
    ReportType,
    ReportPeriod,
    ReportStatus,
    ReportFormat,
    ReportPriority
)


# ============================================================================
# ROUTER CONFIGURATION / تكوين الموجه
# ============================================================================

router = APIRouter(
    prefix="/api/v1/reports",
    tags=["Executive Reporting"],
    responses={
        404: {"description": "Resource not found / المورد غير موجود"},
        500: {"description": "Internal server error / خطأ داخلي في الخادم"}
    }
)


# ============================================================================
# PYDANTIC MODELS / نماذج Pydantic
# ============================================================================

class GenerateReportRequest(BaseModel):
    """طلب توليد تقرير / Generate report request"""
    tenant_id: str = Field(..., description="Tenant identifier / معرف المستأجر")
    report_type: str = Field(..., description="Report type / نوع التقرير")
    report_period: str = Field(..., description="Report period / فترة التقرير")
    period_start: Optional[datetime] = Field(None, description="Custom period start / بداية فترة مخصصة")
    period_end: Optional[datetime] = Field(None, description="Custom period end / نهاية فترة مخصصة")
    report_format: Optional[str] = Field("json", description="Report format / صيغة التقرير")
    priority: Optional[str] = Field("medium", description="Report priority / أولوية التقرير")
    generated_by: Optional[str] = Field(None, description="User generating report / المستخدم المولد للتقرير")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional metadata / بيانات إضافية")
    
    @validator('report_type')
    def validate_report_type(cls, v):
        valid_types = [t.value for t in ReportType]
        if v not in valid_types:
            raise ValueError(f"Invalid report_type. Must be one of: {', '.join(valid_types)}")
        return v
    
    @validator('report_period')
    def validate_report_period(cls, v):
        valid_periods = [p.value for p in ReportPeriod]
        if v not in valid_periods:
            raise ValueError(f"Invalid report_period. Must be one of: {', '.join(valid_periods)}")
        return v
    
    @validator('report_format')
    def validate_report_format(cls, v):
        if v:
            valid_formats = [f.value for f in ReportFormat]
            if v not in valid_formats:
                raise ValueError(f"Invalid report_format. Must be one of: {', '.join(valid_formats)}")
        return v
    
    @validator('priority')
    def validate_priority(cls, v):
        if v:
            valid_priorities = [p.value for p in ReportPriority]
            if v not in valid_priorities:
                raise ValueError(f"Invalid priority. Must be one of: {', '.join(valid_priorities)}")
        return v


class CreateScheduleRequest(BaseModel):
    """طلب إنشاء جدولة / Create schedule request"""
    tenant_id: str = Field(..., description="Tenant identifier / معرف المستأجر")
    report_type: str = Field(..., description="Report type / نوع التقرير")
    report_period: str = Field(..., description="Report period / فترة التقرير")
    report_format: Optional[str] = Field("json", description="Report format / صيغة التقرير")
    schedule_config: Dict[str, Any] = Field(..., description="Schedule configuration / تكوين الجدولة")
    email_recipients: Optional[List[str]] = Field(None, description="Email recipients / مستلمو البريد الإلكتروني")
    enabled: Optional[bool] = Field(True, description="Enable schedule / تفعيل الجدولة")
    
    @validator('report_type')
    def validate_report_type(cls, v):
        valid_types = [t.value for t in ReportType]
        if v not in valid_types:
            raise ValueError(f"Invalid report_type. Must be one of: {', '.join(valid_types)}")
        return v


class UpdateScheduleRequest(BaseModel):
    """طلب تحديث جدولة / Update schedule request"""
    schedule_config: Optional[Dict[str, Any]] = Field(None, description="Schedule configuration / تكوين الجدولة")
    email_recipients: Optional[List[str]] = Field(None, description="Email recipients / مستلمو البريد الإلكتروني")
    enabled: Optional[bool] = Field(None, description="Enable/disable schedule / تفعيل/تعطيل الجدولة")


class ExportReportRequest(BaseModel):
    """طلب تصدير تقرير / Export report request"""
    export_format: str = Field(..., description="Export format / صيغة التصدير")
    include_insights: Optional[bool] = Field(True, description="Include insights / تضمين الرؤى")
    exported_by: Optional[str] = Field(None, description="User exporting / المستخدم المصدِّر")
    
    @validator('export_format')
    def validate_export_format(cls, v):
        valid_formats = [f.value for f in ReportFormat]
        if v not in valid_formats:
            raise ValueError(f"Invalid export_format. Must be one of: {', '.join(valid_formats)}")
        return v


class CreateTemplateRequest(BaseModel):
    """طلب إنشاء قالب / Create template request"""
    tenant_id: Optional[str] = Field(None, description="Tenant identifier / معرف المستأجر")
    template_name: str = Field(..., description="Template name / اسم القالب")
    report_type: str = Field(..., description="Report type / نوع التقرير")
    template_structure: Dict[str, Any] = Field(..., description="Template structure / هيكل القالب")
    styling_config: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Styling configuration / تكوين التنسيق")
    is_default: Optional[bool] = Field(False, description="Set as default / تعيين كافتراضي")
    description: Optional[str] = Field(None, description="Template description / وصف القالب")


# ============================================================================
# ENDPOINTS / نقاط النهاية
# ============================================================================

@router.get(
    "",
    summary="List Reports | عرض التقارير",
    description="""
    List executive reports with filtering options.
    عرض التقارير التنفيذية مع خيارات التصفية.
    
    Filters:
    - Tenant / المستأجر
    - Report type / نوع التقرير
    - Status / الحالة
    - Date range / نطاق التاريخ
    
    Returns paginated list of reports.
    يعيد قائمة مقسمة من التقارير.
    """
)
async def list_reports(
    tenant_id: Optional[str] = Query(None, description="Filter by tenant / تصفية حسب المستأجر"),
    report_type: Optional[str] = Query(None, description="Filter by type / تصفية حسب النوع"),
    status: Optional[str] = Query(None, description="Filter by status / تصفية حسب الحالة"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum results / الحد الأقصى للنتائج")
):
    """
    List executive reports / عرض التقارير التنفيذية
    """
    try:
        engine = get_executive_reporting_engine()
        
        # Validate enums
        report_type_enum = ReportType(report_type) if report_type else None
        status_enum = ReportStatus(status) if status else None
        
        # Get reports
        reports = await engine.list_reports(
            tenant_id=tenant_id,
            report_type=report_type_enum,
            status=status_enum,
            limit=limit
        )
        
        return {
            'status': 'success',
            'data': {
                'reports': reports,
                'total_count': len(reports),
                'filters': {
                    'tenant_id': tenant_id,
                    'report_type': report_type,
                    'status': status,
                    'limit': limit
                }
            },
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list reports: {str(e)}")


@router.post(
    "/generate",
    summary="Generate Report | توليد تقرير",
    description="""
    Generate a new executive report.
    توليد تقرير تنفيذي جديد.
    
    Report Types:
    - City Performance / أداء المدينة
    - Infrastructure Health / صحة البنية التحتية
    - Budget Utilization / استخدام الميزانية
    - Service Delivery / تقديم الخدمات
    
    The report generation is asynchronous. Check status using GET /reports/{report_id}.
    توليد التقرير غير متزامن. تحقق من الحالة باستخدام GET /reports/{report_id}.
    """
)
async def generate_report(request: GenerateReportRequest):
    """
    Generate new executive report / توليد تقرير تنفيذي جديد
    """
    try:
        engine = get_executive_reporting_engine()
        
        # Generate report
        report_id = await engine.create_report(
            tenant_id=request.tenant_id,
            report_type=ReportType(request.report_type),
            report_period=ReportPeriod(request.report_period),
            period_start=request.period_start,
            period_end=request.period_end,
            generated_by=request.generated_by,
            report_format=ReportFormat(request.report_format),
            priority=ReportPriority(request.priority),
            metadata=request.metadata
        )
        
        return {
            'status': 'success',
            'data': {
                'report_id': report_id,
                'message': 'Report generation started',
                'report_type': request.report_type,
                'report_period': request.report_period
            },
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate report: {str(e)}")


@router.get(
    "/{report_id}",
    summary="Get Report | الحصول على تقرير",
    description="""
    Get specific report by ID.
    الحصول على تقرير محدد بالمعرف.
    
    Returns:
    - Report metadata / بيانات التقرير الوصفية
    - Report data / بيانات التقرير
    - Generation status / حالة التوليد
    - Access statistics / إحصائيات الوصول
    """
)
async def get_report(report_id: str):
    """
    Get report by ID / الحصول على تقرير بالمعرف
    """
    try:
        engine = get_executive_reporting_engine()
        
        # Get report
        report = await engine.get_report(report_id)
        
        if not report:
            raise HTTPException(status_code=404, detail=f"Report {report_id} not found")
        
        # Log access
        async with engine.db_pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO report_access_log (report_id, accessed_by, access_type)
                VALUES ($1, $2, $3)
            """, report_id, 'api_user', 'view')
        
        return {
            'status': 'success',
            'data': report,
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get report: {str(e)}")


@router.delete(
    "/{report_id}",
    summary="Delete Report | حذف تقرير",
    description="""
    Delete a specific report.
    حذف تقرير محدد.
    
    This will permanently delete the report and all associated data.
    سيتم حذف التقرير وجميع البيانات المرتبطة نهائياً.
    """
)
async def delete_report(report_id: str):
    """
    Delete report / حذف تقرير
    """
    try:
        engine = get_executive_reporting_engine()
        
        async with engine.db_pool.acquire() as conn:
            # Check if report exists
            exists = await conn.fetchval(
                "SELECT EXISTS(SELECT 1 FROM executive_reports WHERE report_id = $1)",
                report_id
            )
            
            if not exists:
                raise HTTPException(status_code=404, detail=f"Report {report_id} not found")
            
            # Delete report
            await conn.execute(
                "DELETE FROM executive_reports WHERE report_id = $1",
                report_id
            )
        
        return {
            'status': 'success',
            'message': f'Report {report_id} deleted successfully',
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete report: {str(e)}")


@router.post(
    "/{report_id}/export",
    summary="Export Report | تصدير تقرير",
    description="""
    Export report in specified format.
    تصدير التقرير بالصيغة المحددة.
    
    Supported formats:
    - PDF (requires template)
    - Excel (XLSX)
    - JSON (raw data)
    - CSV (tabular data)
    
    Returns export information and download URL.
    يعيد معلومات التصدير ورابط التنزيل.
    """
)
async def export_report(report_id: str, request: ExportReportRequest):
    """
    Export report in specified format / تصدير التقرير بالصيغة المحددة
    """
    try:
        engine = get_executive_reporting_engine()
        
        # Get report
        report = await engine.get_report(report_id)
        
        if not report:
            raise HTTPException(status_code=404, detail=f"Report {report_id} not found")
        
        # Create export entry
        async with engine.db_pool.acquire() as conn:
            export_id = await conn.fetchval("""
                INSERT INTO report_exports (
                    report_id, export_format, exported_by, export_status
                )
                VALUES ($1, $2, $3, 'pending')
                RETURNING export_id
            """, report_id, request.export_format, request.exported_by)
            
            # Log access
            await conn.execute("""
                INSERT INTO report_access_log (report_id, accessed_by, access_type)
                VALUES ($1, $2, $3)
            """, report_id, request.exported_by or 'api_user', 'export')
        
        # In production, this would trigger actual file generation
        # For now, return export information
        
        return {
            'status': 'success',
            'data': {
                'export_id': export_id,
                'report_id': report_id,
                'export_format': request.export_format,
                'export_status': 'pending',
                'message': 'Export started, check status using export_id'
            },
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to export report: {str(e)}")


@router.get(
    "/{report_id}/insights",
    summary="Get Report Insights | الحصول على رؤى التقرير",
    description="""
    Get AI-generated insights from report data.
    الحصول على الرؤى المُنشأة بالذكاء الاصطناعي من بيانات التقرير.
    
    Returns:
    - Trend analysis / تحليل الاتجاهات
    - Anomaly detection / كشف الشذوذات
    - Recommendations / التوصيات
    - Risk alerts / تنبيهات المخاطر
    """
)
async def get_report_insights(report_id: str):
    """
    Get report insights / الحصول على رؤى التقرير
    """
    try:
        engine = get_executive_reporting_engine()
        
        async with engine.db_pool.acquire() as conn:
            # Check if report exists
            exists = await conn.fetchval(
                "SELECT EXISTS(SELECT 1 FROM executive_reports WHERE report_id = $1)",
                report_id
            )
            
            if not exists:
                raise HTTPException(status_code=404, detail=f"Report {report_id} not found")
            
            # Get insights
            insights = await conn.fetch("""
                SELECT 
                    insight_id,
                    insight_type,
                    insight_category,
                    title,
                    description,
                    impact_level,
                    confidence_score,
                    action_required,
                    action_taken,
                    created_at
                FROM report_insights
                WHERE report_id = $1
                ORDER BY 
                    CASE impact_level
                        WHEN 'critical' THEN 1
                        WHEN 'high' THEN 2
                        WHEN 'medium' THEN 3
                        WHEN 'low' THEN 4
                    END,
                    confidence_score DESC
            """, report_id)
        
        insights_list = [dict(row) for row in insights]
        
        return {
            'status': 'success',
            'data': {
                'report_id': report_id,
                'insights': insights_list,
                'insights_count': len(insights_list)
            },
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get insights: {str(e)}")


@router.get(
    "/schedules/list",
    summary="List Schedules | عرض الجداول",
    description="""
    List all report schedules.
    عرض جميع جداول التقارير.
    
    Returns:
    - Active schedules / الجداول النشطة
    - Schedule configuration / تكوين الجدولة
    - Execution history / سجل التنفيذ
    - Next run times / أوقات التشغيل التالية
    """
)
async def list_schedules(
    tenant_id: Optional[str] = Query(None, description="Filter by tenant / تصفية حسب المستأجر"),
    enabled: Optional[bool] = Query(None, description="Filter by enabled status / تصفية حسب الحالة")
):
    """
    List report schedules / عرض جداول التقارير
    """
    try:
        engine = get_executive_reporting_engine()
        
        conditions = []
        params = []
        
        if tenant_id:
            conditions.append(f"tenant_id = ${len(params) + 1}")
            params.append(tenant_id)
        
        if enabled is not None:
            conditions.append(f"enabled = ${len(params) + 1}")
            params.append(enabled)
        
        where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""
        
        async with engine.db_pool.acquire() as conn:
            schedules = await conn.fetch(f"""
                SELECT 
                    schedule_id,
                    tenant_id,
                    report_type,
                    report_period,
                    report_format,
                    enabled,
                    last_run_at,
                    next_run_at,
                    total_executions,
                    successful_executions,
                    failed_executions,
                    created_at,
                    created_by
                FROM report_schedules
                {where_clause}
                ORDER BY next_run_at ASC
            """, *params)
        
        schedules_list = [dict(row) for row in schedules]
        
        return {
            'status': 'success',
            'data': {
                'schedules': schedules_list,
                'total_count': len(schedules_list)
            },
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list schedules: {str(e)}")


@router.post(
    "/schedules/create",
    summary="Create Schedule | إنشاء جدولة",
    description="""
    Create a new report schedule.
    إنشاء جدولة تقرير جديدة.
    
    Schedule Types:
    - Daily (specific time)
    - Weekly (day and time)
    - Monthly (date and time)
    
    Reports will be generated automatically according to schedule.
    سيتم توليد التقارير تلقائياً وفقاً للجدولة.
    """
)
async def create_schedule(request: CreateScheduleRequest):
    """
    Create report schedule / إنشاء جدولة تقرير
    """
    try:
        engine = get_executive_reporting_engine()
        
        # Create schedule
        schedule_id = await engine.schedule_report(
            tenant_id=request.tenant_id,
            report_type=ReportType(request.report_type),
            report_period=ReportPeriod(request.report_period),
            schedule_config=request.schedule_config
        )
        
        # Update email recipients if provided
        if request.email_recipients:
            async with engine.db_pool.acquire() as conn:
                await conn.execute("""
                    UPDATE report_schedules
                    SET email_recipients = $2
                    WHERE schedule_id = $1
                """, schedule_id, request.email_recipients)
        
        return {
            'status': 'success',
            'data': {
                'schedule_id': schedule_id,
                'message': 'Schedule created successfully',
                'report_type': request.report_type,
                'report_period': request.report_period
            },
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create schedule: {str(e)}")


@router.put(
    "/schedules/{schedule_id}",
    summary="Update Schedule | تحديث جدولة",
    description="""
    Update an existing report schedule.
    تحديث جدولة تقرير موجودة.
    
    Can update:
    - Schedule configuration / تكوين الجدولة
    - Email recipients / مستلمو البريد الإلكتروني
    - Enable/disable status / حالة التفعيل/التعطيل
    """
)
async def update_schedule(schedule_id: str, request: UpdateScheduleRequest):
    """
    Update report schedule / تحديث جدولة تقرير
    """
    try:
        engine = get_executive_reporting_engine()
        
        updates = []
        params = [schedule_id]
        
        if request.schedule_config is not None:
            params.append(json.dumps(request.schedule_config))
            updates.append(f"schedule_config = ${len(params)}")
        
        if request.email_recipients is not None:
            params.append(request.email_recipients)
            updates.append(f"email_recipients = ${len(params)}")
        
        if request.enabled is not None:
            params.append(request.enabled)
            updates.append(f"enabled = ${len(params)}")
        
        if not updates:
            raise HTTPException(status_code=400, detail="No updates provided")
        
        updates.append(f"updated_at = NOW()")
        
        async with engine.db_pool.acquire() as conn:
            # Check if schedule exists
            exists = await conn.fetchval(
                "SELECT EXISTS(SELECT 1 FROM report_schedules WHERE schedule_id = $1)",
                schedule_id
            )
            
            if not exists:
                raise HTTPException(status_code=404, detail=f"Schedule {schedule_id} not found")
            
            # Update schedule
            await conn.execute(
                f"UPDATE report_schedules SET {', '.join(updates)} WHERE schedule_id = $1",
                *params
            )
        
        return {
            'status': 'success',
            'message': f'Schedule {schedule_id} updated successfully',
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update schedule: {str(e)}")


@router.delete(
    "/schedules/{schedule_id}",
    summary="Delete Schedule | حذف جدولة",
    description="""
    Delete a report schedule.
    حذف جدولة تقرير.
    
    This will stop automatic report generation for this schedule.
    سيتم إيقاف توليد التقارير التلقائي لهذه الجدولة.
    """
)
async def delete_schedule(schedule_id: str):
    """
    Delete report schedule / حذف جدولة تقرير
    """
    try:
        engine = get_executive_reporting_engine()
        
        async with engine.db_pool.acquire() as conn:
            # Check if schedule exists
            exists = await conn.fetchval(
                "SELECT EXISTS(SELECT 1 FROM report_schedules WHERE schedule_id = $1)",
                schedule_id
            )
            
            if not exists:
                raise HTTPException(status_code=404, detail=f"Schedule {schedule_id} not found")
            
            # Delete schedule
            await conn.execute(
                "DELETE FROM report_schedules WHERE schedule_id = $1",
                schedule_id
            )
        
        return {
            'status': 'success',
            'message': f'Schedule {schedule_id} deleted successfully',
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete schedule: {str(e)}")


@router.get(
    "/templates/list",
    summary="List Templates | عرض القوالب",
    description="""
    List all report templates.
    عرض جميع قوالب التقارير.
    
    Returns:
    - Template details / تفاصيل القالب
    - Template structure / هيكل القالب
    - Usage statistics / إحصائيات الاستخدام
    """
)
async def list_templates(
    tenant_id: Optional[str] = Query(None, description="Filter by tenant / تصفية حسب المستأجر"),
    report_type: Optional[str] = Query(None, description="Filter by report type / تصفية حسب نوع التقرير"),
    is_active: Optional[bool] = Query(None, description="Filter by active status / تصفية حسب الحالة النشطة")
):
    """
    List report templates / عرض قوالب التقارير
    """
    try:
        engine = get_executive_reporting_engine()
        
        conditions = []
        params = []
        
        if tenant_id:
            conditions.append(f"tenant_id = ${len(params) + 1}")
            params.append(tenant_id)
        
        if report_type:
            conditions.append(f"report_type = ${len(params) + 1}")
            params.append(report_type)
        
        if is_active is not None:
            conditions.append(f"is_active = ${len(params) + 1}")
            params.append(is_active)
        
        where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""
        
        async with engine.db_pool.acquire() as conn:
            templates = await conn.fetch(f"""
                SELECT 
                    template_id,
                    tenant_id,
                    template_name,
                    report_type,
                    template_version,
                    is_active,
                    is_default,
                    usage_count,
                    last_used_at,
                    description,
                    created_at,
                    created_by
                FROM report_templates
                {where_clause}
                ORDER BY is_default DESC, usage_count DESC
            """, *params)
        
        templates_list = [dict(row) for row in templates]
        
        return {
            'status': 'success',
            'data': {
                'templates': templates_list,
                'total_count': len(templates_list)
            },
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list templates: {str(e)}")


@router.post(
    "/templates/create",
    summary="Create Template | إنشاء قالب",
    description="""
    Create a new report template.
    إنشاء قالب تقرير جديد.
    
    Templates define:
    - Report structure / هيكل التقرير
    - Styling configuration / تكوين التنسيق
    - Required/optional fields / الحقول المطلوبة/الاختيارية
    """
)
async def create_template(request: CreateTemplateRequest):
    """
    Create report template / إنشاء قالب تقرير
    """
    try:
        engine = get_executive_reporting_engine()
        
        async with engine.db_pool.acquire() as conn:
            template_id = await conn.fetchval("""
                INSERT INTO report_templates (
                    tenant_id, template_name, report_type, template_structure,
                    styling_config, is_default, description
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7)
                RETURNING template_id
            """,
                request.tenant_id,
                request.template_name,
                request.report_type,
                json.dumps(request.template_structure),
                json.dumps(request.styling_config),
                request.is_default,
                request.description
            )
        
        return {
            'status': 'success',
            'data': {
                'template_id': template_id,
                'message': 'Template created successfully',
                'template_name': request.template_name
            },
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create template: {str(e)}")


@router.get(
    "/dashboard",
    summary="Get Dashboard Data | الحصول على بيانات لوحة المعلومات",
    description="""
    Get executive reporting dashboard data.
    الحصول على بيانات لوحة معلومات التقارير التنفيذية.
    
    Returns:
    - Report statistics / إحصائيات التقارير
    - Schedule information / معلومات الجدولة
    - Recent activity / النشاط الحديث
    - Performance metrics / مقاييس الأداء
    """
)
async def get_dashboard():
    """
    Get dashboard data / الحصول على بيانات لوحة المعلومات
    """
    try:
        engine = get_executive_reporting_engine()
        
        async with engine.db_pool.acquire() as conn:
            dashboard_data = await conn.fetchrow("SELECT * FROM v_reports_dashboard")
            
            # Get recent reports
            recent_reports = await conn.fetch("""
                SELECT * FROM v_recent_reports LIMIT 10
            """)
            
            # Get performance metrics
            performance = await conn.fetch("""
                SELECT * FROM v_report_performance LIMIT 10
            """)
        
        return {
            'status': 'success',
            'data': {
                'overview': dict(dashboard_data),
                'recent_reports': [dict(row) for row in recent_reports],
                'performance_metrics': [dict(row) for row in performance]
            },
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get dashboard: {str(e)}")


@router.get(
    "/ping",
    summary="Ping Reporting Engine | فحص محرك التقارير",
    description="Quick health check for executive reporting engine / فحص سريع لمحرك التقارير التنفيذية"
)
async def ping_reporting_engine():
    """
    Quick health check / فحص سريع
    """
    try:
        engine = get_executive_reporting_engine()
        
        return {
            'status': 'healthy',
            'message': 'Executive Reporting Engine is operational',
            'engine_initialized': True,
            'active_reports': len(engine.active_reports),
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except RuntimeError as e:
        return {
            'status': 'not_initialized',
            'message': str(e),
            'engine_initialized': False,
            'timestamp': datetime.utcnow().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")
