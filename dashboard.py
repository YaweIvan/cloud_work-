"""
Patent Intelligence Dashboard - Streamlit (Single Page)
Visualizes all patent data reports in one organized view
"""

import streamlit as st
import pandas as pd
import sqlite3
from pathlib import Path
from datetime import datetime

# Page config
st.set_page_config(page_title="Patent Intelligence Dashboard", layout="wide")

st.title("🔬 Global Patent Intelligence Dashboard")
st.markdown("Complete analysis of patent data from PatentsView")

# Get paths
project_root = Path(__file__).parent
db_path = project_root / 'data' / 'patents_data.db'

def get_db_connection():
    """Connect to SQLite database"""
    if not db_path.exists():
        st.error(f"Database not found at {db_path}")
        st.info("Run the pipeline first: `python src/lightweight_pipeline.py`")
        return None
    return sqlite3.connect(str(db_path))

def execute_query(query):
    """Execute SQL query and return DataFrame"""
    conn = get_db_connection()
    if conn is None:
        return None
    try:
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df
    except Exception as e:
        st.error(f"Query error: {e}")
        return None

# ============================================================================
# 1. OVERVIEW METRICS
# ============================================================================
st.header("📊 Overview Metrics")

conn = get_db_connection()
if conn:
    cursor = conn.cursor()
    
    col1, col2, col3, col4 = st.columns(4)
    
    # Total patents
    cursor.execute("SELECT COUNT(*) FROM patents")
    total_patents = cursor.fetchone()[0]
    col1.metric("Total Patents", f"{total_patents:,}")
    
    # Total inventors
    cursor.execute("SELECT COUNT(*) FROM inventors")
    total_inventors = cursor.fetchone()[0]
    col2.metric("Total Inventors", f"{total_inventors:,}")
    
    # Total companies
    cursor.execute("SELECT COUNT(*) FROM companies")
    total_companies = cursor.fetchone()[0]
    col3.metric("Total Companies", f"{total_companies:,}")
    
    # Date range
    cursor.execute("SELECT MIN(year), MAX(year) FROM patents")
    min_year, max_year = cursor.fetchone()
    col4.metric("Year Range", f"{min_year}-{max_year}")
    
    conn.close()

st.markdown("---")

# ============================================================================
# 2. PATENT TRENDS OVER TIME
# ============================================================================
st.header("📈 Patent Trends Over Time")

query_trends = """
SELECT 
    year,
    COUNT(*) as patent_count
FROM patents
WHERE year IS NOT NULL
GROUP BY year
ORDER BY year ASC
"""

df_trends = execute_query(query_trends)
if df_trends is not None and not df_trends.empty:
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        st.line_chart(data=df_trends.set_index('year')['patent_count'])
    
    with col2:
        st.metric("Total Patents", f"{df_trends['patent_count'].sum():,}")
    
    with col3:
        peak_year = df_trends.loc[df_trends['patent_count'].idxmax(), 'year']
        peak_count = df_trends['patent_count'].max()
        st.metric("Peak Year", f"{peak_year:.0f}")
        st.metric("Peak Patents", f"{peak_count:,}")

st.markdown("---")

# ============================================================================
# 3. TOP INVENTORS
# ============================================================================
st.header("👥 Top 50 Inventors")

st.markdown("*Note: 'Country' column contains location_id values from the source data*")

query_top_inventors = """
SELECT 
    i.name as inventor_name,
    COALESCE(l.city || ', ' || l.country_name, l.country_name, i.country) as location,
    COUNT(pi.patent_id) as patent_count
FROM inventors i
LEFT JOIN patent_inventors pi ON i.inventor_id = pi.inventor_id
LEFT JOIN locations l ON i.country = l.location_id
GROUP BY i.inventor_id, i.name, i.country
ORDER BY patent_count DESC
LIMIT 50
"""

df_inventors = execute_query(query_top_inventors)
if df_inventors is not None and not df_inventors.empty:
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("Bar Chart - Top 20")
        chart_data = df_inventors.head(20).sort_values('patent_count', ascending=True)
        st.bar_chart(data=chart_data.set_index('inventor_name')['patent_count'])
    
    with col2:
        st.subheader("Data Table - All 50")
        st.dataframe(df_inventors, use_container_width=True, height=400)
    
    # Download
    csv = df_inventors.to_csv(index=False)
    st.download_button(
        label="⬇️ Download Top Inventors (CSV)",
        data=csv,
        file_name="top_inventors.csv",
        mime="text/csv",
        key="inventors_csv"
    )
else:
    st.warning("No data available")

st.markdown("---")

# ============================================================================
# 4. TOP COMPANIES
# ============================================================================
st.header("🏢 Top 50 Companies")

query_companies = """
SELECT 
    c.name,
    COUNT(pc.patent_id) as patent_count
FROM companies c
LEFT JOIN patent_companies pc ON c.company_id = pc.company_id
GROUP BY c.company_id, c.name
ORDER BY patent_count DESC
LIMIT 50
"""

df_companies = execute_query(query_companies)
if df_companies is not None and not df_companies.empty:
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("Bar Chart - Top 20")
        chart_data = df_companies.head(20).sort_values('patent_count', ascending=True)
        st.bar_chart(data=chart_data.set_index('name')['patent_count'])
    
    with col2:
        st.subheader("Data Table - All 50")
        st.dataframe(df_companies, use_container_width=True, height=400)
    
    # Download
    csv = df_companies.to_csv(index=False)
    st.download_button(
        label="⬇️ Download Top Companies (CSV)",
        data=csv,
        file_name="top_companies.csv",
        mime="text/csv",
        key="companies_csv"
    )
else:
    st.warning("No data available")

st.markdown("---")

# ============================================================================
# 5. LOCATION ANALYSIS
# ============================================================================
st.header("🌍 Patents by Location")

query_countries = """
SELECT 
    COALESCE(l.country_name, l.country, i.country) as country_name,
    COUNT(DISTINCT i.inventor_id) as inventor_count,
    COUNT(DISTINCT pi.patent_id) as patent_count
FROM inventors i
LEFT JOIN patent_inventors pi ON i.inventor_id = pi.inventor_id
LEFT JOIN locations l ON i.country = l.location_id
WHERE i.country IS NOT NULL AND i.country != ''
GROUP BY country_name
ORDER BY patent_count DESC
LIMIT 50
"""

df_countries = execute_query(query_countries)
if df_countries is not None and not df_countries.empty:
    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("Bar Chart - Top 20")
        chart_data = df_countries.head(20).sort_values('patent_count', ascending=True)
        st.bar_chart(data=chart_data.set_index('country_name')['patent_count'])
    
    with col2:
        st.subheader("Data Table - All 50")
        st.dataframe(df_countries, use_container_width=True, height=400)
    
    # Download
    csv = df_countries.to_csv(index=False)
    st.download_button(
        label="⬇️ Download Country Data (CSV)",
        data=csv,
        file_name="country_analysis.csv",
        mime="text/csv",
        key="countries_csv"
    )
else:
    st.warning("No data available")

st.markdown("---")

# ============================================================================
# 6. PATENT-INVENTOR-COMPANY SAMPLE
# ============================================================================
st.header("🔗 Sample: Patents with Inventors & Companies")

query_sample = """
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
"""

df_sample = execute_query(query_sample)
if df_sample is not None and not df_sample.empty:
    st.dataframe(df_sample, use_container_width=True, height=400)
    
    csv = df_sample.to_csv(index=False)
    st.download_button(
        label="⬇️ Download Sample Data (CSV)",
        data=csv,
        file_name="patent_sample.csv",
        mime="text/csv",
        key="sample_csv"
    )
else:
    st.warning("No data available")

st.markdown("---")

# ============================================================================
# 7. RELATIONSHIP TABLES
# ============================================================================
st.header("🔗 Relationship Tables")

tab1, tab2 = st.tabs(["Patent-Inventors", "Patent-Companies"])

with tab1:
    st.subheader("Patent-Inventor Relationships")
    query_pi = """
    SELECT 
        p.patent_id,
        p.title,
        i.inventor_id,
        i.name as inventor_name
    FROM patent_inventors pi
    LEFT JOIN patents p ON pi.patent_id = p.patent_id
    LEFT JOIN inventors i ON pi.inventor_id = i.inventor_id
    LIMIT 1000
    """
    df_pi = execute_query(query_pi)
    if df_pi is not None and not df_pi.empty:
        st.dataframe(df_pi, use_container_width=True, height=400)
        csv = df_pi.to_csv(index=False)
        st.download_button(
            label="⬇️ Download Patent-Inventors (CSV)",
            data=csv,
            file_name="patent_inventors_sample.csv",
            mime="text/csv",
            key="pi_csv"
        )

with tab2:
    st.subheader("Patent-Company Relationships")
    query_pc = """
    SELECT 
        p.patent_id,
        p.title,
        c.company_id,
        c.name as company_name
    FROM patent_companies pc
    LEFT JOIN patents p ON pc.patent_id = p.patent_id
    LEFT JOIN companies c ON pc.company_id = c.company_id
    LIMIT 1000
    """
    df_pc = execute_query(query_pc)
    if df_pc is not None and not df_pc.empty:
        st.dataframe(df_pc, use_container_width=True, height=400)
        csv = df_pc.to_csv(index=False)
        st.download_button(
            label="⬇️ Download Patent-Companies (CSV)",
            data=csv,
            file_name="patent_companies_sample.csv",
            mime="text/csv",
            key="pc_csv"
        )

st.markdown("---")

# ============================================================================
# 8. DATABASE STATISTICS
# ============================================================================
st.header("💾 Database Statistics")

conn = get_db_connection()
if conn:
    cursor = conn.cursor()
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("Table Row Counts")
        tables = ['patents', 'inventors', 'companies', 'patent_inventors', 'patent_companies']
        
        table_stats = {}
        for table in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            table_stats[table] = count
        
        stats_df = pd.DataFrame({
            'Table Name': list(table_stats.keys()),
            'Row Count': list(table_stats.values())
        })
        st.dataframe(stats_df, use_container_width=True)
    
    with col2:
        st.subheader("System Information")
        st.write(f"**Database Path:** `{db_path}`")
        
        if db_path.exists():
            size_mb = db_path.stat().st_size / (1024 * 1024)
            st.write(f"**Database Size:** {size_mb:.2f} MB")
        
        st.write(f"**Last Updated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    conn.close()
else:
    st.error("Cannot connect to database")

st.markdown("---")

st.caption("🔬 Patent Intelligence Dashboard | Data source: PatentsView | Updated: " + datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
