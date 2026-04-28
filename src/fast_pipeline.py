"""
Fast Patent Data Pipeline
Optimized for large files with chunking and memory efficiency
"""

import os
import sys
import pandas as pd
import sqlite3
from pathlib import Path
import json
from datetime import datetime
import numpy as np
import gc

# Add project to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.optimized_loader import OptimizedDataLoader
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
        'db': project_root / 'data' / 'patents.db'
    }
    for path in paths.values():
        if isinstance(path, Path):
            path.mkdir(parents=True, exist_ok=True)
    return paths


def main():
    """Main pipeline execution"""
    print("=" * 60)
    print("PATENT INTELLIGENCE DATA PIPELINE (OPTIMIZED)")
    print("=" * 60)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    paths = setup_paths()
    
    try:
        # Step 1: Load Raw Data
        print("[1/7] Loading raw data...")
        # Use smaller sample size for faster testing
        loader = OptimizedDataLoader(paths['raw'], sample_size=500000)  # 500k rows per file
        raw_data = loader.load_all_data()
        print(f"✓ Loaded {len(raw_data)} datasets")
        for name, df in raw_data.items():
            print(f"  - {name}: {len(df):,} rows")
        
        # Cleanup memory
        gc.collect()
        
        # Step 2: Clean Data
        print("\n[2/7] Cleaning data...")
        cleaner = DataCleaner(raw_data)
        cleaned_data = cleaner.clean_all()
        print("✓ Data cleaned successfully")
        
        # Cleanup memory
        gc.collect()
        
        # Step 3: Save cleaned data
        print("\n[3/7] Saving cleaned data...")
        for name, df in cleaned_data.items():
            output_file = paths['data'] / f"clean_{name}.csv"
            df.to_csv(output_file, index=False)
            print(f"  - {output_file.name}: {len(df):,} rows")
        
        # Cleanup memory
        gc.collect()
        
        # Step 4: Create database and schema
        print("\n[4/7] Creating database...")
        db = Database(paths['db'])
        db.create_schema()
        print(f"✓ Database created: {paths['db']}")
        
        # Step 5: Load data into database
        print("\n[5/7] Loading data into database...")
        db.insert_data(cleaned_data)
        print("✓ Data inserted successfully")
        
        # Step 6: Run analysis queries
        print("\n[6/7] Running analytical queries...")
        analyzer = Analyzer(db)
        analysis_results = analyzer.run_all_queries()
        print(f"✓ {len(analysis_results)} queries executed")
        
        # Step 7: Generate reports
        print("\n[7/7] Generating reports...")
        reporter = Reporter(analysis_results, paths['output'])
        reporter.generate_all_reports()
        print("✓ Reports generated")
        
        print("\n" + "=" * 60)
        print("PIPELINE COMPLETED SUCCESSFULLY")
        print("=" * 60)
        print(f"Output files saved to: {paths['output']}")
        print(f"Database: {paths['db']}")
        print(f"Cleaned data: {paths['data']}")
        
        # List output files
        print("\nGenerated files:")
        for f in sorted(paths['output'].glob('*')):
            size_kb = f.stat().st_size / 1024
            print(f"  ✓ {f.name} ({size_kb:.1f} KB)")
        
        db.close()
        
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
