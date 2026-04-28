"""
Quick test: Process only first few chunks to verify pipeline works
"""

import sys
from pathlib import Path
from datetime import datetime

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.data_loader import DataLoader
from src.data_cleaner import DataCleaner
from src.database import Database
from src.analyzer import Analyzer

print("=" * 70)
print("QUICK PIPELINE TEST - First Chunks Only")
print("=" * 70)
print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

# Setup
paths = {
    'raw': project_root / 'raw',
    'data': project_root / 'data',
    'db': project_root / 'data' / 'patents_quick_test.db'
}

# Remove old test database
if paths['db'].exists():
    paths['db'].unlink()

try:
    # Create database
    print("[1/3] Creating database...")
    db = Database(paths['db'])
    db.create_schema()
    print("[+] Database created\n")
    
    # Load first chunk from each file
    print("[2/3] Loading first chunks...")
    loader = DataLoader(paths['raw'])
    cleaner = DataCleaner({})
    
    total_patents = 0
    total_inventors = 0
    total_companies = 0
    
    # Patents - first chunk only
    patent_file = paths['raw'] / 'g_patent.tsv'
    for i, chunk in enumerate(loader.stream_file(patent_file, 'g_patent.tsv')):
        cleaned = cleaner.clean_patents_chunk(chunk)
        if not cleaned.empty:
            rows = db.insert_patents_batch(cleaned, verbose=False)
            total_patents += rows
        if i >= 0:  # Just first chunk
            break
    print(f"  [+] Patents: {total_patents:,} rows")
    
    # Inventors - first chunk only
    inventor_file = paths['raw'] / 'g_inventor_disambiguated.tsv'
    for i, chunk in enumerate(loader.stream_file(inventor_file, 'g_inventor_disambiguated.tsv')):
        cleaned = cleaner.clean_inventors_chunk(chunk)
        if not cleaned.empty:
            inv_cnt, _ = db.insert_inventors_batch(cleaned, verbose=False)
            total_inventors += inv_cnt
        if i >= 0:  # Just first chunk
            break
    print(f"  [+] Inventors: {total_inventors:,} rows")
    
    # Companies - first chunk only
    company_file = paths['raw'] / 'g_assignee_disambiguated.tsv'
    for i, chunk in enumerate(loader.stream_file(company_file, 'g_assignee_disambiguated.tsv')):
        cleaned = cleaner.clean_companies_chunk(chunk)
        if not cleaned.empty:
            comp_cnt, _ = db.insert_companies_batch(cleaned, verbose=False)
            total_companies += comp_cnt
        if i >= 0:  # Just first chunk
            break
    print(f"  [+] Companies: {total_companies:,} rows\n")
    
    # Run queries
    print("[3/3] Running queries...")
    analyzer = Analyzer(db)
    results = analyzer.run_all_queries()
    print(f"[+] {len(results)} queries executed\n")
    
    # Show sample results
    if 'top_inventors' in results and results['top_inventors']:
        print("Sample: Top 5 Inventors")
        for row in results['top_inventors'][:5]:
            print(f"  {row}")
    
    print("\n" + "=" * 70)
    print("QUICK TEST PASSED - Pipeline works correctly!")
    print("=" * 70)
    
    db.close()

except Exception as e:
    print(f"\n[!] ERROR: {str(e)}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
