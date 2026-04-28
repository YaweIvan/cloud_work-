"""
Data Loader Module
Handles reading raw data from TSV files with chunked processing for large files
"""

import pandas as pd
from pathlib import Path
import warnings

warnings.filterwarnings('ignore')

# Chunk size to avoid memory overflow (50,000 rows per chunk)
CHUNK_SIZE = 50000


class DataLoader:
    """Load and read raw patent data files"""
    
    def __init__(self, raw_dir):
        self.raw_dir = Path(raw_dir)
        self.raw_files = {
            'patents': 'g_patent.tsv',
            'inventors': 'g_inventor_disambiguated.tsv',
            'assignees': 'g_assignee_disambiguated.tsv',
            'figures': 'g_figures.tsv'
        }
    
    def load_all_data(self):
        """Load all raw data files - DEPRECATED: Use stream_file() for large files"""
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
        """Load a single TSV file"""
        try:
            # Try with error handling for malformed rows
            df = pd.read_csv(filepath, sep='\t', dtype=str, low_memory=False, on_bad_lines='skip')
            print(f"  Columns: {list(df.columns)}")
            print(f"  Shape: {df.shape[0]:,} rows")
            return df
        except Exception as e:
            print(f"Error loading {filepath}: {e}")
            print(f"Attempting with engine='python' for better error handling...")
            try:
                # Python engine doesn't support low_memory parameter
                df = pd.read_csv(filepath, sep='\t', dtype=str, 
                                engine='python', on_bad_lines='skip')
                print(f"  Successfully loaded with python engine")
                print(f"  Columns: {list(df.columns)}")
                print(f"  Shape: {df.shape[0]:,} rows")
                return df
            except Exception as e2:
                print(f"Failed with python engine too: {e2}")
                raise
    
    def stream_file(self, filepath, filename_display=None):
        """Stream a TSV file in chunks to avoid memory overflow"""
        if filename_display is None:
            filename_display = filepath.name
        
        print(f"Streaming {filename_display}...")
        try:
            # Use chunksize to read in chunks with robust error handling
            for chunk_num, chunk in enumerate(pd.read_csv(
                filepath, 
                sep='\t', 
                dtype=str, 
                chunksize=CHUNK_SIZE,
                low_memory=False,
                on_bad_lines='skip',
                engine='c'
            )):
                if chunk_num == 0:
                    print(f"  Columns: {list(chunk.columns)}")
                yield chunk
                print(f"  Processed chunk {chunk_num + 1} ({(chunk_num + 1) * CHUNK_SIZE:,} rows)")
        except Exception as e:
            print(f"Error streaming {filepath}: {e}")
            try:
                print(f"Retrying with python engine and on_bad_lines='skip'...")
                for chunk_num, chunk in enumerate(pd.read_csv(
                    filepath,
                    sep='\t',
                    dtype=str,
                    chunksize=CHUNK_SIZE,
                    engine='python',
                    on_bad_lines='skip'
                )):
                    if chunk_num == 0:
                        print(f"  Columns: {list(chunk.columns)}")
                    yield chunk
                    print(f"  Processed chunk {chunk_num + 1} ({(chunk_num + 1) * CHUNK_SIZE:,} rows)")
            except Exception as e2:
                print(f"Failed with python engine: {e2}")
                print(f"Attempting with on_bad_lines='warn'...")
                try:
                    for chunk_num, chunk in enumerate(pd.read_csv(
                        filepath,
                        sep='\t',
                        dtype=str,
                        chunksize=CHUNK_SIZE,
                        engine='python',
                        on_bad_lines='warn'  # Warn instead of skip
                    )):
                        if chunk_num == 0:
                            print(f"  Columns: {list(chunk.columns)}")
                        yield chunk
                        print(f"  Processed chunk {chunk_num + 1} ({(chunk_num + 1) * CHUNK_SIZE:,} rows)")
                except Exception as e3:
                    print(f"[!] ERROR: {e3}")
                    raise
                raise
    
    def stream_all_files(self):
        """Stream all raw data files as generators"""
        generators = {}
        for name, filename in self.raw_files.items():
            file_path = self.raw_dir / filename
            if file_path.exists():
                generators[name] = self.stream_file(file_path, filename)
            else:
                print(f"⚠️ WARNING: {filename} not found")
        return generators
