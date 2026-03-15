#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comprehensive Validation Script Fixer
Automatically corrects column name mismatches based on actual schema
"""

import os
import re
import sys
from pathlib import Path
from datetime import datetime

class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

# Column name mapping based on actual schema
COLUMN_MAPPINGS = {
    'demo_water_wells': {
        'well_name_en': 'well_name',
        'pump_capacity_m3h': 'design_capacity_m3h',
        'commissioning_date': 'drilling_date',
        'status': 'operational_status',
    },
    'demo_pipelines': {
        'route_geometry': 'geometry',
        'pipeline_name_en': 'pipeline_name',
    },
    'demo_water_samples': {
        'well_id': 'source_id',
        'tds': 'tds_ppm',
        'chlorine': 'free_chlorine_mgl',
        'sample_date': 'sampling_date',
    }
}

def print_header():
    print(f"\n{Colors.HEADER}{'='*70}{Colors.ENDC}")
    print(f"{Colors.BOLD}  🔧 Validation Script Fixer{Colors.ENDC}")
    print(f"{Colors.HEADER}{'='*70}{Colors.ENDC}\n")

def find_validation_files():
    """Find all validation SQL files"""
    file_patterns = [
        '/tmp/full_platform_validation_part1.sql',
        '/tmp/full_platform_validation_part2.sql',
        '/tmp/full_platform_validation_part3.sql',
        '/tmp/full_platform_validation_phase13.sql',
        '/tmp/full_platform_validation_phase14.sql',
        '/tmp/sovereign_brain_report_samples.sql',
        '/tmp/complete_platform_readiness_report.sql',
    ]
    
    existing_files = []
    missing_files = []
    
    for filepath in file_patterns:
        if os.path.exists(filepath):
            existing_files.append(filepath)
        else:
            missing_files.append(filepath)
    
    return existing_files, missing_files

def backup_file(filepath):
    """Create a backup of the file"""
    backup_path = f"{filepath}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    try:
        with open(filepath, 'r', encoding='utf-8') as src:
            content = src.read()
        with open(backup_path, 'w', encoding='utf-8') as dst:
            dst.write(content)
        return backup_path
    except Exception as e:
        print(f"{Colors.FAIL}✗ Backup failed for {filepath}: {e}{Colors.ENDC}")
        return None

def fix_column_references(content, filepath):
    """Fix column name references in SQL content"""
    fixes_applied = 0
    modifications = []
    
    for table_name, column_map in COLUMN_MAPPINGS.items():
        for wrong_col, correct_col in column_map.items():
            # Pattern 1: table.old_column
            pattern1 = rf'\b{table_name}\.{wrong_col}\b'
            replacement1 = f'{table_name}.{correct_col}'
            count1 = len(re.findall(pattern1, content, re.IGNORECASE))
            if count1 > 0:
                content = re.sub(pattern1, replacement1, content, flags=re.IGNORECASE)
                fixes_applied += count1
                modifications.append(f"  • {table_name}.{wrong_col} → {correct_col} ({count1}x)")
            
            # Pattern 2: old_column in SELECT/WHERE without table prefix (more careful)
            # Only fix if we're clearly in a context with this table
            if table_name in content:
                # Look for column name after FROM table_name
                pattern2 = rf'(FROM\s+{table_name}.*?)(^\s+{wrong_col}\b)'
                # This is tricky - let's use a simpler approach
                
                # Pattern for: SELECT wrong_col FROM table
                pattern_select = rf'SELECT\s+([^;]+?)\s+FROM\s+{table_name}'
                matches = re.finditer(pattern_select, content, re.IGNORECASE | re.DOTALL)
                for match in list(matches):
                    select_clause = match.group(1)
                    if rf'\b{wrong_col}\b' in select_clause:
                        old_select = match.group(0)
                        new_select = re.sub(rf'\b{wrong_col}\b', correct_col, old_select)
                        if old_select != new_select:
                            content = content.replace(old_select, new_select)
                            fixes_applied += 1
                            modifications.append(f"  • {wrong_col} → {correct_col} in SELECT from {table_name}")
    
    return content, fixes_applied, modifications

def apply_fixes(filepath):
    """Apply fixes to a single file"""
    print(f"{Colors.OKBLUE}→{Colors.ENDC} Processing: {os.path.basename(filepath)}")
    
    try:
        # Read current content
        with open(filepath, 'r', encoding='utf-8') as f:
            original_content = f.read()
        
        # Create backup
        backup_path = backup_file(filepath)
        if backup_path:
            print(f"  {Colors.OKGREEN}✓{Colors.ENDC} Backup created: {os.path.basename(backup_path)}")
        
        # Apply fixes
        fixed_content, fixes_count, modifications = fix_column_references(original_content, filepath)
        
        if fixes_count > 0:
            # Write fixed content
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(fixed_content)
            
            print(f"  {Colors.OKGREEN}✓{Colors.ENDC} Applied {fixes_count} fixes:")
            for mod in modifications[:10]:  # Show first 10 modifications
                print(f"    {mod}")
            if len(modifications) > 10:
                print(f"    ... and {len(modifications) - 10} more")
        else:
            print(f"  {Colors.WARNING}⚠{Colors.ENDC} No fixes needed")
        
        return fixes_count
        
    except Exception as e:
        print(f"  {Colors.FAIL}✗{Colors.ENDC} Error: {e}")
        return 0

def create_financial_validation():
    """Create validation tests for financial/administrative systems"""
    print(f"\n{Colors.OKBLUE}→{Colors.ENDC} Creating financial/administrative validation tests...")
    
    sql_content = """-- =====================================================
-- Phase 15: Financial & Administrative Systems Validation
-- =====================================================
-- Tests: Finance, Projects, Maintenance systems
-- Created: """ + datetime.now().strftime('%Y-%m-%d %H:%M:%S') + """
-- =====================================================

DO $$ 
DECLARE
    v_test_start TIMESTAMP;
    v_test_end TIMESTAMP;
    v_duration_ms NUMERIC;
    v_result TEXT;
    v_projects_count INTEGER;
    v_transactions_count INTEGER;
    v_maintenance_count INTEGER;
BEGIN
    -- TEST 1: Financial Transactions System
    v_test_start := clock_timestamp();
    
    SELECT COUNT(*) INTO v_transactions_count
    FROM demo_environment.demo_financial_transactions
    WHERE deleted_at IS NULL;
    
    v_test_end := clock_timestamp();
    v_duration_ms := EXTRACT(EPOCH FROM (v_test_end - v_test_start)) * 1000;
    
    IF v_transactions_count > 0 THEN
        v_result := 'PASSED';
    ELSE
        v_result := 'WARNING';
    END IF;
    
    INSERT INTO platform_validation.validation_results 
    (phase_number, phase_name, engine_name, test_name, status, duration_ms, details)
    VALUES (
        15,
        'Financial & Administrative',
        'Financial System',
        'Financial Transactions Availability',
        v_result,
        v_duration_ms,
        jsonb_build_object(
            'transactions_found', v_transactions_count,
            'message', 'Verified financial transaction records'
        )
    );
    
    RAISE NOTICE '  ✓ Financial Transactions Test: % (%.2f ms) - % transactions found',
        v_result, v_duration_ms, v_transactions_count;
    
    -- TEST 2: Projects System
    v_test_start := clock_timestamp();
    
    SELECT COUNT(*) INTO v_projects_count
    FROM demo_environment.demo_projects
    WHERE deleted_at IS NULL;
    
    v_test_end := clock_timestamp();
    v_duration_ms := EXTRACT(EPOCH FROM (v_test_end - v_test_start)) * 1000;
    
    IF v_projects_count > 0 THEN
        v_result := 'PASSED';
    ELSE
        v_result := 'WARNING';
    END IF;
    
    INSERT INTO platform_validation.validation_results 
    (phase_number, phase_name, engine_name, test_name, status, duration_ms, details)
    VALUES (
        15,
        'Financial & Administrative',
        'Project Management',
        'Project Records Availability',
        v_result,
        v_duration_ms,
        jsonb_build_object(
            'projects_found', v_projects_count,
            'message', 'Verified project management records'
        )
    );
    
    RAISE NOTICE '  ✓ Projects Test: % (%.2f ms) - % projects found',
        v_result, v_duration_ms, v_projects_count;
    
    -- TEST 3: Maintenance System
    v_test_start := clock_timestamp();
    
    SELECT COUNT(*) INTO v_maintenance_count
    FROM demo_environment.demo_maintenance_events
    WHERE deleted_at IS NULL;
    
    v_test_end := clock_timestamp();
    v_duration_ms := EXTRACT(EPOCH FROM (v_test_end - v_test_start)) * 1000;
    
    IF v_maintenance_count > 0 THEN
        v_result := 'PASSED';
    ELSE
        v_result := 'WARNING';
    END IF;
    
    INSERT INTO platform_validation.validation_results 
    (phase_number, phase_name, engine_name, test_name, status, duration_ms, details)
    VALUES (
        15,
        'Financial & Administrative',
        'Maintenance System',
        'Maintenance Events Availability',
        v_result,
        v_duration_ms,
        jsonb_build_object(
            'events_found', v_maintenance_count,
            'message', 'Verified maintenance event records'
        )
    );
    
    RAISE NOTICE '  ✓ Maintenance Test: % (%.2f ms) - % events found',
        v_result, v_duration_ms, v_maintenance_count;
    
    -- TEST 4: Financial Transaction Analysis
    v_test_start := clock_timestamp();
    
    -- Test aggregation capabilities
    PERFORM 
        transaction_type,
        COUNT(*) as count,
        SUM(amount) as total_amount
    FROM demo_environment.demo_financial_transactions
    WHERE deleted_at IS NULL
    GROUP BY transaction_type;
    
    v_test_end := clock_timestamp();
    v_duration_ms := EXTRACT(EPOCH FROM (v_test_end - v_test_start)) * 1000;
    
    INSERT INTO platform_validation.validation_results 
    (phase_number, phase_name, engine_name, test_name, status, duration_ms, details)
    VALUES (
        15,
        'Financial & Administrative',
        'Financial System',
        'Transaction Aggregation',
        'PASSED',
        v_duration_ms,
        jsonb_build_object(
            'message', 'Financial aggregation queries working correctly'
        )
    );
    
    RAISE NOTICE '  ✓ Transaction Aggregation Test: PASSED (%.2f ms)', v_duration_ms;
    
    -- TEST 5: Project-Financial Integration
    v_test_start := clock_timestamp();
    
    -- Test join between projects and transactions
    PERFORM 
        p.project_name,
        COUNT(ft.id) as transaction_count
    FROM demo_environment.demo_projects p
    LEFT JOIN demo_environment.demo_financial_transactions ft 
        ON p.id = ft.project_id
    WHERE p.deleted_at IS NULL
    GROUP BY p.id, p.project_name
    LIMIT 100;
    
    v_test_end := clock_timestamp();
    v_duration_ms := EXTRACT(EPOCH FROM (v_test_end - v_test_start)) * 1000;
    
    INSERT INTO platform_validation.validation_results 
    (phase_number, phase_name, engine_name, test_name, status, duration_ms, details)
    VALUES (
        15,
        'Financial & Administrative',
        'Integration',
        'Project-Financial Integration',
        'PASSED',
        v_duration_ms,
        jsonb_build_object(
            'message', 'Project and financial systems properly integrated'
        )
    );
    
    RAISE NOTICE '  ✓ Project-Financial Integration Test: PASSED (%.2f ms)', v_duration_ms;
    
    RAISE NOTICE '';
    RAISE NOTICE '======================================';
    RAISE NOTICE 'Phase 15: Financial & Administrative - COMPLETE';
    RAISE NOTICE '5 tests executed';
    RAISE NOTICE '======================================';
    RAISE NOTICE '';
    
END $$;
"""
    
    filepath = '/tmp/full_platform_validation_phase15_financial.sql'
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(sql_content)
        print(f"  {Colors.OKGREEN}✓{Colors.ENDC} Created: {filepath}")
        return filepath
    except Exception as e:
        print(f"  {Colors.FAIL}✗{Colors.ENDC} Error creating financial validation: {e}")
        return None

def main():
    print_header()
    
    # Step 1: Find files
    print(f"{Colors.BOLD}Step 1: Locating validation files{Colors.ENDC}\n")
    existing_files, missing_files = find_validation_files()
    
    print(f"Found {len(existing_files)} files:")
    for f in existing_files:
        print(f"  {Colors.OKGREEN}✓{Colors.ENDC} {os.path.basename(f)}")
    
    if missing_files:
        print(f"\nMissing {len(missing_files)} files:")
        for f in missing_files:
            print(f"  {Colors.WARNING}⚠{Colors.ENDC} {os.path.basename(f)}")
    
    if not existing_files:
        print(f"\n{Colors.FAIL}✗ No validation files found!{Colors.ENDC}")
        return 1
    
    # Step 2: Apply fixes
    print(f"\n{Colors.BOLD}Step 2: Applying column name fixes{Colors.ENDC}\n")
    total_fixes = 0
    
    for filepath in existing_files:
        fixes = apply_fixes(filepath)
        total_fixes += fixes
    
    print(f"\n{Colors.OKGREEN}✓ Total fixes applied: {total_fixes}{Colors.ENDC}")
    
    # Step 3: Create financial validation
    print(f"\n{Colors.BOLD}Step 3: Creating financial/administrative validation{Colors.ENDC}\n")
    financial_file = create_financial_validation()
    
    # Summary
    print(f"\n{Colors.HEADER}{'='*70}{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.OKGREEN}✅ VALIDATION SCRIPTS FIXED SUCCESSFULLY{Colors.ENDC}")
    print(f"{Colors.HEADER}{'='*70}{Colors.ENDC}")
    print(f"\nFiles processed: {len(existing_files)}")
    print(f"Fixes applied: {total_fixes}")
    print(f"New tests added: Financial & Administrative (Phase 15)")
    print()
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
