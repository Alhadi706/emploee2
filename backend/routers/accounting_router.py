import os
"""
Accounting Router — PHASE ACCOUNTING-CORE-01
=============================================
Chart of Accounts · Cost Centers · Journal Entries · Journal Entry Lines

API prefix:   /api/v1/accounting
Tenant:       resolved from X-Tenant-ID header; fallback to canonical INFRA_OPS
Rules:
  - Each journal entry MUST be balanced: SUM(debit) == SUM(credit)
  - Posted entries are locked (no edits / deletions)
  - account_id must exist in chart_of_accounts for the same tenant
  - No negative debit/credit values (enforced in DB + application)
"""

import logging
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Header, HTTPException, Query
import asyncpg

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/accounting", tags=["Accounting"])

CANONICAL_TENANT = "aaaaaaaa-0000-4000-a000-000000000001"

# ─── DB helpers ───────────────────────────────────────────────────────────────

async def _conn():
    return await asyncpg.connect(
        host="localhost", port=5433,
        user="digital", password=os.getenv("DB_PASSWORD", ""),
        database="digital_employees",
    )

def _tid(x: Optional[str]) -> str:
    t = (x or "").strip()
    return CANONICAL_TENANT if not t or t.lower() == "default" else t

def _serial(v):
    if isinstance(v, dict):    return {k: _serial(vv) for k, vv in v.items()}
    if isinstance(v, list):    return [_serial(i) for i in v]
    if isinstance(v, (date, datetime)): return v.isoformat()
    if isinstance(v, Decimal): return float(v)
    return v

def _row(r) -> dict:   return _serial(dict(r)) if r else {}
def _rows(rs) -> list: return [_row(r) for r in rs]

def _parse_date(v) -> date:
    if v is None: return date.today()
    if isinstance(v, date): return v
    try:    return date.fromisoformat(str(v))
    except: return date.today()

async def _next_je_number(conn, tid: str) -> str:
    today = date.today().strftime("%Y%m%d")
    cnt = await conn.fetchval(
        "SELECT COUNT(*) FROM accounting_core.journal_entries WHERE tenant_id=$1", tid
    )
    return f"JE-{today}-{str(cnt + 1).zfill(4)}"


# ═══════════════════════════════════════════════════════════════
# CONTEXT — Projects / Sites
# ═══════════════════════════════════════════════════════════════

@router.get("/projects")
async def get_projects(x_tenant_id: Optional[str] = Header(None)):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        rows = await conn.fetch(
            "SELECT id, name, code FROM workspace.projects WHERE tenant_id=$1 AND status='active' ORDER BY name",
            tid,
        )
        return _rows(rows)
    finally:
        await conn.close()


@router.get("/projects/{project_id}/sites")
async def get_sites(project_id: int, x_tenant_id: Optional[str] = Header(None)):
    conn = await _conn()
    try:
        rows = await conn.fetch(
            "SELECT id, name, site_code AS code FROM workspace.project_sites WHERE project_id=$1 AND status='active' ORDER BY name",
            project_id,
        )
        return _rows(rows)
    finally:
        await conn.close()


# ═══════════════════════════════════════════════════════════════
# CHART OF ACCOUNTS
# ═══════════════════════════════════════════════════════════════

@router.get("/accounts")
async def list_accounts(
    account_type: Optional[str] = None,
    parent_id:    Optional[int] = None,
    active_only:  bool = False,
    search:       Optional[str] = None,
    x_tenant_id:  Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        q = """
            SELECT
                coa.*,
                p.account_name AS parent_name,
                p.account_code AS parent_code
            FROM accounting_core.chart_of_accounts coa
            LEFT JOIN accounting_core.chart_of_accounts p ON p.id = coa.parent_id
            WHERE coa.tenant_id = $1
        """
        params = [tid]
        if account_type:
            params.append(account_type); q += f" AND coa.account_type=${len(params)}"
        if parent_id is not None:
            params.append(parent_id); q += f" AND coa.parent_id=${len(params)}"
        if active_only:
            q += " AND coa.is_active = TRUE"
        if search:
            params.append(f"%{search}%")
            q += f" AND (coa.account_name ILIKE ${len(params)} OR coa.account_code ILIKE ${len(params)})"
        q += " ORDER BY coa.account_code"
        rows = await conn.fetch(q, *params)
        return {"accounts": _rows(rows), "total": len(rows)}
    finally:
        await conn.close()


@router.post("/accounts")
async def create_account(
    body: dict,
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    if not body.get("account_name"):
        raise HTTPException(400, "اسم الحساب مطلوب")
    if not body.get("account_type"):
        raise HTTPException(400, "نوع الحساب مطلوب")
    if body.get("account_type") not in ("asset","liability","equity","revenue","expense"):
        raise HTTPException(400, "نوع الحساب غير صالح")

    conn = await _conn()
    try:
        # auto account_code if not given
        code = (body.get("account_code") or "").strip()
        if not code:
            cnt = await conn.fetchval(
                "SELECT COUNT(*) FROM accounting_core.chart_of_accounts WHERE tenant_id=$1", tid
            )
            code = f"ACC-{str(cnt + 1).zfill(4)}"

        # verify parent belongs to same tenant
        parent_id = body.get("parent_id")
        level = 1
        if parent_id:
            p = await conn.fetchrow(
                "SELECT level FROM accounting_core.chart_of_accounts WHERE id=$1 AND tenant_id=$2",
                int(parent_id), tid,
            )
            if not p:
                raise HTTPException(400, "الحساب الأب غير موجود")
            level = p["level"] + 1

        row = await conn.fetchrow(
            """INSERT INTO accounting_core.chart_of_accounts
               (tenant_id, account_code, account_name, account_type, parent_id, level, is_active, notes)
               VALUES ($1,$2,$3,$4,$5,$6,$7,$8) RETURNING *""",
            tid, code,
            str(body["account_name"]).strip(),
            str(body["account_type"]).strip(),
            int(parent_id) if parent_id else None,
            level,
            bool(body.get("is_active", True)),
            body.get("notes"),
        )
        return _row(row)
    except asyncpg.UniqueViolationError:
        raise HTTPException(400, "رمز الحساب مستخدم مسبقاً")
    finally:
        await conn.close()


@router.put("/accounts/{account_id}")
async def update_account(
    account_id: int,
    body: dict,
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        existing = await conn.fetchrow(
            "SELECT * FROM accounting_core.chart_of_accounts WHERE id=$1 AND tenant_id=$2",
            account_id, tid,
        )
        if not existing:
            raise HTTPException(404, "الحساب غير موجود")

        row = await conn.fetchrow(
            """UPDATE accounting_core.chart_of_accounts
               SET account_name=$1, account_type=$2, is_active=$3, notes=$4, updated_at=NOW()
               WHERE id=$5 AND tenant_id=$6 RETURNING *""",
            str(body.get("account_name", existing["account_name"])).strip(),
            str(body.get("account_type", existing["account_type"])).strip(),
            bool(body.get("is_active", existing["is_active"])),
            body.get("notes", existing["notes"]),
            account_id, tid,
        )
        return _row(row)
    finally:
        await conn.close()


# ═══════════════════════════════════════════════════════════════
# COST CENTERS
# ═══════════════════════════════════════════════════════════════

@router.get("/cost-centers")
async def list_cost_centers(
    project_id:  Optional[int] = None,
    active_only: bool = False,
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        q = """
            SELECT cc.*,
                   p.name AS project_name,
                   ps.name AS site_name
            FROM accounting_core.cost_centers cc
            LEFT JOIN workspace.projects p ON p.id = cc.project_id
            LEFT JOIN workspace.project_sites ps ON ps.id = cc.site_id
            WHERE cc.tenant_id = $1
        """
        params = [tid]
        if project_id:
            params.append(project_id); q += f" AND cc.project_id=${len(params)}"
        if active_only:
            q += " AND cc.is_active = TRUE"
        q += " ORDER BY cc.cost_center_code"
        rows = await conn.fetch(q, *params)
        return {"cost_centers": _rows(rows), "total": len(rows)}
    finally:
        await conn.close()


@router.post("/cost-centers")
async def create_cost_center(
    body: dict,
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    if not body.get("cost_center_name"):
        raise HTTPException(400, "اسم مركز التكلفة مطلوب")
    conn = await _conn()
    try:
        code = (body.get("cost_center_code") or "").strip()
        if not code:
            cnt = await conn.fetchval(
                "SELECT COUNT(*) FROM accounting_core.cost_centers WHERE tenant_id=$1", tid
            )
            code = f"CC-{str(cnt + 1).zfill(4)}"

        row = await conn.fetchrow(
            """INSERT INTO accounting_core.cost_centers
               (tenant_id, cost_center_code, cost_center_name, project_id, site_id, description, is_active)
               VALUES ($1,$2,$3,$4,$5,$6,$7) RETURNING *""",
            tid, code,
            str(body["cost_center_name"]).strip(),
            int(body["project_id"]) if body.get("project_id") else None,
            int(body["site_id"]) if body.get("site_id") else None,
            body.get("description"),
            bool(body.get("is_active", True)),
        )
        return _row(row)
    except asyncpg.UniqueViolationError:
        raise HTTPException(400, "رمز مركز التكلفة مستخدم مسبقاً")
    finally:
        await conn.close()


@router.put("/cost-centers/{cc_id}")
async def update_cost_center(
    cc_id: int,
    body: dict,
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        existing = await conn.fetchrow(
            "SELECT * FROM accounting_core.cost_centers WHERE id=$1 AND tenant_id=$2",
            cc_id, tid,
        )
        if not existing:
            raise HTTPException(404, "مركز التكلفة غير موجود")
        row = await conn.fetchrow(
            """UPDATE accounting_core.cost_centers
               SET cost_center_name=$1, project_id=$2, site_id=$3, description=$4, is_active=$5, updated_at=NOW()
               WHERE id=$6 AND tenant_id=$7 RETURNING *""",
            str(body.get("cost_center_name", existing["cost_center_name"])).strip(),
            int(body["project_id"]) if body.get("project_id") else existing["project_id"],
            int(body["site_id"]) if body.get("site_id") else existing["site_id"],
            body.get("description", existing["description"]),
            bool(body.get("is_active", existing["is_active"])),
            cc_id, tid,
        )
        return _row(row)
    finally:
        await conn.close()


# ═══════════════════════════════════════════════════════════════
# JOURNAL ENTRIES
# ═══════════════════════════════════════════════════════════════

@router.get("/journal-entries")
async def list_journal_entries(
    project_id:   Optional[int] = None,
    site_id:      Optional[int] = None,
    status:       Optional[str] = None,
    date_from:    Optional[str] = None,
    date_to:      Optional[str] = None,
    limit:        int = 100,
    x_tenant_id:  Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        q = """
            SELECT je.*,
                   p.name AS project_name,
                   ps.name AS site_name,
                   cc.cost_center_name,
                   (SELECT COALESCE(SUM(debit),0)  FROM accounting_core.journal_entry_lines WHERE journal_entry_id=je.id) AS total_debit,
                   (SELECT COALESCE(SUM(credit),0) FROM accounting_core.journal_entry_lines WHERE journal_entry_id=je.id) AS total_credit,
                   (SELECT COUNT(*) FROM accounting_core.journal_entry_lines WHERE journal_entry_id=je.id) AS line_count
            FROM accounting_core.journal_entries je
            LEFT JOIN workspace.projects p ON p.id = je.project_id
            LEFT JOIN workspace.project_sites ps ON ps.id = je.site_id
            LEFT JOIN accounting_core.cost_centers cc ON cc.id = je.cost_center_id
            WHERE je.tenant_id = $1
        """
        params = [tid]
        if project_id:
            params.append(project_id); q += f" AND je.project_id=${len(params)}"
        if site_id:
            params.append(site_id); q += f" AND je.site_id=${len(params)}"
        if status:
            params.append(status); q += f" AND je.status=${len(params)}"
        if date_from:
            params.append(_parse_date(date_from)); q += f" AND je.entry_date >= ${len(params)}"
        if date_to:
            params.append(_parse_date(date_to)); q += f" AND je.entry_date <= ${len(params)}"
        q += " ORDER BY je.entry_date DESC, je.id DESC LIMIT $" + str(len(params) + 1)
        params.append(limit)
        rows = await conn.fetch(q, *params)
        return {"entries": _rows(rows), "total": len(rows)}
    finally:
        await conn.close()


@router.get("/journal-entries/{entry_id}")
async def get_journal_entry(
    entry_id: int,
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        entry = await conn.fetchrow(
            """SELECT je.*,
                      p.name AS project_name, ps.name AS site_name,
                      cc.cost_center_name
               FROM accounting_core.journal_entries je
               LEFT JOIN workspace.projects p ON p.id = je.project_id
               LEFT JOIN workspace.project_sites ps ON ps.id = je.site_id
               LEFT JOIN accounting_core.cost_centers cc ON cc.id = je.cost_center_id
               WHERE je.id=$1 AND je.tenant_id=$2""",
            entry_id, tid,
        )
        if not entry:
            raise HTTPException(404, "القيد غير موجود")
        lines = await conn.fetch(
            """SELECT jel.*,
                      coa.account_code, coa.account_name, coa.account_type,
                      cc.cost_center_name, cc.cost_center_code
               FROM accounting_core.journal_entry_lines jel
               JOIN accounting_core.chart_of_accounts coa ON coa.id = jel.account_id
               LEFT JOIN accounting_core.cost_centers cc ON cc.id = jel.cost_center_id
               WHERE jel.journal_entry_id=$1
               ORDER BY jel.id""",
            entry_id,
        )
        result = _row(entry)
        result["lines"] = _rows(lines)
        return result
    finally:
        await conn.close()


@router.post("/journal-entries")
async def create_journal_entry(
    body: dict,
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    lines = body.get("lines", [])

    if not lines:
        raise HTTPException(400, "القيد يجب أن يحتوي على سطور")

    # ── Accounting balancing rule ─────────────────────────────
    total_debit  = sum(float(l.get("debit",  0) or 0) for l in lines)
    total_credit = sum(float(l.get("credit", 0) or 0) for l in lines)
    if round(total_debit, 3) != round(total_credit, 3):
        raise HTTPException(
            400,
            f"القيد غير متوازن: إجمالي المدين={total_debit:.3f} ≠ إجمالي الدائن={total_credit:.3f}"
        )
    if total_debit == 0:
        raise HTTPException(400, "القيد يجب أن يحتوي على مبالغ")

    conn = await _conn()
    try:
        entry_num = body.get("entry_number") or await _next_je_number(conn, tid)

        # ── Resolve project_id / site_id from referenced entity if not provided ──
        ref_type = body.get("reference_type")
        ref_id   = int(body["reference_id"]) if body.get("reference_id") else None
        project_id = int(body["project_id"]) if body.get("project_id") else None
        site_id    = int(body["site_id"])    if body.get("site_id")    else None
        if ref_id and not project_id:
            if ref_type == "purchase_order":
                _ref = await conn.fetchrow(
                    "SELECT project_id, site_id FROM procurement_core.purchase_orders WHERE id=$1 AND tenant_id=$2",
                    ref_id, tid,
                )
            elif ref_type == "stock_receipt":
                _ref = await conn.fetchrow(
                    "SELECT project_id, site_id FROM inventory_core.stock_receipts WHERE id=$1 AND tenant_id=$2",
                    ref_id, tid,
                )
            else:
                _ref = None
            if _ref:
                project_id = project_id or _ref["project_id"]
                site_id    = site_id    or _ref["site_id"]

        # ── Validate all account_ids belong to this tenant ────
        for l in lines:
            if not l.get("account_id"):
                raise HTTPException(400, "كل سطر يجب أن يحتوي على حساب")
            acc = await conn.fetchrow(
                "SELECT id FROM accounting_core.chart_of_accounts WHERE id=$1 AND tenant_id=$2 AND is_active=TRUE",
                int(l["account_id"]), tid,
            )
            if not acc:
                raise HTTPException(400, f"الحساب {l['account_id']} غير موجود أو غير نشط")
            if float(l.get("debit", 0) or 0) < 0 or float(l.get("credit", 0) or 0) < 0:
                raise HTTPException(400, "لا تُقبل قيم سالبة في المدين أو الدائن")

        entry = await conn.fetchrow(
            """INSERT INTO accounting_core.journal_entries
               (tenant_id, entry_number, entry_date, description,
                reference_type, reference_id, project_id, site_id, cost_center_id, status)
               VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10) RETURNING *""",
            tid,
            entry_num,
            _parse_date(body.get("entry_date")),
            body.get("description"),
            ref_type,
            ref_id,
            project_id,
            site_id,
            int(body["cost_center_id"]) if body.get("cost_center_id") else None,
            body.get("status", "draft"),
        )
        entry_id = entry["id"]
        inserted_lines = []
        for l in lines:
            lr = await conn.fetchrow(
                """INSERT INTO accounting_core.journal_entry_lines
                   (journal_entry_id, account_id, debit, credit, cost_center_id, description)
                   VALUES ($1,$2,$3,$4,$5,$6) RETURNING *""",
                entry_id,
                int(l["account_id"]),
                float(l.get("debit",  0) or 0),
                float(l.get("credit", 0) or 0),
                int(l["cost_center_id"]) if l.get("cost_center_id") else None,
                l.get("description"),
            )
            inserted_lines.append(_row(lr))

        result = _row(entry)
        result["lines"] = inserted_lines
        return result
    except asyncpg.UniqueViolationError:
        raise HTTPException(400, "رقم القيد مستخدم مسبقاً")
    finally:
        await conn.close()


@router.post("/journal-entries/{entry_id}/post")
async def post_journal_entry(
    entry_id: int,
    x_tenant_id: Optional[str] = Header(None),
):
    """تغيير حالة القيد من draft → posted (مقفول لا يمكن تعديله)"""
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        entry = await conn.fetchrow(
            "SELECT * FROM accounting_core.journal_entries WHERE id=$1 AND tenant_id=$2",
            entry_id, tid,
        )
        if not entry:
            raise HTTPException(404, "القيد غير موجود")
        if entry["status"] == "posted":
            raise HTTPException(400, "القيد مرحّل بالفعل")

        # verify balance before posting
        totals = await conn.fetchrow(
            "SELECT SUM(debit) AS d, SUM(credit) AS c FROM accounting_core.journal_entry_lines WHERE journal_entry_id=$1",
            entry_id,
        )
        if round(float(totals["d"] or 0), 3) != round(float(totals["c"] or 0), 3):
            raise HTTPException(400, "لا يمكن ترحيل قيد غير متوازن")

        row = await conn.fetchrow(
            "UPDATE accounting_core.journal_entries SET status='posted', updated_at=NOW() WHERE id=$1 RETURNING *",
            entry_id,
        )
        return _row(row)
    finally:
        await conn.close()


@router.delete("/journal-entries/{entry_id}")
async def delete_journal_entry(
    entry_id: int,
    x_tenant_id: Optional[str] = Header(None),
):
    """حذف القيود المسودة فقط — القيود المرحّلة محمية"""
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        entry = await conn.fetchrow(
            "SELECT * FROM accounting_core.journal_entries WHERE id=$1 AND tenant_id=$2",
            entry_id, tid,
        )
        if not entry:
            raise HTTPException(404, "القيد غير موجود")
        if entry["status"] == "posted":
            raise HTTPException(400, "لا يمكن حذف قيد مرحّل")
        await conn.execute("DELETE FROM accounting_core.journal_entries WHERE id=$1", entry_id)
        return {"deleted": True, "id": entry_id}
    finally:
        await conn.close()


# ═══════════════════════════════════════════════════════════════
# SUMMARY — AI Brain queryable
# ═══════════════════════════════════════════════════════════════

@router.get("/summary")
async def get_summary(
    project_id:  Optional[int] = None,
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        params = [tid]
        proj_filter = ""
        if project_id:
            params.append(project_id); proj_filter = f" AND project_id=${len(params)}"

        coa_total   = await conn.fetchval("SELECT COUNT(*) FROM accounting_core.chart_of_accounts WHERE tenant_id=$1", tid)
        cc_total    = await conn.fetchval("SELECT COUNT(*) FROM accounting_core.cost_centers WHERE tenant_id=$1", tid)
        je_total    = await conn.fetchval(f"SELECT COUNT(*) FROM accounting_core.journal_entries WHERE tenant_id=$1{proj_filter}", *params)
        je_posted   = await conn.fetchval(f"SELECT COUNT(*) FROM accounting_core.journal_entries WHERE tenant_id=$1 AND status='posted'{proj_filter.replace('=$2','=$3') if project_id else ''}", *params if not project_id else [tid, "posted", project_id] if False else [tid] + ([project_id] if project_id else []))
        # simpler approach
        je_posted_count = await conn.fetchval(
            f"SELECT COUNT(*) FROM accounting_core.journal_entries WHERE tenant_id=$1 AND status='posted'" + (f" AND project_id=$2" if project_id else ""),
            *([tid, project_id] if project_id else [tid])
        )
        total_debit = await conn.fetchval(
            f"""SELECT COALESCE(SUM(jel.debit),0)
                FROM accounting_core.journal_entry_lines jel
                JOIN accounting_core.journal_entries je ON je.id=jel.journal_entry_id
                WHERE je.tenant_id=$1{proj_filter}""",
            *params
        )
        by_type = await conn.fetch(
            """SELECT account_type, COUNT(*) AS cnt
               FROM accounting_core.chart_of_accounts
               WHERE tenant_id=$1 AND is_active=TRUE
               GROUP BY account_type ORDER BY account_type""",
            tid,
        )
        return {
            "tenant_id": tid,
            "project_id": project_id,
            "chart_of_accounts": {"total": coa_total, "by_type": _rows(by_type)},
            "cost_centers": {"total": cc_total},
            "journal_entries": {
                "total": je_total,
                "posted": je_posted_count,
                "draft": je_total - je_posted_count,
                "total_debit_posted": float(total_debit or 0),
            },
        }
    finally:
        await conn.close()
