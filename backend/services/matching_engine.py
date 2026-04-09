"""
Smart Matching Engine — محرك المطابقة الذكي
==============================================
Automatically compares new asset data against existing records before human review.

Checks performed:
  1. Staff count deviation   (admin — compares Staff_Total vs employees in same project)
  2. Location conflict       (GIS   — ST_DWithin 100m proximity check)
  3. Budget deviation        (Finance — compares vs similar-type asset average)
  4. Duplicate name check    (GIS   — asset with same name in same tenant)

All helpers are async and accept an asyncpg connection pool.
"""

from __future__ import annotations

import logging
import json
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple

logger = logging.getLogger("matching_engine")


# ── Result dataclass ──────────────────────────────────────────────────────────

@dataclass
class MatchResult:
    asset_internal_id: str          # UUID string from workspace.assets.id
    asset_id_label: str             # e.g. "DRW-A1B2C3D4"
    asset_name: str
    asset_type: str

    # Per-dimension flags
    staff_ok: bool = True
    location_ok: bool = True
    budget_ok: bool = True
    duplicate_ok: bool = True

    # Detail lists
    staff_details: Dict[str, Any] = field(default_factory=dict)
    location_details: Dict[str, Any] = field(default_factory=dict)
    budget_details: Dict[str, Any] = field(default_factory=dict)
    duplicate_details: Dict[str, Any] = field(default_factory=dict)

    # Human-readable recommendations (Arabic)
    recommendations: List[str] = field(default_factory=list)

    # Routing decisions
    requires_gis_review: bool = False
    requires_admin_review: bool = False
    requires_finance_review: bool = False

    @property
    def auto_approvable(self) -> bool:
        return (
            self.staff_ok
            and self.location_ok
            and self.budget_ok
            and self.duplicate_ok
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "asset_internal_id": self.asset_internal_id,
            "asset_id_label": self.asset_id_label,
            "asset_name": self.asset_name,
            "asset_type": self.asset_type,
            "auto_approvable": self.auto_approvable,
            "checks": {
                "staff": {"ok": self.staff_ok, **self.staff_details},
                "location": {"ok": self.location_ok, **self.location_details},
                "budget": {"ok": self.budget_ok, **self.budget_details},
                "duplicate": {"ok": self.duplicate_ok, **self.duplicate_details},
            },
            "recommendations": self.recommendations,
            "routing": {
                "requires_gis_review": self.requires_gis_review,
                "requires_admin_review": self.requires_admin_review,
                "requires_finance_review": self.requires_finance_review,
            },
        }


# ── Helpers ───────────────────────────────────────────────────────────────────

def _pool():
    try:
        from main import app
        return app.state.db_pool
    except Exception:
        try:
            from db_pool import get_pool
            return get_pool()
        except Exception as exc:
            raise RuntimeError(f"Cannot get DB pool: {exc}")


# ── Main engine ───────────────────────────────────────────────────────────────

class SmartMatchingEngine:
    """Run all matching checks for a single asset and return a MatchResult."""

    async def match_asset(
        self,
        asset_internal_id: str,
        tenant_id: str,
    ) -> MatchResult:
        """
        Entry point: fetch the asset from DB then run all checks.
        Returns a MatchResult with routing recommendations.
        """
        pool = _pool()
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                SELECT id, asset_id, asset_name, asset_type,
                       properties, geometry,
                       project_id, tenant_id
                FROM workspace.assets
                WHERE id = $1 AND (deleted_at IS NULL OR deleted_at > NOW())
                """,
                asset_internal_id,
            )

        if row is None:
            raise ValueError(f"Asset {asset_internal_id!r} not found")

        props: Dict[str, Any] = json.loads(row["properties"]) if row["properties"] else {}
        result = MatchResult(
            asset_internal_id=str(row["id"]),
            asset_id_label=row["asset_id"] or "",
            asset_name=row["asset_name"] or "",
            asset_type=row["asset_type"] or "",
        )

        pool = _pool()
        async with pool.acquire() as conn:
            # 1. Duplicate name check
            await self._check_duplicate(conn, result, row["asset_name"], str(row["id"]), tenant_id)

            # 2. Location conflict check (only if geometry exists)
            if row["geometry"] is not None:
                await self._check_location(conn, result, str(row["id"]), tenant_id)

            # 3. Staff count check (only for hospital/school-type assets)
            staff_total = self._parse_int(props.get("Staff_Total") or props.get("staff_total"))
            if staff_total and staff_total > 0:
                await self._check_staff_count(conn, result, staff_total, row["project_id"], tenant_id)

            # 4. Budget check (only if budget field present)
            budget = self._parse_float(props.get("budget") or props.get("Budget") or props.get("الميزانية"))
            if budget and budget > 0:
                await self._check_budget(conn, result, budget, row["asset_type"], tenant_id)

        return result

    # ── Check 1: Duplicate name ───────────────────────────────────────────────

    async def _check_duplicate(
        self,
        conn,
        result: MatchResult,
        asset_name: str,
        own_id: str,
        tenant_id: str,
    ) -> None:
        if not asset_name:
            return
        existing = await conn.fetch(
            """
            SELECT asset_id, asset_name
            FROM workspace.assets
            WHERE asset_name ILIKE $1
              AND id <> $2
              AND (tenant_id = $3 OR $3 = '')
              AND deleted_at IS NULL
            LIMIT 5
            """,
            asset_name.strip(),
            own_id,
            tenant_id,
        )
        if existing:
            result.duplicate_ok = False
            result.requires_gis_review = True
            matches = [r["asset_name"] for r in existing]
            result.duplicate_details = {"existing_names": matches}
            result.recommendations.append(
                f"⚠️ يوجد {len(existing)} أصل بنفس الاسم «{asset_name}» — يرجى التحقق من التكرار."
            )
        else:
            result.duplicate_details = {"message": "لا يوجد تكرار في الأسماء"}

    # ── Check 2: Location conflict (100 m radius) ─────────────────────────────

    async def _check_location(
        self,
        conn,
        result: MatchResult,
        own_id: str,
        tenant_id: str,
    ) -> None:
        nearby = await conn.fetch(
            """
            SELECT a.asset_id, a.asset_name,
                   ROUND(ST_Distance(
                       a.geometry::geography,
                       me.geometry::geography
                   )::numeric, 1) AS distance_m
            FROM workspace.assets a
            JOIN workspace.assets me ON me.id = $1
            WHERE a.id <> $1
              AND a.deleted_at IS NULL
              AND (a.tenant_id = $2 OR $2 = '')
              AND a.geometry IS NOT NULL
              AND ST_DWithin(a.geometry::geography, me.geometry::geography, 100)
            ORDER BY distance_m
            LIMIT 10
            """,
            own_id,
            tenant_id,
        )
        if nearby:
            result.location_ok = False
            result.requires_gis_review = True
            conflicts = [
                {"asset_id": r["asset_id"], "name": r["asset_name"], "distance_m": float(r["distance_m"])}
                for r in nearby
            ]
            result.location_details = {"conflicting_assets": conflicts}
            result.recommendations.append(
                f"📍 يوجد {len(nearby)} أصول على بُعد أقل من 100 م — يرجى مراجعة التداخل الجغرافي."
            )
        else:
            result.location_details = {"message": "الموقع لا يتعارض مع أي أصل قائم"}

    # ── Check 3: Staff count vs admin records ─────────────────────────────────

    async def _check_staff_count(
        self,
        conn,
        result: MatchResult,
        staff_total: int,
        project_id: Optional[str],
        tenant_id: str,
    ) -> None:
        """
        Compare Staff_Total (from properties) with the number of employees
        in workspace.employees for the same project.
        Threshold: deviation > 50% flags for admin review.
        """
        if project_id:
            admin_count = await conn.fetchval(
                """
                SELECT COUNT(*) FROM workspace.employees
                WHERE project_id = $1
                """,
                int(project_id),
            )
        else:
            admin_count = await conn.fetchval(
                "SELECT COUNT(*) FROM workspace.employees WHERE tenant_id = $1",
                tenant_id,
            )

        admin_count = admin_count or 0
        deviation_pct = (
            abs(staff_total - admin_count) / max(admin_count, 1) * 100
        )

        result.staff_details = {
            "staff_total_in_data": staff_total,
            "employees_in_admin_db": admin_count,
            "deviation_pct": round(deviation_pct, 1),
        }

        if deviation_pct > 50 or (admin_count == 0 and staff_total > 0):
            result.staff_ok = False
            result.requires_admin_review = True
            result.recommendations.append(
                f"👥 إجمالي الموظفين في البيانات ({staff_total}) يختلف بنسبة "
                f"{deviation_pct:.0f}% عن سجلات الإدارة ({admin_count}) — يرجى المراجعة."
            )
        else:
            result.staff_details["message"] = (
                f"عدد الموظفين ضمن النطاق المتوقع (انحراف {deviation_pct:.0f}%)"
            )

    # ── Check 4: Budget deviation ─────────────────────────────────────────────

    async def _check_budget(
        self,
        conn,
        result: MatchResult,
        budget: float,
        asset_type: str,
        tenant_id: str,
    ) -> None:
        """
        Compare budget against average for same asset_type.
        Threshold: deviation > 30% flags for finance review.
        """
        avg = await conn.fetchval(
            """
            SELECT AVG((properties->>'budget')::numeric)
            FROM workspace.assets
            WHERE asset_type = $1
              AND (tenant_id = $2 OR $2 = '')
              AND deleted_at IS NULL
              AND properties ? 'budget'
              AND (properties->>'budget')::numeric > 0
            """,
            asset_type,
            tenant_id,
        )

        if avg is None or float(avg) == 0:
            result.budget_details = {"message": "لا توجد بيانات ميزانية مقارنة لهذا النوع"}
            return

        avg = float(avg)
        deviation_pct = abs(budget - avg) / avg * 100

        result.budget_details = {
            "new_budget": budget,
            "avg_similar_assets": round(avg, 2),
            "deviation_pct": round(deviation_pct, 1),
        }

        if deviation_pct > 30:
            result.budget_ok = False
            result.requires_finance_review = True
            result.recommendations.append(
                f"💰 الميزانية الجديدة ({budget:,.0f}) تختلف بنسبة {deviation_pct:.0f}% "
                f"عن متوسط الأصول المشابهة ({avg:,.0f}) — يرجى مراجعة القسم المالي."
            )
        else:
            result.budget_details["message"] = (
                f"الميزانية ضمن النطاق المتوقع (انحراف {deviation_pct:.0f}%)"
            )

    # ── Static helpers ────────────────────────────────────────────────────────

    @staticmethod
    def _parse_int(value: Any) -> Optional[int]:
        try:
            return int(float(str(value).replace(",", "")))
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _parse_float(value: Any) -> Optional[float]:
        try:
            return float(str(value).replace(",", ""))
        except (ValueError, TypeError):
            return None


# Module-level singleton
matching_engine = SmartMatchingEngine()
