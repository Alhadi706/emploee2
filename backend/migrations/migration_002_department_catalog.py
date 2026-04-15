#!/usr/bin/env python3
"""
Migration 002: Department Catalog Foundation
=============================================
Creates:
  - platform_department_catalog    (global catalog — 24 department templates)
  - catalog_applicability          (entity_type × catalog mapping)
  - tenant_department_activations  (per-tenant activation records)

Seeds:
  - 24 department templates (7 mandatory Libya municipal + general set)
  - Applicability mapping for 7 entity_types:
      municipality_ly, ministry_ly, governorate_ly, authority_ly,
      national_agency, public_company, oil_company, other_gov
  - Test: activates 3 mandatory departments for INFRA_OPS

Compatibility:
  - admin_core.departments (0 rows) — no FK added now; deferred
  - workspace.departments (6 rows) — unrelated engineering feature; untouched
  - tenant_configuration_engine departments table — aspirational code; DB tables absent
  - No public.departments conflict (does not exist)

Idempotent: safe to run multiple times.
"""
import asyncio
import asyncpg
import os
from pathlib import Path

# ── Load .env ────────────────────────────────────────────────
_env = Path(__file__).parent.parent / ".env"
if _env.exists():
    for _line in _env.read_text().splitlines():
        _line = _line.strip()
        if _line and not _line.startswith("#") and "=" in _line:
            k, v = _line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

DB = dict(
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", 5433)),
    user=os.getenv("DB_USER", "digital"),
    password=os.getenv("DB_PASSWORD", ""),
    database=os.getenv("DB_NAME", "digital_employees"),
)

# ═══════════════════════════════════════════════════════════════
# DDL
# ═══════════════════════════════════════════════════════════════

_DDL_CATALOG = """
CREATE TABLE IF NOT EXISTS platform_department_catalog (
    catalog_id          SERIAL PRIMARY KEY,
    department_code     VARCHAR(60) UNIQUE NOT NULL,
    name_ar             VARCHAR(200) NOT NULL,
    name_en             VARCHAR(200),
    category            VARCHAR(50) NOT NULL,
    -- 'administrative' | 'financial' | 'technical' | 'legal' | 'social'
    -- | 'hr' | 'it' | 'oversight' | 'operational' | 'strategic'

    ui_icon             VARCHAR(60) DEFAULT 'building-2',
    ui_color            VARCHAR(7)  DEFAULT '#6366f1',
    frontend_route      VARCHAR(200),
    -- null = generic shell /dashboard/departments/[code]
    -- set = dedicated page exists e.g. /dashboard/admin-gateway/hr

    description_ar      TEXT,
    display_order       SMALLINT DEFAULT 99,
    is_active           BOOLEAN DEFAULT TRUE,
    created_at          TIMESTAMPTZ DEFAULT NOW(),

    CONSTRAINT catalog_valid_category CHECK (category IN (
        'administrative', 'financial', 'technical', 'legal', 'social',
        'hr', 'it', 'oversight', 'operational', 'strategic'
    ))
);
"""

_DDL_CATALOG_INDEXES = """
CREATE INDEX IF NOT EXISTS idx_catalog_category
    ON platform_department_catalog(category) WHERE is_active;
CREATE INDEX IF NOT EXISTS idx_catalog_code
    ON platform_department_catalog(department_code);
"""

# entity_type values must align with institution_registry.entity_type CHECK constraint
# + the expanded tenants.organization_type values
_DDL_APPLICABILITY = """
CREATE TABLE IF NOT EXISTS catalog_applicability (
    catalog_id      INTEGER NOT NULL
        REFERENCES platform_department_catalog(catalog_id) ON DELETE CASCADE,
    entity_type     VARCHAR(50) NOT NULL,
    -- Must be one of: ministry | national_authority | national_agency | governorate
    --   municipality | local_branch | directorate | center
    --   oil_company  | public_company | other_gov
    --   (+ legacy tenant organization_type values for backward compat)
    --   ministry_ly | governorate_ly | municipality_ly | local_branch_ly
    --   directorate_ly | center_ly | authority_ly

    is_mandatory    BOOLEAN DEFAULT FALSE,
    is_recommended  BOOLEAN DEFAULT TRUE,
    display_order   SMALLINT DEFAULT 99,

    PRIMARY KEY (catalog_id, entity_type)
);
"""

_DDL_APPLICABILITY_INDEXES = """
CREATE INDEX IF NOT EXISTS idx_applicability_entity_type
    ON catalog_applicability(entity_type);
CREATE INDEX IF NOT EXISTS idx_applicability_mandatory
    ON catalog_applicability(entity_type, is_mandatory) WHERE is_mandatory;
"""

_DDL_ACTIVATIONS = """
CREATE TABLE IF NOT EXISTS tenant_department_activations (
    activation_id   SERIAL PRIMARY KEY,
    tenant_id       UUID NOT NULL REFERENCES tenants(tenant_id) ON DELETE CASCADE,
    catalog_id      INTEGER NOT NULL
        REFERENCES platform_department_catalog(catalog_id) ON DELETE RESTRICT,
    manager_user_id VARCHAR(100),              -- NULL = pending manager assignment
    activated_at    TIMESTAMPTZ DEFAULT NOW(),
    activated_by    VARCHAR(100) NOT NULL,
    status          VARCHAR(30) DEFAULT 'pending_manager',
    -- 'pending_manager' | 'active' | 'suspended'
    custom_name_ar  VARCHAR(200),              -- tenant override of catalog name_ar

    UNIQUE (tenant_id, catalog_id),
    CONSTRAINT activation_valid_status CHECK (status IN (
        'pending_manager', 'active', 'suspended'
    ))
);
"""

_DDL_ACTIVATIONS_INDEXES = """
CREATE INDEX IF NOT EXISTS idx_activations_tenant
    ON tenant_department_activations(tenant_id);
CREATE INDEX IF NOT EXISTS idx_activations_catalog
    ON tenant_department_activations(catalog_id);
CREATE INDEX IF NOT EXISTS idx_activations_status
    ON tenant_department_activations(tenant_id, status);
"""

# ═══════════════════════════════════════════════════════════════
# SEED — platform_department_catalog
# ═══════════════════════════════════════════════════════════════
# Fields: (department_code, name_ar, name_en, category, ui_icon, ui_color, frontend_route, description_ar, display_order)

CATALOG_SEED = [
    # ── MANDATORY for municipality_ly (Law 59) ─────────── order 1-7
    ("DEPT_ADMIN_FINANCE",   "الشؤون الإدارية والمالية",       "Administrative & Financial Affairs",
     "administrative", "landmark",        "#3b82f6", None,
     "تختص بإدارة الشؤون الإدارية والمالية وشؤون الموظفين وصرف الرواتب", 1),

    ("DEPT_TECH_INFRA",      "الخدمات الفنية والبنية التحتية", "Technical & Infrastructure Services",
     "technical",      "wrench",          "#f59e0b", "/dashboard/admin-gateway/maintenance",
     "تختص بصيانة الطرق والمرافق والبنية التحتية العامة", 2),

    ("DEPT_SOCIAL",          "الشؤون الاجتماعية والرياضة",     "Social Affairs & Sports",
     "social",         "heart-handshake", "#10b981", None,
     "تختص بالخدمات الاجتماعية والرعاية الأسرية والأنشطة الرياضية", 3),

    ("DEPT_URBAN_PLANNING",  "التخطيط والتصميم العمراني",       "Urban Planning & Design",
     "strategic",      "map",             "#8b5cf6", "/dashboard/admin-gateway/projects",
     "تختص بتخطيط المناطق العمرانية وإصدار تراخيص البناء", 4),

    ("DEPT_LEGAL",           "الشؤون القانونية",                "Legal Affairs",
     "legal",          "scale",           "#ef4444", None,
     "تختص بالشؤون القانونية والعقود والتقاضي", 5),

    ("DEPT_CIVIL_REG",       "سجل السكان والأحوال المدنية",    "Civil Registry & Population",
     "administrative", "id-card",         "#06b6d4", None,
     "تختص بتسجيل المواليد والوفيات والزواج والطلاق وإصدار الوثائق", 6),

    ("DEPT_AUDIT",           "المراقبة الداخلية",               "Internal Audit & Control",
     "oversight",      "shield-check",    "#dc2626", None,
     "تختص بالرقابة الداخلية والتفتيش المالي والإداري", 7),

    # ── RECOMMENDED for municipality_ly ─────────── order 8-14
    ("DEPT_IT",              "تقنية المعلومات",                 "Information Technology",
     "it",             "cpu",             "#6366f1", "/dashboard/admin-gateway/assets",
     "تختص بالبنية التحتية الرقمية والأنظمة والشبكات", 8),

    ("DEPT_HR",              "الموارد البشرية",                 "Human Resources",
     "hr",             "users",           "#14b8a6", "/dashboard/admin-gateway/hr",
     "تختص بإدارة الموظفين والتدريب والتوظيف والمسار الوظيفي", 9),

    ("DEPT_PROCUREMENT",     "المشتريات والعقود",               "Procurement & Contracts",
     "financial",      "shopping-cart",   "#f97316", None,
     "تختص بالمناقصات والمشتريات وإبرام العقود", 10),

    ("DEPT_PUBLIC_HEALTH",   "الصحة العامة والبيئة",            "Public Health & Environment",
     "social",         "activity",        "#84cc16", None,
     "تختص بالرقابة الصحية البيئية والوقاية من الأوبئة", 11),

    ("DEPT_ENVIRONMENT",     "الشؤون البيئية",                  "Environmental Affairs",
     "technical",      "leaf",            "#22c55e", None,
     "تختص بحماية البيئة ومعالجة النفايات والمساحات الخضراء", 12),

    ("DEPT_ENGINEERING",     "الهندسة والمشاريع",               "Engineering & Projects",
     "technical",      "hard-hat",        "#d97706", "/dashboard/admin-gateway/projects",
     "تختص بالإشراف الهندسي وتنفيذ المشاريع الرأسمالية", 13),

    ("DEPT_COMMUNICATIONS",  "الاتصال والعلاقات المجتمعية",    "Community Communication & PR",
     "social",         "megaphone",       "#a855f7", None,
     "تختص بالتواصل المجتمعي والإعلام وشؤون الجمهور", 14),

    # ── GENERAL — common across ministries, authorities, companies ─ order 20+
    ("DEPT_FINANCE",         "الشؤون المالية والميزانية",       "Finance & Budget",
     "financial",      "banknote",        "#16a34a", None,
     "تختص بإعداد الميزانية والحسابات الختامية والرقابة المالية", 20),

    ("DEPT_ADMIN",           "الشؤون الإدارية",                 "Administrative Affairs",
     "administrative", "building",        "#64748b", None,
     "تختص بالإدارة العامة وشؤون الموظفين والتوثيق", 21),

    ("DEPT_STRATEGY",        "التخطيط الاستراتيجي والمتابعة",   "Strategic Planning & Follow-up",
     "strategic",      "target",          "#7c3aed", None,
     "تختص بوضع الخطط الاستراتيجية ومتابعة تنفيذها وقياس الأداء", 22),

    ("DEPT_OPERATIONS",      "العمليات والتشغيل",               "Operations & Maintenance",
     "operational",    "settings",        "#0ea5e9", None,
     "تختص بالعمليات اليومية والصيانة الدورية للمرافق", 23),

    ("DEPT_QA",              "الجودة والتميز المؤسسي",          "Quality Assurance & Excellence",
     "oversight",      "award",           "#be185d", None,
     "تختص بمعايير الجودة وتطوير الأداء المؤسسي", 24),

    ("DEPT_SECURITY",        "الأمن والسلامة المهنية",          "Security & Occupational Safety",
     "operational",    "shield",          "#b91c1c", None,
     "تختص بأمن المنشآت والسلامة المهنية وإدارة المخاطر", 25),

    ("DEPT_EDUCATION",       "التعليم والتدريب",                "Education & Training",
     "social",         "graduation-cap",  "#2563eb", None,
     "تختص بشؤون التعليم والتدريب المهني وتطوير القدرات", 26),

    ("DEPT_MONITORING",      "المتابعة والتفتيش",               "Monitoring & Inspection",
     "oversight",      "eye",             "#dc2626", None,
     "تختص بمتابعة تنفيذ القرارات والتفتيش الميداني", 27),

    ("DEPT_EXECUTIVE",       "مكتب المدير العام",               "Director General's Office",
     "administrative", "briefcase",       "#1e293b", None,
     "المكتب التنفيذي للمدير العام والإدارة العليا", 28),

    ("DEPT_OIL_PRODUCTION",  "العمليات النفطية والإنتاج",       "Oil Operations & Production",
     "operational",    "fuel",            "#78350f", None,
     "تختص بعمليات استخراج النفط والغاز وتشغيل الحقول", 29),
]

# ═══════════════════════════════════════════════════════════════
# SEED — catalog_applicability
#
# Structure: (department_code, entity_type, is_mandatory, is_recommended, display_order)
# entity_type values align with institution_registry.entity_type CHECK
# + municipality_ly / ministry_ly aliases used in tenants.organization_type
# ═══════════════════════════════════════════════════════════════

APPLICABILITY_SEED = [
    # ─────────────────────────────────────────────────
    # municipality (bare) + municipality_ly (Law 59)
    # Same mapping applied to both for compatibility
    # ─────────────────────────────────────────────────
    # Mandatory (7)
    *[("DEPT_ADMIN_FINANCE",  t, True,  True,  1) for t in ("municipality", "municipality_ly")],
    *[("DEPT_TECH_INFRA",     t, True,  True,  2) for t in ("municipality", "municipality_ly")],
    *[("DEPT_SOCIAL",         t, True,  True,  3) for t in ("municipality", "municipality_ly")],
    *[("DEPT_URBAN_PLANNING", t, True,  True,  4) for t in ("municipality", "municipality_ly")],
    *[("DEPT_LEGAL",          t, True,  True,  5) for t in ("municipality", "municipality_ly")],
    *[("DEPT_CIVIL_REG",      t, True,  True,  6) for t in ("municipality", "municipality_ly")],
    *[("DEPT_AUDIT",          t, True,  True,  7) for t in ("municipality", "municipality_ly")],
    # Recommended (7)
    *[("DEPT_IT",             t, False, True,  8) for t in ("municipality", "municipality_ly")],
    *[("DEPT_HR",             t, False, True,  9) for t in ("municipality", "municipality_ly")],
    *[("DEPT_PROCUREMENT",    t, False, True, 10) for t in ("municipality", "municipality_ly")],
    *[("DEPT_PUBLIC_HEALTH",  t, False, True, 11) for t in ("municipality", "municipality_ly")],
    *[("DEPT_ENVIRONMENT",    t, False, True, 12) for t in ("municipality", "municipality_ly")],
    *[("DEPT_ENGINEERING",    t, False, True, 13) for t in ("municipality", "municipality_ly")],
    *[("DEPT_COMMUNICATIONS", t, False, True, 14) for t in ("municipality", "municipality_ly")],

    # ─────────────────────────────────────────────────
    # ministry + ministry_ly
    # ─────────────────────────────────────────────────
    # Mandatory (5)
    *[("DEPT_ADMIN",          t, True,  True,  1) for t in ("ministry", "ministry_ly")],
    *[("DEPT_FINANCE",        t, True,  True,  2) for t in ("ministry", "ministry_ly")],
    *[("DEPT_LEGAL",          t, True,  True,  3) for t in ("ministry", "ministry_ly")],
    *[("DEPT_AUDIT",          t, True,  True,  4) for t in ("ministry", "ministry_ly")],
    *[("DEPT_HR",             t, True,  True,  5) for t in ("ministry", "ministry_ly")],
    # Recommended (6)
    *[("DEPT_IT",             t, False, True,  6) for t in ("ministry", "ministry_ly")],
    *[("DEPT_PROCUREMENT",    t, False, True,  7) for t in ("ministry", "ministry_ly")],
    *[("DEPT_STRATEGY",       t, False, True,  8) for t in ("ministry", "ministry_ly")],
    *[("DEPT_COMMUNICATIONS", t, False, True,  9) for t in ("ministry", "ministry_ly")],
    *[("DEPT_QA",             t, False, True, 10) for t in ("ministry", "ministry_ly")],
    *[("DEPT_MONITORING",     t, False, True, 11) for t in ("ministry", "ministry_ly")],

    # ─────────────────────────────────────────────────
    # governorate + governorate_ly
    # ─────────────────────────────────────────────────
    # Mandatory (3)
    *[("DEPT_ADMIN",          t, True,  True,  1) for t in ("governorate", "governorate_ly")],
    *[("DEPT_LEGAL",          t, True,  True,  2) for t in ("governorate", "governorate_ly")],
    *[("DEPT_AUDIT",          t, True,  True,  3) for t in ("governorate", "governorate_ly")],
    # Recommended (5)
    *[("DEPT_SOCIAL",         t, False, True,  4) for t in ("governorate", "governorate_ly")],
    *[("DEPT_TECH_INFRA",     t, False, True,  5) for t in ("governorate", "governorate_ly")],
    *[("DEPT_URBAN_PLANNING", t, False, True,  6) for t in ("governorate", "governorate_ly")],
    *[("DEPT_STRATEGY",       t, False, True,  7) for t in ("governorate", "governorate_ly")],
    *[("DEPT_MONITORING",     t, False, True,  8) for t in ("governorate", "governorate_ly")],

    # ─────────────────────────────────────────────────
    # national_authority + authority_ly
    # ─────────────────────────────────────────────────
    # Mandatory (4)
    *[("DEPT_ADMIN",          t, True,  True,  1) for t in ("national_authority", "authority_ly")],
    *[("DEPT_FINANCE",        t, True,  True,  2) for t in ("national_authority", "authority_ly")],
    *[("DEPT_LEGAL",          t, True,  True,  3) for t in ("national_authority", "authority_ly")],
    *[("DEPT_AUDIT",          t, True,  True,  4) for t in ("national_authority", "authority_ly")],
    # Recommended (5)
    *[("DEPT_HR",             t, False, True,  5) for t in ("national_authority", "authority_ly")],
    *[("DEPT_IT",             t, False, True,  6) for t in ("national_authority", "authority_ly")],
    *[("DEPT_PROCUREMENT",    t, False, True,  7) for t in ("national_authority", "authority_ly")],
    *[("DEPT_STRATEGY",       t, False, True,  8) for t in ("national_authority", "authority_ly")],
    *[("DEPT_QA",             t, False, True,  9) for t in ("national_authority", "authority_ly")],

    # ─────────────────────────────────────────────────
    # national_agency + agency (legacy)
    # ─────────────────────────────────────────────────
    # Mandatory (4)
    *[("DEPT_ADMIN",          t, True,  True,  1) for t in ("national_agency", "agency")],
    *[("DEPT_FINANCE",        t, True,  True,  2) for t in ("national_agency", "agency")],
    *[("DEPT_LEGAL",          t, True,  True,  3) for t in ("national_agency", "agency")],
    *[("DEPT_AUDIT",          t, True,  True,  4) for t in ("national_agency", "agency")],
    # Recommended (4)
    *[("DEPT_HR",             t, False, True,  5) for t in ("national_agency", "agency")],
    *[("DEPT_IT",             t, False, True,  6) for t in ("national_agency", "agency")],
    *[("DEPT_PROCUREMENT",    t, False, True,  7) for t in ("national_agency", "agency")],
    *[("DEPT_MONITORING",     t, False, True,  8) for t in ("national_agency", "agency")],

    # ─────────────────────────────────────────────────
    # public_company + general company (legacy)
    # ─────────────────────────────────────────────────
    # Mandatory (6)
    ("DEPT_ADMIN",            "public_company", True,  True,  1),
    ("DEPT_FINANCE",          "public_company", True,  True,  2),
    ("DEPT_LEGAL",            "public_company", True,  True,  3),
    ("DEPT_AUDIT",            "public_company", True,  True,  4),
    ("DEPT_HR",               "public_company", True,  True,  5),
    ("DEPT_OPERATIONS",       "public_company", True,  True,  6),
    # Recommended (4)
    ("DEPT_IT",               "public_company", False, True,  7),
    ("DEPT_PROCUREMENT",      "public_company", False, True,  8),
    ("DEPT_QA",               "public_company", False, True,  9),
    ("DEPT_STRATEGY",         "public_company", False, True, 10),

    # ─────────────────────────────────────────────────
    # oil_company
    # ─────────────────────────────────────────────────
    # Mandatory (6)
    ("DEPT_OIL_PRODUCTION",   "oil_company", True,  True,  1),
    ("DEPT_ADMIN",            "oil_company", True,  True,  2),
    ("DEPT_FINANCE",          "oil_company", True,  True,  3),
    ("DEPT_LEGAL",            "oil_company", True,  True,  4),
    ("DEPT_AUDIT",            "oil_company", True,  True,  5),
    ("DEPT_ENGINEERING",      "oil_company", True,  True,  6),
    # Recommended (5)
    ("DEPT_HR",               "oil_company", False, True,  7),
    ("DEPT_IT",               "oil_company", False, True,  8),
    ("DEPT_PROCUREMENT",      "oil_company", False, True,  9),
    ("DEPT_SECURITY",         "oil_company", False, True, 10),
    ("DEPT_QA",               "oil_company", False, True, 11),

    # ─────────────────────────────────────────────────
    # other_gov + government (legacy)
    # ─────────────────────────────────────────────────
    # Mandatory (4)
    *[("DEPT_ADMIN",          t, True,  True,  1) for t in ("other_gov", "government")],
    *[("DEPT_FINANCE",        t, True,  True,  2) for t in ("other_gov", "government")],
    *[("DEPT_LEGAL",          t, True,  True,  3) for t in ("other_gov", "government")],
    *[("DEPT_AUDIT",          t, True,  True,  4) for t in ("other_gov", "government")],
    # Recommended (3)
    *[("DEPT_HR",             t, False, True,  5) for t in ("other_gov", "government")],
    *[("DEPT_IT",             t, False, True,  6) for t in ("other_gov", "government")],
    *[("DEPT_MONITORING",     t, False, True,  7) for t in ("other_gov", "government")],
]


# ═══════════════════════════════════════════════════════════════
# MIGRATION RUNNER
# ═══════════════════════════════════════════════════════════════

async def run_migration(conn):
    print("=" * 64)
    print("  MIGRATION 002 — DEPARTMENT CATALOG FOUNDATION")
    print("=" * 64)

    # Step 1: platform_department_catalog
    print("\n[1/4] Creating platform_department_catalog...")
    await conn.execute(_DDL_CATALOG)
    await conn.execute(_DDL_CATALOG_INDEXES)
    print("      ✓ Table + 2 indexes")

    # Step 2: catalog_applicability
    print("\n[2/4] Creating catalog_applicability...")
    await conn.execute(_DDL_APPLICABILITY)
    await conn.execute(_DDL_APPLICABILITY_INDEXES)
    print("      ✓ Table + 2 indexes")

    # Step 3: tenant_department_activations
    print("\n[3/4] Creating tenant_department_activations...")
    await conn.execute(_DDL_ACTIVATIONS)
    await conn.execute(_DDL_ACTIVATIONS_INDEXES)
    print("      ✓ Table + 3 indexes")

    # Step 4: Seed catalog
    print("\n[4/4] Seeding platform_department_catalog...")
    for entry in CATALOG_SEED:
        code, name_ar, name_en, cat, icon, color, route, desc, order_ = entry
        await conn.execute(
            """
            INSERT INTO platform_department_catalog
                (department_code, name_ar, name_en, category,
                 ui_icon, ui_color, frontend_route, description_ar, display_order)
            VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9)
            ON CONFLICT (department_code) DO UPDATE
                SET name_ar       = EXCLUDED.name_ar,
                    name_en       = EXCLUDED.name_en,
                    category      = EXCLUDED.category,
                    ui_icon       = EXCLUDED.ui_icon,
                    ui_color      = EXCLUDED.ui_color,
                    frontend_route= EXCLUDED.frontend_route,
                    description_ar= EXCLUDED.description_ar,
                    display_order = EXCLUDED.display_order
            """,
            code, name_ar, name_en, cat, icon, color, route, desc, order_,
        )
    cat_count = await conn.fetchval("SELECT COUNT(*) FROM platform_department_catalog")
    print(f"      ✓ {cat_count} department templates in catalog")

    # Seed applicability
    print("\n[4b] Seeding catalog_applicability...")
    for code, entity_type, mandatory, recommended, order_ in APPLICABILITY_SEED:
        cid = await conn.fetchval(
            "SELECT catalog_id FROM platform_department_catalog WHERE department_code=$1", code
        )
        if cid is None:
            print(f"      ⚠ SKIP: catalog_id not found for {code}")
            continue
        await conn.execute(
            """
            INSERT INTO catalog_applicability (catalog_id, entity_type, is_mandatory, is_recommended, display_order)
            VALUES ($1,$2,$3,$4,$5)
            ON CONFLICT (catalog_id, entity_type) DO UPDATE
                SET is_mandatory   = EXCLUDED.is_mandatory,
                    is_recommended = EXCLUDED.is_recommended,
                    display_order  = EXCLUDED.display_order
            """,
            cid, entity_type, mandatory, recommended, order_,
        )
    appl_count = await conn.fetchval("SELECT COUNT(*) FROM catalog_applicability")
    mandatory_count = await conn.fetchval("SELECT COUNT(*) FROM catalog_applicability WHERE is_mandatory")
    print(f"      ✓ {appl_count} applicability entries ({mandatory_count} mandatory)")


# ═══════════════════════════════════════════════════════════════
# VALIDATION TEST SUITE
# ═══════════════════════════════════════════════════════════════

async def run_validation(conn):
    print("\n" + "=" * 64)
    print("  VALIDATION TEST SUITE")
    print("=" * 64)
    results = []

    # Get INFRA_OPS tenant_id
    infra = await conn.fetchrow(
        """
        SELECT t.tenant_id, t.tenant_code, t.registry_entity_id,
               r.entity_type
          FROM tenants t
          LEFT JOIN institution_registry r ON r.registry_id = t.registry_entity_id
         WHERE t.tenant_code = 'INFRA_OPS'
        """
    )
    if not infra:
        results.append("FATAL: INFRA_OPS tenant not found")
        return results

    tenant_id = infra["tenant_id"]
    entity_type = infra["entity_type"] or "public_company"  # fallback
    print(f"\n  INFRA_OPS: tenant_id={tenant_id}, entity_type={entity_type}")

    # V1: catalog for public_company returns correct departments
    print("\n[V1] GET catalog for public_company...")
    depts = await conn.fetch(
        """
        SELECT c.department_code, c.name_ar, c.category,
               a.is_mandatory, a.is_recommended, a.display_order
          FROM platform_department_catalog c
          JOIN catalog_applicability a ON a.catalog_id = c.catalog_id
         WHERE a.entity_type = $1 AND c.is_active = TRUE
         ORDER BY a.display_order
        """,
        entity_type,
    )
    assert len(depts) >= 6, f"Expected ≥6 departments for {entity_type}, got {len(depts)}"
    mandatory = [d for d in depts if d["is_mandatory"]]
    assert len(mandatory) >= 4, f"Expected ≥4 mandatory for {entity_type}"
    results.append(f"V1 ✓  public_company: {len(depts)} depts ({len(mandatory)} mandatory)")
    print(f"       {len(depts)} departments ({len(mandatory)} mandatory)  ✓")

    # V2: municipality_ly mandatory = exactly 7
    print("\n[V2] GET catalog for municipality_ly — mandatory count = 7...")
    mun_depts = await conn.fetch(
        """
        SELECT c.department_code, a.is_mandatory
          FROM platform_department_catalog c
          JOIN catalog_applicability a ON a.catalog_id = c.catalog_id
         WHERE a.entity_type = 'municipality_ly' AND c.is_active = TRUE
         ORDER BY a.display_order
        """
    )
    mun_mandatory = [d for d in mun_depts if d["is_mandatory"]]
    assert len(mun_mandatory) == 7, f"Expected 7 mandatory, got {len(mun_mandatory)}: {[d['department_code'] for d in mun_mandatory]}"
    assert len(mun_depts) == 14, f"Expected 14 total (7+7), got {len(mun_depts)}"
    results.append(f"V2 ✓  municipality_ly: {len(mun_depts)} total, {len(mun_mandatory)} mandatory (Law 59 compliant)")
    print(f"       municipality_ly: {len(mun_depts)} total, {len(mun_mandatory)} mandatory  ✓")

    # V3: batch activation — activate 3 mandatory departments for INFRA_OPS
    print("\n[V3] POST batch activation for INFRA_OPS (3 departments)...")
    await conn.execute("SAVEPOINT sp_activation")
    to_activate = ["DEPT_ADMIN", "DEPT_FINANCE", "DEPT_LEGAL"]
    activated_ids = []
    for code in to_activate:
        cid = await conn.fetchval(
            "SELECT catalog_id FROM platform_department_catalog WHERE department_code=$1", code
        )
        row = await conn.fetchrow(
            """
            INSERT INTO tenant_department_activations
                (tenant_id, catalog_id, activated_by, status)
            VALUES ($1,$2,'migration_002_test','pending_manager')
            ON CONFLICT (tenant_id, catalog_id) DO UPDATE
                SET activated_by = EXCLUDED.activated_by
            RETURNING activation_id, catalog_id, status
            """,
            tenant_id, cid,
        )
        activated_ids.append(row["activation_id"])
    assert len(activated_ids) == 3, "Expected 3 activation records"
    results.append(f"V3 ✓  batch activation: {len(activated_ids)} records created for INFRA_OPS")
    print(f"       Activated: {to_activate}  ✓")

    # V4: GET activated departments returns merged metadata
    print("\n[V4] GET activated departments for INFRA_OPS (merged metadata)...")
    activated = await conn.fetch(
        """
        SELECT c.department_code, c.name_ar, c.category, c.ui_icon,
               c.ui_color, c.frontend_route,
               a2.is_mandatory,
               act.status, act.manager_user_id, act.custom_name_ar
          FROM tenant_department_activations act
          JOIN platform_department_catalog c ON c.catalog_id = act.catalog_id
          LEFT JOIN catalog_applicability a2
               ON a2.catalog_id = c.catalog_id AND a2.entity_type = $2
         WHERE act.tenant_id = $1
         ORDER BY c.display_order
        """,
        tenant_id, entity_type,
    )
    assert len(activated) == 3, f"Expected 3 activated departments, got {len(activated)}"
    for d in activated:
        assert d["department_code"] is not None
        assert d["name_ar"] is not None
        assert d["ui_icon"] is not None
    results.append(f"V4 ✓  activated departments return full metadata: {[d['department_code'] for d in activated]}")
    print(f"       {[d['department_code'] for d in activated]}  ✓")

    # V5: manager assignment changes status to active
    print("\n[V5] Assign manager → status changes to active...")
    act_id = activated_ids[0]
    await conn.execute(
        """
        UPDATE tenant_department_activations
           SET manager_user_id = 'test_manager_001', status = 'active'
         WHERE activation_id = $1
        """,
        act_id,
    )
    updated = await conn.fetchrow(
        "SELECT status, manager_user_id FROM tenant_department_activations WHERE activation_id=$1",
        act_id,
    )
    assert updated["status"] == "active"
    assert updated["manager_user_id"] == "test_manager_001"
    results.append("V5 ✓  manager assignment → status=active")
    print("       manager assigned, status=active  ✓")

    # V6: duplicate activation is idempotent (ON CONFLICT DO NOTHING)
    print("\n[V6] Duplicate activation is idempotent...")
    cid_test = await conn.fetchval(
        "SELECT catalog_id FROM platform_department_catalog WHERE department_code='DEPT_ADMIN'"
    )
    await conn.execute(
        """
        INSERT INTO tenant_department_activations (tenant_id, catalog_id, activated_by)
        VALUES ($1,$2,'test_duplicate')
        ON CONFLICT (tenant_id, catalog_id) DO NOTHING
        """,
        tenant_id, cid_test,
    )
    count = await conn.fetchval(
        "SELECT COUNT(*) FROM tenant_department_activations WHERE tenant_id=$1 AND catalog_id=$2",
        tenant_id, cid_test,
    )
    assert count == 1, f"Expected 1 record, got {count}"
    results.append("V6 ✓  duplicate activation is idempotent (ON CONFLICT DO NOTHING)")
    print("       No duplicate created  ✓")

    # Rollback test data
    await conn.execute("ROLLBACK TO SAVEPOINT sp_activation")
    await conn.execute("RELEASE SAVEPOINT sp_activation")

    # V7: rollback didn't destroy catalog
    print("\n[V7] Catalog intact after activation rollback...")
    intact = await conn.fetchval("SELECT COUNT(*) FROM platform_department_catalog")
    assert intact >= 24, f"Expected ≥24 catalog entries, got {intact}"
    results.append(f"V7 ✓  Catalog intact after rollback: {intact} entries")
    print(f"       {intact} entries in catalog  ✓")

    return results


# ═══════════════════════════════════════════════════════════════
# FINAL VERIFICATION
# ═══════════════════════════════════════════════════════════════

async def final_verification(conn):
    print("\n" + "=" * 64)
    print("  FINAL VERIFICATION")
    print("=" * 64)

    cat_total = await conn.fetchval("SELECT COUNT(*) FROM platform_department_catalog WHERE is_active")
    appl_total = await conn.fetchval("SELECT COUNT(*) FROM catalog_applicability")
    mandatory_total = await conn.fetchval("SELECT COUNT(*) FROM catalog_applicability WHERE is_mandatory")
    activation_total = await conn.fetchval("SELECT COUNT(*) FROM tenant_department_activations")

    # By entity_type summary
    by_type = await conn.fetch(
        """
        SELECT entity_type,
               COUNT(*) as total,
               SUM(CASE WHEN is_mandatory THEN 1 ELSE 0 END) as mandatory_count
          FROM catalog_applicability
         GROUP BY entity_type
         ORDER BY entity_type
        """
    )

    # New tables exist?
    tables = await conn.fetch(
        """
        SELECT table_name FROM information_schema.tables
         WHERE table_schema='public'
           AND table_name IN ('platform_department_catalog','catalog_applicability','tenant_department_activations')
         ORDER BY table_name
        """
    )

    print(f"\n  platform_department_catalog  : {cat_total} active entries")
    print(f"  catalog_applicability        : {appl_total} entries ({mandatory_total} mandatory)")
    print(f"  tenant_department_activations: {activation_total} rows (test data rolled back)")
    print(f"\n  Applicability by entity_type:")
    for r in by_type:
        print(f"    {r['entity_type']:<25} total={r['total']:>3}  mandatory={r['mandatory_count']}")
    print(f"\n  Tables created: {[r['table_name'] for r in tables]}")

    # Categories breakdown
    cats = await conn.fetch(
        "SELECT category, COUNT(*) FROM platform_department_catalog GROUP BY category ORDER BY category"
    )
    print(f"\n  Catalog by category:")
    for c in cats:
        print(f"    {c['category']:<18} : {c['count']} entries")


async def main():
    conn = await asyncpg.connect(**DB)
    try:
        async with conn.transaction():
            await run_migration(conn)

        async with conn.transaction():
            test_results = await run_validation(conn)

        await final_verification(conn)

        print("\n" + "=" * 64)
        print("  VALIDATION SUMMARY")
        print("=" * 64)
        passes = sum(1 for r in test_results if "✓" in r)
        fails  = sum(1 for r in test_results if "✗" in r or "FATAL" in r)
        for r in test_results:
            print(f"  {r}")
        print(f"\n  PASSED: {passes}/7    FAILED: {fails}/7")
        print(f"  MIGRATION STATUS: {'✓ COMPLETE' if fails == 0 else '✗ ISSUES'}")

    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
