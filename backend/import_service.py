"""
Import Service — Context-Aware Data Import for HR (Employees) and Assets
=========================================================================
PHASE HR+ASSETS IMPORT

Rules:
- All imported rows MUST have tenant_id (from header)
- All imported rows MUST have project_id (from user selection)
- All imported rows MUST have site_id (from user selection)
- CSV / Excel (.xlsx) both supported
- Returns: {total, success, failed, errors}
"""

import csv
import io
import uuid
import logging
from typing import Any, Optional
from datetime import datetime

log = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────
# FILE PARSING
# ──────────────────────────────────────────────────────────────

def parse_csv(content: bytes) -> list[dict]:
    """تحليل ملف CSV وإرجاع قائمة صفوف"""
    try:
        text = content.decode("utf-8-sig")  # handles BOM
    except UnicodeDecodeError:
        text = content.decode("latin-1")
    reader = csv.DictReader(io.StringIO(text))
    return [dict(row) for row in reader]


def parse_excel(content: bytes) -> list[dict]:
    """تحليل ملف Excel (.xlsx) وإرجاع قائمة صفوف"""
    try:
        import openpyxl  # lazy import — optional dependency
    except ImportError:
        raise ValueError("مكتبة openpyxl غير مثبتة. شغّل: pip install openpyxl")
    wb = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []
    headers = [str(h).strip() if h is not None else f"col_{i}" for i, h in enumerate(rows[0])]
    result = []
    for row in rows[1:]:
        if all(v is None for v in row):
            continue
        result.append({headers[i]: (str(v).strip() if v is not None else "") for i, v in enumerate(row)})
    return result


def parse_file(filename: str, content: bytes) -> list[dict]:
    """تحليل الملف تبعاً لامتداده"""
    name_lower = filename.lower()
    if name_lower.endswith(".csv"):
        return parse_csv(content)
    elif name_lower.endswith(".xlsx") or name_lower.endswith(".xls"):
        return parse_excel(content)
    else:
        raise ValueError(f"نوع الملف غير مدعوم: {filename}. يُسمح فقط بـ .csv و .xlsx")


# ──────────────────────────────────────────────────────────────
# COLUMN MAPPING
# ──────────────────────────────────────────────────────────────

EMPLOYEE_CANONICAL_MAP = {
    # Arabic & English variants → canonical field name
    "name": "name",
    "الاسم": "name",
    "اسم_الموظف": "name",
    "employee_name": "name",
    "full_name": "name",
    "job_title": "role",
    "المسمى_الوظيفي": "role",
    "role": "role",
    "الدور": "role",
    "department": "department",
    "القسم": "department",
    "salary": "salary",
    "الراتب": "salary",
    "hire_date": "hire_date",
    "تاريخ_التعيين": "hire_date",
    "phone": "phone",
    "الهاتف": "phone",
    "email": "email",
    "البريد_الإلكتروني": "email",
}

ASSET_CANONICAL_MAP = {
    "name": "asset_name",
    "الاسم": "asset_name",
    "asset_name": "asset_name",
    "اسم_الأصل": "asset_name",
    "type": "asset_type",
    "النوع": "asset_type",
    "asset_type": "asset_type",
    "status": "status",
    "الحالة": "status",
    "health_score": "health_score",
    "درجة_الصحة": "health_score",
    "latitude": "latitude",
    "خط_العرض": "latitude",
    "lat": "latitude",
    "longitude": "longitude",
    "خط_الطول": "longitude",
    "lon": "longitude",
    "lng": "longitude",
    "department": "department_owner",
    "القسم": "department_owner",
    "department_owner": "department_owner",
    "installation_date": "installation_date",
    "تاريخ_التركيب": "installation_date",
}


def map_columns(rows: list[dict], canonical_map: dict) -> tuple[list[dict], list[str]]:
    """
    تحويل أعمدة الملف إلى أسماء قانونية.
    يُرجع: (mapped_rows, detected_fields)
    """
    if not rows:
        return [], []

    # بناء خريطة من اسم العمود الأصلي → الاسم القانوني
    col_map: dict[str, str] = {}
    for original_col in rows[0].keys():
        normalized = original_col.strip().lower().replace(" ", "_")
        if normalized in canonical_map:
            col_map[original_col] = canonical_map[normalized]
        elif original_col.strip() in canonical_map:
            col_map[original_col] = canonical_map[original_col.strip()]

    mapped = []
    for row in rows:
        mapped_row: dict[str, Any] = {}
        for orig, val in row.items():
            canonical = col_map.get(orig)
            if canonical:
                mapped_row[canonical] = val if val != "" else None
        mapped.append(mapped_row)

    detected = list(set(col_map.values()))
    return mapped, detected


# ──────────────────────────────────────────────────────────────
# CONTEXT INJECTION
# ──────────────────────────────────────────────────────────────

def inject_context(
    rows: list[dict],
    tenant_id: str,
    project_id: int,
    site_id: int,
    data_type: str,
) -> list[dict]:
    """
    حقن tenant_id + project_id + site_id في كل صف.
    إذا كان الصف يحتوي على project_id مختلف → يُرفض (معالَج لاحقاً).
    """
    result = []
    for row in rows:
        # تجاوز project_id/site_id إن وُجدا بالملف — نستعمل المحدَّد من المستخدم
        row["tenant_id"] = tenant_id
        row["project_id"] = project_id
        row["site_id"] = site_id
        result.append(row)
    return result


# ──────────────────────────────────────────────────────────────
# VALIDATION
# ──────────────────────────────────────────────────────────────

def validate_employee_row(row: dict, idx: int) -> Optional[str]:
    """تحقق من صحة صف موظف. يُرجع رسالة خطأ أو None."""
    if not row.get("name") or str(row["name"]).strip() == "":
        return f"الصف {idx + 1}: حقل الاسم مطلوب"
    return None


def validate_asset_row(row: dict, idx: int) -> Optional[str]:
    """تحقق من صحة صف أصل. يُرجع رسالة خطأ أو None."""
    if not row.get("asset_name") or str(row["asset_name"]).strip() == "":
        return f"الصف {idx + 1}: اسم الأصل مطلوب"
    return None


# ──────────────────────────────────────────────────────────────
# BULK INSERT: EMPLOYEES → workspace.employees
# ──────────────────────────────────────────────────────────────

async def bulk_insert_employees(
    conn,
    rows: list[dict],
    tenant_id: str,
    project_id: int,
    site_id: int,
    batch_id: str,
) -> dict:
    """
    إدراج جماعي في workspace.employees.
    يُضيف أعمدة project_id / site_id / tenant_id / import_batch تلقائياً.
    """
    # تأكد وجود الأعمدة الإضافية
    await conn.execute("""
        ALTER TABLE workspace.employees
            ADD COLUMN IF NOT EXISTS tenant_id   TEXT,
            ADD COLUMN IF NOT EXISTS project_id  INTEGER,
            ADD COLUMN IF NOT EXISTS site_id     INTEGER,
            ADD COLUMN IF NOT EXISTS phone       TEXT,
            ADD COLUMN IF NOT EXISTS email       TEXT,
            ADD COLUMN IF NOT EXISTS import_batch TEXT
    """)

    success_count = 0
    failed_rows: list[dict] = []

    for idx, row in enumerate(rows):
        err = validate_employee_row(row, idx)
        if err:
            failed_rows.append({"row": idx + 1, "reason": err, "data": row})
            continue
        try:
            salary_val = None
            if row.get("salary"):
                try:
                    salary_val = float(str(row["salary"]).replace(",", ""))
                except ValueError:
                    salary_val = None

            hire_date_val = None
            if row.get("hire_date"):
                for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
                    try:
                        hire_date_val = datetime.strptime(str(row["hire_date"]), fmt).date()
                        break
                    except ValueError:
                        continue

            await conn.execute("""
                INSERT INTO workspace.employees
                    (name, role, department, salary, hire_date,
                     phone, email, tenant_id, project_id, site_id, import_batch)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            """,
                str(row.get("name", "")).strip(),
                str(row.get("role", "")).strip() or None,
                str(row.get("department", "")).strip() or None,
                salary_val,
                hire_date_val,
                str(row.get("phone", "")).strip() or None,
                str(row.get("email", "")).strip() or None,
                tenant_id,
                project_id,
                site_id,
                batch_id,
            )
            success_count += 1
        except Exception as ex:
            failed_rows.append({"row": idx + 1, "reason": str(ex), "data": row})

    return {
        "total": len(rows),
        "success": success_count,
        "failed": len(failed_rows),
        "errors": failed_rows,
        "batch_id": batch_id,
    }


# ──────────────────────────────────────────────────────────────
# BULK INSERT: ASSETS → workspace.assets
# ──────────────────────────────────────────────────────────────

# Columns that are NOT stored in properties (they go to dedicated DB columns)
_SKIP_PROPS_KEYS = {
    "latitude", "longitude", "lat", "lon", "lng",
    "خط_العرض", "خط_الطول",
    "tenant_id", "project_id", "site_id",
}


def _build_asset_properties(original_row: dict, asset_name: str, asset_type: str) -> dict:
    """
    بناء قاموس properties من الصف الأصلي.
    يحتفظ بجميع الأعمدة الأصلية من Excel باستثناء أعمدة الإحداثيات والسياق.
    يُضيف Name و type للتوافق مع استعلامات الدماغ.
    """
    props: dict = {}
    for k, v in original_row.items():
        if k.lower().strip() in _SKIP_PROPS_KEYS:
            continue
        if v is None or v == "":
            continue
        props[k] = v
    # Always store Name and type aliases so brain SQL works with ->>'Name' and ->>'type'
    if asset_name and "Name" not in props:
        props["Name"] = asset_name
    if asset_type and "type" not in props:
        props["type"] = asset_type
    return props


async def bulk_insert_assets(
    conn,
    rows: list[dict],
    tenant_id: str,
    project_id: int,
    site_id: int,
    batch_id: str,
    original_rows: list[dict] | None = None,
    source_type: str = "file_upload",
) -> dict:
    """
    إدراج جماعي في workspace.assets.
    - يُنشئ geometry تلقائياً إذا توفرت lat/lon.
    - يحفظ جميع الأعمدة الأصلية من Excel في properties JSONB.
    - يحدد approval flags تلقائياً بناءً على نوع البيانات (Phase 8).
    """
    import json as _json
    from asset_types import classify_asset, get_initial_approval_state
    success_count = 0
    failed_rows: list[dict] = []

    for idx, row in enumerate(rows):
        err = validate_asset_row(row, idx)
        if err:
            failed_rows.append({"row": idx + 1, "reason": err, "data": row})
            continue
        try:
            # lat / lon
            lat = lon = None
            if row.get("latitude") and row.get("longitude"):
                try:
                    lat = float(str(row["latitude"]))
                    lon = float(str(row["longitude"]))
                except ValueError:
                    pass

            health_score_val = 100
            if row.get("health_score"):
                try:
                    health_score_val = int(float(str(row["health_score"])))
                except ValueError:
                    pass

            asset_name = str(row.get("asset_name", "")).strip()
            asset_type = str(row.get("asset_type", "ImportedPoint")).strip() or "ImportedPoint"

            # Build properties: ALL original columns (or mapped row if no original available)
            orig = original_rows[idx] if original_rows and idx < len(original_rows) else row
            props_dict = _build_asset_properties(orig, asset_name, asset_type)
            props_str = _json.dumps(props_dict, ensure_ascii=False, default=str)

            asset_id = f"IMP-{batch_id[:8].upper()}-{idx+1:04d}"

            # ── Phase 8: Smart approval routing ──────────────────────────────
            category = classify_asset(props_dict, source_type, has_geometry=(lat is not None))
            gis_approved, admin_approved, fin_approved, review_level = get_initial_approval_state(category)
            # Store category in properties for future reference
            props_dict['_data_category'] = category.value
            props_str = _json.dumps(props_dict, ensure_ascii=False, default=str)
            # ─────────────────────────────────────────────────────────────────

            if lat is not None and lon is not None:
                await conn.execute("""
                    INSERT INTO workspace.assets
                        (id, asset_id, asset_name, asset_type, status,
                         health_score, installation_date, department_owner,
                         tenant_id, project_id, site_id,
                         import_batch, ingested_by, geometry, properties,
                         review_status, review_level, source_type,
                         gis_approved, admin_approved, fin_approved)
                    VALUES
                        (gen_random_uuid(), $1, $2, $3, $4,
                         $5, $6, $7,
                         $8, $9, $10,
                         $11, 'import_service',
                         ST_SetSRID(ST_MakePoint($12, $13), 4326),
                         $14::jsonb,
                         'pending_review', $15, $16,
                         $17, $18, $19)
                """,
                    asset_id, asset_name, asset_type,
                    str(row.get("status", "pending_review")).strip() or "pending_review",
                    health_score_val,
                    str(row.get("installation_date", "")).strip() or None,
                    str(row.get("department_owner", "")).strip() or None,
                    tenant_id, str(project_id), site_id, batch_id,
                    lon, lat, props_str,
                    review_level, source_type,
                    gis_approved, admin_approved, fin_approved,
                )
            else:
                await conn.execute("""
                    INSERT INTO workspace.assets
                        (id, asset_id, asset_name, asset_type, status,
                         health_score, installation_date, department_owner,
                         tenant_id, project_id, site_id,
                         import_batch, ingested_by, properties,
                         review_status, review_level, source_type,
                         gis_approved, admin_approved, fin_approved)
                    VALUES
                        (gen_random_uuid(), $1, $2, $3, $4,
                         $5, $6, $7,
                         $8, $9, $10,
                         $11, 'import_service', $12::jsonb,
                         'pending_review', $13, $14,
                         $15, $16, $17)
                """,
                    asset_id, asset_name, asset_type,
                    str(row.get("status", "pending_review")).strip() or "pending_review",
                    health_score_val,
                    str(row.get("installation_date", "")).strip() or None,
                    str(row.get("department_owner", "")).strip() or None,
                    tenant_id, str(project_id), site_id, batch_id,
                    props_str,
                    review_level, source_type,
                    gis_approved, admin_approved, fin_approved,
                )
            success_count += 1
        except Exception as ex:
            log.error(f"Asset insert error row {idx+1}: {ex}")
            failed_rows.append({"row": idx + 1, "reason": str(ex), "data": row})

    return {
        "total": len(rows),
        "success": success_count,
        "failed": len(failed_rows),
        "errors": failed_rows,
        "batch_id": batch_id,
    }

# ══════════════════════════════════════════════════════════════════════
# PHASE GLOBAL-IMPORT-SYSTEM
# ══════════════════════════════════════════════════════════════════════

DEPARTMENT_CANONICAL_MAP = {
    "name": "name", "اسم_القسم": "name", "القسم": "name", "department_name": "name",
    "code": "code", "الرمز": "code", "dept_code": "code",
    "manager_name": "manager_name", "المدير": "manager_name", "manager": "manager_name",
    "description": "description", "الوصف": "description", "notes": "description",
    "status": "status", "الحالة": "status",
}
POSITION_CANONICAL_MAP = {
    "title": "title", "position_title": "title", "الوظيفة": "title", "المسمى": "title", "position_name": "title",
    "department": "department", "القسم": "department", "dept": "department",
    "grade": "grade", "الدرجة_الوظيفية": "grade", "grade_name": "grade",
    "description": "description", "الوصف": "description",
    "position_code": "position_code", "الرمز": "position_code",
}
CONTRACT_CANONICAL_MAP = {
    "employee_name": "employee_name", "name": "employee_name", "employee": "employee_name", "الموظف": "employee_name",
    "contract_type": "contract_type", "type": "contract_type", "النوع": "contract_type",
    "start_date": "start_date", "hire_date": "start_date", "تاريخ_البداية": "start_date",
    "end_date": "end_date", "expiry_date": "end_date", "تاريخ_الانتهاء": "end_date",
    "salary": "salary", "base_salary": "salary", "الراتب": "salary", "amount": "salary",
}
GRADE_CANONICAL_MAP = {
    "name": "name", "grade_name": "name", "الدرجة": "name", "اسم_الدرجة": "name",
    "level": "level", "grade_level": "level", "المستوى": "level",
    "min_salary": "min_salary", "salary_min": "min_salary", "الراتب_الأدنى": "min_salary",
    "max_salary": "max_salary", "salary_max": "max_salary", "الراتب_الأعلى": "max_salary",
    "grade_code": "grade_code", "الرمز": "grade_code",
}
WORK_ORDER_CANONICAL_MAP = {
    "title": "title", "الأمر": "title", "name": "title",
    "description": "description", "notes": "description", "الوصف": "description",
    "priority": "priority", "الأولوية": "priority",
    "status": "status", "الحالة": "status",
    "assigned_to": "assigned_to", "assignee": "assigned_to", "الفني": "assigned_to",
    "due_date": "due_date", "deadline": "due_date",
    "work_type": "work_type", "نوع_العمل": "work_type",
}
SPARE_PART_CANONICAL_MAP = {
    "name": "name", "part_name": "name", "القطعة": "name", "اسم_القطعة": "name",
    "part_number": "part_number", "sku": "part_number", "رقم_القطعة": "part_number",
    "quantity": "quantity", "qty": "quantity", "الكمية": "quantity",
    "unit_price": "unit_price", "price": "unit_price", "السعر": "unit_price", "unit_cost": "unit_price",
    "supplier": "supplier", "vendor": "supplier", "المورد": "supplier",
    "category": "category", "الفئة": "category",
}
EXPENSE_CANONICAL_MAP = {
    "description": "description", "البند": "description", "expense_name": "description", "الوصف": "description",
    "amount": "amount", "المبلغ": "amount", "cost": "amount", "القيمة": "amount",
    "category": "category", "التصنيف": "category", "الفئة": "category",
    "date": "date", "expense_date": "date", "التاريخ": "date",
    "approved_by": "approved_by", "approver": "approved_by",
    "status": "status", "الحالة": "status",
}
BUDGET_CANONICAL_MAP = {
    "name": "name", "budget_name": "name", "الميزانية": "name", "اسم_الميزانية": "name",
    "total_amount": "total_amount", "amount": "total_amount", "القيمة": "total_amount",
    "category": "category", "budget_type": "category", "الفئة": "category",
    "fiscal_year": "fiscal_year", "year": "fiscal_year", "السنة_المالية": "fiscal_year",
    "status": "status", "الحالة": "status",
}
INCOMING_CANONICAL_MAP = {
    "subject": "subject", "العنوان": "subject", "الموضوع": "subject",
    "sender": "sender", "من": "sender", "المرسل": "sender",
    "reference_no": "reference_no", "ref": "reference_no",
    "date": "date", "received_date": "date", "التاريخ": "date",
    "status": "status", "الحالة": "status",
    "priority": "priority", "الأولوية": "priority",
    "content": "content", "المحتوى": "content",
}
OUTGOING_CANONICAL_MAP = {
    "subject": "subject", "العنوان": "subject", "الموضوع": "subject",
    "recipient": "recipient", "to": "recipient", "المستلم": "recipient",
    "reference_no": "reference_no", "ref": "reference_no",
    "date": "date", "sent_date": "date", "التاريخ": "date",
    "status": "status", "الحالة": "status",
    "priority": "priority", "الأولوية": "priority",
    "content": "content", "المحتوى": "content",
}
TASK_CANONICAL_MAP = {
    "title": "title", "عنوان_المهمة": "title", "name": "title", "المهمة": "title",
    "description": "description", "notes": "description", "الوصف": "description",
    "status": "status", "الحالة": "status",
    "priority": "priority", "الأولوية": "priority",
    "assigned_to": "assigned_to", "assignee": "assigned_to", "المكلف": "assigned_to",
    "due_date": "due_date", "deadline": "due_date", "تاريخ_الاستحقاق": "due_date",
}

SUPPLIER_CANONICAL_MAP = {
    "supplier_name": "supplier_name", "name": "supplier_name", "المورد": "supplier_name", "الاسم": "supplier_name",
    "supplier_code": "supplier_code", "code": "supplier_code", "رمز": "supplier_code",
    "supplier_type": "supplier_type", "type": "supplier_type", "النوع": "supplier_type",
    "phone": "phone", "mobile": "phone", "جوال": "phone",
    "email": "email", "mail": "email",
    "city": "city", "location": "city",
    "address": "address", "addr": "address",
    "contact_person": "contact_person", "contact": "contact_person",
    "tax_number": "tax_number", "tax": "tax_number", "ضريبي": "tax_number",
    "status": "status", "state": "status",
}

PURCHASE_REQUEST_CANONICAL_MAP = {
    "title": "title", "subject": "title", "الطلب": "title", "الموضوع": "title",
    "request_type": "request_type", "type": "request_type", "النوع": "request_type",
    "priority": "priority", "level": "priority", "الأولوية": "priority",
    "requested_by": "requested_by", "requester": "requested_by", "من": "requested_by",
    "status": "status", "state": "status", "الحالة": "status",
    "estimated_cost": "estimated_cost", "cost": "estimated_cost", "budget": "estimated_cost",
    "required_date": "required_date", "needed_by": "required_date", "deadline": "required_date",
    "description": "description", "notes": "description",
}

PURCHASE_ORDER_CANONICAL_MAP = {
    "title": "title", "subject": "title", "الأمر": "title",
    "supplier_name": "supplier_name", "vendor": "supplier_name", "مورد": "supplier_name",
    "total_amount": "total_amount", "amount": "total_amount", "المبلغ": "total_amount",
    "currency": "currency", "curr": "currency",
    "status": "status", "state": "status", "الحالة": "status",
    "issued_date": "issued_date", "date": "issued_date", "issue_date": "issued_date",
    "expected_delivery_date": "expected_delivery_date", "delivery_date": "expected_delivery_date",
    "description": "description", "notes": "description",
}

CANONICAL_MAP_REGISTRY: dict[str, dict] = {
    "employees":         EMPLOYEE_CANONICAL_MAP,
    "assets":            ASSET_CANONICAL_MAP,
    "departments":       DEPARTMENT_CANONICAL_MAP,
    "positions":         POSITION_CANONICAL_MAP,
    "contracts":         CONTRACT_CANONICAL_MAP,
    "grades":            GRADE_CANONICAL_MAP,
    "work_orders":       WORK_ORDER_CANONICAL_MAP,
    "spare_parts":       SPARE_PART_CANONICAL_MAP,
    "expenses":          EXPENSE_CANONICAL_MAP,
    "budgets":           BUDGET_CANONICAL_MAP,
    "incoming":          INCOMING_CANONICAL_MAP,
    "outgoing":          OUTGOING_CANONICAL_MAP,
    "tasks":             TASK_CANONICAL_MAP,
    "suppliers":         SUPPLIER_CANONICAL_MAP,
    "purchase_requests": PURCHASE_REQUEST_CANONICAL_MAP,
    "purchase_orders":   PURCHASE_ORDER_CANONICAL_MAP,
}


def _parse_date(val):
    if not val:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d", "%m/%d/%Y"):
        try:
            return datetime.strptime(str(val).strip(), fmt).date()
        except ValueError:
            continue
    return None


def _numeric(val):
    if not val:
        return None
    try:
        return float(str(val).replace(",", ""))
    except (ValueError, TypeError):
        return None


async def bulk_insert_departments(conn, rows, tenant_id, batch_id):
    await conn.execute("ALTER TABLE workspace.departments ADD COLUMN IF NOT EXISTS tenant_id TEXT, ADD COLUMN IF NOT EXISTS import_batch TEXT")
    success_count = 0; failed_rows = []
    for idx, row in enumerate(rows):
        if not row.get("name"):
            failed_rows.append({"row": idx+1, "reason": "اسم القسم مطلوب"}); continue
        try:
            await conn.execute("INSERT INTO workspace.departments (name,code,description,status,tenant_id,import_batch) VALUES ($1,$2,$3,$4,$5,$6)",
                str(row.get("name","")).strip(), str(row.get("code","")).strip() or None,
                str(row.get("description","")).strip() or None, str(row.get("status","active")).strip() or "active",
                tenant_id, batch_id)
            success_count += 1
        except Exception as ex:
            failed_rows.append({"row": idx+1, "reason": str(ex)})
    return {"total": len(rows), "success": success_count, "failed": len(failed_rows), "errors": failed_rows, "batch_id": batch_id}


async def bulk_insert_positions(conn, rows, tenant_id, batch_id):
    await conn.execute("ALTER TABLE hr_core.positions ADD COLUMN IF NOT EXISTS tenant_id TEXT, ADD COLUMN IF NOT EXISTS import_batch TEXT")
    success_count = 0; failed_rows = []
    for idx, row in enumerate(rows):
        if not row.get("title"):
            failed_rows.append({"row": idx+1, "reason": "عنوان المسمى مطلوب"}); continue
        try:
            code = str(row.get("position_code","")).strip() or f"POS-{batch_id[:6]}-{idx+1:03d}"
            await conn.execute("INSERT INTO hr_core.positions (position_code,position_name,department,description,is_active,tenant_id,import_batch) VALUES ($1,$2,$3,$4,TRUE,$5,$6)",
                code, str(row.get("title","")).strip(), str(row.get("department","")).strip() or None,
                str(row.get("description","")).strip() or None, tenant_id, batch_id)
            success_count += 1
        except Exception as ex:
            failed_rows.append({"row": idx+1, "reason": str(ex)})
    return {"total": len(rows), "success": success_count, "failed": len(failed_rows), "errors": failed_rows, "batch_id": batch_id}


async def bulk_insert_grades(conn, rows, tenant_id, batch_id):
    await conn.execute("ALTER TABLE hr_core.grades ADD COLUMN IF NOT EXISTS tenant_id TEXT, ADD COLUMN IF NOT EXISTS import_batch TEXT")
    success_count = 0; failed_rows = []
    for idx, row in enumerate(rows):
        if not row.get("name"):
            failed_rows.append({"row": idx+1, "reason": "اسم الدرجة مطلوب"}); continue
        try:
            code = str(row.get("grade_code","")).strip() or f"GRD-{batch_id[:6]}-{idx+1:03d}"
            await conn.execute("INSERT INTO hr_core.grades (grade_code,grade_name,grade_level,base_salary_min,base_salary_max,is_active,tenant_id,import_batch) VALUES ($1,$2,$3,$4,$5,TRUE,$6,$7)",
                code, str(row.get("name","")).strip(), int(_numeric(row.get("level")) or 1),
                _numeric(row.get("min_salary")), _numeric(row.get("max_salary")), tenant_id, batch_id)
            success_count += 1
        except Exception as ex:
            failed_rows.append({"row": idx+1, "reason": str(ex)})
    return {"total": len(rows), "success": success_count, "failed": len(failed_rows), "errors": failed_rows, "batch_id": batch_id}


async def bulk_insert_contracts(conn, rows, tenant_id, batch_id):
    try:
        await conn.execute("ALTER TABLE hr_core.contracts ALTER COLUMN employee_id DROP NOT NULL")
    except Exception:
        pass
    await conn.execute("ALTER TABLE hr_core.contracts ADD COLUMN IF NOT EXISTS employee_name TEXT, ADD COLUMN IF NOT EXISTS tenant_id TEXT, ADD COLUMN IF NOT EXISTS import_batch TEXT")
    success_count = 0; failed_rows = []
    for idx, row in enumerate(rows):
        if not row.get("employee_name"):
            failed_rows.append({"row": idx+1, "reason": "اسم الموظف مطلوب"}); continue
        try:
            cn = f"CTR-{batch_id[:6]}-{idx+1:04d}"
            await conn.execute("INSERT INTO hr_core.contracts (employee_name,contract_number,contract_type,start_date,end_date,base_salary,is_active,tenant_id,import_batch) VALUES ($1,$2,$3,$4,$5,$6,TRUE,$7,$8)",
                str(row.get("employee_name","")).strip(), cn,
                str(row.get("contract_type","full_time")).strip() or "full_time",
                _parse_date(row.get("start_date")), _parse_date(row.get("end_date")),
                _numeric(row.get("salary")), tenant_id, batch_id)
            success_count += 1
        except Exception as ex:
            failed_rows.append({"row": idx+1, "reason": str(ex)})
    return {"total": len(rows), "success": success_count, "failed": len(failed_rows), "errors": failed_rows, "batch_id": batch_id}


async def bulk_insert_work_orders(conn, rows, tenant_id, project_id, site_id, batch_id):
    await conn.execute("ALTER TABLE workspace.work_orders ADD COLUMN IF NOT EXISTS tenant_id TEXT, ADD COLUMN IF NOT EXISTS project_id TEXT, ADD COLUMN IF NOT EXISTS site_id INTEGER, ADD COLUMN IF NOT EXISTS import_batch TEXT")
    success_count = 0; failed_rows = []
    for idx, row in enumerate(rows):
        if not row.get("title"):
            failed_rows.append({"row": idx+1, "reason": "عنوان أمر العمل مطلوب"}); continue
        try:
            wo_num = f"WO-IMP-{batch_id[:6]}-{idx+1:04d}"
            await conn.execute("INSERT INTO workspace.work_orders (work_order_number,title,description,work_type,priority,status,assigned_team,tenant_id,project_id,site_id,import_batch) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11)",
                wo_num, str(row.get("title","")).strip(), str(row.get("description","")).strip() or None,
                str(row.get("work_type","corrective")).strip() or "corrective",
                str(row.get("priority","medium")).strip() or "medium",
                str(row.get("status","pending")).strip() or "pending",
                str(row.get("assigned_to","")).strip() or None,
                tenant_id, str(project_id), site_id, batch_id)
            success_count += 1
        except Exception as ex:
            failed_rows.append({"row": idx+1, "reason": str(ex)})
    return {"total": len(rows), "success": success_count, "failed": len(failed_rows), "errors": failed_rows, "batch_id": batch_id}


async def bulk_insert_spare_parts(conn, rows, tenant_id, project_id, site_id, batch_id):
    await conn.execute("ALTER TABLE operations_core.items ADD COLUMN IF NOT EXISTS tenant_id TEXT, ADD COLUMN IF NOT EXISTS project_id TEXT, ADD COLUMN IF NOT EXISTS site_id INTEGER, ADD COLUMN IF NOT EXISTS import_batch TEXT")
    success_count = 0; failed_rows = []
    for idx, row in enumerate(rows):
        if not row.get("name"):
            failed_rows.append({"row": idx+1, "reason": "اسم القطعة مطلوب"}); continue
        try:
            code = str(row.get("part_number","")).strip() or f"SP-{batch_id[:6]}-{idx+1:04d}"
            await conn.execute("INSERT INTO operations_core.items (item_code,item_name,supplier,unit_cost,category,tenant_id,project_id,site_id,import_batch) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9)",
                code, str(row.get("name","")).strip(), str(row.get("supplier","")).strip() or None,
                _numeric(row.get("unit_price")), str(row.get("category","")).strip() or None,
                tenant_id, str(project_id), site_id, batch_id)
            success_count += 1
        except Exception as ex:
            failed_rows.append({"row": idx+1, "reason": str(ex)})
    return {"total": len(rows), "success": success_count, "failed": len(failed_rows), "errors": failed_rows, "batch_id": batch_id}


async def bulk_insert_expenses(conn, rows, tenant_id, project_id, batch_id):
    await conn.execute("ALTER TABLE finance_core.expenses ADD COLUMN IF NOT EXISTS tenant_id TEXT, ADD COLUMN IF NOT EXISTS project_id TEXT, ADD COLUMN IF NOT EXISTS import_batch TEXT")
    success_count = 0; failed_rows = []
    for idx, row in enumerate(rows):
        if not row.get("amount"):
            failed_rows.append({"row": idx+1, "reason": "المبلغ مطلوب"}); continue
        try:
            code = f"EXP-IMP-{batch_id[:6]}-{idx+1:04d}"
            exp_date = _parse_date(row.get("date")) or datetime.now().date()
            await conn.execute("INSERT INTO finance_core.expenses (expense_code,amount,expense_date,description,notes,status,approved_by,tenant_id,project_id,import_batch) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10)",
                code, _numeric(row.get("amount")), exp_date,
                str(row.get("description","")).strip() or None, str(row.get("notes","")).strip() or None,
                str(row.get("status","pending")).strip() or "pending",
                str(row.get("approved_by","")).strip() or None,
                tenant_id, str(project_id) if project_id else None, batch_id)
            success_count += 1
        except Exception as ex:
            failed_rows.append({"row": idx+1, "reason": str(ex)})
    return {"total": len(rows), "success": success_count, "failed": len(failed_rows), "errors": failed_rows, "batch_id": batch_id}


async def bulk_insert_budgets(conn, rows, tenant_id, project_id, batch_id):
    await conn.execute("ALTER TABLE finance_core.budgets ADD COLUMN IF NOT EXISTS tenant_id TEXT, ADD COLUMN IF NOT EXISTS import_batch TEXT")
    success_count = 0; failed_rows = []
    for idx, row in enumerate(rows):
        if not row.get("name"):
            failed_rows.append({"row": idx+1, "reason": "اسم الميزانية مطلوب"}); continue
        try:
            code = f"BDG-IMP-{batch_id[:6]}-{idx+1:04d}"
            yr = int(_numeric(row.get("fiscal_year")) or datetime.now().year)
            total = _numeric(row.get("total_amount")) or 0
            await conn.execute("INSERT INTO finance_core.budgets (budget_code,budget_name,budget_type,budget_year,entity_type,entity_id,total_amount,allocated_amount,consumed_amount,reserved_amount,available_amount,status,notes,tenant_id,import_batch) VALUES ($1,$2,$3,$4,$5,$6,$7,0,0,0,$7,$8,$9,$10,$11)",
                code, str(row.get("name","")).strip(),
                str(row.get("category","operational")).strip() or "operational",
                yr, "project" if project_id else "organization", project_id, total,
                str(row.get("status","draft")).strip() or "draft",
                str(row.get("notes","")).strip() or None, tenant_id, batch_id)
            success_count += 1
        except Exception as ex:
            failed_rows.append({"row": idx+1, "reason": str(ex)})
    return {"total": len(rows), "success": success_count, "failed": len(failed_rows), "errors": failed_rows, "batch_id": batch_id}


async def bulk_insert_incoming(conn, rows, tenant_id, batch_id):
    await conn.execute("ALTER TABLE admin_core.incoming_letters ADD COLUMN IF NOT EXISTS tenant_id TEXT, ADD COLUMN IF NOT EXISTS import_batch TEXT")
    success_count = 0; failed_rows = []
    for idx, row in enumerate(rows):
        if not row.get("subject"):
            failed_rows.append({"row": idx+1, "reason": "الموضوع مطلوب"}); continue
        try:
            ref = str(row.get("reference_no","")).strip() or f"INC-IMP-{batch_id[:6]}-{idx+1:04d}"
            rec_date = _parse_date(row.get("date")) or datetime.now().date()
            await conn.execute("INSERT INTO admin_core.incoming_letters (reference_number,sender_name,subject,received_date,priority,status,content,tenant_id,import_batch) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9)",
                ref, str(row.get("sender","")).strip() or None,
                str(row.get("subject","")).strip(), rec_date,
                str(row.get("priority","normal")).strip() or "normal",
                str(row.get("status","received")).strip() or "received",
                str(row.get("content","")).strip() or None, tenant_id, batch_id)
            success_count += 1
        except Exception as ex:
            failed_rows.append({"row": idx+1, "reason": str(ex)})
    return {"total": len(rows), "success": success_count, "failed": len(failed_rows), "errors": failed_rows, "batch_id": batch_id}


async def bulk_insert_outgoing(conn, rows, tenant_id, batch_id):
    await conn.execute("ALTER TABLE admin_core.outgoing_letters ADD COLUMN IF NOT EXISTS tenant_id TEXT, ADD COLUMN IF NOT EXISTS import_batch TEXT")
    success_count = 0; failed_rows = []
    for idx, row in enumerate(rows):
        if not row.get("subject"):
            failed_rows.append({"row": idx+1, "reason": "الموضوع مطلوب"}); continue
        try:
            ref = str(row.get("reference_no","")).strip() or f"OUT-IMP-{batch_id[:6]}-{idx+1:04d}"
            snt_date = _parse_date(row.get("date")) or datetime.now().date()
            await conn.execute("INSERT INTO admin_core.outgoing_letters (reference_number,recipient_name,subject,sent_date,priority,status,content,tenant_id,import_batch) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9)",
                ref, str(row.get("recipient","")).strip() or None,
                str(row.get("subject","")).strip(), snt_date,
                str(row.get("priority","normal")).strip() or "normal",
                str(row.get("status","sent")).strip() or "sent",
                str(row.get("content","")).strip() or None, tenant_id, batch_id)
            success_count += 1
        except Exception as ex:
            failed_rows.append({"row": idx+1, "reason": str(ex)})
    return {"total": len(rows), "success": success_count, "failed": len(failed_rows), "errors": failed_rows, "batch_id": batch_id}


async def bulk_insert_tasks(conn, rows, tenant_id, project_id, batch_id):
    await conn.execute("""CREATE TABLE IF NOT EXISTS workspace.tasks (
        id SERIAL PRIMARY KEY, title TEXT NOT NULL, description TEXT,
        status TEXT DEFAULT 'pending', priority TEXT DEFAULT 'medium',
        assigned_to TEXT, due_date DATE, tenant_id TEXT, project_id TEXT,
        import_batch TEXT, created_at TIMESTAMP DEFAULT NOW())""")
    success_count = 0; failed_rows = []
    for idx, row in enumerate(rows):
        if not row.get("title"):
            failed_rows.append({"row": idx+1, "reason": "عنوان المهمة مطلوب"}); continue
        try:
            await conn.execute("INSERT INTO workspace.tasks (title,description,status,priority,assigned_to,due_date,tenant_id,project_id,import_batch) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9)",
                str(row.get("title","")).strip(), str(row.get("description","")).strip() or None,
                str(row.get("status","pending")).strip() or "pending",
                str(row.get("priority","medium")).strip() or "medium",
                str(row.get("assigned_to","")).strip() or None,
                _parse_date(row.get("due_date")),
                tenant_id, str(project_id) if project_id else None, batch_id)
            success_count += 1
        except Exception as ex:
            failed_rows.append({"row": idx+1, "reason": str(ex)})
    return {"total": len(rows), "success": success_count, "failed": len(failed_rows), "errors": failed_rows, "batch_id": batch_id}


async def bulk_insert_suppliers(conn, rows, tenant_id, batch_id):
    success_count = 0; failed_rows = []
    for idx, row in enumerate(rows):
        if not row.get("supplier_name"):
            failed_rows.append({"row": idx+1, "reason": "اسم المورّد مطلوب"}); continue
        try:
            code = str(row.get("supplier_code","")).strip() or f"SUP-IMP-{batch_id[:6]}-{idx+1:04d}"
            await conn.execute(
                "INSERT INTO procurement_core.suppliers (tenant_id,supplier_code,supplier_name,supplier_type,phone,email,city,address,contact_person,tax_number,status) "
                "VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11)",
                tenant_id, code,
                str(row.get("supplier_name","")).strip(),
                str(row.get("supplier_type","goods")).strip() or "goods",
                str(row.get("phone","")).strip() or None,
                str(row.get("email","")).strip() or None,
                str(row.get("city","")).strip() or None,
                str(row.get("address","")).strip() or None,
                str(row.get("contact_person","")).strip() or None,
                str(row.get("tax_number","")).strip() or None,
                str(row.get("status","active")).strip() or "active",
            )
            success_count += 1
        except Exception as ex:
            failed_rows.append({"row": idx+1, "reason": str(ex)})
    return {"total": len(rows), "success": success_count, "failed": len(failed_rows), "errors": failed_rows, "batch_id": batch_id}


async def bulk_insert_purchase_requests(conn, rows, tenant_id, project_id, batch_id):
    success_count = 0; failed_rows = []
    for idx, row in enumerate(rows):
        if not row.get("title"):
            failed_rows.append({"row": idx+1, "reason": "عنوان الطلب مطلوب"}); continue
        try:
            from datetime import date as _date
            req_num = f"PR-IMP-{batch_id[:6]}-{idx+1:04d}"
            await conn.execute(
                "INSERT INTO procurement_core.purchase_requests (tenant_id,project_id,request_number,title,description,request_type,priority,requested_by,estimated_cost,status,required_date) "
                "VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11)",
                tenant_id,
                int(project_id) if project_id else None,
                req_num,
                str(row.get("title","")).strip(),
                str(row.get("description","")).strip() or None,
                str(row.get("request_type","goods")).strip() or "goods",
                str(row.get("priority","medium")).strip() or "medium",
                str(row.get("requested_by","")).strip() or None,
                _numeric(row.get("estimated_cost")),
                str(row.get("status","pending")).strip() or "pending",
                _parse_date(row.get("required_date")),
            )
            success_count += 1
        except Exception as ex:
            failed_rows.append({"row": idx+1, "reason": str(ex)})
    return {"total": len(rows), "success": success_count, "failed": len(failed_rows), "errors": failed_rows, "batch_id": batch_id}


async def bulk_insert_purchase_orders(conn, rows, tenant_id, project_id, batch_id):
    success_count = 0; failed_rows = []
    for idx, row in enumerate(rows):
        if not row.get("title"):
            failed_rows.append({"row": idx+1, "reason": "عنوان أمر الشراء مطلوب"}); continue
        try:
            po_num = f"PO-IMP-{batch_id[:6]}-{idx+1:04d}"
            # try to resolve supplier by name
            supplier_id = None
            sup_name = str(row.get("supplier_name","")).strip()
            if sup_name:
                sup_row = await conn.fetchrow("SELECT id FROM procurement_core.suppliers WHERE tenant_id=$1 AND supplier_name ILIKE $2 LIMIT 1", tenant_id, sup_name)
                if sup_row:
                    supplier_id = sup_row["id"]
            await conn.execute(
                "INSERT INTO procurement_core.purchase_orders (tenant_id,project_id,supplier_id,po_number,title,description,total_amount,currency,status,issued_date,expected_delivery_date) "
                "VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11)",
                tenant_id,
                int(project_id) if project_id else None,
                supplier_id,
                po_num,
                str(row.get("title","")).strip(),
                str(row.get("description","")).strip() or None,
                _numeric(row.get("total_amount")) or 0,
                str(row.get("currency","LYD")).strip() or "LYD",
                str(row.get("status","draft")).strip() or "draft",
                _parse_date(row.get("issued_date")),
                _parse_date(row.get("expected_delivery_date")),
            )
            success_count += 1
        except Exception as ex:
            failed_rows.append({"row": idx+1, "reason": str(ex)})
    return {"total": len(rows), "success": success_count, "failed": len(failed_rows), "errors": failed_rows, "batch_id": batch_id}


async def bulk_insert_warehouses(conn, rows, tenant_id, project_id, batch_id):
    success_count = 0; failed_rows = []
    for idx, row in enumerate(rows):
        if not row.get("warehouse_name"):
            failed_rows.append({"row": idx+1, "reason": "اسم المستودع مطلوب"}); continue
        try:
            from datetime import date as _date
            code = str(row.get("warehouse_code","")).strip() or f"WH-IMP-{batch_id[:6]}-{idx+1:04d}"
            await conn.execute(
                "INSERT INTO inventory_core.warehouses (tenant_id,project_id,warehouse_code,warehouse_name,warehouse_type,location_name,status,notes) "
                "VALUES ($1,$2,$3,$4,$5,$6,$7,$8) ON CONFLICT (tenant_id,warehouse_code) DO NOTHING",
                tenant_id,
                int(project_id) if project_id else None,
                code,
                str(row.get("warehouse_name","")).strip(),
                str(row.get("warehouse_type","general")).strip() or "general",
                str(row.get("location_name","")).strip() or None,
                str(row.get("status","active")).strip() or "active",
                str(row.get("notes","")).strip() or None,
            )
            success_count += 1
        except Exception as ex:
            failed_rows.append({"row": idx+1, "reason": str(ex)})
    return {"total": len(rows), "success": success_count, "failed": len(failed_rows), "errors": failed_rows, "batch_id": batch_id}


async def bulk_insert_inventory_items(conn, rows, tenant_id, batch_id):
    success_count = 0; failed_rows = []
    for idx, row in enumerate(rows):
        if not row.get("item_name"):
            failed_rows.append({"row": idx+1, "reason": "اسم الصنف مطلوب"}); continue
        try:
            code = str(row.get("item_code","")).strip() or f"ITEM-IMP-{batch_id[:6]}-{idx+1:04d}"
            await conn.execute(
                "INSERT INTO inventory_core.inventory_items (tenant_id,item_code,item_name,item_category,unit,min_stock_level,max_stock_level,default_cost,status,notes) "
                "VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10) ON CONFLICT (tenant_id,item_code) DO NOTHING",
                tenant_id,
                code,
                str(row.get("item_name","")).strip(),
                str(row.get("item_category","")).strip() or None,
                str(row.get("unit","piece")).strip() or "piece",
                _numeric(row.get("min_stock_level")) or 0,
                _numeric(row.get("max_stock_level")) or 0,
                _numeric(row.get("default_cost")) or 0,
                str(row.get("status","active")).strip() or "active",
                str(row.get("notes","")).strip() or None,
            )
            success_count += 1
        except Exception as ex:
            failed_rows.append({"row": idx+1, "reason": str(ex)})
    return {"total": len(rows), "success": success_count, "failed": len(failed_rows), "errors": failed_rows, "batch_id": batch_id}


async def bulk_insert_chart_of_accounts(conn, rows, tenant_id, batch_id):
    """استيراد دليل الحسابات — يدعم parent_code لربط التسلسل الهرمي"""
    success_count = 0; failed_rows = []
    # first pass: insert top-level accounts (no parent_code)
    # second pass: insert accounts with parent_code
    VALID_TYPES = {'asset', 'liability', 'equity', 'revenue', 'expense'}
    for pass_num in [1, 2]:
        for idx, row in enumerate(rows):
            has_parent = bool(str(row.get("parent_code", "")).strip())
            if pass_num == 1 and has_parent:    continue
            if pass_num == 2 and not has_parent: continue
            if not row.get("account_name"):
                failed_rows.append({"row": idx+1, "reason": "اسم الحساب مطلوب"}); continue
            acc_type = str(row.get("account_type", "expense")).strip().lower()
            if acc_type not in VALID_TYPES:
                failed_rows.append({"row": idx+1, "reason": f"نوع الحساب غير صالح: {acc_type}"}); continue
            try:
                code = str(row.get("account_code", "")).strip() or f"ACC-IMP-{batch_id[:6]}-{idx+1:04d}"
                parent_id = None
                if has_parent:
                    parent_code = str(row.get("parent_code", "")).strip()
                    parent_id = await conn.fetchval(
                        "SELECT id FROM accounting_core.chart_of_accounts WHERE tenant_id=$1 AND account_code=$2",
                        tenant_id, parent_code,
                    )
                level = 1
                if parent_id:
                    pl = await conn.fetchval("SELECT level FROM accounting_core.chart_of_accounts WHERE id=$1", parent_id)
                    level = (pl or 1) + 1
                is_active_val = str(row.get("is_active", "true")).strip().lower() not in ('false', '0', 'no', 'inactive')
                await conn.execute(
                    "INSERT INTO accounting_core.chart_of_accounts "
                    "(tenant_id,account_code,account_name,account_type,parent_id,level,is_active,notes) "
                    "VALUES ($1,$2,$3,$4,$5,$6,$7,$8) ON CONFLICT (tenant_id,account_code) DO NOTHING",
                    tenant_id, code,
                    str(row.get("account_name", "")).strip(),
                    acc_type, parent_id, level, is_active_val,
                    str(row.get("notes", "")).strip() or None,
                )
                success_count += 1
            except Exception as ex:
                failed_rows.append({"row": idx+1, "reason": str(ex)})
    return {"total": len(rows), "success": success_count, "failed": len(failed_rows), "errors": failed_rows, "batch_id": batch_id}


async def bulk_insert_cost_centers(conn, rows, tenant_id, batch_id):
    success_count = 0; failed_rows = []
    for idx, row in enumerate(rows):
        if not row.get("cost_center_name"):
            failed_rows.append({"row": idx+1, "reason": "اسم مركز التكلفة مطلوب"}); continue
        try:
            code = str(row.get("cost_center_code", "")).strip() or f"CC-IMP-{batch_id[:6]}-{idx+1:04d}"
            is_active_val = str(row.get("is_active", "true")).strip().lower() not in ('false', '0', 'no', 'inactive')
            await conn.execute(
                "INSERT INTO accounting_core.cost_centers "
                "(tenant_id,cost_center_code,cost_center_name,description,is_active) "
                "VALUES ($1,$2,$3,$4,$5) ON CONFLICT (tenant_id,cost_center_code) DO NOTHING",
                tenant_id, code,
                str(row.get("cost_center_name", "")).strip(),
                str(row.get("description", "")).strip() or None,
                is_active_val,
            )
            success_count += 1
        except Exception as ex:
            failed_rows.append({"row": idx+1, "reason": str(ex)})
    return {"total": len(rows), "success": success_count, "failed": len(failed_rows), "errors": failed_rows, "batch_id": batch_id}


async def dispatch_import(module_key, conn, rows, tenant_id, project_id, site_id, batch_id, original_rows=None):
    """الدالة الموحدة للإرسال — router يستدعيها مباشرة."""
    match module_key:
        case "employees":         return await bulk_insert_employees(conn, rows, tenant_id, project_id, site_id, batch_id)
        case "assets":            return await bulk_insert_assets(conn, rows, tenant_id, project_id, site_id, batch_id, original_rows=original_rows)
        case "departments":       return await bulk_insert_departments(conn, rows, tenant_id, batch_id)
        case "positions":         return await bulk_insert_positions(conn, rows, tenant_id, batch_id)
        case "contracts":         return await bulk_insert_contracts(conn, rows, tenant_id, batch_id)
        case "grades":            return await bulk_insert_grades(conn, rows, tenant_id, batch_id)
        case "work_orders":       return await bulk_insert_work_orders(conn, rows, tenant_id, project_id, site_id, batch_id)
        case "spare_parts":       return await bulk_insert_spare_parts(conn, rows, tenant_id, project_id, site_id, batch_id)
        case "expenses":          return await bulk_insert_expenses(conn, rows, tenant_id, project_id, batch_id)
        case "budgets":           return await bulk_insert_budgets(conn, rows, tenant_id, project_id, batch_id)
        case "incoming":          return await bulk_insert_incoming(conn, rows, tenant_id, batch_id)
        case "outgoing":          return await bulk_insert_outgoing(conn, rows, tenant_id, batch_id)
        case "tasks":             return await bulk_insert_tasks(conn, rows, tenant_id, project_id, batch_id)
        case "suppliers":         return await bulk_insert_suppliers(conn, rows, tenant_id, batch_id)
        case "purchase_requests": return await bulk_insert_purchase_requests(conn, rows, tenant_id, project_id, batch_id)
        case "purchase_orders":   return await bulk_insert_purchase_orders(conn, rows, tenant_id, project_id, batch_id)
        case "warehouses":        return await bulk_insert_warehouses(conn, rows, tenant_id, project_id, batch_id)
        case "inventory_items":   return await bulk_insert_inventory_items(conn, rows, tenant_id, batch_id)
        case "chart_of_accounts": return await bulk_insert_chart_of_accounts(conn, rows, tenant_id, batch_id)
        case "cost_centers":      return await bulk_insert_cost_centers(conn, rows, tenant_id, batch_id)
        case _:                   raise ValueError(f"وحدة الاستيراد '{module_key}' غير معرّفة")
