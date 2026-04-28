"""
Optimized Data Loader with Sampling
Handles large files efficiently by loading samples first
"""

import pandas as pd
from pathlib import Path
import warnings

warnings.filterwarnings('ignore')


class OptimizedDataLoader:
    """Load raw patent data files with memory optimization"""
    
    def __init__(self, raw_dir, sample_size=None):
        """
        Initialize loader
        sample_size: if set, load only first N rows (for testing)
        """
        self.raw_dir = Path(raw_dir)
        self.sample_size = sample_size
        self.raw_files = {
            'patents': 'g_patent.tsv',
            'inventors': 'g_inventor_disambiguated.tsv',
            'assignees': 'g_assignee_disambiguated.tsv',
        }
    
    def load_all_data(self):
        """Load all raw data files"""
        data = {}
        for name, filename in self.raw_files.items():
            file_path = self.raw_dir / filename
            if file_path.exists():
                print(f"Loading {filename}...")
                data[name] = self.load_file(file_path)
            else:
                print(f"⚠️ WARNING: {filename} not found")
        return data
    
    def load_file(self, filepath):
        """Load a single TSV file with chunking for memory efficiency"""
        try:
            print(f"  Attempting to load file (size: {filepath.stat().st_size / (1024**3):.2f}GB)...")
            
            # For very large files, use chunking with on_bad_lines skipping
            if self.sample_size:
                print(f"  Loading first {self.sample_size:,} rows...")
                df = pd.read_csv(
                    filepath, 
                    sep='\t', 
                    dtype=str, 
                    nrows=self.sample_size,
                    on_bad_lines='skip',
                    engine='python'
                )
            else:
                # Load with skipping bad lines
                try:
                    df = pd.read_csv(
                        filepath, 
                        sep='\t', 
                        dtype=str, 
                        low_memory=False,
                        on_bad_lines='skip'
                    )
                except Exception as e:
                    print(f"  C engine failed, trying python engine...")
                    df = pd.read_csv(
                        filepath, 
                        sep='\t', 
                        dtype=str,
                        on_bad_lines='skip',
                        engine='python'
                    )
            
            print(f"  ✓ Loaded: {len(df):,} rows, {len(df.columns)} columns")
            return df
            
        except Exception as e:
            print(f"  ❌ Error loading {filepath}: {e}")
            raise
