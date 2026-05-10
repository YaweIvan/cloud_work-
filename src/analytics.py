"""
Advanced Analytics Module for Patent Intelligence
Provides meaningful analysis, insights, and statistical functions
"""

import pandas as pd
import numpy as np
from scipy import stats
import sqlite3
from pathlib import Path


class PatentAnalytics:
    """Advanced analytics for patent data"""
    
    def __init__(self, db_path):
        self.db_path = db_path
    
    def get_connection(self):
        """Get database connection"""
        return sqlite3.connect(str(self.db_path), check_same_thread=False)
    
    def execute_query(self, query):
        """Execute query and return DataFrame"""
        conn = self.get_connection()
        try:
            df = pd.read_sql_query(query, conn)
            return df
        finally:
            conn.close()
    
    # ========================================================================
    # INVENTION IMPORTANCE ANALYSIS
    # ========================================================================
    
    def analyze_patent_importance(self, limit=100):
        """Analyze which patents are most important based on multiple factors"""
        
        query = """
        SELECT 
            p.patent_id,
            p.title,
            p.abstract,
            p.year,
            COUNT(DISTINCT pi.inventor_id) as inventor_count,
            COUNT(DISTINCT pc.company_id) as company_count,
            LENGTH(COALESCE(p.abstract, '')) as abstract_length,
            COUNT(DISTINCT pi.inventor_id) * COUNT(DISTINCT pc.company_id) as collaboration_score
        FROM patents p
        LEFT JOIN patent_inventors pi ON p.patent_id = pi.patent_id
        LEFT JOIN patent_companies pc ON p.patent_id = pc.patent_id
        WHERE p.abstract IS NOT NULL AND p.abstract != ''
        GROUP BY p.patent_id, p.title, p.abstract, p.year
        ORDER BY collaboration_score DESC, abstract_length DESC
        LIMIT %d
        """ % limit
        
        df = self.execute_query(query)
        
        if df is not None and not df.empty:
            # Calculate importance composite score
            df['abstract_complexity'] = df['abstract_length'] / df['abstract_length'].max()
            df['inventor_diversity'] = df['inventor_count'] / df['inventor_count'].max()
            df['company_interest'] = df['company_count'] / (df['company_count'].max() + 1)
            
            df['importance_score'] = (
                df['abstract_complexity'] * 0.35 +
                df['inventor_diversity'] * 0.35 +
                df['company_interest'] * 0.30
            )
            
            return df.sort_values('importance_score', ascending=False)
        
        return df
    
    # ========================================================================
    # INVENTOR PRODUCTIVITY & IMPACT
    # ========================================================================
    
    def inventor_productivity_analysis(self, top_n=50):
        """Analyze inventor productivity patterns and impact"""
        
        query = """
        SELECT 
            i.inventor_id,
            i.name,
            COUNT(DISTINCT pi.patent_id) as total_patents,
            COUNT(DISTINCT p.year) as years_active,
            MIN(p.year) as first_patent_year,
            MAX(p.year) as last_patent_year,
            COUNT(DISTINCT pc.company_id) as unique_companies,
            COUNT(DISTINCT pi2.inventor_id) as collaborators
        FROM inventors i
        LEFT JOIN patent_inventors pi ON i.inventor_id = pi.inventor_id
        LEFT JOIN patents p ON pi.patent_id = p.patent_id
        LEFT JOIN patent_companies pc ON p.patent_id = pc.patent_id
        LEFT JOIN patent_inventors pi2 ON pi.patent_id = pi2.patent_id AND pi2.inventor_id != i.inventor_id
        WHERE i.inventor_id IS NOT NULL
        GROUP BY i.inventor_id, i.name
        HAVING COUNT(DISTINCT pi.patent_id) > 0
        ORDER BY total_patents DESC
        LIMIT %d
        """ % top_n
        
        df = self.execute_query(query)
        
        if df is not None and not df.empty:
            # Calculate productivity metrics
            df['career_length'] = df['last_patent_year'] - df['first_patent_year'] + 1
            df['patents_per_year'] = df['total_patents'] / df['years_active']
            df['collaboration_index'] = df['collaborators'] / df['total_patents']
            
            return df
        
        return df
    
    # ========================================================================
    # COMPANY INNOVATION ANALYSIS
    # ========================================================================
    
    def company_innovation_analysis(self, top_n=50):
        """Analyze company innovation patterns"""
        
        query = """
        SELECT 
            c.company_id,
            c.name,
            COUNT(DISTINCT pc.patent_id) as total_patents,
            COUNT(DISTINCT pi.inventor_id) as unique_inventors,
            COUNT(DISTINCT p.year) as years_active,
            MIN(p.year) as first_patent_year,
            MAX(p.year) as last_patent_year,
            AVG(LENGTH(p.abstract)) as avg_abstract_length
        FROM companies c
        LEFT JOIN patent_companies pc ON c.company_id = pc.company_id
        LEFT JOIN patents p ON pc.patent_id = p.patent_id
        LEFT JOIN patent_inventors pi ON p.patent_id = pi.patent_id
        WHERE c.company_id IS NOT NULL
        GROUP BY c.company_id, c.name
        HAVING COUNT(DISTINCT pc.patent_id) > 0
        ORDER BY total_patents DESC
        LIMIT %d
        """ % top_n
        
        df = self.execute_query(query)
        
        if df is not None and not df.empty:
            # Calculate innovation metrics
            df['career_length'] = df['last_patent_year'] - df['first_patent_year'] + 1
            df['patents_per_year'] = df['total_patents'] / df['years_active']
            df['innovation_intensity'] = df['unique_inventors'] / df['total_patents']
            df['research_depth'] = df['avg_abstract_length'] / 500  # Normalize by expected length
            
            return df
        
        return df
    
    # ========================================================================
    # TECHNOLOGY TRENDS
    # ========================================================================
    
    def technology_trend_analysis(self, keywords_dict):
        """
        Analyze trends in specific technology areas
        
        Args:
            keywords_dict: Dict mapping technology names to keyword lists
            Example: {'AI': ['neural', 'learning', 'deep'], 'Blockchain': ['chain', 'distributed']}
        """
        
        results = {}
        
        for tech_name, keywords in keywords_dict.items():
            keyword_filter = ' OR '.join([f"abstract LIKE '%{kw}%'" for kw in keywords])
            
            query = f"""
            SELECT 
                year,
                COUNT(*) as patent_count
            FROM patents
            WHERE ({keyword_filter})
            AND year > 0
            GROUP BY year
            ORDER BY year ASC
            """
            
            df = self.execute_query(query)
            if df is not None and not df.empty:
                results[tech_name] = df
        
        return results
    
    # ========================================================================
    # COLLABORATION NETWORKS
    # ========================================================================
    
    def collaboration_strength(self, top_n=50):
        """Analyze collaboration strength and patterns"""
        
        query = """
        SELECT 
            i1.name as inventor1,
            i2.name as inventor2,
            COUNT(DISTINCT pi1.patent_id) as joint_patents
        FROM patent_inventors pi1
        JOIN patent_inventors pi2 ON pi1.patent_id = pi2.patent_id 
            AND pi1.inventor_id < pi2.inventor_id
        JOIN inventors i1 ON pi1.inventor_id = i1.inventor_id
        JOIN inventors i2 ON pi2.inventor_id = i2.inventor_id
        GROUP BY pi1.inventor_id, pi2.inventor_id, i1.name, i2.name
        HAVING COUNT(DISTINCT pi1.patent_id) > 1
        ORDER BY joint_patents DESC
        LIMIT %d
        """ % top_n
        
        return self.execute_query(query)
    
    # ========================================================================
    # GROWTH RATE ANALYSIS
    # ========================================================================
    
    def growth_rate_analysis(self, by_country=False):
        """Analyze growth rates of patent filings"""
        
        if by_country:
            query = """
            SELECT 
                COALESCE(l.country_name, l.country, i.country) as region,
                p.year,
                COUNT(*) as patent_count
            FROM patents p
            LEFT JOIN patent_inventors pi ON p.patent_id = pi.patent_id
            LEFT JOIN inventors i ON pi.inventor_id = i.inventor_id
            LEFT JOIN locations l ON i.country = l.location_id
            WHERE p.year > 0
            GROUP BY region, p.year
            ORDER BY region, p.year
            """
        else:
            query = """
            SELECT 
                year,
                COUNT(*) as patent_count
            FROM patents
            WHERE year > 0
            GROUP BY year
            ORDER BY year ASC
            """
        
        df = self.execute_query(query)
        
        if df is not None and not df.empty:
            # Calculate year-over-year growth rates
            if by_country:
                df['yoy_growth'] = df.groupby('region')['patent_count'].pct_change() * 100
            else:
                df['yoy_growth'] = df['patent_count'].pct_change() * 100
            
            return df
        
        return df
    
    # ========================================================================
    # MARKET CONCENTRATION ANALYSIS (HERFINDAHL INDEX)
    # ========================================================================
    
    def market_concentration(self):
        """Calculate market concentration metrics (HHI - Herfindahl-Hirschman Index)"""
        
        # Inventor concentration
        query_inv = """
        SELECT 
            COUNT(*) as patent_count
        FROM (
            SELECT COUNT(DISTINCT pi.patent_id) as patents_per_inventor
            FROM patent_inventors pi
            GROUP BY pi.inventor_id
        )
        """
        
        # Company concentration
        query_comp = """
        SELECT 
            COUNT(*) as patent_count
        FROM (
            SELECT COUNT(DISTINCT pc.patent_id) as patents_per_company
            FROM patent_companies pc
            GROUP BY pc.company_id
        )
        """
        
        df_inv = self.execute_query(query_inv)
        df_comp = self.execute_query(query_comp)
        
        results = {}
        
        if df_inv is not None:
            total_inv = df_inv['patent_count'].sum()
            market_shares_inv = (df_inv['patent_count'] / total_inv * 100) ** 2
            hhi_inv = market_shares_inv.sum()
            results['inventor_hhi'] = hhi_inv
            results['inventor_concentration_level'] = self._interpret_hhi(hhi_inv)
        
        if df_comp is not None:
            total_comp = df_comp['patent_count'].sum()
            market_shares_comp = (df_comp['patent_count'] / total_comp * 100) ** 2
            hhi_comp = market_shares_comp.sum()
            results['company_hhi'] = hhi_comp
            results['company_concentration_level'] = self._interpret_hhi(hhi_comp)
        
        return results
    
    @staticmethod
    def _interpret_hhi(hhi):
        """Interpret HHI value"""
        if hhi < 1500:
            return "Competitive (Unconcentrated)"
        elif hhi < 2500:
            return "Moderately Concentrated"
        else:
            return "Highly Concentrated"
    
    # ========================================================================
    # EMERGING INVENTORS
    # ========================================================================
    
    def emerging_inventors(self, years_active=3, min_recent_patents=5):
        """Identify emerging inventors (recent high activity)"""
        
        query = f"""
        SELECT 
            i.inventor_id,
            i.name,
            COUNT(DISTINCT pi.patent_id) as total_patents,
            COUNT(DISTINCT CASE WHEN p.year >= (SELECT MAX(year) FROM patents) - 2 
                             THEN pi.patent_id END) as recent_patents,
            MAX(p.year) as last_patent_year,
            COUNT(DISTINCT p.year) as years_active
        FROM inventors i
        LEFT JOIN patent_inventors pi ON i.inventor_id = pi.inventor_id
        LEFT JOIN patents p ON pi.patent_id = p.patent_id
        GROUP BY i.inventor_id, i.name
        HAVING COUNT(DISTINCT CASE WHEN p.year >= (SELECT MAX(year) FROM patents) - 2 
                                    THEN pi.patent_id END) >= {min_recent_patents}
        ORDER BY recent_patents DESC
        LIMIT 50
        """
        
        return self.execute_query(query)
    
    # ========================================================================
    # PATENT LIFECYCLE
    # ========================================================================
    
    def patent_lifecycle_stages(self):
        """Analyze patents by lifecycle stage (emerging, peak, declining)"""
        
        query = """
        WITH year_stats AS (
            SELECT 
                p.year,
                COUNT(*) as patent_count,
                AVG(LENGTH(p.abstract)) as avg_abstract_length
            FROM patents p
            WHERE p.year > 0
            GROUP BY p.year
        ),
        years_ranked AS (
            SELECT 
                year,
                patent_count,
                avg_abstract_length,
                ROW_NUMBER() OVER (ORDER BY year) as year_rank,
                COUNT(*) OVER () as total_years,
                ROUND(100.0 * patent_count / AVG(patent_count) OVER (), 0) as index_100
            FROM year_stats
        )
        SELECT 
            year,
            patent_count,
            index_100,
            CASE 
                WHEN year_rank <= total_years * 0.25 THEN 'Growth Phase'
                WHEN year_rank <= total_years * 0.75 THEN 'Maturity Phase'
                ELSE 'Saturation/Decline Phase'
            END as lifecycle_stage
        FROM years_ranked
        ORDER BY year
        """
        
        return self.execute_query(query)


# Example usage functions
def get_analyst(db_path='data/patents_data.db'):
    """Get a PatentAnalytics instance"""
    return PatentAnalytics(db_path)


if __name__ == "__main__":
    # Example usage
    db_path = Path(__file__).parent / 'data' / 'patents_data.db'
    analyst = PatentAnalytics(db_path)
    
    print("Patent Analytics Module Loaded")
    print("Available methods:")
    print("- analyze_patent_importance()")
    print("- inventor_productivity_analysis()")
    print("- company_innovation_analysis()")
    print("- technology_trend_analysis()")
    print("- collaboration_strength()")
    print("- growth_rate_analysis()")
    print("- market_concentration()")
    print("- emerging_inventors()")
    print("- patent_lifecycle_stages()")
