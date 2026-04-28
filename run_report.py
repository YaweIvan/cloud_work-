"""
Generate and display patent analysis report in terminal
"""
import sys
sys.path.insert(0, 'src')

from database import Database
from analyzer import Analyzer
from reporter import Reporter

print("\n" + "="*60)
print("RUNNING PATENT INTELLIGENCE ANALYSIS")
print("="*60 + "\n")

db = Database('data/patents_data.db')
analyzer = Analyzer(db)
results = analyzer.run_all_queries()
reporter = Reporter(results, 'output')
reporter.generate_console_report()
db.close()

print("\n" + "="*60)
print("All reports saved to output/ folder")
print("="*60)
