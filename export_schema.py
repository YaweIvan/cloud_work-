#!/usr/bin/env python3
"""Export database schema to SQL file"""

import sqlite3
from pathlib import Path

# Connect to database
db_path = Path('data/patents_data.db')
conn = sqlite3.connect(str(db_path))
cursor = conn.cursor()

# Get all table schemas
cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' ORDER BY name")
tables = cursor.fetchall()

schema = []
for table in tables:
    if table[0]:
        schema.append(table[0])

cursor.close()
conn.close()

# Write to file
schema_file = Path('sql/schema.sql')
schema_file.parent.mkdir(parents=True, exist_ok=True)

with open(schema_file, 'w') as f:
    f.write('-- Patent Intelligence Database Schema\n')
    f.write('-- Generated: 2026-04-27\n')
    f.write('-- Database: patents_data.db\n\n')
    for sql in schema:
        f.write(sql + ';\n\n')

print(f'[+] Schema exported to {schema_file}')
print(f'[+] Tables exported: {len(schema)}')
