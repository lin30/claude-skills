import os
import sys
import subprocess

def run_fetch():
    # Get absolute path to src directory
    current_dir = os.path.dirname(os.path.abspath(__file__))
    src_dir = os.path.join(current_dir, "src")
    
    print("Step 1: Fetching Macro Data...")
    result = subprocess.run([sys.executable, "fetch_macro.py"], cwd=src_dir)
    if result.returncode != 0:
        print("Error fetching data. Exiting.")
        sys.exit(1)

def run_analyze():
    # Get absolute path to src directory
    current_dir = os.path.dirname(os.path.abspath(__file__))
    src_dir = os.path.join(current_dir, "src")
    
    print("Step 2: Analyzing Data & Generating Thesis...")
    result = subprocess.run([sys.executable, "analyze_macro.py"], cwd=src_dir)
    if result.returncode != 0:
        print("Error analyzing data. Exiting.")
        sys.exit(1)

def main():
    print("==========================================")
    print("    MACRO THESIS GENERATOR (v1.0)         ")
    print("    China x US x Polymarket Analysis      ")
    print("==========================================")
    
    run_fetch()
    run_analyze()
    
    print("\n✅ DONE! Report available at src/macro_report.md")

if __name__ == "__main__":
    main()
