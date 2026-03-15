#!/usr/bin/env python3
"""
🔴 ERP SYSTEM STRESS TEST & REALITY SIMULATION
==================================================
Simulates 30 days of real ERP operations to validate constraints.

Author: Senior ERP QA Architect
Date: 2026-02-25
Goal: Break the system before users do.
"""

import asyncio
import asyncpg
import random
from datetime import datetime, timedelta, date
from decimal import Decimal
from typing import List, Dict, Tuple, Optional
import json
from dataclasses import dataclass, asdict


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CONFIGURATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "digital_employees",
    "user": "digital",
    "password": "digital123"  # Update if different
}

SIMULATION_START_DATE = date(2026, 1, 1)
SIMULATION_DAYS = 30

# Libyan city coordinates (lon, lat)
LIBYAN_CITIES = {
    "Tripoli": (13.1913, 32.8872),
    "Benghazi": (20.0687, 32.1193),
    "Misrata": (15.0897, 32.3754),
    "Zawiya": (12.7278, 32.7572),
    "Bayda": (21.7587, 32.7628),
}

# Project templates
PROJECT_TEMPLATES = [
    {
        "code": "PRJ-TRIPOLI-SCHOOLS-2026",
        "name": "Tripoli Schools Renovation Program",
        "name_ar": "برنامج تجديد مدارس طرابلس",
        "type": "education",
        "city": "Tripoli",
        "budget": 3500000.00,
        "employee_count": 25,
    },
    {
        "code": "PRJ-BENGHAZI-ROADS-2026",
        "name": "Benghazi Road Infrastructure Project",
        "name_ar": "مشروع البنية التحتية للطرق في بنغازي",
        "type": "infrastructure",
        "city": "Benghazi",
        "budget": 5200000.00,
        "employee_count": 30,
    },
    {
        "code": "PRJ-MISRATA-HEALTH-2026",
        "name": "Misrata Health Facilities Upgrade",
        "name_ar": "تطوير المرافق الصحية في مصراتة",
        "type": "health",
        "city": "Misrata",
        "budget": 4100000.00,
        "employee_count": 22,
    },
]

# Employee name pools (Libyan names)
FIRST_NAMES = [
    "Ahmed", "Ali", "Omar", "Hassan", "Khaled", "Mahmoud", "Salem", "Ibrahim",
    "Fatima", "Aisha", "Nour", "Mariam", "Salma", "Layla", "Huda", "Zahra",
    "Yousef", "Tariq", "Mustafa", "Samir", "Amina", "Rania", "Najwa", "Samira"
]

LAST_NAMES = [
    "Al-Mansouri", "Al-Gaddafi", "Al-Warfalli", "Al-Mabrouk", "Al-Sherif",
    "El-Mahdi", "Ben Khalifa", "Abu Baker", "Al-Senussi", "Al-Ferjani",
    "El-Maghrabi", "Al-Zawawi", "Ben Omar", "Al-Tawil", "El-Misrati"
]

JOB_TITLES = [
    "Project Manager", "Civil Engineer", "Site Supervisor", "Accountant",
    "HR Specialist", "Quality Inspector", "Safety Officer", "Procurement Officer",
    "Admin Assistant", "Technical Lead", "GIS Specialist", "Surveyor"
]

# GIS asset types per project type
GIS_ASSETS_MAP = {
    "education": ["school", "building", "playground", "sports_field"],
    "infrastructure": ["road", "bridge", "traffic_light", "road_sign"],
    "health": ["clinic", "hospital_wing", "ambulance_station", "medical_lab"],
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DATA CLASSES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@dataclass
class SimulationLog:
    """Tracks simulation operations"""
    timestamp: datetime
    operation: str
    category: str  # project, employee, finance, gis, constraint_test
    success: bool
    details: str
    error: Optional[str] = None


@dataclass
class SimulationStats:
    """Overall simulation statistics"""
    projects_created: int = 0
    employees_created: int = 0
    assignments_created: int = 0
    journal_entries_created: int = 0
    gis_assets_created: int = 0
    constraint_violations_detected: int = 0
    constraint_violations_expected: int = 0
    total_operations: int = 0
    failed_operations: int = 0


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SIMULATION ENGINE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class ERPSimulator:
    """Main ERP simulation engine"""
    
    def __init__(self):
        self.conn = None
        self.logs: List[SimulationLog] = []
        self.stats = SimulationStats()
        self.projects: List[Dict] = []
        self.employees: List[Dict] = []
        self.accounts: Dict[str, int] = {}
        
        # Color codes for terminal output
        self.GREEN = "\033[92m"
        self.RED = "\033[91m"
        self.YELLOW = "\033[93m"
        self.BLUE = "\033[94m"
        self.RESET = "\033[0m"
        self.BOLD = "\033[1m"
    
    def log(self, operation: str, category: str, success: bool, details: str, error: str = None):
        """Add log entry"""
        log_entry = SimulationLog(
            timestamp=datetime.now(),
            operation=operation,
            category=category,
            success=success,
            details=details,
            error=error
        )
        self.logs.append(log_entry)
        self.stats.total_operations += 1
        if not success:
            self.stats.failed_operations += 1
        
        # Print to console
        status = f"{self.GREEN}✅ PASS{self.RESET}" if success else f"{self.RED}❌ FAIL{self.RESET}"
        print(f"[{log_entry.timestamp.strftime('%H:%M:%S')}] {status} {category.upper()}: {details}")
        if error:
            print(f"    {self.RED}Error: {error}{self.RESET}")
    
    async def connect(self):
        """Connect to database"""
        print(f"\n{self.BOLD}━━━ Connecting to Database ━━━{self.RESET}")
        try:
            self.conn = await asyncpg.connect(**DB_CONFIG)
            self.log("connect_db", "system", True, "Connected to PostgreSQL")
            print(f"{self.GREEN}Connected to: {DB_CONFIG['database']}{self.RESET}\n")
        except Exception as e:
            self.log("connect_db", "system", False, "Failed to connect", str(e))
            raise
    
    async def close(self):
        """Close database connection"""
        if self.conn:
            await self.conn.close()
            print(f"\n{self.GREEN}Database connection closed{self.RESET}")
    
    # ──────────────────────────────────────────────────────────────────
    # PHASE 1: LOAD CHART OF ACCOUNTS
    # ──────────────────────────────────────────────────────────────────
    
    async def load_accounts(self):
        """Load chart of accounts for later use"""
        print(f"\n{self.BOLD}━━━ Loading Chart of Accounts ━━━{self.RESET}")
        
        rows = await self.conn.fetch(
            "SELECT account_id, account_code, account_name FROM finance_erp.chart_of_accounts"
        )
        
        for row in rows:
            self.accounts[row['account_code']] = row['account_id']
            print(f"  {row['account_code']} - {row['account_name']}")
        
        self.log("load_accounts", "system", True, f"Loaded {len(self.accounts)} accounts")
        print(f"{self.GREEN}Loaded {len(self.accounts)} accounts{self.RESET}\n")
    
    # ──────────────────────────────────────────────────────────────────
    # PHASE 2: CREATE PROJECTS
    # ──────────────────────────────────────────────────────────────────
    
    async def create_projects(self):
        """Create 3 test projects"""
        print(f"\n{self.BOLD}━━━ Creating Projects ━━━{self.RESET}")
        
        for template in PROJECT_TEMPLATES:
            try:
                lon, lat = LIBYAN_CITIES[template['city']]
                
                project_id = await self.conn.fetchval("""
                    INSERT INTO core_erp.projects (
                        project_code, project_name, project_name_ar, project_type,
                        location, country, city, budget_allocated, 
                        start_date, status, created_by
                    ) VALUES (
                        $1, $2, $3, $4,
                        ST_SetSRID(ST_MakePoint($5, $6), 4326),
                        'Libya', $7, $8,
                        $9, 'active', 'simulation'
                    )
                    RETURNING project_id
                """, 
                    template['code'], template['name'], template['name_ar'], template['type'],
                    lon, lat, template['city'], Decimal(str(template['budget'])),
                    SIMULATION_START_DATE
                )
                
                self.projects.append({
                    'id': project_id,
                    'code': template['code'],
                    'name': template['name'],
                    'city': template['city'],
                    'type': template['type'],
                    'budget': template['budget'],
                    'employee_count': template['employee_count']
                })
                
                self.stats.projects_created += 1
                self.log("create_project", "project", True, 
                        f"Created: {template['name']} (ID={project_id})")
                
            except Exception as e:
                self.log("create_project", "project", False, 
                        f"Failed: {template['name']}", str(e))
        
        print(f"{self.GREEN}Created {self.stats.projects_created} projects{self.RESET}\n")
    
    # ──────────────────────────────────────────────────────────────────
    # PHASE 3: CREATE EMPLOYEES & ASSIGNMENTS
    # ──────────────────────────────────────────────────────────────────
    
    async def create_employees(self):
        """Create employees and assign to projects"""
        print(f"\n{self.BOLD}━━━ Creating Employees & Assignments ━━━{self.RESET}")
        
        employee_counter = 1
        
        for project in self.projects:
            print(f"\n{self.BLUE}Project: {project['name']}{self.RESET}")
            
            for i in range(project['employee_count']):
                try:
                    # Generate employee data
                    first_name = random.choice(FIRST_NAMES)
                    last_name = random.choice(LAST_NAMES)
                    emp_code = f"EMP-{employee_counter:04d}"
                    national_id = f"LY{random.randint(100000000, 999999999)}"
                    job_title = random.choice(JOB_TITLES)
                    base_salary = Decimal(random.randint(1500, 5000))
                    
                    # Create employee
                    employee_id = await self.conn.fetchval("""
                        INSERT INTO hr_erp.employees (
                            employee_code, national_id, first_name, last_name,
                            hire_date, employment_status, job_title, 
                            base_salary, nationality, created_at
                        ) VALUES (
                            $1, $2, $3, $4, $5, 'active', $6, $7, 'Libya', NOW()
                        )
                        RETURNING employee_id
                    """,
                        emp_code, national_id, first_name, last_name,
                        SIMULATION_START_DATE, job_title, base_salary
                    )
                    
                    self.stats.employees_created += 1
                    
                    # Assign to project (100% allocation)
                    assignment_id = await self.conn.fetchval("""
                        INSERT INTO hr_erp.employee_assignments (
                            employee_id, project_id, start_date,
                            allocation_percentage, role, is_active
                        ) VALUES (
                            $1, $2, $3, 100.00, $4, TRUE
                        )
                        RETURNING assignment_id
                    """,
                        employee_id, project['id'], SIMULATION_START_DATE, job_title
                    )
                    
                    self.stats.assignments_created += 1
                    
                    self.employees.append({
                        'id': employee_id,
                        'code': emp_code,
                        'name': f"{first_name} {last_name}",
                        'project_id': project['id'],
                        'salary': base_salary,
                        'job_title': job_title
                    })
                    
                    if i == 0:  # Log only first employee per project
                        self.log("create_employee", "hr", True,
                                f"{emp_code} - {first_name} {last_name} ({job_title}) → {project['code']}")
                    
                    employee_counter += 1
                    
                except Exception as e:
                    self.log("create_employee", "hr", False,
                            f"Failed to create employee {employee_counter}", str(e))
        
        print(f"\n{self.GREEN}Created {self.stats.employees_created} employees{self.RESET}")
        print(f"{self.GREEN}Created {self.stats.assignments_created} assignments{self.RESET}\n")
    
    # ──────────────────────────────────────────────────────────────────
    # PHASE 4: SIMULATE 30 DAYS OF FINANCIAL OPERATIONS
    # ──────────────────────────────────────────────────────────────────
    
    async def simulate_finances(self):
        """Generate 30 days of financial transactions"""
        print(f"\n{self.BOLD}━━━ Simulating 30 Days of Financial Operations ━━━{self.RESET}")
        
        # Get account IDs
        cash_account = self.accounts.get('1110')
        expense_account = self.accounts.get('5110')
        
        if not cash_account or not expense_account:
            print(f"{self.RED}Missing required accounts (Cash/Salaries){self.RESET}")
            return
        
        current_date = SIMULATION_START_DATE
        
        for day in range(1, SIMULATION_DAYS + 1):
            current_date = SIMULATION_START_DATE + timedelta(days=day-1)
            
            if day % 5 == 0:  # Log every 5 days
                print(f"\n{self.BLUE}Day {day}/{SIMULATION_DAYS}: {current_date.strftime('%Y-%m-%d')}{self.RESET}")
            
            for project in self.projects:
                try:
                    # Generate daily operational expense (random)
                    expense_amount = Decimal(random.randint(500, 5000))
                    
                    # Create journal entry
                    entry_number = f"JE-{project['code']}-{current_date.strftime('%Y%m%d')}"
                    
                    entry_id = await self.conn.fetchval("""
                        INSERT INTO finance_erp.journal_entries (
                            project_id, entry_number, entry_date, posting_date,
                            entry_type, description, status, created_by, fiscal_period
                        ) VALUES (
                            $1, $2, $3, $3, 'journal',
                            $4, 'posted', 'simulation', $5
                        )
                        RETURNING entry_id
                    """,
                        project['id'], entry_number, current_date,
                        f"Daily operational expenses - {project['city']}",
                        current_date.strftime('%Y-%m')
                    )
                    
                    # Create balanced lines (Debit expense, Credit cash)
                    await self.conn.execute("""
                        INSERT INTO finance_erp.journal_entry_lines (
                            entry_id, account_id, debit_amount, credit_amount
                        ) VALUES 
                            ($1, $2, $3, 0),
                            ($1, $4, 0, $3)
                    """,
                        entry_id, expense_account, expense_amount, cash_account
                    )
                    
                    self.stats.journal_entries_created += 1
                    
                    # Log only first entry of each day
                    if project == self.projects[0] and day % 5 == 0:
                        self.log("create_journal", "finance", True,
                                f"Day {day}: {entry_number} = {expense_amount} LYD")
                    
                except Exception as e:
                    self.log("create_journal", "finance", False,
                            f"Day {day} - {project['code']}", str(e))
            
            # Monthly payroll (Day 1, 15, 30)
            if day in [1, 15, 30]:
                await self.simulate_payroll(current_date)
        
        print(f"\n{self.GREEN}Created {self.stats.journal_entries_created} journal entries{self.RESET}\n")
    
    async def simulate_payroll(self, payroll_date: date):
        """Generate payroll entries"""
        print(f"\n{self.YELLOW}💰 Payroll Processing: {payroll_date.strftime('%Y-%m-%d')}{self.RESET}")
        
        cash_account = self.accounts.get('1110')
        salary_account = self.accounts.get('5110')
        
        for project in self.projects:
            try:
                # Get all employees for this project
                project_employees = [e for e in self.employees if e['project_id'] == project['id']]
                total_payroll = sum(e['salary'] for e in project_employees)
                
                # Create payroll entry
                entry_number = f"PAYROLL-{project['code']}-{payroll_date.strftime('%Y%m%d')}"
                
                entry_id = await self.conn.fetchval("""
                    INSERT INTO finance_erp.journal_entries (
                        project_id, entry_number, entry_date, posting_date,
                        entry_type, description, status, created_by
                    ) VALUES (
                        $1, $2, $3, $3, 'payroll',
                        $4, 'posted', 'simulation'
                    )
                    RETURNING entry_id
                """,
                    project['id'], entry_number, payroll_date,
                    f"Payroll for {len(project_employees)} employees"
                )
                
                # Balanced entry
                await self.conn.execute("""
                    INSERT INTO finance_erp.journal_entry_lines (
                        entry_id, account_id, debit_amount, credit_amount
                    ) VALUES 
                        ($1, $2, $3, 0),
                        ($1, $4, 0, $3)
                """,
                    entry_id, salary_account, total_payroll, cash_account
                )
                
                self.log("payroll", "finance", True,
                        f"{project['code']}: {len(project_employees)} employees = {total_payroll} LYD")
                
            except Exception as e:
                self.log("payroll", "finance", False,
                        f"Payroll for {project['code']}", str(e))
    
    # ──────────────────────────────────────────────────────────────────
    # PHASE 5: CREATE GIS ASSETS
    # ──────────────────────────────────────────────────────────────────
    
    async def create_gis_assets(self):
        """Generate GIS assets for each project"""
        print(f"\n{self.BOLD}━━━ Creating GIS Assets ━━━{self.RESET}")
        
        for project in self.projects:
            print(f"\n{self.BLUE}Project: {project['name']}{self.RESET}")
            
            asset_types = GIS_ASSETS_MAP.get(project['type'], ['building'])
            lon, lat = LIBYAN_CITIES[project['city']]
            
            # Create 5-8 assets per project
            num_assets = random.randint(5, 8)
            
            for i in range(num_assets):
                try:
                    asset_type = random.choice(asset_types)
                    asset_code = f"AST-{project['code']}-{i+1:03d}"
                    asset_name = f"{asset_type.replace('_', ' ').title()} #{i+1}"
                    
                    # Random nearby location (within ~2km)
                    offset_lon = random.uniform(-0.02, 0.02)
                    offset_lat = random.uniform(-0.02, 0.02)
                    asset_lon = lon + offset_lon
                    asset_lat = lat + offset_lat
                    
                    # Get project type mapping
                    gis_asset_type = 'building' if asset_type not in ['road', 'bridge'] else 'road'
                    
                    asset_id = await self.conn.fetchval("""
                        INSERT INTO gis_data.gis_assets (
                            project_id, asset_code, asset_name, asset_type,
                            acquisition_cost, current_value, acquisition_date,
                            status, properties, created_from_upload
                        ) VALUES (
                            $1, $2, $3, $4, $5, $5, $6, 'active',
                            $7::jsonb, TRUE
                        )
                        RETURNING asset_id
                    """,
                        project['id'], asset_code, asset_name, gis_asset_type,
                        Decimal(random.randint(50000, 500000)),
                        SIMULATION_START_DATE,
                        json.dumps({
                            'original_type': asset_type,
                            'location': {'lon': asset_lon, 'lat': asset_lat},
                            'city': project['city']
                        })
                    )
                    
                    self.stats.gis_assets_created += 1
                    
                    if i == 0:  # Log only first asset per project
                        self.log("create_gis_asset", "gis", True,
                                f"{asset_code} - {asset_name} → {project['code']}")
                    
                except Exception as e:
                    self.log("create_gis_asset", "gis", False,
                            f"Asset for {project['code']}", str(e))
        
        print(f"\n{self.GREEN}Created {self.stats.gis_assets_created} GIS assets{self.RESET}\n")
    
    # ──────────────────────────────────────────────────────────────────
    # PHASE 6: CONSTRAINT VIOLATION TESTS (FAILURE INJECTION)
    # ──────────────────────────────────────────────────────────────────
    
    async def test_constraints(self):
        """Test all integrity constraints by attempting violations"""
        print(f"\n{self.BOLD}━━━ Testing Constraint Violations (Failure Injection) ━━━{self.RESET}")
        print(f"{self.YELLOW}The following operations SHOULD fail...{self.RESET}\n")
        
        self.stats.constraint_violations_expected = 0
        
        # Test 1: Journal entry without project_id
        await self.test_constraint(
            "Journal Entry without project_id",
            """
            INSERT INTO finance_erp.journal_entries (
                entry_number, entry_date, posting_date, entry_type,
                description, status, created_by
            ) VALUES (
                'JE-ORPHAN-001', CURRENT_DATE, CURRENT_DATE, 'journal',
                'Orphan entry test', 'draft', 'test'
            )
            """,
            expected_error="not-null constraint"
        )
        
        # Test 2: Journal entry with invalid project_id
        await self.test_constraint(
            "Journal Entry with invalid project_id",
            """
            INSERT INTO finance_erp.journal_entries (
                project_id, entry_number, entry_date, posting_date, entry_type,
                description, status, created_by
            ) VALUES (
                999999, 'JE-INVALID-001', CURRENT_DATE, CURRENT_DATE, 'journal',
                'Invalid project test', 'draft', 'test'
            )
            """,
            expected_error="foreign key constraint"
        )
        
        # Test 3: Employee assignment without project
        await self.test_constraint(
            "Employee assignment without project_id",
            f"""
            INSERT INTO hr_erp.employee_assignments (
                employee_id, start_date, allocation_percentage, is_active
            ) VALUES (
                {self.employees[0]['id']}, CURRENT_DATE, 100.00, TRUE
            )
            """,
            expected_error="not-null constraint"
        )
        
        # Test 4: GIS asset without project
        await self.test_constraint(
            "GIS asset without project_id",
            """
            INSERT INTO gis_data.gis_assets (
                asset_code, asset_name, asset_type, status
            ) VALUES (
                'AST-ORPHAN-001', 'Orphan Asset', 'building', 'active'
            )
            """,
            expected_error="not-null constraint"
        )
        
        # Test 5: Project location outside Libya
        await self.test_constraint(
            "Project location outside Libya (London)",
            """
            INSERT INTO core_erp.projects (
                project_code, project_name, project_type,
                location, city, budget_allocated, start_date, status, created_by
            ) VALUES (
                'PRJ-LONDON-TEST', 'Test Project', 'other',
                ST_SetSRID(ST_MakePoint(-0.1278, 51.5074), 4326),
                'London', 100000.00, CURRENT_DATE, 'active', 'test'
            )
            """,
            expected_error="must be within Libya"
        )
        
        # Test 6: Unbalanced journal entry
        await self.test_unbalanced_entry()
        
        # Test 7: Delete project with dependencies
        await self.test_constraint(
            "Delete project with dependencies",
            f"""
            DELETE FROM core_erp.projects WHERE project_id = {self.projects[0]['id']}
            """,
            expected_error="foreign key constraint"
        )
        
        # Test 8: Invalid allocation percentage
        await self.test_constraint(
            "Employee allocation > 100%",
            f"""
            INSERT INTO hr_erp.employee_assignments (
                employee_id, project_id, start_date, allocation_percentage, is_active
            ) VALUES (
                {self.employees[0]['id']}, {self.projects[1]['id']},
                CURRENT_DATE, 150.00, TRUE
            )
            """,
            expected_error="chk_assignments_allocation_valid"
        )
        
        print(f"\n{self.BOLD}Constraint Test Summary:{self.RESET}")
        print(f"  Expected violations: {self.stats.constraint_violations_expected}")
        print(f"  Detected violations: {self.stats.constraint_violations_detected}")
        
        success_rate = (self.stats.constraint_violations_detected / 
                       self.stats.constraint_violations_expected * 100)
        
        if success_rate == 100:
            print(f"  {self.GREEN}✅ ALL CONSTRAINTS WORKING CORRECTLY (100%){self.RESET}\n")
        else:
            print(f"  {self.RED}⚠️  SOME CONSTRAINTS FAILED ({success_rate:.1f}%){self.RESET}\n")
    
    async def test_constraint(self, test_name: str, sql: str, expected_error: str):
        """Test a single constraint violation"""
        self.stats.constraint_violations_expected += 1
        
        try:
            await self.conn.execute(sql)
            # If we reach here, the constraint FAILED to block the operation
            self.log(f"constraint_test_{test_name}", "constraint_test", False,
                    f"❌ CONSTRAINT FAILED: {test_name} was allowed (should be blocked)")
            print(f"  {self.RED}❌ FAILED: {test_name} - Operation was ALLOWED!{self.RESET}")
            
        except Exception as e:
            error_msg = str(e).lower()
            if expected_error.lower() in error_msg:
                # Expected error - constraint is working!
                self.stats.constraint_violations_detected += 1
                self.log(f"constraint_test_{test_name}", "constraint_test", True,
                        f"✅ BLOCKED: {test_name}")
                print(f"  {self.GREEN}✅ PASSED: {test_name} - Correctly blocked{self.RESET}")
            else:
                # Unexpected error
                self.log(f"constraint_test_{test_name}", "constraint_test", False,
                        f"Unexpected error: {test_name}", str(e))
                print(f"  {self.YELLOW}⚠️  UNEXPECTED: {test_name} - Wrong error: {error_msg[:50]}{self.RESET}")
    
    async def test_unbalanced_entry(self):
        """Test unbalanced journal entry (special case)"""
        self.stats.constraint_violations_expected += 1
        test_name = "Unbalanced journal entry"
        
        try:
            # Start a transaction
            async with self.conn.transaction():
                entry_id = await self.conn.fetchval("""
                    INSERT INTO finance_erp.journal_entries (
                        project_id, entry_number, entry_date, posting_date,
                        entry_type, description, status, created_by
                    ) VALUES (
                        $1, 'JE-UNBALANCED-TEST', CURRENT_DATE, CURRENT_DATE,
                        'journal', 'Unbalanced test', 'draft', 'test'
                    )
                    RETURNING entry_id
                """, self.projects[0]['id'])
                
                # Add unbalanced lines (1000 debit, 500 credit)
                await self.conn.execute("""
                    INSERT INTO finance_erp.journal_entry_lines (
                        entry_id, account_id, debit_amount, credit_amount
                    ) VALUES 
                        ($1, $2, 1000.00, 0),
                        ($1, $3, 0, 500.00)
                """, entry_id, self.accounts['5110'], self.accounts['1110'])
                
                # Transaction will fail on commit due to deferred trigger
            
            # If we reach here, constraint failed
            self.log(f"constraint_test_{test_name}", "constraint_test", False,
                    f"❌ CONSTRAINT FAILED: {test_name}")
            print(f"  {self.RED}❌ FAILED: {test_name} - Was ALLOWED!{self.RESET}")
            
        except Exception as e:
            if "balanced" in str(e).lower():
                self.stats.constraint_violations_detected += 1
                self.log(f"constraint_test_{test_name}", "constraint_test", True,
                        f"✅ BLOCKED: {test_name}")
                print(f"  {self.GREEN}✅ PASSED: {test_name} - Correctly blocked{self.RESET}")
            else:
                self.log(f"constraint_test_{test_name}", "constraint_test", False,
                        f"Unexpected error: {test_name}", str(e))
    
    # ──────────────────────────────────────────────────────────────────
    # PHASE 7: GENERATE REPORTS
    # ──────────────────────────────────────────────────────────────────
    
    async def generate_report(self):
        """Generate comprehensive simulation report"""
        print(f"\n{self.BOLD}{'=' * 80}{self.RESET}")
        print(f"{self.BOLD}ERP SIMULATION REPORT{self.RESET}")
        print(f"{self.BOLD}{'=' * 80}{self.RESET}\n")
        
        print(f"{self.BOLD}1. SIMULATION STATISTICS{self.RESET}")
        print(f"{'─' * 80}")
        print(f"  Projects created:           {self.stats.projects_created}")
        print(f"  Employees created:          {self.stats.employees_created}")
        print(f"  Assignments created:        {self.stats.assignments_created}")
        print(f"  Journal entries created:    {self.stats.journal_entries_created}")
        print(f"  GIS assets created:         {self.stats.gis_assets_created}")
        print(f"  Total operations:           {self.stats.total_operations}")
        print(f"  Failed operations:          {self.stats.failed_operations}")
        print(f"  Success rate:               {((self.stats.total_operations - self.stats.failed_operations) / self.stats.total_operations * 100):.1f}%\n")
        
        print(f"{self.BOLD}2. CONSTRAINT VALIDATION{self.RESET}")
        print(f"{'─' * 80}")
        print(f"  Violations attempted:       {self.stats.constraint_violations_expected}")
        print(f"  Violations blocked:         {self.stats.constraint_violations_detected}")
        constraint_effectiveness = (self.stats.constraint_violations_detected / 
                                   self.stats.constraint_violations_expected * 100)
        print(f"  Constraint effectiveness:   {constraint_effectiveness:.1f}%")
        
        if constraint_effectiveness == 100:
            print(f"  {self.GREEN}✅ ALL CONSTRAINTS WORKING PERFECTLY{self.RESET}\n")
        else:
            print(f"  {self.RED}⚠️  SOME CONSTRAINTS MAY NEED ATTENTION{self.RESET}\n")
        
        # Database integrity check
        print(f"{self.BOLD}3. DATABASE INTEGRITY CHECK{self.RESET}")
        print(f"{'─' * 80}")
        
        integrity_rows = await self.conn.fetch("SELECT * FROM core_erp.integrity_check")
        for row in integrity_rows:
            status_symbol = "✅" if "PASS" in row['integrity_status'] else "⚠️ "
            print(f"  {status_symbol} {row['table_name']:25} | "
                  f"Records: {row['total_records']:5} | "
                  f"NULL project_id: {row['null_project_ids']:3} | "
                  f"{row['integrity_status']}")
        
        # Project financials
        print(f"\n{self.BOLD}4. PROJECT FINANCIAL SUMMARY{self.RESET}")
        print(f"{'─' * 80}")
        
        for project in self.projects:
            financials = await self.conn.fetchrow(
                "SELECT * FROM core_erp.get_project_financials($1)",
                project['id']
            )
            
            print(f"\n  {self.BLUE}{project['name']}{self.RESET}")
            print(f"    Budget Allocated:    {financials['budget_allocated']:>15,.2f} LYD")
            print(f"    Budget Spent:        {financials['budget_spent']:>15,.2f} LYD")
            print(f"    Budget Remaining:    {financials['budget_remaining']:>15,.2f} LYD")
            print(f"    Spend Percentage:    {financials['spend_percentage']:>15.1f}%")
            print(f"    Transactions:        {financials['transaction_count']:>15}")
        
        # Can projects be deleted?
        print(f"\n{self.BOLD}5. PROJECT DELETION TEST{self.RESET}")
        print(f"{'─' * 80}")
        
        for project in self.projects:
            result = await self.conn.fetchrow(
                "SELECT * FROM core_erp.can_delete_project($1)",
                project['id']
            )
            
            if result['can_delete']:
                print(f"  {self.GREEN}✅ {project['code']:30} CAN be deleted{self.RESET}")
            else:
                print(f"  {self.RED}❌ {project['code']:30} CANNOT be deleted{self.RESET}")
                print(f"     Reason: {result['reason']}")
                print(f"     Blocking: {result['blocking_entities']}")
        
        # Orphan records check
        print(f"\n{self.BOLD}6. ORPHAN RECORDS CHECK{self.RESET}")
        print(f"{'─' * 80}")
        
        orphans = await self.conn.fetch("SELECT * FROM core_erp.find_orphan_records()")
        has_orphans = False
        
        for row in orphans:
            if row['orphan_count'] > 0:
                has_orphans = True
                print(f"  {self.RED}❌ {row['table_name']:40} - {row['orphan_count']} orphans{self.RESET}")
                print(f"     Sample IDs: {row['sample_ids']}")
        
        if not has_orphans:
            print(f"  {self.GREEN}✅ NO ORPHAN RECORDS FOUND - Perfect integrity!{self.RESET}")
        
        # Failed operations summary
        print(f"\n{self.BOLD}7. FAILED OPERATIONS (Non-Constraint){self.RESET}")
        print(f"{'─' * 80}")
        
        failed_logs = [log for log in self.logs if not log.success and log.category != 'constraint_test']
        
        if failed_logs:
            print(f"  {self.RED}Found {len(failed_logs)} unexpected failures:{self.RESET}\n")
            for log in failed_logs[:10]:  # Show first 10
                print(f"  [{log.timestamp.strftime('%H:%M:%S')}] {log.category.upper()}: {log.details}")
                print(f"    Error: {log.error}\n")
        else:
            print(f"  {self.GREEN}✅ NO UNEXPECTED FAILURES{self.RESET}")
        
        # Final verdict
        print(f"\n{self.BOLD}{'=' * 80}{self.RESET}")
        print(f"{self.BOLD}FINAL VERDICT{self.RESET}")
        print(f"{self.BOLD}{'=' * 80}{self.RESET}\n")
        
        all_green = (
            constraint_effectiveness == 100 and
            not has_orphans and
            len(failed_logs) == 0
        )
        
        if all_green:
            print(f"{self.GREEN}{self.BOLD}")
            print("  ✅✅✅ ERP SYSTEM INTEGRITY: EXCELLENT ✅✅✅")
            print(f"{self.RESET}")
            print("  All constraints working perfectly.")
            print("  No orphan records detected.")
            print("  All operations completed successfully.")
            print("  System is PRODUCTION-READY for pilot phase.")
        else:
            print(f"{self.YELLOW}{self.BOLD}")
            print("  ⚠️  ERP SYSTEM INTEGRITY: NEEDS ATTENTION ⚠️ ")
            print(f"{self.RESET}")
            if constraint_effectiveness < 100:
                print("  → Some constraints are not working as expected")
            if has_orphans:
                print("  → Orphan records detected (data integrity issue)")
            if failed_logs:
                print("  → Some operations failed unexpectedly")
            print("  Review errors above before production deployment.")
        
        print(f"\n{self.BOLD}{'=' * 80}{self.RESET}\n")
    
    # ──────────────────────────────────────────────────────────────────
    # MAIN ORCHESTRATOR
    # ──────────────────────────────────────────────────────────────────
    
    async def run_simulation(self):
        """Run complete simulation"""
        try:
            await self.connect()
            await self.load_accounts()
            await self.create_projects()
            await self.create_employees()
            await self.simulate_finances()
            await self.create_gis_assets()
            await self.test_constraints()
            await self.generate_report()
            
        except Exception as e:
            print(f"\n{self.RED}{self.BOLD}FATAL ERROR:{self.RESET} {str(e)}")
            import traceback
            traceback.print_exc()
        
        finally:
            await self.close()


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MAIN ENTRY POINT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def main():
    """Main entry point"""
    print("""
╔════════════════════════════════════════════════════════════════╗
║                                                                ║
║  🔴 ERP SYSTEM STRESS TEST & REALITY SIMULATION 🔴           ║
║                                                                ║
║  Goal: Break the system before users do                       ║
║  Duration: 30 simulated days in ~60 seconds                   ║
║                                                                ║
╚════════════════════════════════════════════════════════════════╝
""")
    
    simulator = ERPSimulator()
    await simulator.run_simulation()


if __name__ == "__main__":
    asyncio.run(main())
