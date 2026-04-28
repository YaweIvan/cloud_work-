"""
Minimal test to diagnose pipeline issues
"""
import sys
from pathlib import Path
import sqlite3

# Test 1: Database creation
print("[TEST 1] Creating database...")
project_root = Path(__file__).parent
db_path = project_root / 'data' / 'test.db'

try:
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    cursor.execute('CREATE TABLE IF NOT EXISTS test (id INTEGER PRIMARY KEY, value TEXT)')
    conn.commit()
    conn.close()
    print("[+] Database creation OK\n")
except Exception as e:
    print(f"[!] Database error: {e}\n")
    sys.exit(1)

# Test 2: Import modules
print("[TEST 2] Importing modules...")
try:
    sys.path.insert(0, str(project_root))
    from src.data_loader import DataLoader
    from src.database import Database
    from src.analyzer import Analyzer
    print("[+] Module imports OK\n")
except Exception as e:
    print(f"[!] Import error: {e}\n")
    sys.exit(1)

# Test 3: Check if raw files exist
print("[TEST 3] Checking raw files...")
raw_dir = project_root / 'raw'
files_found = list(raw_dir.glob('*.tsv'))
if files_found:
    print(f"[+] Found {len(files_found)} TSV files:")
    for f in files_found:
        size_mb = f.stat().st_size / (1024*1024)
        print(f"    - {f.name}: {size_mb:.1f} MB")
else:
    print("[!] No TSV files found in raw/ - pipeline cannot run without data")
    print("    Download from: https://data.uspto.gov/bulkdata/datasets/pvgpatdis")
    print("\n[+] All tests passed, but no data to process")
    sys.exit(0)

print("\n[+] All diagnostic tests passed!")
