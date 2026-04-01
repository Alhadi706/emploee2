"""
Policy Memory Router — PHASE POLICY-MEM
=========================================

REST API for institutional procedure and policy memory.

Endpoints:
  Admin (policy_admin role required):
    POST   /api/v1/policy/                  — create policy
    POST   /api/v1/policy/{id}/activate     — activate a draft
    PUT    /api/v1/policy/{id}              — update active policy
    POST   /api/v1/policy/{id}/archive      — archive a policy
    GET    /api/v1/policy/                  — list all active policies
    GET    /api/v1/policy/{topic}/history   — version history for a topic

  Admin reporting:
    GET    /api/v1/policy/report/usage      — usage report by date range
    GET    /api/v1/policy/report/gaps       — unanswered / gap questions
    POST   /api/v1/policy/report/aggregate  — manually trigger daily aggregation

  Brain (internal — also callable from admin UI):
    POST   /api/v1/policy/search            — search active policies by question

Role enforcement:
  All write operations require X-Policy-Role: policy_admin header.
  Read/search operations are open to any authenticated tenant.
"""

import logging
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Header, HTTPException, Query, Request
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/policy",
    tags=["policy_memory", "institutional"],
)


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

class PolicyCreateRequest(BaseModel):
    tenant_id: str                  = Field(..., min_length=1)
    topic: str                      = Field(..., min_length=1, description="Unique key: 'ترخيص_محل_تجاري'")
    title: str                      = Field(..., min_length=1)
    canonical_answer: str           = Field(..., min_length=10)
    department: Optional[str]       = None
    unit: Optional[str]             = None
    required_documents: List[str]   = Field(default_factory=list)
    workflow_steps: List[Dict[str, Any]] = Field(default_factory=list)
    conditions: Dict[str, Any]      = Field(default_factory=dict)
    keywords: List[str]             = Field(default_factory=list)
    trigger_patterns: List[str]     = Field(default_factory=list)
    approved_by: str                = Field(..., min_length=1)
    effective_from: Optional[datetime] = None
    effective_until: Optional[datetime] = None
    change_reason: str              = Field(default="إنشاء أولي")
    activate_immediately: bool      = Field(default=False)


class PolicyUpdateRequest(BaseModel):
    approved_by: str                = Field(..., min_length=1)
    change_reason: str              = Field(..., min_length=5)
    canonical_answer: Optional[str] = None
    title: Optional[str]            = None
    required_documents: Optional[List[str]] = None
    workflow_steps: Optional[List[Dict[str, Any]]] = None
    conditions: Optional[Dict[str, Any]] = None
    keywords: Optional[List[str]]   = None
    trigger_patterns: Optional[List[str]] = None
    effective_from: Optional[datetime] = None
    effective_until: Optional[datetime] = None


class PolicySearchRequest(BaseModel):
    tenant_id: str                  = Field(..., min_length=1)
    question: str                   = Field(..., min_length=3)
    min_confidence: float           = Field(default=0.75, ge=0.0, le=1.0)


class PolicyActivateRequest(BaseModel):
    change_reason: str              = Field(..., min_length=5)


class PolicyArchiveRequest(BaseModel):
    change_reason: str              = Field(..., min_length=5)


# ---------------------------------------------------------------------------
# Role guard helper
# ---------------------------------------------------------------------------

def _require_admin(x_policy_role: Optional[str]) -> None:
    """Raise 403 if caller is not policy_admin."""
    if x_policy_role != "policy_admin":
        raise HTTPException(
            status_code=403,
            detail="هذه العملية تتطلب صلاحية policy_admin. "
                   "أضف الترويسة X-Policy-Role: policy_admin"
        )


def _get_service(request: Request):
    """Extract db_pool from app state and return PolicyMemoryService."""
    try:
        from policy_memory_service import get_policy_service
        db_pool = getattr(request.app.state, "db_pool", None)
        if db_pool is None:
            raise HTTPException(status_code=503, detail="قاعدة البيانات غير متاحة")
        return get_policy_service(db_pool)
    except ImportError:
        raise HTTPException(status_code=503, detail="policy_memory_service غير متاح")


# ---------------------------------------------------------------------------
# Admin — write endpoints
# ---------------------------------------------------------------------------

@router.post("/", summary="إنشاء سياسة جديدة", status_code=201)
async def create_policy(
    body: PolicyCreateRequest,
    request: Request,
    x_policy_role: Optional[str] = Header(None, alias="X-Policy-Role"),
    x_created_by: str = Header("system", alias="X-User-ID"),
):
    """
    إنشاء سياسة/إجراء مؤسسي جديد.
    يبدأ بحالة draft ما لم يكن activate_immediately=True.
    يتطلب: X-Policy-Role: policy_admin
    """
    _require_admin(x_policy_role)
    svc = _get_service(request)
    try:
        result = await svc.create_policy(
            tenant_id=body.tenant_id,
            created_by=x_created_by,
            approved_by=body.approved_by,
            topic=body.topic,
            title=body.title,
            canonical_answer=body.canonical_answer,
            department=body.department,
            unit=body.unit,
            required_documents=body.required_documents,
            workflow_steps=body.workflow_steps,
            conditions=body.conditions,
            keywords=body.keywords,
            trigger_patterns=body.trigger_patterns,
            effective_from=body.effective_from,
            effective_until=body.effective_until,
            change_reason=body.change_reason,
            activate_immediately=body.activate_immediately,
        )
        return {"success": True, **result}
    except Exception as e:
        logger.error(f"[PolicyRouter] create_policy: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{policy_id}/activate", summary="تفعيل سياسة مسودة")
async def activate_policy(
    policy_id: str,
    body: PolicyActivateRequest,
    request: Request,
    x_policy_role: Optional[str] = Header(None, alias="X-Policy-Role"),
    x_user_id: str = Header("system", alias="X-User-ID"),
    x_tenant_id: str = Header(..., alias="X-Tenant-ID"),
):
    """
    ترقية سياسة من draft إلى active.
    أي سياسة active موجودة لنفس الموضوع تُؤرشف تلقائياً.
    يتطلب: X-Policy-Role: policy_admin
    """
    _require_admin(x_policy_role)
    svc = _get_service(request)
    try:
        result = await svc.activate_policy(
            tenant_id=x_tenant_id,
            policy_id=policy_id,
            activated_by=x_user_id,
            change_reason=body.change_reason,
        )
        return {"success": True, **result}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"[PolicyRouter] activate_policy: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{policy_id}", summary="تحديث سياسة نشطة")
async def update_policy(
    policy_id: str,
    body: PolicyUpdateRequest,
    request: Request,
    x_policy_role: Optional[str] = Header(None, alias="X-Policy-Role"),
    x_user_id: str = Header("system", alias="X-User-ID"),
    x_tenant_id: str = Header(..., alias="X-Tenant-ID"),
):
    """
    تحديث سياسة نشطة — النسخة القديمة تُحفظ في الأرشيف تلقائياً.
    يتطلب: X-Policy-Role: policy_admin
    """
    _require_admin(x_policy_role)
    svc = _get_service(request)
    try:
        result = await svc.update_active_policy(
            tenant_id=x_tenant_id,
            policy_id=policy_id,
            updated_by=x_user_id,
            approved_by=body.approved_by,
            change_reason=body.change_reason,
            canonical_answer=body.canonical_answer,
            title=body.title,
            required_documents=body.required_documents,
            workflow_steps=body.workflow_steps,
            conditions=body.conditions,
            keywords=body.keywords,
            trigger_patterns=body.trigger_patterns,
            effective_from=body.effective_from,
            effective_until=body.effective_until,
        )
        return {"success": True, **result}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"[PolicyRouter] update_policy: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{policy_id}/archive", summary="أرشفة سياسة")
async def archive_policy(
    policy_id: str,
    body: PolicyArchiveRequest,
    request: Request,
    x_policy_role: Optional[str] = Header(None, alias="X-Policy-Role"),
    x_user_id: str = Header("system", alias="X-User-ID"),
    x_tenant_id: str = Header(..., alias="X-Tenant-ID"),
):
    """
    أرشفة سياسة — تصبح غير مرئية للبرين ولكن تبقى في السجل.
    يتطلب: X-Policy-Role: policy_admin
    """
    _require_admin(x_policy_role)
    svc = _get_service(request)
    try:
        result = await svc.archive_policy(
            tenant_id=x_tenant_id,
            policy_id=policy_id,
            archived_by=x_user_id,
            change_reason=body.change_reason,
        )
        return {"success": True, **result}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"[PolicyRouter] archive_policy: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# Admin — read endpoints
# ---------------------------------------------------------------------------

@router.get("/", summary="قائمة السياسات النشطة")
async def list_active_policies(
    request: Request,
    x_tenant_id: str = Header(..., alias="X-Tenant-ID"),
):
    """إرجاع كل السياسات النشطة للمستأجر."""
    svc = _get_service(request)
    try:
        policies = await svc.list_active_policies(x_tenant_id)
        return {"success": True, "count": len(policies), "policies": policies}
    except Exception as e:
        logger.error(f"[PolicyRouter] list: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{topic}/history", summary="سجل إصدارات موضوع")
async def get_version_history(
    topic: str,
    request: Request,
    x_tenant_id: str = Header(..., alias="X-Tenant-ID"),
):
    """سجل كامل بكل إصدارات سياسة معينة من الأحدث للأقدم."""
    svc = _get_service(request)
    try:
        history = await svc.get_version_history(x_tenant_id, topic)
        return {"success": True, "count": len(history), "history": history}
    except Exception as e:
        logger.error(f"[PolicyRouter] history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# Reporting endpoints
# ---------------------------------------------------------------------------

@router.get("/report/usage", summary="تقرير الاستخدام")
async def usage_report(
    request: Request,
    x_tenant_id: str = Header(..., alias="X-Tenant-ID"),
    from_date: date = Query(..., description="تاريخ البداية YYYY-MM-DD"),
    to_date: date = Query(..., description="تاريخ النهاية YYYY-MM-DD"),
):
    """
    تقرير اإداري: كم مرة سُئل عن كل موضوع، معدل التغطية، عدد الثغرات.
    """
    if (to_date - from_date).days > 90:
        raise HTTPException(status_code=400, detail="النطاق الأقصى 90 يوماً")
    svc = _get_service(request)
    try:
        data = await svc.get_usage_report(x_tenant_id, from_date, to_date)
        # Add coverage_rate computed field
        for row in data:
            tq = row.get("total_queries", 0)
            ac = row.get("answered_count", 0)
            row["coverage_rate"] = round(ac / tq, 4) if tq else 0.0
        return {
            "success": True,
            "tenant_id": x_tenant_id,
            "from_date": str(from_date),
            "to_date": str(to_date),
            "count": len(data),
            "report": data,
        }
    except Exception as e:
        logger.error(f"[PolicyRouter] usage_report: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/report/gaps", summary="تقرير الثغرات")
async def gap_report(
    request: Request,
    x_tenant_id: str = Header(..., alias="X-Tenant-ID"),
    min_count: int = Query(default=2, ge=1, description="حد أدنى لعدد التكرارات"),
    days_back: int = Query(default=30, ge=1, le=90),
):
    """
    أسئلة لم تجد إجابة في الذاكرة المؤسسية — مقترحات لتحديث الإجراءات.
    """
    svc = _get_service(request)
    try:
        gaps = await svc.get_gap_report(x_tenant_id, min_count=min_count, days_back=days_back)
        return {
            "success": True,
            "tenant_id": x_tenant_id,
            "days_back": days_back,
            "min_count": min_count,
            "gap_count": len(gaps),
            "gaps": gaps,
        }
    except Exception as e:
        logger.error(f"[PolicyRouter] gap_report: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/report/aggregate", summary="تجميع يومي يدوي")
async def aggregate_daily(
    request: Request,
    x_policy_role: Optional[str] = Header(None, alias="X-Policy-Role"),
    x_tenant_id: str = Header(..., alias="X-Tenant-ID"),
    target_date: Optional[date] = Query(None, description="اليوم المراد تجميعه (default: أمس)"),
):
    """
    تشغيل يدوي لتجميع الإحصائيات اليومية.
    يُنفَّذ تلقائياً بـ cron — يمكن استدعاؤه يدوياً.
    يتطلب: X-Policy-Role: policy_admin
    """
    _require_admin(x_policy_role)
    svc = _get_service(request)
    try:
        count = await svc.aggregate_daily_summary(
            tenant_id=x_tenant_id,
            target_date=target_date,
        )
        return {
            "success": True,
            "tenant_id": x_tenant_id,
            "target_date": str(target_date) if target_date else "yesterday",
            "topics_aggregated": count,
        }
    except Exception as e:
        logger.error(f"[PolicyRouter] aggregate_daily: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# Brain / public — search
# ---------------------------------------------------------------------------

@router.post("/search", summary="بحث في السياسات النشطة")
async def search_policies(
    body: PolicySearchRequest,
    request: Request,
):
    """
    البحث في الذاكرة المؤسسية بسؤال طبيعي.
    نفس المنطق الذي يستخدمه البرين داخلياً.
    """
    svc = _get_service(request)
    try:
        hits = await svc.search_active(
            tenant_id=body.tenant_id,
            question=body.question,
            min_confidence=body.min_confidence,
        )
        return {
            "success": True,
            "query": body.question,
            "hits": len(hits),
            "results": hits,
        }
    except Exception as e:
        logger.error(f"[PolicyRouter] search: {e}")
        raise HTTPException(status_code=500, detail=str(e))
