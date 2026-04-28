"""
Load g_location_disambiguated.tsv into the locations table.
Download from: https://patentsview.org/download/data-download-tables
File: g_location_disambiguated.tsv
Place in: raw/g_location_disambiguated.tsv
"""
import sqlite3
import pandas as pd
from pathlib import Path

db_path = Path('data/patents_data.db')
tsv_path = Path('raw/g_location_disambiguated.tsv')

if not tsv_path.exists():
    print("ERROR: raw/g_location_disambiguated.tsv not found.")
    print("Download from: https://patentsview.org/download/data-download-tables")
    exit(1)

conn = sqlite3.connect(str(db_path))

conn.execute("""
    CREATE TABLE IF NOT EXISTS locations (
        location_id TEXT PRIMARY KEY,
        city TEXT,
        state TEXT,
        country TEXT,
        country_name TEXT
    )
""")

COUNTRY_NAMES = {
    'US': 'United States', 'CN': 'China', 'JP': 'Japan', 'DE': 'Germany',
    'KR': 'South Korea', 'GB': 'United Kingdom', 'FR': 'France', 'CA': 'Canada',
    'TW': 'Taiwan', 'AU': 'Australia', 'NL': 'Netherlands', 'CH': 'Switzerland',
    'SE': 'Sweden', 'IL': 'Israel', 'IT': 'Italy', 'FI': 'Finland',
    'DK': 'Denmark', 'NO': 'Norway', 'BE': 'Belgium', 'AT': 'Austria',
    'SG': 'Singapore', 'IN': 'India', 'RU': 'Russia', 'BR': 'Brazil',
    'ES': 'Spain', 'MX': 'Mexico', 'NZ': 'New Zealand', 'IE': 'Ireland',
    'PT': 'Portugal', 'PL': 'Poland', 'HU': 'Hungary', 'CZ': 'Czech Republic',
}

print("Loading locations...")
for chunk in pd.read_csv(tsv_path, sep='\t', chunksize=50000, on_bad_lines='skip', low_memory=False):
    chunk.columns = [c.lower() for c in chunk.columns]
    df = pd.DataFrame()
    df['location_id'] = chunk.get('location_id', chunk.iloc[:, 0]).astype(str)
    df['city'] = chunk.get('disambig_city', chunk.get('city', '')).fillna('').astype(str)
    df['state'] = chunk.get('disambig_state', chunk.get('state', '')).fillna('').astype(str)
    df['country'] = chunk.get('disambig_country', chunk.get('country', '')).fillna('').astype(str).str.upper()
    df['country_name'] = df['country'].map(COUNTRY_NAMES).fillna(df['country'])
    df.to_sql('locations', conn, if_exists='append', index=False)
    print(f"  Inserted {len(df):,} rows...")

conn.execute("CREATE INDEX IF NOT EXISTS idx_locations_id ON locations(location_id)")
conn.commit()
conn.close()
print("Done. locations table ready.")
