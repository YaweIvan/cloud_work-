================================================================================
      GLOBAL PATENT INTELLIGENCE DATA PIPELINE - PROJECT SUBMISSION
================================================================================

PROJECT OVERVIEW
================================================================================
A complete data pipeline that processes 9.3 million real patents from the 
USPTO PatentsView database, stores them in SQLite, runs 7 analytical SQL 
queries, generates comprehensive reports, and displays everything in an 
interactive Streamlit dashboard.

DATA PROCESSED:
- 9.3+ million patent records from 1976-2025
- 640,000+ inventor records from 100+ countries
- 511,000+ company/assignee records
- 99,000+ geographic locations
- Database size: 1.7 GB (SQLite)

================================================================================
DASHBOARD & LINKS
================================================================================

INTERACTIVE DASHBOARD
   To launch the dashboard, run:
   $ streamlit run specialization_dashboard.py
   
   Default URL: http://localhost:8501
   
   Features:
   ✅ 6 interactive pages with 5+ visualizations each
   ✅ Real-time filtering and analysis
   ✅ Patent search across 9M+ records
   ✅ Multi-factor importance weighting
   ✅ Inventor/Company rankings (by count & importance)
   ✅ Global trend analysis by country
   ✅ Export results as CSV

 GITHUB REPOSITORY
   Repository: https://github.com/[YOUR-USERNAME]/[YOUR-REPO]
   
   Code Structure:
   - Python scripts: src/, *.py files
   - SQL scripts: sql/schema.sql
   - Clean data: data/clean_*.csv
   - Database: data/patents_data.db
   - Output reports: output/


================================================================================
KEY FEATURES IMPLEMENTED
================================================================================

1. WEIGHT-BASED IMPORTANCE SCORING
   Multi-factor algorithm (not just patent counting)
   Formula: (Abstract_Complexity × 0.35) + (Inventor_Diversity × 0.35) 
              + (Company_Interest × 0.30)
   Score ranges: 0.0-1.0 (incremental to breakthrough innovation)
   See WEIGHT_CALCULATION_README.md for full methodology

2. ADVANCED ANALYTICS
    Patent importance analysis with 3-factor weighting
    Inventor productivity tracking
    Company innovation patterns
    Growth trajectory analysis
    Market concentration metrics
    Emerging inventor identification

3. DATABASE ARCHITECTURE
    6 normalized tables (patents, inventors, companies, locations, joins)
    9.3M patent records indexed by ID
    Optimized for complex analytical queries
    ACID compliance with SQLite

4. REPORTING SYSTEM
    7 SQL analytical queries (Q1-Q7)
    Terminal output reports
    JSON report export
    CSV exports for all rankings
    Patent trends by year (1976-2025)
    Multi-country comparison

5. DATA PIPELINE
     Streaming chunk-based loading (50K rows/chunk)
    Automatic data cleaning (date fixes, null handling)
    Duplicate removal
    Location name resolution (UUID → City/Country)
    Memory-efficient (processes 2.3 GB without loading all at once)



FILE STRUCTURE & WHAT EACH DOES


ENTRY POINTS (Run These)
├─ src/lightweight_pipeline.py    Full pipeline (load → clean → DB → analyze)
├─ run_report.py                  Generate reports only (DB must exist)
├─ dashboard_enhanced.py          Launch interactive web dashboard
├─ dashboard.py                   Alternative dashboard version
├─ download_locations.py          Get location names from PatentsView API
├─ load_locations.py              Load locations into database

SOURCE CODE (src/)
├─ analytics.py                   Advanced analytics & insights
├─ analyzer.py                    7 SQL queries (Q1-Q7)
├─ data_loader.py                 Reads raw TSV files in chunks
├─ data_cleaner.py                Cleans each chunk (dates, nulls, etc)
├─ database.py                    SQLite operations
├─ reporter.py                    Report generation & formatting
└─ specialization_dashboard.py    Weight-based analysis for specialization


CONFIGURATION & DOCUMENTATION
├─ sql/schema.sql                 Database table definitions (DDL)
├─ README.md                      Main project documentation



DATA FILES
├─ data/patents_data.db           Main SQLite database (1.7 GB)
├─ data/clean_patents.csv         Cleaned patent records
├─ data/clean_inventors.csv       Cleaned inventor records
├─ data/clean_companies.csv       Cleaned company records
├─ raw/                           Original TSV files (2.3 GB)
└─ output/                        Generated reports & exports



DATABASE SCHEMA (6 TABLES)


patents (9.3M rows)
├─ patent_id          TEXT PRIMARY KEY
├─ title              TEXT
├─ abstract           TEXT  
├─ filing_date        TEXT
├─ year               INTEGER
└─ [indexed for fast queries]

inventors (640K rows)
├─ inventor_id        TEXT PRIMARY KEY
├─ name               TEXT
├─ country            TEXT (UUID to location)
└─ [optimized queries]

companies (511K rows)
├─ company_id         TEXT PRIMARY KEY
├─ name               TEXT
└─ [indexed]

patent_inventors (950K rows) - Links patents ↔ inventors
├─ patent_id          TEXT (FK → patents)
└─ inventor_id        TEXT (FK → inventors)

patent_companies (8.5M rows) - Links patents ↔ companies
├─ patent_id          TEXT (FK → patents)
└─ company_id         TEXT (FK → companies)

locations (99K rows) - Resolves location UUIDs to city/country
├─ location_id        TEXT PRIMARY KEY (UUID)
├─ city               TEXT
├─ state              TEXT
├─ country            TEXT
└─ country_name       TEXT



WEIGHT CALCULATION METHODOLOGY


SYSTEM 1: Patent Importance Score
Used for identifying truly important innovations

Formula:
  Importance = (Abstract_Length × 0.35) + (Inventor_Count × 0.35) 
               + (Company_Count × 0.30)

Score Ranges:
  0.0-0.3   → Incremental innovation
  0.3-0.6   → Standard innovation
  0.6-0.9   → Advanced innovation
  0.9-1.0   → Breakthrough innovation

Example:
  Patent A (simple, 1 inventor, 0 companies) = 0.07 score
  Patent B (complex, 8 inventors, 3 companies) = 0.765 score

SYSTEM 2: Inventor Importance Score
Used for ranking inventors by quality, not just quantity

Formula:
  Weight = (Complexity × 0.40) + (Collaboration × 0.35) + (Recency × 0.25)

Components:
  - Complexity (40%): Title + abstract length
  - Collaboration (35%): Number of companies involved
  - Recency (25%): Patent year (recent = higher)

Impact:
  Inventor with 100 simple patents can rank lower than inventor with 
  20 complex, collaborative patents because weight-based scoring 
  prioritizes quality over quantity.


HOW TO USE


QUICK START (5 minutes)
1. Extract this submission package
2. cd to "cloud work" directory
3. Run: streamlit run dashboard_enhanced.py
4. Browser opens → Explore 6 interactive pages

GENERATE REPORTS (2 minutes)
1. Database must exist (run pipeline first)
2. Run: python run_report.py
3. Check: output/report.txt (terminal output)
           output/report.json (JSON format)

RUN FULL PIPELINE (30-60 minutes first time)
1. Place raw TSV files in raw/ directory
2. Run: python src/lightweight_pipeline.py
3. Outputs: Database, reports, CSV files all generated



