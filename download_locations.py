"""
Download g_location_disambiguated.tsv from PatentsView and extract to raw/
"""
import urllib.request
import zipfile
import os
from pathlib import Path

RAW_DIR = Path('raw')
RAW_DIR.mkdir(exist_ok=True)

TSV_PATH = RAW_DIR / 'g_location_disambiguated.tsv'
ZIP_PATH = RAW_DIR / 'g_location_disambiguated.tsv.zip'

# PatentsView direct download URL
URL = 'https://s3.amazonaws.com/data.patentsview.org/download/g_location_disambiguated.tsv.zip'

def download_with_progress(url, dest):
    print(f"Downloading: {url}")
    def progress(count, block_size, total_size):
        if total_size > 0:
            pct = min(count * block_size * 100 / total_size, 100)
            mb = count * block_size / (1024 * 1024)
            print(f"\r  {pct:.1f}%  {mb:.1f} MB downloaded", end='', flush=True)
    urllib.request.urlretrieve(url, dest, reporthook=progress)
    print()

if TSV_PATH.exists():
    print(f"Already exists: {TSV_PATH} — skipping download.")
else:
    try:
        download_with_progress(URL, ZIP_PATH)
        print(f"Extracting to {RAW_DIR}/...")
        with zipfile.ZipFile(ZIP_PATH, 'r') as z:
            z.extractall(RAW_DIR)
        ZIP_PATH.unlink()  # delete zip after extraction
        print(f"Done. File saved to: {TSV_PATH}")
    except Exception as e:
        print(f"\nERROR: {e}")
        print("\nManual download steps:")
        print("1. Go to: https://patentsview.org/download/data-download-tables")
        print("2. Find 'g_location_disambiguated' and download the zip")
        print("3. Extract the .tsv file into the raw/ folder")
