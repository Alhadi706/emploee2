#!/usr/bin/env python3
"""
Direct Database Simulation Executor
Executes simulation directly using psycopg2 to bypass terminal issues
"""

import subprocess
import sys
import os
from datetime import datetime

def execute_simulation_via_psql():
    """Execute simulation using psql in a clean subshell"""
    
    print("=" * 80)
    print("FULL PLATFORM OPERATIONAL SIMULATION")
    print("=" * 80)
    print(f"Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Write results to a file that we can read back
    output_file = '/tmp/sim_complete_output.txt'
    
    # Execute in a completely detached process
    command = (
        f"sudo -u postgres psql -p 5433 -d digital_employees "
        f"-f /tmp/simulation_full_platform.sql > {output_file} 2>&1"
    )
    
    print("Launching simulation in detached process...")
    print(f"Output will be written to: {output_file}")
    print()
    
    # Use os.system to bypass terminal issues
    os.system(f"rm -f {output_file}")  # Clear old output
    
    # Execute
    exit_code = os.system(command)
    
    print()
    print("=" * 80)
    print("Reading simulation results...")
    print("=" * 80)
    print()
    
    # Read and display the output
    try:
        with open(output_file, 'r') as f:
            content = f.read()
            
            # Count phases and errors
            phase_count = content.count('PHASE')
            error_count = content.count('ERROR')
            
            # Display key sections
            lines = content.split('\n')
            for i, line in enumerate(lines):
                # Print phase headers
                if 'PHASE' in line and '=====' in line:
                    print(f"\n{line}")
                # Print summary lines
                elif any(kw in line for kw in ['organization', 'Created', 'Generated', 'SUCCESS', 'VALIDATION']):
                    print(f"  {line.strip()}")
            
            print()
            print("=" * 80)
            print("SIMULATION SUMMARY")
            print("=" * 80)
            print(f"Phases Found: {phase_count}")
            print(f"Errors: {error_count}")
            print(f"Exit Code: {exit_code >> 8}")  # os.system returns exit code shifted
            print()
            
            # Show last 20 lines for final report
            print("Final Output (last 20 lines):")
            print("-" * 80)
            for line in lines[-20:]:
                print(line)
                
    except FileNotFoundError:
        print(f"Error: Output file not found: {output_file}")
        return 1
    except Exception as e:
        print(f"Error reading output: {e}")
        return 1
    
    return 0

if __name__ == '__main__':
    sys.exit(execute_simulation_via_psql())
