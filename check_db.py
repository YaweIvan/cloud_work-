import sqlite3
conn = sqlite3.connect('data/patents_data.db')
cursor = conn.cursor()

# Check all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
print('Tables in database:')
for table in cursor.fetchall():
    print(f'  - {table[0]}')

# Check inventors table
print('\nInventors sample (first 2 rows):')
cursor.execute('SELECT * FROM inventors LIMIT 2')
cols = [desc[0] for desc in cursor.description]
print(f'Columns: {cols}')
for row in cursor.fetchall():
    print(row)

# Check patent_inventors
print('\nPatent_inventors sample (first 2 rows):')
cursor.execute('SELECT * FROM patent_inventors LIMIT 2')
cols = [desc[0] for desc in cursor.description]
print(f'Columns: {cols}')
for row in cursor.fetchall():
    print(row)

# Check patent_companies
print('\nPatent_companies sample (first 2 rows):')
cursor.execute('SELECT * FROM patent_companies LIMIT 2')
cols = [desc[0] for desc in cursor.description]
print(f'Columns: {cols}')
for row in cursor.fetchall():
    print(row)

conn.close()
