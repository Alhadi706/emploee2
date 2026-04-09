"""
Asset Type Classifier — Phase 8: Department Competency Routing
==============================================================
Classifies imported/added assets and determines which departments
need to approve them, so each department only sees what's relevant.

Classification Logic:
  LOCATION_ONLY  → GIS only
  ADMIN_ONLY     → Admin only
  FINANCE_ONLY   → Finance only
  ADMIN_FINANCE  → Admin then Finance
  GIS_ADMIN      → GIS then Admin
  FULL           → GIS → Admin → Finance
"""

from enum import Enum
from typing import Tuple


class DataCategory(Enum):
    LOCATION_ONLY = "location_only"   # GIS only
    ADMIN_ONLY    = "admin_only"       # Admin only
    FINANCE_ONLY  = "finance_only"     # Finance only
    ADMIN_FINANCE = "admin_finance"    # Admin → Finance
    GIS_ADMIN     = "gis_admin"        # GIS → Admin
    FULL          = "full"             # GIS → Admin → Finance


# Keyword sets (Arabic + English) for each data domain
_LOCATION_KEYS = {
    'lat', 'lon', 'lng', 'latitude', 'longitude', 'coordinates',
    'geometry', 'location', 'point', 'northing', 'easting',
    'إحداثيات', 'موقع', 'خط_عرض', 'خط_طول', 'إحداثية', 'coord',
}

_ADMIN_KEYS = {
    'employee', 'staff', 'full_name', 'department', 'project',
    'position', 'job_title', 'personnel', 'worker', 'manager', 'supervisor',
    'المدير', 'موظف', 'الاسم', 'القسم', 'الوظيفة', 'المشروع', 'موظفين',
    'اسم_المدرسة', 'مدير', 'عدد_المعلمين', 'حالة_الصيانة', 'school',
}

_FINANCE_KEYS = {
    'budget', 'cost', 'amount', 'salary', 'expense', 'price', 'value',
    'revenue', 'payment', 'invoice', 'financial', 'fund', 'grant', 'tax',
    'ميزانية', 'تكلفة', 'راتب', 'مصروف', 'مبلغ', 'سعر', 'قيمة', 'دفع',
}


def _key_matches(prop_keys: list[str], keyword_set: set[str]) -> bool:
    """Check if any property key (lowercased) matches the keyword set."""
    for k in prop_keys:
        k_lower = str(k).lower().replace(' ', '_').replace('-', '_')
        # Exact match first
        if k_lower in keyword_set:
            return True
        # Partial containment — only for keywords >= 4 chars to avoid false positives
        for kw in keyword_set:
            if len(kw) >= 4 and len(k_lower) >= 4:
                if kw in k_lower or k_lower in kw:
                    return True
    return False


def classify_asset(properties: dict, source_type: str, has_geometry: bool = False) -> DataCategory:
    """
    Determine what approvals an asset needs.

    Args:
        properties:   The asset's properties dict (from uploaded file or manual entry)
        source_type:  'file_upload' | 'map_drawing' | 'admin_manual_entry' | 'finance_manual_entry'
        has_geometry: Whether the asset has lat/lon coordinates

    Returns:
        DataCategory indicating required approval chain
    """
    # Map drawings always need GIS only — location validation is the only concern
    if source_type == 'map_drawing':
        return DataCategory.LOCATION_ONLY

    # Finance department entries need Finance only
    if source_type == 'finance_manual_entry':
        return DataCategory.FINANCE_ONLY

    # Admin manual entries need Admin (possibly Finance too)
    if source_type == 'admin_manual_entry':
        prop_keys = list(properties.keys())
        has_finance = _key_matches(prop_keys, _FINANCE_KEYS)
        return DataCategory.ADMIN_FINANCE if has_finance else DataCategory.ADMIN_ONLY

    # File uploads — inspect the data
    prop_keys = list(properties.keys())
    has_location = has_geometry or _key_matches(prop_keys, _LOCATION_KEYS)
    has_admin    = _key_matches(prop_keys, _ADMIN_KEYS)
    has_finance  = _key_matches(prop_keys, _FINANCE_KEYS)

    # Pure location (e.g. infrastructure coords, road points)
    if has_location and not has_admin and not has_finance:
        return DataCategory.LOCATION_ONLY

    # Pure admin (e.g. employee names, departments — no coords, no finance)
    if has_admin and not has_location and not has_finance:
        return DataCategory.ADMIN_ONLY

    # Pure financial (e.g. budget tables)
    if has_finance and not has_location and not has_admin:
        return DataCategory.FINANCE_ONLY

    # Admin + Finance (e.g. project cost sheets)
    if has_admin and has_finance and not has_location:
        return DataCategory.ADMIN_FINANCE

    # Location + Admin (e.g. schools with staff counts)
    if has_location and has_admin and not has_finance:
        return DataCategory.GIS_ADMIN

    # Everything else (location + finance, or all three) → full review
    return DataCategory.FULL


def get_initial_approval_state(category: DataCategory) -> Tuple[bool, bool, bool, str]:
    """
    Return initial approval flags and starting review_level for a category.

    Returns:
        (gis_approved, admin_approved, fin_approved, review_level)
    """
    mapping = {
        DataCategory.LOCATION_ONLY: (False, True,  True,  'gis'),
        DataCategory.ADMIN_ONLY:    (True,  False, True,  'admin'),
        DataCategory.FINANCE_ONLY:  (True,  True,  False, 'finance'),
        DataCategory.ADMIN_FINANCE: (True,  False, False, 'admin'),
        DataCategory.GIS_ADMIN:     (False, False, True,  'gis'),
        DataCategory.FULL:          (False, False, False, 'gis'),
    }
    return mapping[category]


def get_next_review_level(category: DataCategory, current_approvals: dict) -> str | None:
    """
    Determine the next reviewer after a department approves.

    Args:
        category:          The asset's DataCategory
        current_approvals: dict with keys 'gis_approved', 'admin_approved', 'fin_approved'

    Returns:
        next review_level string, or 'completed' if all done
    """
    gis = current_approvals.get('gis_approved', False)
    adm = current_approvals.get('admin_approved', False)
    fin = current_approvals.get('fin_approved', False)

    if gis and adm and fin:
        return 'completed'

    # Routing chains per category
    if category == DataCategory.LOCATION_ONLY:
        return 'completed' if gis else 'gis'

    if category == DataCategory.ADMIN_ONLY:
        return 'completed' if adm else 'admin'

    if category == DataCategory.FINANCE_ONLY:
        return 'completed' if fin else 'finance'

    if category == DataCategory.ADMIN_FINANCE:
        if not adm:
            return 'admin'
        return 'completed' if fin else 'finance'

    if category == DataCategory.GIS_ADMIN:
        if not gis:
            return 'gis'
        return 'completed' if adm else 'admin'

    # FULL: gis → admin → finance
    if not gis:
        return 'gis'
    if not adm:
        return 'admin'
    return 'completed' if fin else 'finance'
