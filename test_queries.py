"""
Test database schema and queries without data loading
"""
import sys
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.database import Database
from src.analyzer import Analyzer

# Create test database
print("[TEST] Creating test database with schema...")
db_path = project_root / 'data' / 'test_queries.db'
if db_path.exists():
    db_path.unlink()

try:
    db = Database(db_path)
    db.create_schema()
    print("[+] Schema created successfully\n")
except Exception as e:
    print(f"[!] Schema creation failed: {e}")
    sys.exit(1)

# Insert sample test data
print("[TEST] Inserting sample test data...")
try:
    sample_patents = [
        ('US1', 'Patent 1', 'Abstract 1', '2020-01-01', 2020),
        ('US2', 'Patent 2', 'Abstract 2', '2021-06-15', 2021),
        ('US3', 'Patent 3', 'Abstract 3', '2022-12-31', 2022),
    ]
    
    for patent_id, title, abstract, filing_date, year in sample_patents:
        db.cursor.execute('''
            INSERT INTO patents (patent_id, title, abstract, filing_date, year)
            VALUES (?, ?, ?, ?, ?)
        ''', (patent_id, title, abstract, filing_date, year))
    
    sample_inventors = [
        ('INV1', 'John Doe', 'US'),
        ('INV2', 'Jane Smith', 'CA'),
        ('INV3', 'Bob Johnson', 'US'),
    ]
    
    for inventor_id, name, country in sample_inventors:
        db.cursor.execute('''
            INSERT INTO inventors (inventor_id, name, country)
            VALUES (?, ?, ?)
        ''', (inventor_id, name, country))
    
    # Add relationships
    relationships = [
        ('US1', 'INV1'),
        ('US1', 'INV2'),
        ('US2', 'INV2'),
        ('US3', 'INV3'),
    ]
    
    for patent_id, inventor_id in relationships:
        db.cursor.execute('''
            INSERT INTO patent_inventors (patent_id, inventor_id)
            VALUES (?, ?)
        ''', (patent_id, inventor_id))
    
    db.conn.commit()
    print("[+] Sample data inserted\n")
except Exception as e:
    print(f"[!] Data insertion failed: {e}")
    sys.exit(1)

# Test queries
print("[TEST] Running sample queries...\n")

try:
    # Query 1: Top inventors
    print("Query 1 - Top Inventors:")
    db.cursor.execute('''
        SELECT i.inventor_id, i.name, i.country, COUNT(pi.patent_id) as patent_count
        FROM inventors i
        LEFT JOIN patent_inventors pi ON i.inventor_id = pi.inventor_id
        GROUP BY i.inventor_id
        ORDER BY patent_count DESC
        LIMIT 10
    ''')
    
    results = db.cursor.fetchall()
    for row in results:
        print(f"  {row}")
    print()
    
    # Query 2: Patents by year
    print("Query 2 - Patents by Year:")
    db.cursor.execute('''
        SELECT year, COUNT(*) as patent_count
        FROM patents
        GROUP BY year
        ORDER BY year ASC
    ''')
    
    results = db.cursor.fetchall()
    for row in results:
        print(f"  {row}")
    print()
    
    # Query 3: Countries
    print("Query 3 - Inventors by Country:")
    db.cursor.execute('''
        SELECT country, COUNT(DISTINCT inventor_id) as inventor_count
        FROM inventors
        WHERE country IS NOT NULL
        GROUP BY country
        ORDER BY inventor_count DESC
    ''')
    
    results = db.cursor.fetchall()
    for row in results:
        print(f"  {row}")
    print()
    
    print("[+] All queries executed successfully!")
    
except Exception as e:
    print(f"[!] Query execution failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

finally:
    db.close()
    print("\n[+] Database closed successfully")
