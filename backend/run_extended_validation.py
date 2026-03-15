#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extended Platform Validation Executor
Phases 13-14 + Sovereign Brain Reports + Complete Readiness Report
"""

import subprocess
import os
import sys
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
    """Print execution header"""
    print(f"\n{Colors.HEADER}{'='*70}{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.OKCYAN}    🧠 Extended Platform Validation{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.OKCYAN}    Phase 13-14 + AI Reports + Readiness Assessment{Colors.ENDC}")
    print(f"{Colors.HEADER}{'='*70}{Colors.ENDC}\n")
    print(f"{Colors.OKBLUE}Start Time:{Colors.ENDC} {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

def print_phase_info():
    """Print information about phases being executed"""
    phases = [
        ("Phase 13", "Satellite Data Validation", "🛰️"),
        ("Phase 14", "Platform Stress Testing", "🏋️"),
        ("AI Reports", "Sovereign Brain Response Samples", "🧠"),
        ("Final Report", "Complete Platform Readiness", "🎯")
    ]
    
    print(f"{Colors.BOLD}Execution Plan:{Colors.ENDC}\n")
    for phase, description, icon in phases:
        print(f"  {icon}  {Colors.OKGREEN}{phase}{Colors.ENDC}: {description}")
    print()

def combine_sql_files():
    """Combine all SQL files into one"""
    sql_files = [
        '/tmp/full_platform_validation_phase13.sql',
        '/tmp/full_platform_validation_phase14.sql',
        '/tmp/sovereign_brain_report_samples.sql',
        '/tmp/complete_platform_readiness_report.sql'
    ]
    
    output_file = '/tmp/extended_platform_validation_complete.sql'
    
    print(f"{Colors.OKBLUE}→{Colors.ENDC} Combining SQL files...\n")
    
    # Check if all files exist
    missing_files = []
    for file in sql_files:
        if not os.path.exists(file):
            missing_files.append(file)
    
    if missing_files:
        print(f"{Colors.FAIL}✗{Colors.ENDC} Missing files:")
        for file in missing_files:
            print(f"  - {file}")
        return None
    
    # Combine files
    try:
        with open(output_file, 'w', encoding='utf-8') as outfile:
            # Add header
            outfile.write("-- =====================================================\n")
            outfile.write("-- EXTENDED PLATFORM VALIDATION - COMPLETE\n")
            outfile.write("-- =====================================================\n")
            outfile.write("-- Phase 13: Satellite Data Validation\n")
            outfile.write("-- Phase 14: Platform Stress Testing\n")
            outfile.write("-- AI Reports: Sovereign Brain Response Samples\n")
            outfile.write("-- Final Report: Complete Platform Readiness\n")
            outfile.write("-- =====================================================\n")
            outfile.write(f"-- Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            outfile.write("-- =====================================================\n\n")
            
            for idx, sql_file in enumerate(sql_files, 1):
                print(f"  {Colors.OKGREEN}✓{Colors.ENDC} Adding part {idx}/4: {os.path.basename(sql_file)}")
                
                with open(sql_file, 'r', encoding='utf-8') as infile:
                    content = infile.read()
                    outfile.write(content)
                    outfile.write("\n\n")
        
        # Get file statistics
        file_size = os.path.getsize(output_file)
        with open(output_file, 'r', encoding='utf-8') as f:
            line_count = sum(1 for _ in f)
        
        print(f"\n  {Colors.OKGREEN}✓{Colors.ENDC} Combined file created: {output_file}")
        print(f"    Size: {file_size:,} bytes")
        print(f"    Lines: {line_count:,}\n")
        
        return output_file
        
    except Exception as e:
        print(f"{Colors.FAIL}✗{Colors.ENDC} Error combining files: {str(e)}\n")
        return None

def execute_validation(sql_file):
    """Execute the validation SQL file"""
    print(f"{Colors.OKBLUE}→{Colors.ENDC} Executing extended validation...\n")
    
    output_file = '/tmp/extended_validation_results.txt'
    
    # PostgreSQL connection parameters
    cmd = [
        'sudo', '-u', 'postgres',
        'psql', '-p', '5433',
        '-d', 'digital_employees',
        '-f', sql_file
    ]
    
    try:
        print(f"  {Colors.WARNING}⏳{Colors.ENDC} Running validation (this may take 30-60 seconds)...\n")
        
        # Execute command and capture output
        with open(output_file, 'w', encoding='utf-8') as f:
            process = subprocess.Popen(
                cmd,
                stdout=f,
                stderr=subprocess.STDOUT,
                text=True
            )
            
            return_code = process.wait()
        
        if return_code == 0:
            print(f"  {Colors.OKGREEN}✓{Colors.ENDC} Validation completed successfully\n")
        else:
            print(f"  {Colors.WARNING}⚠{Colors.ENDC} Validation completed with warnings (code: {return_code})\n")
        
        # Display last part of output
        print(f"{Colors.OKBLUE}→{Colors.ENDC} Output (last 100 lines):\n")
        print(f"{Colors.OKCYAN}{'─'*70}{Colors.ENDC}\n")
        
        with open(output_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            display_lines = lines[-100:] if len(lines) > 100 else lines
            
            for line in display_lines:
                line = line.rstrip()
                if 'ERROR' in line or 'FATAL' in line:
                    print(f"{Colors.FAIL}{line}{Colors.ENDC}")
                elif 'WARNING' in line or '⚠' in line:
                    print(f"{Colors.WARNING}{line}{Colors.ENDC}")
                elif '✓' in line or 'PASSED' in line or 'SUCCESS' in line:
                    print(f"{Colors.OKGREEN}{line}{Colors.ENDC}")
                else:
                    print(line)
        
        print(f"\n{Colors.OKCYAN}{'─'*70}{Colors.ENDC}\n")
        print(f"  Full output saved to: {output_file}\n")
        
        return return_code == 0
        
    except subprocess.CalledProcessError as e:
        print(f"{Colors.FAIL}✗{Colors.ENDC} Execution failed: {str(e)}\n")
        return False
    except Exception as e:
        print(f"{Colors.FAIL}✗{Colors.ENDC} Unexpected error: {str(e)}\n")
        return False

def display_summary():
    """Display validation summary from database"""
    print(f"{Colors.OKBLUE}→{Colors.ENDC} Fetching validation summary...\n")
    
    query = """
    SELECT 
        test_phase,
        COUNT(*) as total_tests,
        COUNT(*) FILTER (WHERE status = 'PASSED') as passed,
        COUNT(*) FILTER (WHERE status = 'FAILED') as failed,
        COUNT(*) FILTER (WHERE status = 'WARNING') as warnings,
        ROUND(AVG(execution_time_ms), 2) as avg_time_ms
    FROM platform_validation.validation_results
    WHERE test_phase IN ('Phase 13', 'Phase 14', 'Final Report')
    GROUP BY test_phase
    ORDER BY test_phase;
    """
    
    cmd = [
        'sudo', '-u', 'postgres',
        'psql', '-p', '5433',
        '-d', 'digital_employees',
        '-c', query,
        '-t'  # Tuples only (no headers)
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        
        print(f"{Colors.BOLD}Extended Validation Summary:{Colors.ENDC}\n")
        print(f"{'Phase':<20} {'Total':<10} {'Passed':<10} {'Failed':<10} {'Warnings':<10} {'Avg Time':<10}")
        print(f"{'-'*70}")
        
        if result.stdout.strip():
            for line in result.stdout.strip().split('\n'):
                parts = [p.strip() for p in line.split('|')]
                if len(parts) >= 6:
                    phase = parts[0]
                    total = parts[1]
                    passed = parts[2]
                    failed = parts[3]
                    warnings = parts[4]
                    avg_time = parts[5]
                    
                    # Color code based on results
                    if int(failed) > 0:
                        status_color = Colors.FAIL
                    elif int(warnings) > 0:
                        status_color = Colors.WARNING
                    else:
                        status_color = Colors.OKGREEN
                    
                    print(f"{status_color}{phase:<20} {total:<10} {passed:<10} {failed:<10} {warnings:<10} {avg_time:<10}{Colors.ENDC}")
        else:
            print(f"{Colors.WARNING}No results found. Tests may not have run yet.{Colors.ENDC}")
        
        print()
        
        # Get readiness score
        readiness_query = """
        SELECT 
            test_output->>'readiness_score' as score,
            test_output->>'recommendation' as recommendation
        FROM platform_validation.validation_results
        WHERE test_name = 'Complete Platform Readiness'
        ORDER BY tested_at DESC
        LIMIT 1;
        """
        
        cmd_readiness = [
            'sudo', '-u', 'postgres',
            'psql', '-p', '5433',
            '-d', 'digital_employees',
            '-c', readiness_query,
            '-t'
        ]
        
        result_readiness = subprocess.run(cmd_readiness, capture_output=True, text=True, check=True)
        
        if result_readiness.stdout.strip():
            parts = [p.strip() for p in result_readiness.stdout.strip().split('|')]
            if len(parts) >= 2:
                score = parts[0]
                recommendation = parts[1]
                
                print(f"{Colors.BOLD}{Colors.OKCYAN}{'='*70}{Colors.ENDC}")
                print(f"{Colors.BOLD}Platform Readiness Score: {score}/100{Colors.ENDC}")
                print(f"{Colors.BOLD}Recommendation: {recommendation}{Colors.ENDC}")
                print(f"{Colors.BOLD}{Colors.OKCYAN}{'='*70}{Colors.ENDC}\n")
        
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"{Colors.WARNING}⚠{Colors.ENDC} Could not fetch summary: {str(e)}\n")
        return False
    except Exception as e:
        print(f"{Colors.WARNING}⚠{Colors.ENDC} Error fetching summary: {str(e)}\n")
        return False

def main():
    """Main execution function"""
    try:
        print_header()
        print_phase_info()
        
        # Step 1: Combine SQL files
        combined_file = combine_sql_files()
        if not combined_file:
            print(f"{Colors.FAIL}✗{Colors.ENDC} Failed to combine SQL files. Exiting.\n")
            return 1
        
        # Step 2: Execute validation
        success = execute_validation(combined_file)
        if not success:
            print(f"{Colors.WARNING}⚠{Colors.ENDC} Validation completed with issues.\n")
        
        # Step 3: Display summary
        display_summary()
        
        # Final message
        print(f"\n{Colors.OKGREEN}{'='*70}{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.OKGREEN}✓ Extended Platform Validation Complete!{Colors.ENDC}")
        print(f"{Colors.OKGREEN}{'='*70}{Colors.ENDC}\n")
        
        print(f"{Colors.OKBLUE}End Time:{Colors.ENDC} {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        
        print(f"{Colors.BOLD}Next Steps:{Colors.ENDC}")
        print(f"  1. Review the Complete Platform Readiness Report above")
        print(f"  2. Check AI report samples in database: SELECT * FROM ai_reports.brain_responses")
        print(f"  3. Review satellite validation: SELECT * FROM satellite_data.sentinel2_scenes")
        print(f"  4. Check stress testing results: SELECT * FROM stress_testing.test_sessions")
        print(f"  5. If readiness score >= 85, proceed with UI development")
        print()
        
        return 0
        
    except KeyboardInterrupt:
        print(f"\n\n{Colors.WARNING}⚠{Colors.ENDC} Execution interrupted by user.\n")
        return 130
    except Exception as e:
        print(f"\n{Colors.FAIL}✗{Colors.ENDC} Unexpected error: {str(e)}\n")
        return 1

if __name__ == '__main__':
    sys.exit(main())
