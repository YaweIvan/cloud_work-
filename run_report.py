"""
Generate and display patent analysis report in terminal
"""
import sys
import time
sys.path.insert(0, 'src')

from database import Database
from analyzer import Analyzer
from reporter import Reporter

print("\n" + "="*60)
print("RUNNING PATENT INTELLIGENCE ANALYSIS")
print("="*60 + "\n")

total_start = time.time()

# Load database
db_start = time.time()
db = Database('data/patents_data.db')
db_time = time.time() - db_start
print(f"[✓] Database connected ({db_time:.2f}s)\n")

# Run queries
analyzer = Analyzer(db)
results = analyzer.run_all_queries()

# Generate reports
print()
reporter = Reporter(results, 'output')
reporter.generate_all_reports()

db.close()

total_time = time.time() - total_start
print("\n" + "="*60)
print(f"All reports saved to output/ folder")
print(f"Total execution time: {total_time:.2f}s")
print("="*60)
