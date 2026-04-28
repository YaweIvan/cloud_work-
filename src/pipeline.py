"""
Global Patent Intelligence Data Pipeline
Orchestrates data loading, cleaning, storing, and analysis
"""

import os
import sys
import pandas as pd
import sqlite3
from pathlib import Path
import json
from datetime import datetime
import numpy as np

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
        'sql': project_root / 'sql',
        'db': project_root / 'data' / 'patents_data.db'  # Changed from patents.db to avoid directory conflict
    }
    for key, path in paths.items():
        if key != 'db' and isinstance(path, Path):  # Don't mkdir for db file, only for directories
            path.mkdir(parents=True, exist_ok=True)
    return paths


def main():
    """Main pipeline execution"""
    print("=" * 60)
    print("PATENT INTELLIGENCE DATA PIPELINE")
    print("=" * 60)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    paths = setup_paths()
    
    try:
        # Step 1: Create database and schema FIRST
        print("[1/5] Creating database...")
        db = Database(paths['db'])
        db.create_schema()
        print(f"[+] Database created: {paths['db']}\n")
        
        # Step 2: Stream and load patents data
        print("[2/5] Streaming and loading patent data...")
        loader = DataLoader(paths['raw'])
        patent_file = paths['raw'] / 'g_patent.tsv'
        total_patents = 0
        if patent_file.exists():
            for chunk in loader.stream_file(patent_file, 'g_patent.tsv'):
                inserted = db.insert_patents_chunk(chunk)
                total_patents += inserted
            print(f"[+] Loaded {total_patents:,} patents into database\n")
        else:
            print(f"[!] WARNING: g_patent.tsv not found\n")
        
        # Step 3: Stream and load inventors data
        print("[3/5] Streaming and loading inventor data...")
        inventor_file = paths['raw'] / 'g_inventor_disambiguated.tsv'
        total_inventors = 0
        total_relationships = 0
        if inventor_file.exists():
            for chunk in loader.stream_file(inventor_file, 'g_inventor_disambiguated.tsv'):
                inv_inserted, rel_inserted = db.insert_inventors_chunk(chunk)
                total_inventors += inv_inserted
                total_relationships += rel_inserted
            print(f"[+] Loaded {total_inventors:,} inventors and {total_relationships:,} relationships into database\n")
        else:
            print(f"[!] WARNING: g_inventor_disambiguated.tsv not found\n")
        
        # Step 4: Stream and load companies data
        print("[4/5] Streaming and loading company data...")
        companies_file = paths['raw'] / 'g_assignee_disambiguated.tsv'
        total_companies = 0
        total_company_relationships = 0
        if companies_file.exists():
            for chunk in loader.stream_file(companies_file, 'g_assignee_disambiguated.tsv'):
                comp_inserted, comp_rel_inserted = db.insert_companies_chunk(chunk)
                total_companies += comp_inserted
                total_company_relationships += comp_rel_inserted
            print(f"[+] Loaded {total_companies:,} companies and {total_company_relationships:,} relationships into database\n")
        else:
            print(f"[!] WARNING: g_assignee_disambiguated.tsv not found\n")
        
        # Step 5: Generate summary report
        print("[5/5] Generating summary report...")
        summary = f"""
        PATENT DATA LOAD SUMMARY
        ========================
        Patents:        {total_patents:,}
        Inventors:      {total_inventors:,}
        Companies:      {total_companies:,}
        
        Database: {paths['db']}
        Created:  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """
        print(summary)
        
        # Save summary
        summary_file = paths['output'] / 'load_summary.txt'
        with open(summary_file, 'w') as f:
            f.write(summary)
        print(f"[+] Summary saved to {summary_file}\n")
        
        print("=" * 60)
        print("PIPELINE COMPLETED SUCCESSFULLY")
        print("=" * 60)
        
        db.close()
        
    except Exception as e:
        print(f"\n[!] ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
