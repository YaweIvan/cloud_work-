"""
Analyzer Module
Runs analytical SQL queries on patent data
"""


class Analyzer:
    """Execute analytical queries on patent database"""
    
    def __init__(self, db):
        self.db = db
        self.results = {}
    
    def run_all_queries(self):
        """Run all required queries with timing info"""
        import sys
        import time
        
        print("\n--- Running SQL Queries (7 total) ---")
        start_time = time.time()
        
        queries = [
            ('q1_top_inventors', self.q1_top_inventors, 'Top Inventors'),
            ('q2_top_companies', self.q2_top_companies, 'Top Companies'),
            ('q3_top_countries', self.q3_top_countries, 'Top Countries'),
            ('q4_trends_over_time', self.q4_trends_over_time, 'Patent Trends'),
            ('q5_join_query', self.q5_join_query, 'Complex Join'),
            ('q6_cte_query', self.q6_cte_query, 'CTE Query'),
            ('q7_ranking_query', self.q7_ranking_query, 'Rankings')
        ]
        
        for i, (key, method, label) in enumerate(queries, 1):
            query_start = time.time()
            sys.stdout.write(f"  [{i}/7] Running {label}... ")
            sys.stdout.flush()
            self.results[key] = method()
            query_time = time.time() - query_start
            print(f"✓ ({query_time:.2f}s)")
        
        total_time = time.time() - start_time
        print(f"[✓] All queries completed in {total_time:.2f}s")
        return self.results
    
    def q1_top_inventors(self):
        """Q1: Top Inventors - Who has the most patents?"""
        query = '''
        SELECT 
            i.inventor_id,
            i.name,
            COALESCE(l.city || ', ' || l.country_name, l.country_name, i.country) as country,
            COUNT(pi.patent_id) as patent_count
        FROM inventors i
        LEFT JOIN patent_inventors pi ON i.inventor_id = pi.inventor_id
        LEFT JOIN locations l ON i.country = l.location_id
        GROUP BY i.inventor_id, i.name, i.country
        ORDER BY patent_count DESC
        LIMIT 50
        '''
        columns, results = self.db.execute_query(query)
        print(f"[+] Q1: Top Inventors - {len(results)} results")
        return {'columns': columns, 'data': results}
    
    def q2_top_companies(self):
        """Q2: Top Companies - Which companies own the most patents?"""
        query = '''
        SELECT 
            c.company_id,
            c.name,
            COUNT(pc.patent_id) as patent_count
        FROM companies c
        LEFT JOIN patent_companies pc ON c.company_id = pc.company_id
        GROUP BY c.company_id, c.name
        ORDER BY patent_count DESC
        LIMIT 50
        '''
        columns, results = self.db.execute_query(query)
        print(f"[+] Q2: Top Companies - {len(results)} results")
        return {'columns': columns, 'data': results}
    
    def q3_top_countries(self):
        """Q3: Countries - Which countries produce the most patents?"""
        query = '''
        SELECT 
            COALESCE(l.country_name, l.country, i.country) as country,
            COUNT(DISTINCT pi.patent_id) as patent_count,
            COUNT(DISTINCT i.inventor_id) as inventor_count
        FROM inventors i
        JOIN patent_inventors pi ON i.inventor_id = pi.inventor_id
        LEFT JOIN locations l ON i.country = l.location_id
        WHERE i.country IS NOT NULL AND i.country != ''
        GROUP BY 1
        ORDER BY patent_count DESC
        LIMIT 50
        '''
        columns, results = self.db.execute_query(query)
        print(f"[+] Q3: Top Countries - {len(results)} results")
        return {'columns': columns, 'data': results}
    
    def q4_trends_over_time(self):
        """Q4: Trends Over Time - How many patents are created each year?"""
        query = '''
        SELECT 
            year,
            COUNT(*) as patent_count
        FROM patents
        WHERE year IS NOT NULL
        GROUP BY year
        ORDER BY year ASC
        '''
        columns, results = self.db.execute_query(query)
        print(f"[+] Q4: Trends Over Time - {len(results)} results")
        return {'columns': columns, 'data': results}
    
    def q5_join_query(self):
        """Q5: JOIN Query - Combine patents with inventors and companies"""
        query = '''
        SELECT 
            p.patent_id,
            p.title,
            p.year,
            i.name as inventor_name,
            i.country,
            c.name as company_name
        FROM patents p
        LEFT JOIN patent_inventors pi ON p.patent_id = pi.patent_id
        LEFT JOIN inventors i ON pi.inventor_id = i.inventor_id
        LEFT JOIN patent_companies pc ON p.patent_id = pc.patent_id
        LEFT JOIN companies c ON pc.company_id = c.company_id
        LIMIT 1000
        '''
        columns, results = self.db.execute_query(query)
        print(f"[+] Q5: JOIN Query - {len(results)} results")
        return {'columns': columns, 'data': results}
    
    def q6_cte_query(self):
        """Q6: CTE Query - Break a complex query into steps"""
        query = '''
        WITH inventor_patent_counts AS (
            SELECT 
                i.inventor_id,
                i.name,
                COUNT(pi.patent_id) as patent_count
            FROM inventors i
            LEFT JOIN patent_inventors pi ON i.inventor_id = pi.inventor_id
            GROUP BY i.inventor_id, i.name
        ),
        top_inventors AS (
            SELECT *
            FROM inventor_patent_counts
            WHERE patent_count > 0
            ORDER BY patent_count DESC
            LIMIT 100
        )
        SELECT 
            ti.inventor_id,
            ti.name,
            ti.patent_count,
            ROUND(100.0 * ti.patent_count / MAX(ti.patent_count) OVER (), 2) as percentage_of_max
        FROM top_inventors ti
        ORDER BY ti.patent_count DESC
        LIMIT 50
        '''
        columns, results = self.db.execute_query(query)
        print(f"[+] Q6: CTE Query - {len(results)} results")
        return {'columns': columns, 'data': results}
    
    def q7_ranking_query(self):
        """Q7: Ranking Query - Rank inventors using window functions"""
        query = '''
        SELECT 
            inventor_id,
            name,
            country,
            patent_count,
            RANK() OVER (ORDER BY patent_count DESC) as rank,
            DENSE_RANK() OVER (ORDER BY patent_count DESC) as dense_rank,
            ROW_NUMBER() OVER (ORDER BY patent_count DESC) as row_num,
            ROUND(100.0 * patent_count / SUM(patent_count) OVER (), 2) as pct_of_total
        FROM (
            SELECT 
                i.inventor_id,
                i.name,
                COALESCE(l.city || ', ' || l.country_name, l.country_name, i.country) as country,
                COUNT(pi.patent_id) as patent_count
            FROM inventors i
            LEFT JOIN patent_inventors pi ON i.inventor_id = pi.inventor_id
            LEFT JOIN locations l ON i.country = l.location_id
            GROUP BY i.inventor_id, i.name, i.country
        )
        WHERE patent_count > 0
        ORDER BY patent_count DESC
        LIMIT 100
        '''
        columns, results = self.db.execute_query(query)
        print(f"[+] Q7: Ranking Query - {len(results)} results")
        return {'columns': columns, 'data': results}
