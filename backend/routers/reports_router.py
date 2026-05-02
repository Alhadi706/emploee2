import os
"""
Reports Router — PHASE GOVERNMENT-REPORTS-01
============================================
Official Government Reporting Layer

Aggregates live data from all ERP modules:
  workspace        (projects, employees)         tenant_id = text
  accounting_core  (journal_entries, lines)       tenant_id = uuid
  contracts_core   (contracts, contractors)       tenant_id = text
  procurement_core (purchase_requests, orders)    tenant_id = text
  inventory_core   (stock_receipts, issues)       tenant_id = text
  fleet_core       (vehicles, equipment, fuel)    tenant_id = uuid
  revenue_core     (invoices, collections)        tenant_id = uuid
  workflow_core    (approval_requests)            tenant_id = text

No fake tables — all queries hit the live source-of-truth.

API prefix: /api/v1/gov-reports
"""

import logging
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Header, Query
import asyncpg

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/gov-reports", tags=["Government Reports"])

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
    if isinstance(v, dict):             return {k: _serial(vv) for k, vv in v.items()}
    if isinstance(v, list):             return [_serial(i) for i in v]
    if isinstance(v, (date, datetime)): return v.isoformat()
    if isinstance(v, Decimal):          return float(v)
    return v

def _row(r) -> dict:   return _serial(dict(r)) if r else {}
def _rows(rs) -> list: return [_row(r) for r in rs]


# ──────────────────────────────────────────────────────────────────────────────
# CONTEXT — Projects / Sites for filter dropdowns
# ──────────────────────────────────────────────────────────────────────────────

@router.get("/projects")
async def get_projects(x_tenant_id: Optional[str] = Header(None)):
    tid  = _tid(x_tenant_id)
    conn = await _conn()
    try:
        rows = await conn.fetch(
            "SELECT id, name, code, status FROM workspace.projects WHERE tenant_id=$1 ORDER BY name",
            tid,
        )
        return _rows(rows)
    finally:
        await conn.close()


@router.get("/sites")
async def get_sites(
    project_id: Optional[int] = Query(None),
    x_tenant_id: Optional[str] = Header(None),
):
    tid  = _tid(x_tenant_id)
    conn = await _conn()
    try:
        if project_id:
            rows = await conn.fetch(
                "SELECT id, name, code, project_id FROM workspace.project_sites WHERE project_id=$1 ORDER BY name",
                project_id,
            )
        else:
            rows = await conn.fetch(
                """SELECT ps.id, ps.name, ps.code, ps.project_id
                   FROM workspace.project_sites ps
                   JOIN workspace.projects p ON p.id=ps.project_id
                   WHERE p.tenant_id=$1 ORDER BY ps.name""",
                tid,
            )
        return _rows(rows)
    finally:
        await conn.close()


# ══════════════════════════════════════════════════════════════════
# REPORT 1 — EXECUTIVE OVERVIEW
# ══════════════════════════════════════════════════════════════════

@router.get("/executive")
async def executive_overview(
    project_id: Optional[int]  = Query(None),
    x_tenant_id: Optional[str] = Header(None),
):
    """
    Cross-module executive summary.
    Returns totals for leadership/ministerial view.
    """
    tid  = _tid(x_tenant_id)
    conn = await _conn()
    try:
        # Project filter clause (text schemas)
        pf_text = f" AND project_id={project_id}" if project_id else ""
        # Project filter clause (uuid schemas)
        pf_uuid = f" AND project_id={project_id}" if project_id else ""

        # ── Projects ─────────────────────────────────────────────
        proj = await conn.fetchrow("""
            SELECT
              COUNT(*) FILTER (WHERE status='active')   AS active,
              COUNT(*) FILTER (WHERE status='planning') AS planning,
              COUNT(*) FILTER (WHERE status='completed')AS completed,
              COUNT(*) FILTER (WHERE status='on_hold')  AS on_hold,
              COUNT(*)                                  AS total,
              COALESCE(SUM(budget::numeric),0)          AS total_budget
            FROM workspace.projects
            WHERE tenant_id=$1
        """, tid)

        # ── Employees ─────────────────────────────────────────────
        emp_total = await conn.fetchval(
            "SELECT COUNT(*) FROM workspace.employees WHERE tenant_id=$1",
            tid
        )

        # ── Accounting ────────────────────────────────────────────
        je = await conn.fetchrow(f"""
            SELECT
              COUNT(*) FILTER (WHERE status='posted') AS posted,
              COUNT(*) FILTER (WHERE status='draft')  AS draft,
              COUNT(*) AS total
            FROM accounting_core.journal_entries
            WHERE tenant_id=$1::uuid {pf_uuid}
        """, tid)

        # Debit totals from journal_entry_lines via join
        je_totals = await conn.fetchrow(f"""
            SELECT
              COALESCE(SUM(jl.debit), 0)  AS total_debit,
              COALESCE(SUM(jl.credit), 0) AS total_credit
            FROM accounting_core.journal_entry_lines jl
            JOIN accounting_core.journal_entries je ON je.id=jl.journal_entry_id
            WHERE je.tenant_id=$1::uuid AND je.status='posted' {pf_uuid.replace('project_id', 'je.project_id')}
        """, tid)

        # ── Contracts ─────────────────────────────────────────────
        ct = await conn.fetchrow(f"""
            SELECT
              COUNT(*) FILTER (WHERE status='active')    AS active,
              COUNT(*) FILTER (WHERE status='completed') AS completed,
              COUNT(*) FILTER (WHERE status='draft')     AS draft,
              COUNT(*) AS total,
              COALESCE(SUM(contract_value),0) AS total_value
            FROM contracts_core.contracts
            WHERE tenant_id=$1 {pf_text}
        """, tid)

        # ── Procurement ───────────────────────────────────────────
        pr_counts = await conn.fetchrow(f"""
            SELECT
              COUNT(*) FILTER (WHERE status='pending')  AS pr_pending,
              COUNT(*) FILTER (WHERE status='approved') AS pr_approved,
              COUNT(*) AS pr_total
            FROM procurement_core.purchase_requests
            WHERE tenant_id=$1 {pf_text}
        """, tid)

        po_counts = await conn.fetchrow(f"""
            SELECT
              COUNT(*) FILTER (WHERE status='issued')    AS po_issued,
              COUNT(*) FILTER (WHERE status='completed') AS po_completed,
              COUNT(*) AS po_total,
              COALESCE(SUM(total_amount),0) AS total_amount
            FROM procurement_core.purchase_orders
            WHERE tenant_id=$1 {pf_text}
        """, tid)

        # ── Revenue ───────────────────────────────────────────────
        inv = await conn.fetchrow(f"""
            SELECT
              COUNT(*) FILTER (WHERE status='paid')     AS paid,
              COUNT(*) FILTER (WHERE status='unpaid')   AS unpaid,
              COUNT(*) FILTER (WHERE status='overdue')  AS overdue,
              COUNT(*) AS total,
              COALESCE(SUM(invoice_amount),0) AS total_invoiced
            FROM revenue_core.invoices
            WHERE tenant_id=$1::uuid {pf_uuid}
        """, tid)

        coll = await conn.fetchrow(f"""
            SELECT
              COUNT(*) AS count,
              COALESCE(SUM(amount_received),0) AS total_collected
            FROM revenue_core.collections
            WHERE tenant_id=$1::uuid {pf_uuid}
        """, tid)

        # ── Fleet ─────────────────────────────────────────────────
        veh = await conn.fetchrow(f"""
            SELECT
              COUNT(*) FILTER (WHERE status='active')      AS active,
              COUNT(*) FILTER (WHERE status='maintenance') AS maintenance,
              COUNT(*) FILTER (WHERE status='retired')     AS retired,
              COUNT(*) AS total
            FROM fleet_core.vehicles
            WHERE tenant_id=$1::uuid {' AND assigned_project_id=' + str(project_id) if project_id else ''}
        """, tid)

        eqp = await conn.fetchrow(f"""
            SELECT
              COUNT(*) FILTER (WHERE status='active')      AS active,
              COUNT(*) FILTER (WHERE status='maintenance') AS maintenance,
              COUNT(*) AS total
            FROM fleet_core.equipment
            WHERE tenant_id=$1::uuid {' AND assigned_project_id=' + str(project_id) if project_id else ''}
        """, tid)

        # ── Workflow / Approvals ──────────────────────────────────
        wf = await conn.fetchrow("""
            SELECT
              COUNT(*) FILTER (WHERE status='pending')  AS pending,
              COUNT(*) FILTER (WHERE status='approved') AS approved,
              COUNT(*) FILTER (WHERE status='rejected') AS rejected,
              COUNT(*) AS total
            FROM workflow_core.approval_requests
            WHERE tenant_id=$1
        """, tid)

        # ── Inventory ─────────────────────────────────────────────
        inv_items = await conn.fetchval(
            "SELECT COUNT(*) FROM inventory_core.inventory_items WHERE tenant_id=$1",
            tid
        )

        # ── Fuel totals ───────────────────────────────────────────
        fuel_total = await conn.fetchval(f"""
            SELECT COALESCE(SUM(total_cost),0) FROM fleet_core.fuel_records
            WHERE tenant_id=$1::uuid {' AND project_id=' + str(project_id) if project_id else ''}
        """, tid)

        # ── Inventory value ────────────────────────────────────────
        inv_received = await conn.fetchval(f"""
            SELECT COALESCE(SUM(sri.total_cost),0)
            FROM inventory_core.stock_receipt_items sri
            JOIN inventory_core.stock_receipts sr ON sr.id=sri.stock_receipt_id
            WHERE sr.tenant_id=$1 {' AND sr.project_id=' + str(project_id) if project_id else ''}
        """, tid)
        inv_issued = await conn.fetchval(f"""
            SELECT COALESCE(SUM(sii.total_cost),0)
            FROM inventory_core.stock_issue_items sii
            JOIN inventory_core.stock_issues si ON si.id=sii.stock_issue_id
            WHERE si.tenant_id=$1 {' AND si.project_id=' + str(project_id) if project_id else ''}
        """, tid)

        return {
            "generated_at": datetime.utcnow().isoformat(),
            "tenant_id": tid,
            "project_filter": project_id,
            "projects": _row(proj),
            "employees": {"total": emp_total},
            "journal_entries": {**_row(je), **_row(je_totals)},
            "contracts": _row(ct),
            "procurement": {**_row(pr_counts), **_row(po_counts)},
            "revenue": {
                "paid_invoices":   int(inv["paid"]),
                "unpaid_invoices": int(inv["unpaid"]),
                "overdue_invoices":int(inv["overdue"]),
                "total_invoiced":  float(inv["total_invoiced"]),
                "total_collected": float(coll["total_collected"]),
                "total_outstanding": float(inv["total_invoiced"]) - float(coll["total_collected"]),
            },
            "fleet": {
                "active_vehicles":      int(veh["active"]      or 0),
                "maintenance_vehicles": int(veh["maintenance"] or 0),
                "total_vehicles":       int(veh["total"]       or 0),
                "active_equipment":     int(eqp["active"]      or 0),
                "total_equipment":      int(eqp["total"]       or 0),
                "total_fuel_cost":      float(fuel_total       or 0),
            },
            "approvals": _row(wf),
            "inventory": {
                "total_received_value": float(inv_received or 0),
                "total_issued_value":   float(inv_issued   or 0),
            },
        }
    finally:
        await conn.close()


# ══════════════════════════════════════════════════════════════════
# REPORT 2 — FINANCIAL SUMMARY
# ══════════════════════════════════════════════════════════════════

@router.get("/financial")
async def financial_report(
    project_id: Optional[int]  = Query(None),
    site_id: Optional[int]     = Query(None),
    x_tenant_id: Optional[str] = Header(None),
):
    """
    Financial breakdown: journal entries, invoices, collections, PO spend, fuel cost.
    """
    tid  = _tid(x_tenant_id)
    conn = await _conn()
    try:
        pf_text = f" AND project_id={project_id}" if project_id else ""
        sf_text = f" AND site_id={site_id}"       if site_id    else ""
        pf_uuid = f" AND project_id={project_id}" if project_id else ""
        sf_uuid = f" AND site_id={site_id}"       if site_id    else ""

        # ── Accounting: totals by project ─────────────────────────
        je_by_project = await conn.fetch(f"""
            SELECT
              p.name AS project_name,
              je.project_id,
              COUNT(je.id) AS entries,
              COALESCE(SUM(jl.debit), 0)  AS total_debit,
              COALESCE(SUM(jl.credit), 0) AS total_credit
            FROM accounting_core.journal_entries je
            JOIN accounting_core.journal_entry_lines jl ON jl.journal_entry_id=je.id
            LEFT JOIN workspace.projects p ON p.id=je.project_id
            WHERE je.tenant_id=$1::uuid AND je.status='posted' {pf_uuid} {sf_uuid.replace('site_id', 'je.site_id')}
            GROUP BY je.project_id, p.name
            ORDER BY total_debit DESC
        """, tid)

        # ── Revenue: invoices by project ──────────────────────────
        inv_by_project = await conn.fetch(f"""
            SELECT
              p.name AS project_name,
              inv.project_id,
              COUNT(inv.id)                                             AS invoice_count,
              COALESCE(SUM(inv.invoice_amount), 0)                     AS total_invoiced,
              COALESCE(SUM(inv.invoice_amount) FILTER (WHERE inv.status='paid'),   0) AS paid_amount,
              COALESCE(SUM(inv.invoice_amount) FILTER (WHERE inv.status='unpaid'), 0) AS unpaid_amount,
              COALESCE(SUM(inv.invoice_amount) FILTER (WHERE inv.status='overdue'),0) AS overdue_amount
            FROM revenue_core.invoices inv
            LEFT JOIN workspace.projects p ON p.id=inv.project_id
            WHERE inv.tenant_id=$1::uuid {pf_uuid} {sf_uuid.replace('site_id', 'inv.site_id')}
            GROUP BY inv.project_id, p.name
            ORDER BY total_invoiced DESC
        """, tid)

        # ── Collections totals ────────────────────────────────────
        coll_totals = await conn.fetchrow(f"""
            SELECT
              COUNT(*) AS count,
              COALESCE(SUM(amount_received), 0) AS total_collected,
              COALESCE(SUM(amount_received) FILTER (WHERE status='confirmed'), 0) AS confirmed
            FROM revenue_core.collections
            WHERE tenant_id=$1::uuid {pf_uuid} {sf_uuid.replace('site_id', 'site_id')}
        """, tid)

        # ── Procurement spend ─────────────────────────────────────
        po_spend = await conn.fetch(f"""
            SELECT
              p.name AS project_name,
              po.project_id,
              COUNT(po.id)                  AS po_count,
              COALESCE(SUM(po.total_amount),0) AS total_spent
            FROM procurement_core.purchase_orders po
            LEFT JOIN workspace.projects p ON p.id=po.project_id
            WHERE po.tenant_id=$1::text AND po.status IN ('issued','completed','delivered') {pf_text} {sf_text.replace('site_id','po.site_id')}
            GROUP BY po.project_id, p.name
            ORDER BY total_spent DESC
        """, tid)

        # ── Fuel cost by project ──────────────────────────────────
        fuel_spend = await conn.fetch(f"""
            SELECT
              p.name AS project_name,
              fr.project_id,
              COALESCE(SUM(fr.quantity),0)   AS total_liters,
              COALESCE(SUM(fr.total_cost),0) AS total_cost
            FROM fleet_core.fuel_records fr
            LEFT JOIN workspace.projects p ON p.id=fr.project_id
            WHERE fr.tenant_id=$1::uuid {pf_uuid} {sf_uuid.replace('site_id', 'fr.site_id')}
            GROUP BY fr.project_id, p.name
            ORDER BY total_cost DESC
        """, tid)

        # ── Summary totals ────────────────────────────────────────
        grand_totals = await conn.fetchrow(f"""
            SELECT
              (SELECT COALESCE(SUM(jl.debit),0)
               FROM accounting_core.journal_entries je
               JOIN accounting_core.journal_entry_lines jl ON jl.journal_entry_id=je.id
               WHERE je.tenant_id=$1::uuid AND je.status='posted' {pf_uuid}) AS total_debits,
              (SELECT COALESCE(SUM(invoice_amount),0)
               FROM revenue_core.invoices
               WHERE tenant_id=$1::uuid {pf_uuid}) AS total_invoiced,
              (SELECT COALESCE(SUM(amount_received),0)
               FROM revenue_core.collections
               WHERE tenant_id=$1::uuid {pf_uuid}) AS total_collected,
              (SELECT COALESCE(SUM(total_amount),0)
               FROM procurement_core.purchase_orders
               WHERE tenant_id=$1::text AND status IN ('issued','completed','delivered') {pf_text}) AS total_po_spend,
              (SELECT COALESCE(SUM(total_cost),0)
               FROM fleet_core.fuel_records
               WHERE tenant_id=$1::uuid {pf_uuid}) AS total_fuel_cost
        """, tid)

        return {
            "generated_at": datetime.utcnow().isoformat(),
            "project_filter": project_id,
            "site_filter": site_id,
            "grand_totals": _row(grand_totals),
            "journal_entries_by_project": _rows(je_by_project),
            "invoices_by_project": _rows(inv_by_project),
            "collections": _row(coll_totals),
            "procurement_spend_by_project": _rows(po_spend),
            "fuel_cost_by_project": _rows(fuel_spend),
        }
    finally:
        await conn.close()


# ══════════════════════════════════════════════════════════════════
# REPORT 3 — PROCUREMENT & CONTRACTS
# ══════════════════════════════════════════════════════════════════

@router.get("/procurement")
async def procurement_report(
    project_id: Optional[int]  = Query(None),
    x_tenant_id: Optional[str] = Header(None),
):
    """
    Procurement and contracts: suppliers, PRs, POs, contracts, contractors.
    """
    tid  = _tid(x_tenant_id)
    conn = await _conn()
    try:
        pf = f" AND project_id={project_id}" if project_id else ""

        # ── Suppliers ─────────────────────────────────────────────
        sup = await conn.fetchrow("""
            SELECT
              COUNT(*) FILTER (WHERE status='active')   AS active,
              COUNT(*) FILTER (WHERE status='inactive') AS inactive,
              COUNT(*) AS total
            FROM procurement_core.suppliers
            WHERE tenant_id=$1
        """, tid)

        # ── Purchase Requests ─────────────────────────────────────
        pr = await conn.fetchrow(f"""
            SELECT
              COUNT(*) FILTER (WHERE status='pending')  AS pending,
              COUNT(*) FILTER (WHERE status='approved') AS approved,
              COUNT(*) FILTER (WHERE status='rejected') AS rejected,
              COUNT(*) FILTER (WHERE status='po_issued')AS po_issued,
              COUNT(*) AS total
            FROM procurement_core.purchase_requests
            WHERE tenant_id=$1 {pf}
        """, tid)

        # ── Purchase Orders ───────────────────────────────────────
        po = await conn.fetchrow(f"""
            SELECT
              COUNT(*) FILTER (WHERE status='draft')     AS draft,
              COUNT(*) FILTER (WHERE status='issued')    AS issued,
              COUNT(*) FILTER (WHERE status='delivered') AS delivered,
              COUNT(*) FILTER (WHERE status='completed') AS completed,
              COUNT(*) AS total,
              COALESCE(SUM(total_amount),0) AS total_value,
              COALESCE(SUM(total_amount) FILTER (WHERE status IN ('issued','delivered','completed')), 0) AS committed_value
            FROM procurement_core.purchase_orders
            WHERE tenant_id=$1 {pf}
        """, tid)

        # ── POs by project ────────────────────────────────────────
        po_by_proj = await conn.fetch(f"""
            SELECT
              p.name AS project_name,
              po.project_id,
              COUNT(po.id) AS po_count,
              COALESCE(SUM(po.total_amount),0) AS total_value
            FROM procurement_core.purchase_orders po
            LEFT JOIN workspace.projects p ON p.id=po.project_id
            WHERE po.tenant_id=$1 {pf}
            GROUP BY po.project_id, p.name
            ORDER BY total_value DESC LIMIT 20
        """, tid)

        # ── Contracts ─────────────────────────────────────────────
        ct = await conn.fetchrow(f"""
            SELECT
              COUNT(*) FILTER (WHERE status='active')    AS active,
              COUNT(*) FILTER (WHERE status='draft')     AS draft,
              COUNT(*) FILTER (WHERE status='completed') AS completed,
              COUNT(*) FILTER (WHERE status='terminated')AS terminated,
              COUNT(*) AS total,
              COALESCE(SUM(contract_value),0)                           AS total_value,
              COALESCE(SUM(contract_value) FILTER (WHERE status='active'),0) AS active_value
            FROM contracts_core.contracts
            WHERE tenant_id=$1 {pf}
        """, tid)

        # ── Contracts by project ──────────────────────────────────
        ct_by_proj = await conn.fetch(f"""
            SELECT
              p.name AS project_name,
              c.project_id,
              COUNT(c.id) AS count,
              COALESCE(SUM(c.contract_value),0) AS total_value,
              MIN(c.start_date) AS earliest_start,
              MAX(c.end_date) AS latest_end
            FROM contracts_core.contracts c
            LEFT JOIN workspace.projects p ON p.id=c.project_id
            WHERE c.tenant_id=$1 {pf}
            GROUP BY c.project_id, p.name
            ORDER BY total_value DESC LIMIT 20
        """, tid)

        # ── Contractors ───────────────────────────────────────────
        contr = await conn.fetchrow("""
            SELECT
              COUNT(*) FILTER (WHERE status='active')      AS active,
              COUNT(*) FILTER (WHERE status='inactive')    AS inactive,
              COUNT(*) FILTER (WHERE status='blacklisted') AS blacklisted,
              COUNT(*) AS total
            FROM contracts_core.contractors
            WHERE tenant_id=$1
        """, tid)

        # ── Recent pending POs ────────────────────────────────────
        recent_pending = await conn.fetch(f"""
            SELECT po.po_number, po.title, po.total_amount, po.status,
                   po.issued_date, p.name AS project_name
            FROM procurement_core.purchase_orders po
            LEFT JOIN workspace.projects p ON p.id=po.project_id
            WHERE po.tenant_id=$1 AND po.status IN ('draft','issued') {pf}
            ORDER BY po.created_at DESC LIMIT 10
        """, tid)

        return {
            "generated_at": datetime.utcnow().isoformat(),
            "project_filter": project_id,
            "suppliers": _row(sup),
            "purchase_requests": _row(pr),
            "purchase_orders": _row(po),
            "purchase_orders_by_project": _rows(po_by_proj),
            "contracts": _row(ct),
            "contracts_by_project": _rows(ct_by_proj),
            "contractors": _row(contr),
            "recent_pending_pos": _rows(recent_pending),
        }
    finally:
        await conn.close()


# ══════════════════════════════════════════════════════════════════
# REPORT 4 — OPERATIONS & PROJECT CONTROL
# ══════════════════════════════════════════════════════════════════

@router.get("/operations")
async def operations_report(
    project_id: Optional[int]  = Query(None),
    site_id: Optional[int]     = Query(None),
    x_tenant_id: Optional[str] = Header(None),
):
    """
    Operational snapshot: projects, fleet, inventory, workflow, work orders.
    """
    tid  = _tid(x_tenant_id)
    conn = await _conn()
    try:
        pf_text = f" AND project_id={project_id}" if project_id else ""
        sf_text = f" AND site_id={site_id}"       if site_id    else ""
        pf_uuid = f" AND project_id={project_id}" if project_id else ""
        sf_uuid = f" AND site_id={site_id}"       if site_id    else ""

        # ── Projects status breakdown ─────────────────────────────
        proj_status = await conn.fetch("""
            SELECT
              p.id, p.name, p.code, p.status, p.budget,
              p.start_date, p.end_date,
              (SELECT COUNT(*) FROM contracts_core.contracts c WHERE c.project_id=p.id AND c.tenant_id=p.tenant_id) AS contracts_count,
              (SELECT COALESCE(SUM(contract_value),0) FROM contracts_core.contracts c WHERE c.project_id=p.id AND c.tenant_id=p.tenant_id) AS contracts_total,
              (SELECT COUNT(*) FROM fleet_core.vehicles v WHERE v.assigned_project_id=p.id AND v.tenant_id::text=p.tenant_id) AS vehicles_assigned,
              (SELECT COUNT(*) FROM fleet_core.equipment e WHERE e.assigned_project_id=p.id AND e.tenant_id::text=p.tenant_id) AS equipment_assigned
            FROM workspace.projects p
            WHERE p.tenant_id=$1
            ORDER BY p.status, p.name
        """, tid)

        # ── Fleet operational status ──────────────────────────────
        fleet_status = await conn.fetchrow(f"""
            SELECT
              (SELECT COUNT(*) FROM fleet_core.vehicles   WHERE tenant_id=$1::uuid AND status='active' {pf_uuid}) AS vehicles_active,
              (SELECT COUNT(*) FROM fleet_core.vehicles   WHERE tenant_id=$1::uuid AND status='maintenance' {pf_uuid}) AS vehicles_maintenance,
              (SELECT COUNT(*) FROM fleet_core.vehicles   WHERE tenant_id=$1::uuid AND status='out_of_service' {pf_uuid}) AS vehicles_oos,
              (SELECT COUNT(*) FROM fleet_core.equipment  WHERE tenant_id=$1::uuid AND status='active' {pf_uuid}) AS equipment_active,
              (SELECT COUNT(*) FROM fleet_core.equipment  WHERE tenant_id=$1::uuid AND status='maintenance' {pf_uuid}) AS equipment_maintenance,
              (SELECT COALESCE(SUM(quantity),0) FROM fleet_core.fuel_records WHERE tenant_id=$1::uuid {pf_uuid}) AS total_fuel_liters,
              (SELECT COALESCE(SUM(total_cost),0) FROM fleet_core.fuel_records WHERE tenant_id=$1::uuid {pf_uuid}) AS total_fuel_cost
        """, tid)

        # ── Fuel breakdown by type ────────────────────────────────
        fuel_by_type = await conn.fetch(f"""
            SELECT fuel_type,
              COUNT(*) AS records,
              COALESCE(SUM(quantity),0) AS total_liters,
              COALESCE(SUM(total_cost),0) AS total_cost
            FROM fleet_core.fuel_records
            WHERE tenant_id=$1::uuid {pf_uuid} {sf_uuid.replace('site_id','site_id')}
            GROUP BY fuel_type ORDER BY total_cost DESC
        """, tid)

        # ── Fuel by project ───────────────────────────────────────
        fuel_by_proj = await conn.fetch(f"""
            SELECT
              p.name AS project_name, fr.project_id,
              COALESCE(SUM(fr.quantity),0) AS liters,
              COALESCE(SUM(fr.total_cost),0) AS cost
            FROM fleet_core.fuel_records fr
            LEFT JOIN workspace.projects p ON p.id=fr.project_id
            WHERE fr.tenant_id=$1::uuid {pf_uuid}
            GROUP BY fr.project_id, p.name ORDER BY cost DESC LIMIT 10
        """, tid)

        # ── Inventory ─────────────────────────────────────────────
        inventory = await conn.fetchrow(f"""
            SELECT
              (SELECT COUNT(*) FROM inventory_core.inventory_items WHERE tenant_id=$1) AS total_items,
              (SELECT COUNT(*) FROM inventory_core.stock_receipts WHERE tenant_id=$1 {pf_text}) AS total_receipts,
              (SELECT COUNT(*) FROM inventory_core.stock_issues   WHERE tenant_id=$1 {pf_text} {sf_text.replace('site_id','site_id')}) AS total_issues,
              (SELECT COALESCE(SUM(sri.total_cost),0)
               FROM inventory_core.stock_receipt_items sri
               JOIN inventory_core.stock_receipts sr ON sr.id=sri.stock_receipt_id
               WHERE sr.tenant_id=$1 {pf_text.replace('project_id','sr.project_id')}) AS total_received_value,
              (SELECT COALESCE(SUM(sii.total_cost),0)
               FROM inventory_core.stock_issue_items sii
               JOIN inventory_core.stock_issues si ON si.id=sii.stock_issue_id
               WHERE si.tenant_id=$1 {pf_text.replace('project_id','si.project_id')}) AS total_issued_value
        """, tid)

        # ── Workflow / Approvals ──────────────────────────────────
        approvals = await conn.fetchrow(f"""
            SELECT
              COUNT(*) FILTER (WHERE status='pending')  AS pending,
              COUNT(*) FILTER (WHERE status='approved') AS approved,
              COUNT(*) FILTER (WHERE status='rejected') AS rejected,
              COUNT(*) AS total
            FROM workflow_core.approval_requests
            WHERE tenant_id=$1 {pf_text}
        """, tid)

        # ── Recent approvals ──────────────────────────────────────
        recent_approvals = await conn.fetch(f"""
            SELECT request_number, title, entity_type, status, created_at
            FROM workflow_core.approval_requests
            WHERE tenant_id=$1 AND status='pending' {pf_text}
            ORDER BY created_at DESC LIMIT 10
        """, tid)

        return {
            "generated_at": datetime.utcnow().isoformat(),
            "project_filter": project_id,
            "site_filter": site_id,
            "projects_breakdown": _rows(proj_status),
            "fleet_status": _row(fleet_status),
            "fuel_by_type": _rows(fuel_by_type),
            "fuel_by_project": _rows(fuel_by_proj),
            "inventory": _row(inventory),
            "approvals": _row(approvals),
            "pending_approvals_list": _rows(recent_approvals),
        }
    finally:
        await conn.close()


# ══════════════════════════════════════════════════════════════════
# EXPORT — CSV endpoint for key reports
# ══════════════════════════════════════════════════════════════════

@router.get("/export/projects-csv")
async def export_projects_csv(x_tenant_id: Optional[str] = Header(None)):
    """CSV export of projects list for official documentation."""
    import csv, io
    from fastapi.responses import StreamingResponse

    tid  = _tid(x_tenant_id)
    conn = await _conn()
    try:
        rows = await conn.fetch(
            "SELECT id, name, code, status, budget, start_date, end_date FROM workspace.projects WHERE tenant_id=$1 ORDER BY name",
            tid,
        )
    finally:
        await conn.close()

    buf = io.StringIO()
    w   = csv.writer(buf)
    w.writerow(["ID", "الاسم", "الرمز", "الحالة", "الميزانية", "تاريخ البدء", "تاريخ الانتهاء"])
    for r in rows:
        w.writerow([r["id"], r["name"], r["code"], r["status"],
                    r["budget"], r["start_date"], r["end_date"]])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=projects.csv"}
    )


@router.get("/export/contracts-csv")
async def export_contracts_csv(
    project_id: Optional[int]  = Query(None),
    x_tenant_id: Optional[str] = Header(None),
):
    """CSV export of contracts for official documentation."""
    import csv, io
    from fastapi.responses import StreamingResponse

    tid  = _tid(x_tenant_id)
    conn = await _conn()
    try:
        pf = f"AND c.project_id={project_id}" if project_id else ""
        rows = await conn.fetch(f"""
            SELECT c.contract_number, c.contract_title, c.contract_type,
                   c.contract_value, c.currency, c.status,
                   c.start_date, c.end_date,
                   p.name AS project_name,
                   k.contractor_name
            FROM contracts_core.contracts c
            LEFT JOIN workspace.projects p ON p.id=c.project_id
            LEFT JOIN contracts_core.contractors k ON k.id=c.contractor_id
            WHERE c.tenant_id=$1 {pf}
            ORDER BY c.contract_value DESC
        """, tid)
    finally:
        await conn.close()

    buf = io.StringIO()
    w   = csv.writer(buf)
    w.writerow(["رقم العقد","العنوان","النوع","القيمة","العملة","الحالة","البدء","الانتهاء","المشروع","المقاول"])
    for r in rows:
        w.writerow([r["contract_number"], r["contract_title"], r["contract_type"],
                    r["contract_value"], r["currency"], r["status"],
                    r["start_date"], r["end_date"], r["project_name"], r["contractor_name"]])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=contracts.csv"}
    )


@router.get("/unified")
async def unified_report(x_tenant_id: Optional[str] = Header(None)):
    """تقرير موحد — يجمع بيانات جميع الوحدات المربوطة"""
    tid  = _tid(x_tenant_id)
    conn = await _conn()
    try:
        # projects + milestones
        projects = await conn.fetchval("SELECT COUNT(*) FROM workspace.projects WHERE tenant_id=$1", tid)
        milestones = await conn.fetch("""
            SELECT milestone_name, status, planned_percentage, actual_percentage
            FROM project_control.project_milestones WHERE tenant_id=$1 ORDER BY id
        """, tid)

        # hr assignments
        assignments = await conn.fetch("""
            SELECT pa.status, pa.notes, p.name AS project_name,
                   e.name AS employee_name, pos.position_name_ar AS position
            FROM hr_core.position_assignments pa
            LEFT JOIN workspace.projects p ON p.id=pa.project_id
            LEFT JOIN workspace.employees e ON e.id=pa.employee_id
            LEFT JOIN hr_core.positions pos ON pos.id=pa.position_id
            WHERE pa.tenant_id=$1
        """, tid)

        # contracts
        contracts = await conn.fetch("""
            SELECT c.contract_number, c.contract_title, c.contract_value, c.status,
                   p.name AS project_name, k.contractor_name
            FROM contracts_core.contracts c
            LEFT JOIN workspace.projects p ON p.id=c.project_id
            LEFT JOIN contracts_core.contractors k ON k.id=c.contractor_id
            WHERE c.tenant_id=$1
        """, tid)

        # journal entries
        journal = await conn.fetch("""
            SELECT je.entry_number, je.description, je.entry_date, je.status,
                   p.name AS project_name,
                   COALESCE(SUM(jl.debit),0) AS total_debit
            FROM accounting_core.journal_entries je
            LEFT JOIN workspace.projects p ON p.id=je.project_id
            LEFT JOIN accounting_core.journal_entry_lines jl ON jl.journal_entry_id=je.id
            WHERE je.tenant_id=$1
            GROUP BY je.id, je.entry_number, je.description, je.entry_date, je.status, p.name
            ORDER BY je.entry_date DESC
        """, tid)

        # correspondence
        incoming = await conn.fetchval("SELECT COUNT(*) FROM admin_core.incoming_letters")
        outgoing = await conn.fetchval("SELECT COUNT(*) FROM admin_core.outgoing_letters")

        # workflow approvals
        approvals = await conn.fetchval(
            "SELECT COUNT(*) FROM workflow_core.approval_requests WHERE tenant_id=$1", tid
        ) if True else 0

        try:
            approvals = await conn.fetchval(
                "SELECT COUNT(*) FROM workflow_core.approval_requests WHERE tenant_id=$1", tid
            )
        except Exception:
            approvals = 0

    finally:
        await conn.close()

    from datetime import datetime
    return {
        "generated_at": datetime.utcnow().isoformat(),
        "tenant_id": tid,
        "summary": {
            "projects": projects,
            "milestones": len(milestones),
            "hr_assignments": len(assignments),
            "contracts": len(contracts),
            "journal_entries": len(journal),
            "incoming_letters": incoming,
            "outgoing_letters": outgoing,
            "workflow_approvals": approvals,
        },
        "milestones": _rows(milestones),
        "hr_assignments": _rows(assignments),
        "contracts": _rows(contracts),
        "journal_entries": _rows(journal),
        "correspondence": {"incoming": incoming, "outgoing": outgoing},
        "workflow": {"approval_requests": approvals},
    }
