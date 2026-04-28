"""
Data Cleaner Module
Handles data cleaning, transformation, and schema mapping
"""

import pandas as pd
import numpy as np
from datetime import datetime


class DataCleaner:
    """Clean and transform raw patent data"""
    
    def __init__(self, raw_data):
        self.raw_data = raw_data
    
    def clean_all(self):
        """Clean all datasets"""
        cleaned = {}
        
        if 'patents' in self.raw_data:
            cleaned['patents'] = self.clean_patents()
        if 'inventors' in self.raw_data:
            cleaned['inventors'] = self.clean_inventors()
        if 'assignees' in self.raw_data:
            cleaned['companies'] = self.clean_companies()
        
        return cleaned
    
    def clean_patents_chunk(self, chunk):
        """Clean a chunk of patent data for streaming"""
        df = chunk.copy()
        
        # Rename columns if needed
        if 'patent_date' in df.columns:
            df = df.rename(columns={'patent_date': 'filing_date'})
        if 'patent_title' in df.columns:
            df = df.rename(columns={'patent_title': 'title'})
        
        # Ensure required columns exist
        if 'patent_id' not in df.columns:
            return df.iloc[0:0]  # Return empty dataframe
        
        # Add missing columns
        if 'abstract' not in df.columns:
            df['abstract'] = ''
        if 'title' not in df.columns:
            df['title'] = ''
        if 'filing_date' not in df.columns:
            df['filing_date'] = pd.Timestamp.now()
        
        # Convert dates to string format for SQLite
        df['filing_date'] = pd.to_datetime(df['filing_date'], errors='coerce').dt.strftime('%Y-%m-%d')
        
        # Extract year as integer
        df['year'] = pd.to_datetime(df['filing_date'], errors='coerce').dt.year.astype('Int64')
        
        # Remove duplicates and nulls
        df = df.drop_duplicates(subset=['patent_id'])
        df = df.dropna(subset=['patent_id', 'filing_date'])
        
        # Select final columns and ensure correct dtypes
        df = df[['patent_id', 'title', 'abstract', 'filing_date', 'year']]
        df['patent_id'] = df['patent_id'].astype(str)
        df['title'] = df['title'].astype(str).fillna('')
        df['abstract'] = df['abstract'].astype(str).fillna('')
        df['year'] = df['year'].fillna(0).astype(int)
        
        return df
    
    def clean_inventors_chunk(self, chunk):
        """Clean a chunk of inventor data for streaming"""
        df = chunk.copy()
        
        if 'inventor_id' not in df.columns or 'patent_id' not in df.columns:
            return df.iloc[0:0]  # Return empty dataframe
        
        clean_df = pd.DataFrame()
        clean_df['inventor_id'] = df['inventor_id']
        clean_df['patent_id'] = df['patent_id']
        
        # Combine first and last name
        first_name = df.get('disambig_inventor_name_first', pd.Series([''] * len(df)))
        last_name = df.get('disambig_inventor_name_last', pd.Series([''] * len(df)))
        clean_df['name'] = (first_name.fillna('').astype(str) + ' ' + last_name.fillna('').astype(str)).str.strip()
        
        # Extract country from location_id
        if 'location_id' in df.columns:
            clean_df['country'] = df['location_id'].fillna('').astype(str)
        else:
            clean_df['country'] = ''
        
        clean_df = clean_df.drop_duplicates(subset=['inventor_id', 'patent_id'])
        clean_df = clean_df.dropna(subset=['inventor_id', 'patent_id'])
        
        return clean_df
    
    def clean_companies_chunk(self, chunk):
        """Clean a chunk of company/assignee data for streaming"""
        df = chunk.copy()
        
        if 'assignee_id' in df.columns:
            df = df.rename(columns={'assignee_id': 'company_id'})
        
        if 'patent_id' not in df.columns or 'company_id' not in df.columns:
            return df.iloc[0:0]  # Return empty dataframe
        
        # Build company name from organization field
        clean_df = pd.DataFrame()
        clean_df['company_id'] = df['company_id']
        clean_df['patent_id'] = df['patent_id']
        
        # Use organization name (primary field in this dataset)
        if 'disambig_assignee_organization' in df.columns:
            clean_df['name'] = df['disambig_assignee_organization'].fillna('').astype(str).str.strip()
        else:
            clean_df['name'] = ''
        
        # Filter out rows with empty names and duplicates
        clean_df = clean_df[clean_df['name'] != ''].copy()
        clean_df = clean_df.drop_duplicates(subset=['company_id', 'patent_id'])
        clean_df = clean_df.dropna(subset=['company_id', 'patent_id'])
        
        return clean_df
    
    def clean_patents(self):
        """Clean and transform patent data"""
        df = self.raw_data['patents'].copy()
        
        # Rename columns
        df = df.rename(columns={
            'patent_id': 'patent_id',
            'patent_date': 'filing_date',
            'patent_title': 'title'
        })
        
        # Keep only needed columns, add others if missing
        required_cols = ['patent_id', 'title', 'filing_date']
        df = df[[col for col in required_cols if col in df.columns]]
        
        # Convert date column
        df['filing_date'] = pd.to_datetime(df['filing_date'], errors='coerce')
        df['year'] = df['filing_date'].dt.year
        
        # Add abstract column (placeholder - not available in patent.tsv)
        df['abstract'] = ''
        
        # Remove duplicates and nulls
        df = df.drop_duplicates(subset=['patent_id'])
        df = df.dropna(subset=['patent_id', 'filing_date'])
        
        # Select final columns
        df = df[['patent_id', 'title', 'abstract', 'filing_date', 'year']]
        
        print(f"Cleaned patents: {len(df):,} unique records")
        return df
    
    def clean_inventors(self):
        """Clean and transform inventor data"""
        df = self.raw_data['inventors'].copy()
        
        # The actual columns available are:
        # patent_id, inventor_sequence, inventor_id, disambig_inventor_name_first, 
        # disambig_inventor_name_last, gender_code, location_id
        
        if 'inventor_id' in df.columns and 'patent_id' in df.columns:
            clean_df = pd.DataFrame()
            clean_df['inventor_id'] = df['inventor_id']
            clean_df['patent_id'] = df['patent_id']
            
            # Combine first and last name
            first_name = df.get('disambig_inventor_name_first', '')
            last_name = df.get('disambig_inventor_name_last', '')
            clean_df['name'] = (first_name.fillna('') + ' ' + last_name.fillna('')).str.strip()
            
            # Extract country from location_id (country code)
            if 'location_id' in df.columns:
                clean_df['country'] = df['location_id'].fillna('').astype(str)
            else:
                clean_df['country'] = ''
            
            clean_df = clean_df.drop_duplicates(subset=['inventor_id', 'patent_id'])
            clean_df = clean_df.dropna(subset=['inventor_id'])
            
            print(f"Cleaned inventors: {len(clean_df):,} records")
            return clean_df
        else:
            print(f"Error: Missing required inventor columns")
            print(f"Available inventor columns: {list(df.columns)}")
            return df
    
    def clean_companies(self):
        """Clean and transform company/assignee data"""
        df = self.raw_data['assignees'].copy()
        
        # Check for actual columns
        print(f"Assignee columns: {list(df.columns)}")
        
        if 'assignee_id' in df.columns:
            df = df.rename(columns={'assignee_id': 'company_id'})
        
        if 'patent_id' in df.columns and 'company_id' in df.columns:
            # Find assignee name column
            name_col = None
            for col in df.columns:
                if 'name' in col.lower():
                    name_col = col
                    break
            
            if name_col:
                clean_df = pd.DataFrame()
                clean_df['company_id'] = df['company_id']
                clean_df['patent_id'] = df['patent_id']
                clean_df['name'] = df[name_col].fillna('')
                
                clean_df = clean_df.drop_duplicates(subset=['company_id', 'patent_id'])
                clean_df = clean_df.dropna(subset=['company_id', 'patent_id'])
                
                print(f"Cleaned companies: {len(clean_df):,} records")
                return clean_df
            else:
                print(f"No name column found in companies. Available: {list(df.columns)}")
                # Fallback: return basic structure
                clean_df = pd.DataFrame()
                if 'company_id' in df.columns:
                    clean_df['company_id'] = df['company_id']
                if 'patent_id' in df.columns:
                    clean_df['patent_id'] = df['patent_id']
                clean_df['name'] = ''
                return clean_df
        
        print(f"Available company columns: {list(df.columns)}")
        return df
