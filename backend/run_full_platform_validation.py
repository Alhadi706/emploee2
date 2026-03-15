#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║     محاكاة التحقق الشامل من المنصة الذكية                     ║
║     FULL PLATFORM VALIDATION SIMULATION                       ║
║                                                               ║
║  Tests all 13 platform engines comprehensively                ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝

Created: March 10, 2026
"""

import subprocess
import sys
import os
from datetime import datetime
from pathlib import Path

class Colors:
    """ANSI color codes for terminal output"""
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

def print_header():
    """Print validation header"""
    print(f"{Colors.BOLD}{Colors.HEADER}")
    print("╔═══════════════════════════════════════════════════════════════╗")
    print("║                                                               ║")
    print("║     محاكاة التحقق الشامل من المنصة الذكية                     ║")
    print("║     FULL PLATFORM VALIDATION SIMULATION                       ║")
    print("║                                                               ║")
    print("╚═══════════════════════════════════════════════════════════════╝")
    print(f"{Colors.ENDC}")
    print()
    print(f"{Colors.OKBLUE}Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{Colors.ENDC}")
    print()

def print_phases():
    """Print validation phases"""
    print(f"{Colors.BOLD}Validation Phases:{Colors.ENDC}")
    phases = [
        "Phase 1: Database & Schema Validation",
        "Phase 2: GIS Engine & Spatial Intelligence",
        "Phase 3: Water Quality Engine",
        "Phase 4: Risk Engine",
        "Phase 5: Simulation Engine & Scenarios",
        "Phase 6: Autonomous Operations & Automation",
        "Phase 7: AI Reasoning & Cognitive Engine",
        "Phase 8: Workflow Engine & Approvals",
        "Phase 9: Notification System & Alerting",
        "Phase 10: Knowledge Graph & Entity Relationships",
        "Phase 11: Integration Engine & External Systems",
        "Phase 12: Final Validation Report",
        "Phase 15: Financial & Administrative Systems"
    ]
    for i, phase in enumerate(phases, 1):
        print(f"  {i:2d}. {phase}")
    print()

def combine_sql_files():
    """Combine all SQL parts into one file"""
    print(f"{Colors.OKCYAN}Preparing validation script...{Colors.ENDC}")
    
    parts = [
        '/tmp/full_platform_validation_part1.sql',
        '/tmp/full_platform_validation_part2.sql',
        '/tmp/full_platform_validation_part3.sql',
        '/tmp/full_platform_validation_phase15_financial.sql'
    ]
    
    output_file = '/tmp/full_platform_validation_complete.sql'
    
    try:
        with open(output_file, 'w', encoding='utf-8') as outfile:
            for part in parts:
                if Path(part).exists():
                    with open(part, 'r', encoding='utf-8') as infile:
                        outfile.write(infile.read())
                        outfile.write('\n\n')
                else:
                    print(f"{Colors.WARNING}⚠ Warning: {part} not found{Colors.ENDC}")
                    return None
        
        print(f"{Colors.OKGREEN}✓ Validation script prepared{Colors.ENDC}")
        print(f"  File: {output_file}")
        
        # Get file size
        size_kb = Path(output_file).stat().st_size / 1024
        print(f"  Size: {size_kb:.1f} KB")
        
        # Count lines
        with open(output_file, 'r') as f:
            lines = len(f.readlines())
        print(f"  Lines: {lines}")
        print()
        
        return output_file
        
    except Exception as e:
        print(f"{Colors.FAIL}✗ Error preparing script: {e}{Colors.ENDC}")
        return None

def execute_validation(sql_file):
    """Execute the validation SQL script"""
    print(f"{Colors.BOLD}{'='*70}{Colors.ENDC}")
    print(f"{Colors.BOLD}Executing Full Platform Validation...{Colors.ENDC}")
    print(f"{Colors.BOLD}{'='*70}{Colors.ENDC}")
    print()
    
    output_file = '/tmp/platform_validation_results.txt'
    
    # Build psql command
    cmd = [
        'sudo', '-u', 'postgres',
        'psql', '-p', '5433', '-d', 'digital_employees',
        '-f', sql_file
    ]
    
    print(f"Command: {' '.join(cmd)}")
    print(f"Output: {output_file}")
    print()
    
    try:
        # Execute with output capture
        with open(output_file, 'w', encoding='utf-8') as f:
            process = subprocess.Popen(
                cmd,
                stdout=f,
                stderr=subprocess.STDOUT,
                text=True
            )
            
            # Wait for completion
            return_code = process.wait()
        
        print()
        print(f"{Colors.BOLD}{'='*70}{Colors.ENDC}")
        print(f"{Colors.BOLD}Validation Execution Complete{Colors.ENDC}")
        print(f"{Colors.BOLD}{'='*70}{Colors.ENDC}")
        print()
        
        # Read and display key results
        with open(output_file, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
        
        # Display last 100 lines (final report)
        print(f"{Colors.OKGREEN}Final Report (last 100 lines):{Colors.ENDC}")
        print(f"{Colors.BOLD}{'─'*70}{Colors.ENDC}")
        for line in lines[-100:]:
            if 'ERROR' in line:
                print(f"{Colors.FAIL}{line.rstrip()}{Colors.ENDC}")
            elif '✓' in line or 'PASSED' in line:
                print(f"{Colors.OKGREEN}{line.rstrip()}{Colors.ENDC}")
            elif '!' in line or 'WARNING' in line:
                print(f"{Colors.WARNING}{line.rstrip()}{Colors.ENDC}")
            elif '═' in line or '╔' in line or '╚' in line or '║' in line:
                print(f"{Colors.BOLD}{Colors.HEADER}{line.rstrip()}{Colors.ENDC}")
            else:
                print(line.rstrip())
        
        print()
        print(f"{Colors.BOLD}{'='*70}{Colors.ENDC}")
        print(f"{Colors.OKGREEN}✓ Validation results saved to: {output_file}{Colors.ENDC}")
        print(f"{Colors.OKGREEN}✓ Total output lines: {len(lines)}{Colors.ENDC}")
        print(f"{Colors.BOLD}{'='*70}{Colors.ENDC}")
        print()
        
        return return_code
        
    except Exception as e:
        print(f"{Colors.FAIL}✗ Error executing validation: {e}{Colors.ENDC}")
        return 1

def display_summary():
    """Display validation summary from database"""
    print(f"{Colors.BOLD}Querying validation summary...{Colors.ENDC}")
    print()
    
    query = """
    SELECT 
        COUNT(*) as total_tests,
        COUNT(*) FILTER (WHERE status = 'PASSED') as passed,
        COUNT(*) FILTER (WHERE status = 'FAILED') as failed,
        COUNT(*) FILTER (WHERE status = 'WARNING') as warnings,
        ROUND((COUNT(*) FILTER (WHERE status = 'PASSED')::NUMERIC / COUNT(*)) * 100, 1) as success_rate
    FROM platform_validation.validation_results;
    """
    
    cmd = [
        'sudo', '-u', 'postgres',
        'psql', '-p', '5433', '-d', 'digital_employees',
        '-t', '-A', '-F', '|',
        '-c', query
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        if result.returncode == 0 and result.stdout.strip():
            parts = result.stdout.strip().split('|')
            if len(parts) == 5:
                total, passed, failed, warnings, success_rate = parts
                
                print(f"{Colors.BOLD}📊 Validation Summary:{Colors.ENDC}")
                print(f"  Total Tests: {total}")
                print(f"  {Colors.OKGREEN}✓ Passed: {passed}{Colors.ENDC}")
                print(f"  {Colors.FAIL}✗ Failed: {failed}{Colors.ENDC}")
                print(f"  {Colors.WARNING}⚠ Warnings: {warnings}{Colors.ENDC}")
                print(f"  Success Rate: {success_rate}%")
                print()
        
    except Exception as e:
        print(f"{Colors.WARNING}⚠ Could not retrieve summary: {e}{Colors.ENDC}")

def main():
    """Main execution function"""
    print_header()
    print_phases()
    
    # Step 1: Combine SQL files
    sql_file = combine_sql_files()
    if not sql_file:
        print(f"{Colors.FAIL}✗ Failed to prepare validation script{Colors.ENDC}")
        return 1
    
    # Step 2: Execute validation
    return_code = execute_validation(sql_file)
    
    # Step 3: Display summary
    if return_code == 0:
        display_summary()
    
    # Final message
    print()
    print(f"{Colors.BOLD}{'='*70}{Colors.ENDC}")
    if return_code == 0:
        print(f"{Colors.OKGREEN}{Colors.BOLD}✅ FULL PLATFORM VALIDATION COMPLETED SUCCESSFULLY{Colors.ENDC}")
    else:
        print(f"{Colors.WARNING}{Colors.BOLD}⚠ VALIDATION COMPLETED WITH ERRORS (Exit Code: {return_code}){Colors.ENDC}")
    print(f"{Colors.BOLD}{'='*70}{Colors.ENDC}")
    print()
    print(f"{Colors.OKBLUE}End Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{Colors.ENDC}")
    print()
    
    return return_code

if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print(f"\n{Colors.WARNING}⚠ Validation interrupted by user{Colors.ENDC}")
        sys.exit(130)
    except Exception as e:
        print(f"\n{Colors.FAIL}✗ Unexpected error: {e}{Colors.ENDC}")
        sys.exit(1)
