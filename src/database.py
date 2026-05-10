"""
Database Module
Handles SQLite database creation and operations
"""

import sqlite3
import os
from pathlib import Path
import pandas as pd


class Database:
    """SQLite database handler for patent data"""
    
    def __init__(self, db_path):
        self.db_path = Path(db_path)
        
        # Ensure directory exists
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Convert to string - SQLite handles paths fine on Windows
        db_file = str(self.db_path.resolve())
        try:
            self.conn = sqlite3.connect(db_file)
            self.cursor = self.conn.cursor()
            print(f"[+] Connected to database: {self.db_path}")
        except Exception as e:
            print(f"[!] Error connecting to database: {e}")
            raise
    
    def insert_patents_batch(self, df_chunk, verbose=True):
        """Insert a batch of patents efficiently"""
        if df_chunk.empty:
            return 0
        
        rows_inserted = 0
        try:
            for _, row in df_chunk.iterrows():
                self.cursor.execute('''
                    INSERT OR IGNORE INTO patents 
                    (patent_id, title, abstract, filing_date, year)
                    VALUES (?, ?, ?, ?, ?)
                ''', (row['patent_id'], row['title'], row['abstract'], 
                      row['filing_date'], row['year']))
                rows_inserted += 1
            self.conn.commit()
            if verbose:
                print(f"  [+] Inserted {rows_inserted:,} patents")
        except Exception as e:
            print(f"  [!] Error inserting patents: {e}")
            self.conn.rollback()
        
        return rows_inserted
    
    def insert_inventors_batch(self, df_chunk, verbose=True):
        """Insert a batch of inventors and relationships efficiently"""
        if df_chunk.empty:
            return 0, 0
        
        inventors_inserted = 0
        relationships_inserted = 0
        try:
            # Insert unique inventors
            unique_inventors = df_chunk[['inventor_id', 'name', 'country']].drop_duplicates(subset=['inventor_id'])
            for _, row in unique_inventors.iterrows():
                self.cursor.execute('''
                    INSERT OR IGNORE INTO inventors 
                    (inventor_id, name, country)
                    VALUES (?, ?, ?)
                ''', (row['inventor_id'], row['name'], row['country']))
                inventors_inserted += 1
            
            # Insert patent-inventor relationships
            for _, row in df_chunk.iterrows():
                self.cursor.execute('''
                    INSERT OR IGNORE INTO patent_inventors 
                    (patent_id, inventor_id)
                    VALUES (?, ?)
                ''', (row['patent_id'], row['inventor_id']))
                relationships_inserted += 1
            
            self.conn.commit()
            if verbose:
                print(f"  [+] Inserted {inventors_inserted:,} inventors, {relationships_inserted:,} relationships")
        except Exception as e:
            print(f"  [!] Error inserting inventors: {e}")
            self.conn.rollback()
        
        return inventors_inserted, relationships_inserted
    
    def insert_companies_batch(self, df_chunk, verbose=True):
        """Insert a batch of companies and relationships efficiently"""
        if df_chunk.empty:
            return 0, 0
        
        companies_inserted = 0
        relationships_inserted = 0
        try:
            # Insert unique companies
            unique_companies = df_chunk[['company_id', 'name']].drop_duplicates(subset=['company_id'])
            for _, row in unique_companies.iterrows():
                self.cursor.execute('''
                    INSERT OR IGNORE INTO companies 
                    (company_id, name)
                    VALUES (?, ?)
                ''', (row['company_id'], row['name']))
                companies_inserted += 1
            
            # Insert patent-company relationships
            for _, row in df_chunk.iterrows():
                self.cursor.execute('''
                    INSERT OR IGNORE INTO patent_companies 
                    (patent_id, company_id)
                    VALUES (?, ?)
                ''', (row['patent_id'], row['company_id']))
                relationships_inserted += 1
            
            self.conn.commit()
            if verbose:
                print(f"  [+] Inserted {companies_inserted:,} companies, {relationships_inserted:,} relationships")
        except Exception as e:
            print(f"  [!] Error inserting companies: {e}")
            self.conn.rollback()
        
        return companies_inserted, relationships_inserted
    
    def create_schema(self):
        """Create database schema"""
        
        # Patents table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS patents (
                patent_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                abstract TEXT,
                filing_date DATE,
                year INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Inventors table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS inventors (
                inventor_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                country TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Locations table (required by dashboard + analyzer joins)
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS locations (
                location_id TEXT PRIMARY KEY,
                city TEXT,
                country_name TEXT
            )
        ''')

        # Companies table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS companies (
                company_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Patent-Inventor relationship

        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS patent_inventors (
                patent_id TEXT,
                inventor_id TEXT,
                PRIMARY KEY (patent_id, inventor_id),
                FOREIGN KEY (patent_id) REFERENCES patents(patent_id),
                FOREIGN KEY (inventor_id) REFERENCES inventors(inventor_id)
            )
        ''')
        
        # Patent-Company relationship
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS patent_companies (
                patent_id TEXT,
                company_id TEXT,
                PRIMARY KEY (patent_id, company_id),
                FOREIGN KEY (patent_id) REFERENCES patents(patent_id),
                FOREIGN KEY (company_id) REFERENCES companies(company_id)
            )
        ''')
        
        # Performance settings
        self.cursor.execute('PRAGMA journal_mode = WAL')
        self.cursor.execute('PRAGMA cache_size = -64000')
        self.cursor.execute('PRAGMA synchronous = NORMAL')
        
        # Create comprehensive indexes for fast joins
        indexes = [
            'CREATE INDEX IF NOT EXISTS idx_patents_id ON patents(patent_id)',
            'CREATE INDEX IF NOT EXISTS idx_patents_year ON patents(year)',
            'CREATE INDEX IF NOT EXISTS idx_patents_date ON patents(filing_date)',
            'CREATE INDEX IF NOT EXISTS idx_inventors_id ON inventors(inventor_id)',
            'CREATE INDEX IF NOT EXISTS idx_inventors_country ON inventors(country)',
            'CREATE INDEX IF NOT EXISTS idx_companies_id ON companies(company_id)',
            'CREATE INDEX IF NOT EXISTS idx_locations_id ON locations(location_id)',
            'CREATE INDEX IF NOT EXISTS idx_patent_inventors_patent ON patent_inventors(patent_id)',
            'CREATE INDEX IF NOT EXISTS idx_patent_inventors_inventor ON patent_inventors(inventor_id)',
            'CREATE INDEX IF NOT EXISTS idx_patent_companies_patent ON patent_companies(patent_id)',
            'CREATE INDEX IF NOT EXISTS idx_patent_companies_company ON patent_companies(company_id)',
        ]
        
        for idx_query in indexes:
            self.cursor.execute(idx_query)
        
        self.conn.commit()
        print("[+] Database schema created with performance indexes")
    
    def insert_data(self, cleaned_data):
        """Insert cleaned data into database"""
        
        # Insert patents
        if 'patents' in cleaned_data:
            df_patents = cleaned_data['patents']
            for _, row in df_patents.iterrows():
                self.cursor.execute('''
                    INSERT OR IGNORE INTO patents 
                    (patent_id, title, abstract, filing_date, year)
                    VALUES (?, ?, ?, ?, ?)
                ''', (row['patent_id'], row['title'], row['abstract'], 
                      row['filing_date'], row['year']))
            self.conn.commit()
            print(f"✓ Inserted {len(df_patents):,} patents")
        
        # Insert inventors
        if 'inventors' in cleaned_data:
            df_inventors = cleaned_data['inventors']
            
            # Insert unique inventors
            unique_inventors = df_inventors[['inventor_id', 'name', 'country']].drop_duplicates(subset=['inventor_id'])
            for _, row in unique_inventors.iterrows():
                self.cursor.execute('''
                    INSERT OR IGNORE INTO inventors 
                    (inventor_id, name, country)
                    VALUES (?, ?, ?)
                ''', (row['inventor_id'], row['name'], row['country']))
            
            # Insert patent-inventor relationships
            for _, row in df_inventors.iterrows():
                self.cursor.execute('''
                    INSERT OR IGNORE INTO patent_inventors 
                    (patent_id, inventor_id)
                    VALUES (?, ?)
                ''', (row['patent_id'], row['inventor_id']))
            
            self.conn.commit()
            print(f"✓ Inserted {len(unique_inventors):,} inventors")
        
        # Insert companies
        if 'companies' in cleaned_data:
            df_companies = cleaned_data['companies']
            
            # Insert unique companies
            unique_companies = df_companies[['company_id', 'name']].drop_duplicates(subset=['company_id'])
            for _, row in unique_companies.iterrows():
                self.cursor.execute('''
                    INSERT OR IGNORE INTO companies 
                    (company_id, name)
                    VALUES (?, ?)
                ''', (row['company_id'], row['name']))
            
            # Insert patent-company relationships
            for _, row in df_companies.iterrows():
                self.cursor.execute('''
                    INSERT OR IGNORE INTO patent_companies 
                    (patent_id, company_id)
                    VALUES (?, ?)
                ''', (row['patent_id'], row['company_id']))
            
            self.conn.commit()
            print(f"✓ Inserted {len(unique_companies):,} companies")
    
    def execute_query(self, query):
        """Execute a query and return results"""
        self.cursor.execute(query)
        columns = [description[0] for description in self.cursor.description]
        results = self.cursor.fetchall()
        return columns, results
    
    def close(self):
        """Close database connection"""
        self.conn.close()
    
    def insert_patents_chunk(self, chunk):
        """Insert a chunk of patent data"""
        try:
            # Rename columns if needed
            if 'patent_date' in chunk.columns:
                chunk = chunk.rename(columns={'patent_date': 'filing_date'})
            if 'patent_title' in chunk.columns:
                chunk = chunk.rename(columns={'patent_title': 'title'})
            
            # Ensure required columns exist
            if 'patent_id' not in chunk.columns:
                return 0
            
            # Add missing columns
            if 'abstract' not in chunk.columns:
                chunk['abstract'] = ''
            if 'filing_date' not in chunk.columns:
                chunk['filing_date'] = pd.Timestamp.now()
            if 'year' not in chunk.columns:
                chunk['year'] = pd.to_datetime(chunk['filing_date'], errors='coerce').dt.year
            
            # Prepare data for insertion
            chunk['filing_date'] = pd.to_datetime(chunk['filing_date'], errors='coerce')
            chunk['year'] = chunk['filing_date'].dt.year
            
            rows_inserted = 0
            for _, row in chunk.iterrows():
                try:
                    self.cursor.execute('''
                        INSERT OR IGNORE INTO patents 
                        (patent_id, title, abstract, filing_date, year)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (str(row.get('patent_id', '')), 
                          str(row.get('title', '')), 
                          str(row.get('abstract', '')),
                          row['filing_date'],
                          int(row.get('year', 0)) if pd.notna(row.get('year')) else None))
                    rows_inserted += 1
                except Exception:
                    pass  # Skip rows with errors
            
            self.conn.commit()
            return rows_inserted
        except Exception as e:
            print(f"Error inserting patents chunk: {e}")
            return 0
    
    def insert_inventors_chunk(self, chunk):
        """Insert a chunk of inventor data"""
        try:
            # Check required columns
            if 'inventor_id' not in chunk.columns or 'patent_id' not in chunk.columns:
                return 0, 0
            
            # Build name from first and last name if available
            if 'disambig_inventor_name_first' in chunk.columns or 'disambig_inventor_name_last' in chunk.columns:
                first_name = chunk.get('disambig_inventor_name_first', pd.Series()).fillna('')
                last_name = chunk.get('disambig_inventor_name_last', pd.Series()).fillna('')
                chunk['name'] = (first_name + ' ' + last_name).str.strip()
            elif 'name' not in chunk.columns:
                chunk['name'] = chunk.get('inventor_id', 'Unknown')
            
            # Add country if available
            if 'country' not in chunk.columns:
                chunk['country'] = None
            
            # Insert unique inventors
            unique_inventors = chunk[['inventor_id', 'name', 'country']].drop_duplicates(subset=['inventor_id'])
            inventors_inserted = 0
            for _, row in unique_inventors.iterrows():
                try:
                    self.cursor.execute('''
                        INSERT OR IGNORE INTO inventors 
                        (inventor_id, name, country)
                        VALUES (?, ?, ?)
                    ''', (str(row['inventor_id']), str(row['name']), str(row.get('country', ''))))
                    inventors_inserted += 1
                except Exception:
                    pass
            
            # Insert patent-inventor relationships
            relationships_inserted = 0
            for _, row in chunk.iterrows():
                try:
                    self.cursor.execute('''
                        INSERT OR IGNORE INTO patent_inventors 
                        (patent_id, inventor_id)
                        VALUES (?, ?)
                    ''', (str(row['patent_id']), str(row['inventor_id'])))
                    relationships_inserted += 1
                except Exception:
                    pass
            
            self.conn.commit()
            return inventors_inserted, relationships_inserted
        except Exception as e:
            print(f"Error inserting inventors chunk: {e}")
            return 0, 0
    
    def insert_companies_chunk(self, chunk):
        """Insert a chunk of company data"""
        try:
            # Rename columns for consistency
            if 'assignee_id' in chunk.columns:
                chunk = chunk.rename(columns={'assignee_id': 'company_id'})
            if 'assignee_organization' in chunk.columns:
                chunk = chunk.rename(columns={'assignee_organization': 'name'})
            
            # Check required columns
            if 'company_id' not in chunk.columns:
                return 0, 0
            
            if 'name' not in chunk.columns:
                chunk['name'] = chunk.get('company_id', 'Unknown')
            
            # Insert unique companies
            unique_companies = chunk[['company_id', 'name']].drop_duplicates(subset=['company_id'])
            companies_inserted = 0
            for _, row in unique_companies.iterrows():
                try:
                    self.cursor.execute('''
                        INSERT OR IGNORE INTO companies 
                        (company_id, name)
                        VALUES (?, ?)
                    ''', (str(row['company_id']), str(row['name'])))
                    companies_inserted += 1
                except Exception:
                    pass
            
            # Insert patent-company relationships if patent_id exists
            if 'patent_id' in chunk.columns:
                relationships_inserted = 0
                for _, row in chunk.iterrows():
                    try:
                        self.cursor.execute('''
                            INSERT OR IGNORE INTO patent_companies 
                            (patent_id, company_id)
                            VALUES (?, ?)
                        ''', (str(row['patent_id']), str(row['company_id'])))
                        relationships_inserted += 1
                    except Exception:
                        pass
            else:
                relationships_inserted = 0
            
            self.conn.commit()
            return companies_inserted, relationships_inserted
        except Exception as e:
            print(f"Error inserting companies chunk: {e}")
            return 0, 0
