"""
Lightweight pipeline for patent data processing
Processes data in small chunks to avoid memory issues
"""

import os
import sys
import pandas as pd
from pathlib import Path
from datetime import datetime

# Add project to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.data_loader import DataLoader
from src.data_cleaner import DataCleaner
from src.database import Database
from src.analyzer import Analyzer
from src.reporter import Reporter


def setup_paths():
    """Create and return project paths"""
    paths = {
        'raw': project_root / 'raw',
        'data': project_root / 'data',
        'output': project_root / 'output',
        'db': project_root / 'data' / 'patents_data.db'
    }
    for key, path in paths.items():
        if key != 'db' and isinstance(path, Path):
            path.mkdir(parents=True, exist_ok=True)
    return paths


def main():
    """Lightweight pipeline with batch processing"""
    print("=" * 70)
    print("PATENT DATA PIPELINE - BATCH PROCESSING MODE")
    print("=" * 70)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    paths = setup_paths()
    
    try:
        # Step 1: Create database
        print("[1/4] Creating database and schema...")
        db = Database(paths['db'])
        db.create_schema()
        print(f"[+] Database ready at {paths['db']}\n")
        
        # Step 2: Stream and load data
        print("[2/4] Processing patent data in batches...")
        loader = DataLoader(paths['raw'])
        cleaner = DataCleaner({})
        
        total_patents = 0
        total_inventors = 0
        total_companies = 0
        batch_size = 0
        
        # Process patents
        patent_file = paths['raw'] / 'g_patent.tsv'
        if patent_file.exists():
            print("\n  [2a] Patents:")
            for chunk in loader.stream_file(patent_file, 'g_patent.tsv'):
                cleaned = cleaner.clean_patents_chunk(chunk)
                if not cleaned.empty:
                    rows = db.insert_patents_batch(cleaned, verbose=False)
                    total_patents += rows
                    batch_size += 1
                    if batch_size % 20 == 0:
                        print(f"      Processed {batch_size} batches ({total_patents:,} patents)")
            print(f"  [+] Total: {total_patents:,} patents\n")
        else:
            print(f"  [!] g_patent.tsv not found\n")
        
        # Process inventors
        inventor_file = paths['raw'] / 'g_inventor_disambiguated.tsv'
        if inventor_file.exists():
            print("  [2b] Inventors:")
            try:
                batch_size = 0
                for chunk in loader.stream_file(inventor_file, 'g_inventor_disambiguated.tsv'):
                    cleaned = cleaner.clean_inventors_chunk(chunk)
                    if not cleaned.empty:
                        inv_cnt, rel_cnt = db.insert_inventors_batch(cleaned, verbose=False)
                        total_inventors += inv_cnt
                        batch_size += 1
                        if batch_size % 20 == 0:
                            print(f"      Processed {batch_size} batches ({total_inventors:,} inventors)")
                print(f"  [+] Total: {total_inventors:,} inventors\n")
            except Exception as e:
                print(f"  [!] ERROR processing inventors: {e}")
                print(f"  [+] Partial: {total_inventors:,} inventors loaded before error\n")
        else:
            print(f"  [!] g_inventor_disambiguated.tsv not found\n")
        
        # Process companies
        company_file = paths['raw'] / 'g_assignee_disambiguated.tsv'
        if company_file.exists():
            print("  [2c] Companies:")
            try:
                batch_size = 0
                for chunk in loader.stream_file(company_file, 'g_assignee_disambiguated.tsv'):
                    cleaned = cleaner.clean_companies_chunk(chunk)
                    if not cleaned.empty:
                        comp_cnt, rel_cnt = db.insert_companies_batch(cleaned, verbose=False)
                        total_companies += comp_cnt
                        batch_size += 1
                        if batch_size % 20 == 0:
                            print(f"      Processed {batch_size} batches ({total_companies:,} companies)")
                print(f"  [+] Total: {total_companies:,} companies\n")
            except Exception as e:
                print(f"  [!] ERROR processing companies: {e}")
                print(f"  [+] Partial: {total_companies:,} companies loaded before error\n")
        else:
            print(f"  [!] g_assignee_disambiguated.tsv not found\n")
        
        # Step 3: Run queries
        print("[3/4] Executing analytical queries...")
        analyzer = Analyzer(db)
        results = analyzer.run_all_queries()
        print(f"[+] {len(results)} queries completed\n")
        
        # Step 4: Generate reports
        print("[4/4] Generating reports...")
        reporter = Reporter(results, paths['output'])
        reporter.generate_all_reports()
        print("[+] Reports generated\n")
        
        # Summary
        print("=" * 70)
        print("PIPELINE COMPLETED SUCCESSFULLY")
        print("=" * 70)
        print(f"Patents:  {total_patents:,}")
        print(f"Inventors: {total_inventors:,}")
        print(f"Companies: {total_companies:,}")
        print(f"\nDatabase: {paths['db']}")
        print(f"Reports:  {paths['output']}")
        
        db.close()
        
    except KeyboardInterrupt:
        print("\n[!] Pipeline interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n[!] ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
