#!/usr/bin/env python3
"""
Automated runner for data_fixed_location.py - runs every 15 minutes with predefined inputs.
Press Ctrl+C to stop.
"""

import subprocess
import sys
import time
import signal
from datetime import datetime


# Configuration
LOCATION_LABEL = "wellness"
ESTIMATED_OCCUPANCY = "5"
INTERVAL_SECONDS = 15 * 60  # 15 minutes
DATA_SCRIPT = "data_fixed_location.py"


class AutomatedRunner:
    def __init__(self):
        self.running = True
        self.run_count = 0
        
        # Set up signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        # Windows also uses CTRL_BREAK_EVENT
        if hasattr(signal, 'SIGBREAK'):
            signal.signal(signal.SIGBREAK, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """Handle interrupt signals gracefully."""
        print(f"\n\n[{datetime.now().strftime('%H:%M:%S')}] Interrupt received. Stopping...")
        self.running = False

    def run_data_script(self) -> bool:
        """Run data.py with predefined inputs. Returns True if successful."""
        self.run_count += 1
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        print(f"\n{'='*60}")
        print(f"Run #{self.run_count} - {timestamp}")
        print(f"{'='*60}")
        
        # Prepare inputs: location label + newline + occupancy + newline
        inputs = f"{LOCATION_LABEL}\n{ESTIMATED_OCCUPANCY}\n"
        
        try:
            # Run data.py with the inputs piped to stdin
            result = subprocess.run(
                [sys.executable, DATA_SCRIPT],
                input=inputs,
                text=True,
                capture_output=True,
                timeout=300  # 5 minute timeout per run
            )
            
            # Print stdout from data.py
            if result.stdout:
                print(result.stdout)
            
            # Print stderr if any
            if result.stderr:
                print(f"[STDERR] {result.stderr}", file=sys.stderr)
            
            if result.returncode == 0:
                print(f"\n[SUCCESS] Run #{self.run_count} completed successfully.")
                return True
            else:
                print(f"\n[ERROR] Run #{self.run_count} failed with exit code {result.returncode}")
                return False
                
        except subprocess.TimeoutExpired:
            print(f"\n[ERROR] Run #{self.run_count} timed out after 5 minutes")
            return False
        except FileNotFoundError:
            print(f"\n[ERROR] Could not find {DATA_SCRIPT}. Make sure it's in the same directory.")
            return False
        except Exception as e:
            print(f"\n[ERROR] Run #{self.run_count} failed with exception: {e}")
            return False

    def wait_with_interrupt_check(self, seconds: int) -> bool:
        """Wait for specified seconds, checking for interrupt every second."""
        for _ in range(seconds):
            if not self.running:
                return False
            time.sleep(1)
        return True

    def run(self):
        """Main loop - run data.py every 15 minutes until interrupted."""
        print(f"Starting automated data collection...")
        print(f"Location: {LOCATION_LABEL}")
        print(f"Occupancy: {ESTIMATED_OCCUPANCY}")
        print(f"Interval: {INTERVAL_SECONDS // 60} minutes")
        print(f"Using fixed coordinates (no browser needed)")
        print(f"Press Ctrl+C to stop\n")
        
        # Run immediately on start
        if not self.running:
            return
            
        # Track the scheduled next run time based on when the last run started
        from datetime import timedelta
        
        # Run #1 starts now
        run_start_time = datetime.now()
        
        self.run_data_script()
        
        # Then run every 15 minutes, scheduled from previous run's start time
        while self.running:
            # Calculate next run time: previous run start + 15 minutes
            next_run_time = run_start_time + timedelta(seconds=INTERVAL_SECONDS)
            
            # Calculate wait time from now until next scheduled run
            now = datetime.now()
            wait_seconds = (next_run_time - now).total_seconds()
            
            if wait_seconds > 0:
                print(f"\n[{now.strftime('%H:%M:%S')}] Waiting {wait_seconds/60:.1f} minutes until next run...")
                print(f"Next run at: {next_run_time.strftime('%Y-%m-%d %H:%M:%S')}")
                
                if not self.wait_with_interrupt_check(int(wait_seconds)):
                    break
            else:
                # We're behind schedule, run immediately
                print(f"\n[{now.strftime('%H:%M:%S')}] Behind schedule, running immediately...")
                print(f"Next run was scheduled for: {next_run_time.strftime('%Y-%m-%d %H:%M:%S')}")
            
            if not self.running:
                break
            
            # Update run_start_time for next iteration
            run_start_time = next_run_time
            self.run_data_script()
        
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Automated runner stopped.")
        print(f"Total runs completed: {self.run_count}")


def main():
    runner = AutomatedRunner()
    runner.run()


if __name__ == "__main__":
    main()