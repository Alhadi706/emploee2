#!/usr/bin/env python3
"""
Full Platform Simulation Executor
Executes the 6-month operational simulation and captures results
"""

import subprocess
import sys
import time
from datetime import datetime

def run_simulation():
    """Execute the simulation SQL script"""
    
    print("=" * 80)
    print("FULL PLATFORM OPERATIONAL SIMULATION")
    print("=" * 80)
    print(f"Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    print("Simulation Parameters:")
    print("  - Duration: 6 months (180 days)")
    print("  - Organization: 1 major water utility (Riyadh)")
    print("  - Assets: 120 wells, 40 tanks, 320km pipelines, 25 pump stations")
    print("  - Data: 6000 samples, 500K sensor readings, 2500 maintenance events")
    print()
    print("=" * 80)
    print()
    
    # Define the command
    cmd = [
        'sudo', '-u', 'postgres',
        'psql', '-p', '5433', '-d', 'digital_employees',
        '-f', '/tmp/simulation_full_platform.sql'
    ]
    
    print("Executing simulation script...")
    print()
    
    # Run the command and stream output
    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            universal_newlines=True
        )
        
        # Counter for phases
        phase_count = 0
        error_count = 0
        
        # Read output line by line
        for line in process.stdout:
            line = line.rstrip()
            
            # Track phases
            if 'PHASE' in line and '=====' in line:
                phase_count += 1
                print(f"\n{line}")
            # Track errors
            elif 'ERROR' in line:
                error_count += 1
                print(f"  ! {line}")
            # Print important messages
            elif any(keyword in line for keyword in ['SUCCESS', 'organization', 'Created', 'Generated', 'VALIDATION', 'REPORT']):
                print(f"  {line}")
            # Print timing information
            elif 'Time:' in line:
                print(f"    {line}")
        
        # Wait for completion
        return_code = process.wait()
        
        print()
        print("=" * 80)
        print("SIMULATION COMPLETE")
        print("=" * 80)
        print(f"End Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Phases Completed: {phase_count}")
        print(f"Errors Encountered: {error_count}")
        print(f"Exit Code: {return_code}")
        print()
        
        if return_code == 0:
            print("✓ Simulation executed successfully!")
            print("\nNext steps:")
            print("  1. Review /tmp/simulation_output.txt for detailed results")
            print("  2. Check validation report in database")
            print("  3. Analyze AI reasoning outputs")
        else:
            print("✗ Simulation completed with errors")
            print("\nPlease review the error messages above")
        
        return return_code
        
    except Exception as e:
        print(f"\n✗ Error executing simulation: {e}", file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(run_simulation())
