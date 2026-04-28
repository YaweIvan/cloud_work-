"""
Quick test to verify streaming works without hanging
"""
import sys
from pathlib import Path

# Add project to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.data_loader import DataLoader

# Test streaming one chunk
raw_dir = project_root / 'raw'
loader = DataLoader(raw_dir)
patent_file = raw_dir / 'g_patent.tsv'

if patent_file.exists():
    print("[TEST] Starting to stream g_patent.tsv...")
    chunk_count = 0
    for chunk in loader.stream_file(patent_file, 'g_patent.tsv'):
        chunk_count += 1
        print(f"  Chunk {chunk_count}: {len(chunk)} rows")
        if chunk_count >= 2:  # Just test first 2 chunks
            break
    print("[+] Streaming test passed!")
else:
    print("[!] g_patent.tsv not found")
