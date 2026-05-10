"""
Specialization Analyzer - Weight-based Patent Analysis
Analyzes patents by importance/weight metrics rather than just quantity
Focuses on patent quality, impact, and specialization trends
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple


class SpecializationAnalyzer:
    """Rank entities by patent importance/weight, not just quantity"""
    
    def __init__(self, db):
        self.db = db
        self.results = {}
    
    def calculate_patent_weight(self):
        """
        Calculate importance weight for each patent
        Weight factors:
        1. Patent age (recent + established = optimal)
        2. Collaboration level (number of inventors/companies)
        3. Patent complexity (title + abstract length)
        4. Filing consistency (indicates sustained research)
        """
        query = '''
        SELECT 
            p.patent_id,
            p.title,
            p.abstract,
            p.year,
            p.filing_date,
            (COUNT(DISTINCT pi.inventor_id) + COUNT(DISTINCT pc.company_id)) as collaboration_count,
            LENGTH(COALESCE(p.title, '')) + LENGTH(COALESCE(p.abstract, '')) as complexity_score
        FROM patents p
        LEFT JOIN patent_inventors pi ON p.patent_id = pi.patent_id
        LEFT JOIN patent_companies pc ON p.patent_id = pc.patent_id
        GROUP BY p.patent_id, p.title, p.abstract, p.year, p.filing_date
        '''
        columns, results = self.db.execute_query(query)
        
        # Convert to DataFrame for calculations
        df = pd.DataFrame(results, columns=columns)
        
        # Normalize scores
        max_year = df['year'].max()
        df['year_recency'] = (df['year'] - df['year'].min()) / (max_year - df['year'].min() + 1)
        df['collab_score'] = df['collaboration_count'] / (df['collaboration_count'].max() + 1)
        df['complexity_norm'] = df['complexity_score'] / (df['complexity_score'].max() + 1)
        
        # Composite weight: 40% recency, 30% collaboration, 30% complexity
        df['patent_weight'] = (
            0.40 * df['year_recency'] +
            0.30 * df['collab_score'] +
            0.30 * df['complexity_norm']
        )
        
        return df
    
    def top_inventors_by_weight(self, limit=50):
        """
        Q1W: Top Inventors by Patent Weight
        Rank inventors by total importance of their patents, not quantity
        """
        query = f'''
        SELECT 
            i.inventor_id,
            i.name,
            COALESCE(l.city || ', ' || l.country_name, l.country_name, i.country) as location,
            COUNT(DISTINCT pi.patent_id) as patent_count,
            ROUND(AVG(LENGTH(COALESCE(p.title, '')) + LENGTH(COALESCE(p.abstract, ''))), 0) as avg_complexity,
            COUNT(DISTINCT pc2.company_id) as company_collaborations,
            ROUND(AVG(CASE WHEN p.year > 0 THEN p.year ELSE 2024 END), 0) as avg_patent_year
        FROM inventors i
        JOIN patent_inventors pi ON i.inventor_id = pi.inventor_id
        JOIN patents p ON pi.patent_id = p.patent_id
        LEFT JOIN locations l ON i.country = l.location_id
        LEFT JOIN patent_companies pc2 ON p.patent_id = pc2.patent_id
        GROUP BY i.inventor_id, i.name, i.country, l.city, l.country_name
        ORDER BY (COUNT(DISTINCT pi.patent_id) + COUNT(DISTINCT pc2.company_id)) DESC
        LIMIT {limit}
        '''
        columns, results = self.db.execute_query(query)
        
        # Apply weight calculation: complexity + collaborations + recency
        weighted_results = []
        for row in results:
            patent_count, avg_complexity, collab, avg_year = row[3:7]
            weight = (
                (avg_complexity / 1000 * 0.4) +  # Patent complexity weight
                (collab / 10 * 0.35) +  # Collaboration weight
                ((avg_year - 1970) / 50 * 0.25)  # Recency weight
            )
            weighted_results.append((*row, weight))
        
        # Sort by weight
        weighted_results.sort(key=lambda x: x[-1], reverse=True)
        
        print(f"[+] Q1W: Top Inventors by Patent Weight - {len(weighted_results)} results")
        return {'columns': columns + ['weight_score'], 'data': weighted_results}
        
        # Apply weight calculation: complexity + collaborations + recency
        weighted_results = []
        for row in results:
            patent_count, avg_complexity, collab, avg_year = row[3:7]
            weight = (
                (avg_complexity / 1000 * 0.4) +  # Patent complexity weight
                (collab / 10 * 0.35) +  # Collaboration weight
                ((avg_year - 1970) / 50 * 0.25)  # Recency weight
            )
            weighted_results.append((*row, weight))
        
        # Sort by weight
        weighted_results.sort(key=lambda x: x[-1], reverse=True)
        
        print(f"[+] Q1W: Top Inventors by Patent Weight - {len(weighted_results)} results")
        return {'columns': columns + ['weight_score'], 'data': weighted_results}
    
    def top_companies_by_weight(self, limit=50):
        """
        Q2W: Top Companies by Patent Weight
        Rank companies by importance/quality of their patent portfolio
        """
        query = f'''
        SELECT 
            c.company_id,
            c.name,
            COUNT(DISTINCT pc.patent_id) as patent_count,
            COUNT(DISTINCT pi2.inventor_id) as inventor_pool_size,
            ROUND(AVG(LENGTH(COALESCE(p.title, '')) + LENGTH(COALESCE(p.abstract, ''))), 0) as avg_patent_complexity,
            MIN(p.year) as earliest_patent,
            MAX(p.year) as latest_patent
        FROM companies c
        JOIN patent_companies pc ON c.company_id = pc.company_id
        JOIN patents p ON pc.patent_id = p.patent_id
        LEFT JOIN patent_inventors pi2 ON p.patent_id = pi2.patent_id
        GROUP BY c.company_id, c.name
        ORDER BY 
            COUNT(DISTINCT pi2.inventor_id) DESC,
            AVG(LENGTH(COALESCE(p.title, '')) + LENGTH(COALESCE(p.abstract, ''))) DESC
        LIMIT {limit}
        '''
        columns, results = self.db.execute_query(query)
        print(f"[+] Q2W: Top Companies by Weight - {len(results)} results")
        return {'columns': columns, 'data': results}
    
    def top_countries_by_weight(self, limit=50):
        """
        Q3W: Top Countries by Patent Weight
        Rank countries by the quality/importance of their patent contributions
        """
        query = f'''
        SELECT 
            COALESCE(i.country, 'Unknown') as country,
            COUNT(DISTINCT pi.patent_id) as patent_count,
            COUNT(DISTINCT i.inventor_id) as inventor_count,
            COUNT(DISTINCT c.company_id) as company_count,
            ROUND(AVG(LENGTH(COALESCE(p.title, '')) + LENGTH(COALESCE(p.abstract, ''))), 0) as avg_patent_complexity,
            ROUND(AVG(p.year), 0) as avg_year,
            COUNT(DISTINCT pc.company_id) as total_org_involvement
        FROM inventors i
        JOIN patent_inventors pi ON i.inventor_id = pi.inventor_id
        JOIN patents p ON pi.patent_id = p.patent_id
        LEFT JOIN companies c ON c.company_id IN (
            SELECT company_id FROM patent_companies WHERE patent_id = p.patent_id
        )
        LEFT JOIN patent_companies pc ON p.patent_id = pc.patent_id
        WHERE i.country IS NOT NULL AND i.country != ''
        GROUP BY i.country
        ORDER BY 
            total_org_involvement DESC,
            avg_patent_complexity DESC,
            COUNT(DISTINCT pi.patent_id) DESC
        LIMIT {limit}
        '''
        columns, results = self.db.execute_query(query)
        print(f"[+] Q3W: Top Countries by Weight - {len(results)} results")
        return {'columns': columns, 'data': results}
    
    def specialized_trends_by_year(self, limit=100):
        """
        Q4W: Specialization Trends Over Time
        Show average patent complexity/weight trends by year
        """
        query = f'''
        SELECT 
            p.year,
            COUNT(*) as patent_count,
            ROUND(AVG(LENGTH(COALESCE(p.title, '')) + LENGTH(COALESCE(p.abstract, ''))), 0) as avg_complexity,
            COUNT(DISTINCT pi.inventor_id) as unique_inventors,
            COUNT(DISTINCT pc.company_id) as unique_companies,
            ROUND(COUNT(DISTINCT pi.inventor_id) * 1.0 / COUNT(*), 2) as inventors_per_patent,
            ROUND(COUNT(DISTINCT pc.company_id) * 1.0 / COUNT(*), 2) as companies_per_patent
        FROM patents p
        LEFT JOIN patent_inventors pi ON p.patent_id = pi.patent_id
        LEFT JOIN patent_companies pc ON p.patent_id = pc.patent_id
        WHERE p.year IS NOT NULL
        GROUP BY p.year
        ORDER BY p.year ASC
        LIMIT {limit}
        '''
        columns, results = self.db.execute_query(query)
        print(f"[+] Q4W: Specialization Trends - {len(results)} results")
        return {'columns': columns, 'data': results}
    
    def inventor_specialization_profile(self, inventor_id):
        """
        Detailed specialization profile for a single inventor
        Shows their patent portfolio breakdown and quality metrics
        """
        query = f'''
        SELECT 
            i.name,
            COUNT(pi.patent_id) as total_patents,
            AVG(LENGTH(COALESCE(p.title, '')) + LENGTH(COALESCE(p.abstract, ''))) as avg_patent_complexity,
            MIN(p.year) as first_patent_year,
            MAX(p.year) as latest_patent_year,
            COUNT(DISTINCT c.company_id) as companies_worked_with,
            COUNT(DISTINCT i2.inventor_id) as collaborators
        FROM patent_inventors pi
        JOIN inventors i ON pi.inventor_id = i.inventor_id
        JOIN patents p ON pi.patent_id = p.patent_id
        LEFT JOIN patent_companies pc ON p.patent_id = pc.patent_id
        LEFT JOIN companies c ON pc.company_id = c.company_id
        LEFT JOIN patent_inventors pi2 ON p.patent_id = pi2.patent_id AND pi2.inventor_id != i.inventor_id
        LEFT JOIN inventors i2 ON pi2.inventor_id = i2.inventor_id
        WHERE pi.inventor_id = {inventor_id}
        GROUP BY i.inventor_id, i.name
        '''
        columns, results = self.db.execute_query(query)
        if results:
            return {'columns': columns, 'data': results[0]}
        return None
    
    def company_specialization_profile(self, company_id):
        """
        Detailed specialization profile for a single company
        Shows their patent portfolio breakdown and quality metrics
        """
        query = f'''
        SELECT 
            c.name,
            COUNT(pc.patent_id) as total_patents,
            AVG(LENGTH(COALESCE(p.title, '')) + LENGTH(COALESCE(p.abstract, ''))) as avg_patent_complexity,
            MIN(p.year) as first_patent_year,
            MAX(p.year) as latest_patent_year,
            COUNT(DISTINCT i.inventor_id) as total_inventors,
            COUNT(DISTINCT i.country) as countries_represented
        FROM patent_companies pc
        JOIN companies c ON pc.company_id = c.company_id
        JOIN patents p ON pc.patent_id = p.patent_id
        LEFT JOIN patent_inventors pi ON p.patent_id = pi.patent_id
        LEFT JOIN inventors i ON pi.inventor_id = i.inventor_id
        WHERE pc.company_id = {company_id}
        GROUP BY pc.company_id, c.name
        '''
        columns, results = self.db.execute_query(query)
        if results:
            return {'columns': columns, 'data': results[0]}
        return None
    
    def top_patent_quality_distribution(self, limit=20):
        """
        Distribution of patent quality (by complexity/weight)
        Useful for pie charts - shows quality tier distribution
        """
        query = '''
        SELECT 
            CASE 
                WHEN complexity_score < (SELECT PERCENTILE_CONT(0.33) WITHIN GROUP (ORDER BY LENGTH(COALESCE(title, '')) + LENGTH(COALESCE(abstract, ''))) FROM patents) THEN 'Low Complexity'
                WHEN complexity_score < (SELECT PERCENTILE_CONT(0.67) WITHIN GROUP (ORDER BY LENGTH(COALESCE(title, '')) + LENGTH(COALESCE(abstract, ''))) FROM patents) THEN 'Medium Complexity'
                ELSE 'High Complexity'
            END as quality_tier,
            COUNT(*) as patent_count,
            ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM patents), 2) as percentage
        FROM (
            SELECT 
                LENGTH(COALESCE(p.title, '')) + LENGTH(COALESCE(p.abstract, '')) as complexity_score
            FROM patents p
        ) subq
        GROUP BY quality_tier
        ORDER BY patent_count DESC
        '''
        try:
            columns, results = self.db.execute_query(query)
            print(f"[+] Patent Quality Distribution - {len(results)} tiers")
            return {'columns': columns, 'data': results}
        except:
            # Fallback for SQLite without PERCENTILE_CONT
            query_fallback = '''
            SELECT 
                CASE 
                    WHEN (LENGTH(COALESCE(p.title, '')) + LENGTH(COALESCE(p.abstract, ''))) > 1000 THEN 'High Complexity'
                    WHEN (LENGTH(COALESCE(p.title, '')) + LENGTH(COALESCE(p.abstract, ''))) > 500 THEN 'Medium Complexity'
                    ELSE 'Low Complexity'
                END as quality_tier,
                COUNT(*) as patent_count,
                ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM patents), 2) as percentage
            FROM patents p
            GROUP BY quality_tier
            ORDER BY patent_count DESC
            '''
            columns, results = self.db.execute_query(query_fallback)
            print(f"[+] Patent Quality Distribution (fallback) - {len(results)} tiers")
            return {'columns': columns, 'data': results}
    
    def run_all_specialization_queries(self):
        """Run all specialization-based queries"""
        print("\n--- Running Specialization Analysis Queries ---")
        
        self.results['q1w_inventors_by_weight'] = self.top_inventors_by_weight()
        self.results['q2w_companies_by_weight'] = self.top_companies_by_weight()
        self.results['q3w_countries_by_weight'] = self.top_countries_by_weight()
        self.results['q4w_specialization_trends'] = self.specialized_trends_by_year()
        self.results['patent_quality_distribution'] = self.top_patent_quality_distribution()
        
        print("\n[✓] Specialization Analysis Complete")
        return self.results
