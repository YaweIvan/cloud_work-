#!/usr/bin/env python3
"""Test company data cleaning"""

import pandas as pd
from pathlib import Path

raw_path = Path('raw') / 'g_assignee_disambiguated.tsv'

count = 0
for chunk_num, chunk in enumerate(pd.read_csv(raw_path, sep='\t', chunksize=50000)):
    # Rename assignee_id to company_id
    if 'assignee_id' in chunk.columns:
        chunk = chunk.rename(columns={'assignee_id': 'company_id'})
    
    # Build company name from organization field
    clean_df = pd.DataFrame()
    clean_df['company_id'] = chunk['company_id']
    clean_df['patent_id'] = chunk['patent_id']
    clean_df['name'] = chunk['disambig_assignee_organization'].fillna('').astype(str).str.strip()
    
    # Filter empty names
    clean_df = clean_df[clean_df['name'] != ''].copy()
    clean_df = clean_df.drop_duplicates(subset=['company_id', 'patent_id'])
    
    if not clean_df.empty:
        count += len(clean_df)
        print(f'Chunk {chunk_num}: {len(clean_df)} rows')
        if chunk_num == 0:
            print(f'  Sample: {clean_df.iloc[0].to_dict()}')
        if chunk_num >= 2:
            break

print(f'\nTotal: {count} rows in first 3 chunks')
