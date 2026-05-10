import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import re

st.set_page_config(
    page_title="Patent Specialization Analytics",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    html, body { background-color: #0b0b0f; color: #e6e6e6; }
    section[data-testid="stAppViewContainer"] { background-color: #0b0b0f; }
    .stApp { background-color: #0b0b0f; }
    .header-title { color: #4da3ff; font-size: 32px; font-weight: bold; margin-bottom: 10px; }
    .subheader-title { color: #57d38c; font-size: 20px; font-weight: bold; margin-top: 20px; margin-bottom: 10px; }
    .info-box { background: #121219; border-left: 4px solid #4da3ff; padding: 15px; border-radius: 8px; }
    .warning-box { background: #1a1a12; border-left: 4px solid #ffb020; padding: 15px; border-radius: 8px; }
    .success-box { background: #0f1a13; border-left: 4px solid #57d38c; padding: 15px; border-radius: 8px; }
    .stDataFrame { background: #0b0b0f; }
    </style>
    """,
    unsafe_allow_html=True,
)

DARK_TEMPLATE = "plotly_dark"
DARK_BG       = "#0b0b0f"
DARK_PAPER    = "#121219"

# High-contrast colour palette for pie charts (works on dark backgrounds)
PIE_COLORS = [
    "#4da3ff", "#57d38c", "#ffb020", "#ff6b6b", "#a78bfa",
    "#34d399", "#f472b6", "#fbbf24", "#60a5fa", "#818cf8",
]


def dark_layout(fig, height=420):
    fig.update_layout(
        height=height,
        template=DARK_TEMPLATE,
        plot_bgcolor=DARK_BG,
        paper_bgcolor=DARK_PAPER,
        font=dict(color="#e6e6e6"),
    )
    return fig


project_root = Path(__file__).parent


def _db_path() -> Path:
    return project_root / "data" / "patents_data.db"


def get_db_connection():
    path = _db_path()
    if not path.exists():
        st.error(f"Database not found at {path}")
        return None
    try:
        conn = sqlite3.connect(str(path), timeout=10)
        conn.row_factory = sqlite3.Row
        return conn
    except Exception as e:
        st.error(f"Database connection error: {e}")
        return None


@st.cache_data(ttl=1800)
def execute_query(query: str, params=None) -> pd.DataFrame:
    conn = get_db_connection()
    if conn is None:
        return pd.DataFrame()
    try:
        df = pd.read_sql_query(query, conn, params=params or [])
        return df
    except Exception as e:
        st.error(f"Query error: {e}")
        return pd.DataFrame()
    finally:
        try:
            conn.close()
        except Exception:
            pass


@st.cache_resource
def ensure_indexes():
    conn = get_db_connection()
    if conn is None:
        return
    try:
        conn.execute("CREATE INDEX IF NOT EXISTS idx_pi_inventor ON patent_inventors(inventor_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_pi_patent   ON patent_inventors(patent_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_pc_patent   ON patent_companies(patent_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_pc_company  ON patent_companies(company_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_p_year      ON patents(year)")
        conn.commit()
    except Exception:
        pass
    finally:
        conn.close()


ensure_indexes()


def compute_patent_weight(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        df["weight_score"] = pd.Series(dtype=float)
        return df
    year         = pd.to_numeric(df.get("year", 0), errors="coerce").fillna(0)
    min_y, max_y = year.min(), year.max()
    year_rec     = (year - min_y) / (max_y - min_y + 1.0)
    collab       = pd.to_numeric(df.get("collaboration_count", 0), errors="coerce").fillna(0)
    collab_s     = collab / (collab.max() + 1.0)
    complexity   = pd.to_numeric(df.get("complexity_score", 0), errors="coerce").fillna(0)
    complex_n    = complexity / (complexity.max() + 1.0)
    df["weight_score"] = (0.40 * year_rec + 0.30 * collab_s + 0.30 * complex_n).round(4)
    return df


@st.cache_data(ttl=3600)
def get_weight_points_for_inventor(limit: int = 2000) -> pd.DataFrame:
    q = """
    SELECT
        i.inventor_id,
        i.name                                                          AS inventor_name,
        COUNT(DISTINCT pi.patent_id)                                    AS patent_count,
        AVG(LENGTH(COALESCE(p.title,'')) + LENGTH(COALESCE(p.abstract,'')))
                                                                        AS avg_complexity_chars,
        COUNT(DISTINCT pc.company_id)                                   AS collaboration_count,
        AVG(CASE WHEN p.year > 0 THEN p.year ELSE NULL END)             AS avg_year
    FROM inventors i
    JOIN patent_inventors pi ON i.inventor_id = pi.inventor_id
    JOIN patents p            ON pi.patent_id  = p.patent_id
    LEFT JOIN patent_companies pc ON p.patent_id = pc.patent_id
    GROUP BY i.inventor_id, i.name
    HAVING COUNT(DISTINCT pi.patent_id) > 0
    ORDER BY patent_count DESC
    LIMIT ?
    """
    df = execute_query(q, (limit,))
    if df.empty:
        return df
    df["complexity_score"]    = pd.to_numeric(df["avg_complexity_chars"], errors="coerce").fillna(0)
    df["collaboration_count"] = pd.to_numeric(df["collaboration_count"],  errors="coerce").fillna(0)
    df["year"]                = pd.to_numeric(df["avg_year"],             errors="coerce").fillna(0)
    df = compute_patent_weight(df)
    return df[[
        "inventor_id", "inventor_name", "patent_count",
        "avg_complexity_chars", "collaboration_count", "weight_score",
    ]].rename(columns={"avg_complexity_chars": "complexity"})


def get_top_inventors_by_weight(n: int = 15) -> pd.DataFrame:
    d = get_weight_points_for_inventor()
    return d.nlargest(n, "weight_score") if not d.empty else d


def get_top_inventors_by_quantity(n: int = 15) -> pd.DataFrame:
    d = get_weight_points_for_inventor()
    return d.nlargest(n, "patent_count") if not d.empty else d


@st.cache_data(ttl=3600)
def get_inventor_list() -> pd.DataFrame:
    return execute_query(
        "SELECT inventor_id, name AS inventor_name FROM inventors ORDER BY name LIMIT 5000"
    )


@st.cache_data(ttl=1800)
def get_top_patents_for_inventor(inventor_id: str, top_n: int = 10) -> pd.DataFrame:
    q = """
    SELECT
        p.patent_id, p.title, p.year,
        LENGTH(COALESCE(p.title,'')) + LENGTH(COALESCE(p.abstract,''))  AS complexity_chars,
        COUNT(DISTINCT pi2.inventor_id)                                  AS inventor_count,
        COUNT(DISTINCT pc.company_id)                                    AS company_count
    FROM patents p
    JOIN patent_inventors pi   ON p.patent_id  = pi.patent_id
    LEFT JOIN patent_inventors pi2 ON p.patent_id = pi2.patent_id
    LEFT JOIN patent_companies pc  ON p.patent_id = pc.patent_id
    WHERE pi.inventor_id = ? AND p.year IS NOT NULL
    GROUP BY p.patent_id, p.title, p.year
    ORDER BY complexity_chars DESC
    LIMIT ?
    """
    df = execute_query(q, (inventor_id, top_n))
    if df.empty:
        return df
    df["complexity_score"]    = pd.to_numeric(df["complexity_chars"], errors="coerce").fillna(0)
    df["collaboration_count"] = pd.to_numeric(df["company_count"],    errors="coerce").fillna(0)
    df["year"]                = pd.to_numeric(df["year"],              errors="coerce").fillna(0)
    return compute_patent_weight(df)


@st.cache_data(ttl=3600)
def get_top_companies(limit: int = 50) -> pd.DataFrame:
    q = """
    SELECT
        c.company_id,
        c.name                                                              AS company_name,
        COUNT(DISTINCT pc.patent_id)                                        AS patent_count,
        AVG(p.year)                                                         AS avg_year,
        AVG(LENGTH(COALESCE(p.title,'')) + LENGTH(COALESCE(p.abstract,''))) AS avg_complexity_chars,
        COUNT(DISTINCT pi.inventor_id)                                      AS inventor_pool
    FROM companies c
    JOIN patent_companies pc ON c.company_id = pc.company_id
    JOIN patents p            ON pc.patent_id = p.patent_id
    LEFT JOIN patent_inventors pi ON p.patent_id = pi.patent_id
    WHERE p.year > 0
    GROUP BY c.company_id, c.name
    HAVING COUNT(DISTINCT pc.patent_id) > 0
    ORDER BY patent_count DESC
    LIMIT ?
    """
    df = execute_query(q, (limit,))
    if df.empty:
        return df
    min_y, max_y       = df["avg_year"].min(), df["avg_year"].max()
    df["year_recency"] = (df["avg_year"] - min_y) / (max_y - min_y + 1.0)
    cx = pd.to_numeric(df["avg_complexity_chars"], errors="coerce").fillna(0)
    df["complexity_norm"] = cx / (cx.max() + 1.0)
    co = pd.to_numeric(df["inventor_pool"], errors="coerce").fillna(0)
    df["collab_score"]    = co / (co.max() + 1.0)
    df["weight_score"]    = (
        0.40 * df["year_recency"] + 0.30 * df["collab_score"] + 0.30 * df["complexity_norm"]
    ).round(4)
    return df[["company_name", "patent_count", "weight_score", "inventor_pool"]]


@st.cache_data(ttl=3600)
def get_company_list() -> pd.DataFrame:
    return execute_query(
        "SELECT company_id, name AS company_name FROM companies ORDER BY name LIMIT 3000"
    )


@st.cache_data(ttl=1800)
def get_patents_for_company(company_id: str, top_n: int = 10) -> pd.DataFrame:
    q = """
    SELECT
        p.patent_id, p.title, p.year,
        LENGTH(COALESCE(p.title,'')) + LENGTH(COALESCE(p.abstract,'')) AS complexity_chars,
        COUNT(DISTINCT pi.inventor_id)                                  AS inventor_count,
        COUNT(DISTINCT pc2.company_id)                                  AS company_count
    FROM patents p
    JOIN patent_companies pc  ON p.patent_id = pc.patent_id
    LEFT JOIN patent_inventors pi  ON p.patent_id = pi.patent_id
    LEFT JOIN patent_companies pc2 ON p.patent_id = pc2.patent_id
    WHERE pc.company_id = ? AND p.year IS NOT NULL
    GROUP BY p.patent_id, p.title, p.year
    ORDER BY complexity_chars DESC
    LIMIT ?
    """
    df = execute_query(q, (company_id, top_n))
    if df.empty:
        return df
    df["complexity_score"]    = pd.to_numeric(df["complexity_chars"], errors="coerce").fillna(0)
    df["collaboration_count"] = pd.to_numeric(df["company_count"],    errors="coerce").fillna(0)
    df["year"]                = pd.to_numeric(df["year"],              errors="coerce").fillna(0)
    return compute_patent_weight(df)


@st.cache_data(ttl=3600)
def get_top_countries(limit: int = 50) -> pd.DataFrame:
    q = """
    SELECT
        COALESCE(l.country_name, i.country, 'Unknown') AS country,
        COUNT(DISTINCT pi.patent_id)                    AS patent_count,
        COUNT(DISTINCT i.inventor_id)                   AS inventor_count
    FROM inventors i
    JOIN patent_inventors pi ON i.inventor_id = pi.inventor_id
    LEFT JOIN locations l    ON i.country = l.location_id
    WHERE i.country IS NOT NULL AND i.country != ''
    GROUP BY COALESCE(l.country_name, i.country, 'Unknown')
    ORDER BY patent_count DESC
    LIMIT ?
    """
    return execute_query(q, (limit,))


@st.cache_data(ttl=3600)
def get_country_list() -> pd.DataFrame:
    q = """
    SELECT DISTINCT
        COALESCE(l.country_name, i.country) AS country_name,
        i.country                            AS country_id
    FROM inventors i
    LEFT JOIN locations l ON i.country = l.location_id
    WHERE i.country IS NOT NULL AND i.country != ''
    ORDER BY country_name
    LIMIT 200
    """
    return execute_query(q)


@st.cache_data(ttl=1800)
def get_patents_for_country(country_id: str, top_n: int = 10) -> pd.DataFrame:
    q = """
    SELECT
        p.patent_id, p.title, p.year,
        LENGTH(COALESCE(p.title,'')) + LENGTH(COALESCE(p.abstract,'')) AS complexity_chars,
        COUNT(DISTINCT pi2.inventor_id)                                 AS inventor_count,
        COUNT(DISTINCT pc.company_id)                                   AS company_count
    FROM patents p
    JOIN patent_inventors pi   ON p.patent_id   = pi.patent_id
    JOIN inventors i            ON pi.inventor_id = i.inventor_id
    LEFT JOIN patent_inventors pi2 ON p.patent_id = pi2.patent_id
    LEFT JOIN patent_companies pc  ON p.patent_id = pc.patent_id
    WHERE i.country = ? AND p.year IS NOT NULL
    GROUP BY p.patent_id, p.title, p.year
    ORDER BY complexity_chars DESC
    LIMIT ?
    """
    df = execute_query(q, (country_id, top_n))
    if df.empty:
        return df
    df["complexity_score"]    = pd.to_numeric(df["complexity_chars"], errors="coerce").fillna(0)
    df["collaboration_count"] = pd.to_numeric(df["company_count"],    errors="coerce").fillna(0)
    df["year"]                = pd.to_numeric(df["year"],              errors="coerce").fillna(0)
    return compute_patent_weight(df)


@st.cache_data(ttl=3600)
def get_patent_trends() -> pd.DataFrame:
    q = """
    SELECT year, COUNT(*) AS patent_count
    FROM patents
    WHERE year IS NOT NULL AND year > 0
    GROUP BY year ORDER BY year ASC
    """
    df = execute_query(q)
    return df.tail(50) if not df.empty and len(df) > 50 else df


@st.cache_data(ttl=3600)
def get_patent_complexity_trend() -> pd.DataFrame:
    q = """
    SELECT
        year,
        AVG(LENGTH(COALESCE(title,'')) + LENGTH(COALESCE(abstract,''))) AS avg_complexity
    FROM patents
    WHERE year IS NOT NULL AND year > 0
    GROUP BY year ORDER BY year ASC
    """
    df = execute_query(q)
    return df.tail(50) if not df.empty and len(df) > 50 else df


@st.cache_data(ttl=3600)
def get_collaboration_ratios() -> pd.DataFrame:
    q = """
    SELECT
        p.year,
        COUNT(DISTINCT pi.inventor_id) * 1.0 / COUNT(DISTINCT p.patent_id) AS inventors_per_patent,
        COUNT(DISTINCT pc.company_id)  * 1.0 / COUNT(DISTINCT p.patent_id) AS companies_per_patent
    FROM patents p
    LEFT JOIN patent_inventors pi ON p.patent_id = pi.patent_id
    LEFT JOIN patent_companies pc ON p.patent_id = pc.patent_id
    WHERE p.year IS NOT NULL AND p.year > 0
    GROUP BY p.year ORDER BY p.year ASC
    """
    df = execute_query(q)
    return df.tail(50) if not df.empty and len(df) > 50 else df


@st.cache_data(ttl=3600)
def get_company_innovation_timeline(limit: int = 30) -> pd.DataFrame:
    q = """
    SELECT
        c.name AS company_name,
        MIN(p.year)  AS first_year,
        MAX(p.year)  AS latest_year,
        COUNT(DISTINCT pc.patent_id) AS patent_count,
        AVG(LENGTH(COALESCE(p.title,'')) + LENGTH(COALESCE(p.abstract,''))) AS avg_complexity
    FROM companies c
    JOIN patent_companies pc ON c.company_id = pc.company_id
    JOIN patents p           ON pc.patent_id  = p.patent_id
    WHERE p.year IS NOT NULL AND p.year > 0
    GROUP BY c.company_id, c.name
    HAVING COUNT(DISTINCT pc.patent_id) >= 5
    ORDER BY patent_count DESC
    LIMIT ?
    """
    return execute_query(q, (limit,))


@st.cache_data(ttl=3600)
def get_country_ecosystem(limit: int = 30) -> pd.DataFrame:
    q = """
    SELECT
        COALESCE(l.country_name, i.country) AS country,
        COUNT(DISTINCT pi.patent_id)        AS total_patents,
        COUNT(DISTINCT i.inventor_id)       AS total_inventors,
        COUNT(DISTINCT pc.company_id)       AS org_involvement,
        AVG(LENGTH(COALESCE(p.title,'')) + LENGTH(COALESCE(p.abstract,''))) AS avg_complexity
    FROM inventors i
    JOIN patent_inventors pi ON i.inventor_id = pi.inventor_id
    JOIN patents p           ON pi.patent_id  = p.patent_id
    LEFT JOIN patent_companies pc ON p.patent_id = pc.patent_id
    LEFT JOIN locations l    ON i.country = l.location_id
    WHERE i.country IS NOT NULL AND i.country != ''
    GROUP BY COALESCE(l.country_name, i.country)
    ORDER BY total_patents DESC
    LIMIT ?
    """
    return execute_query(q, (limit,))


# ── Chart helpers ──────────────────────────────────────────────────────

def make_pie(df: pd.DataFrame, names_col: str, values_col: str,
             title: str, top_n: int = 8) -> go.Figure:
    """
    Donut chart. Shows the top top_n slices + Others.
    Key insight: pass in a pre-filtered top-N dataframe so named slices
    are a meaningful share. Others = everything outside that top-N.
    Named slices are pulled out and coloured vividly; Others is muted grey.
    """
    if df.empty:
        return go.Figure()

    df = df.copy().sort_values(values_col, ascending=False)
    top    = df.head(top_n)
    others = df.iloc[top_n:][values_col].sum()
    labels = list(top[names_col]) + (["Others"] if others > 0 else [])
    values = list(top[values_col]) + ([others]  if others > 0 else [])

    n_named = len(top)
    # Named slices pulled outward to emphasise them; Others stays flush
    pull = [0.06] * n_named + ([0.0] if others > 0 else [])

    # Vivid colours for named slices; muted grey for Others
    slice_colors = [PIE_COLORS[i % len(PIE_COLORS)] for i in range(n_named)]
    if others > 0:
        slice_colors.append("#2e2e3e")

    fig = go.Figure(go.Pie(
        labels=labels,
        values=values,
        pull=pull,
        hole=0.38,
        marker=dict(colors=slice_colors, line=dict(color="#0b0b0f", width=2)),
        textinfo="label+percent",
        textposition="outside",
        outsidetextfont=dict(color="#e6e6e6", size=12, family="Arial Black"),
        insidetextfont=dict(color="#ffffff", size=11),
        hovertemplate="<b>%{label}</b><br>Value: %{value:,.2f}<br>Share: %{percent}<extra></extra>",
        automargin=True,
        rotation=90,  # start from top so top slice is prominent
    ))

    fig.update_layout(
        height=560,
        template=DARK_TEMPLATE,
        paper_bgcolor=DARK_PAPER,
        title=dict(text=title, font=dict(color="#e6e6e6", size=13)),
        font=dict(color="#e6e6e6"),
        legend=dict(font=dict(color="#e6e6e6", size=10), bgcolor="rgba(0,0,0,0)"),
        margin=dict(t=60, b=60, l=60, r=60),
        showlegend=True,
    )
    return fig


def make_bar(df: pd.DataFrame, x_col: str, y_col: str,
             title: str, color_scale: str = "Reds") -> go.Figure:
    if df.empty:
        return go.Figure()
    fig = px.bar(df, x=x_col, y=y_col, color=y_col,
                 color_continuous_scale=color_scale, title=title)
    fig.update_layout(
        height=400, template=DARK_TEMPLATE,
        paper_bgcolor=DARK_PAPER, plot_bgcolor=DARK_BG,
        font=dict(color="#e6e6e6"), xaxis_tickangle=-45,
        showlegend=False, coloraxis_showscale=False,
    )
    return fig


def normalize_bubble_sizes(series: pd.Series, min_px: float = 10, max_px: float = 45) -> pd.Series:
    """Linearly scale a series into [min_px, max_px] pixel range."""
    lo, hi = series.min(), series.max()
    if hi == lo:
        return pd.Series([min_px + (max_px - min_px) / 2] * len(series), index=series.index)
    return (min_px + (max_px - min_px) * (series - lo) / (hi - lo)).round(1)


# ── Header ─────────────────────────────────────────────────────────────

st.markdown("<div class='header-title'>🎯 Patent Specialization Analytics</div>", unsafe_allow_html=True)
st.markdown(
    """
    <div class='info-box'>
    <b>What is Weight?</b><br/>
    A score from 0–1 measuring patent importance — <b>NOT</b> just a count.<br/><br/>
    🔧 Complexity (40%) &nbsp;•&nbsp; 🤝 Collaborations (30%) &nbsp;•&nbsp; ⏰ Recency (30%)
    </div>
    """,
    unsafe_allow_html=True,
)

tab_inventors, tab_companies, tab_countries, tab_trends = st.tabs([
    "📈 Inventors",
    "🏢 Companies",
    "🌍 Countries",
    "📅 Trends",
])

# ══════════════════════════════════════════════════
# TAB — INVENTORS
# ══════════════════════════════════════════════════
with tab_inventors:

    all_pts = get_weight_points_for_inventor()
    topw    = get_top_inventors_by_weight(15)
    topq    = get_top_inventors_by_quantity(15)

    st.markdown("<div class='subheader-title'>Overview: Weight vs Quantity</div>", unsafe_allow_html=True)
    st.caption("Top 50 inventors by weight score — X = patent count · Y = weight score · bubble size = complexity · color = collaborations")

    if all_pts.empty:
        st.warning("No inventor data returned from the database.")
    else:
        # FIX: Top 50 by weight only — dramatically reduces clutter
        scatter_df = all_pts.nlargest(50, "weight_score").copy()
        scatter_df["bubble_size"] = normalize_bubble_sizes(scatter_df["complexity"], 10, 40)

        fig = px.scatter(
            scatter_df,
            x="patent_count",
            y="weight_score",
            size="bubble_size",
            color="collaboration_count",
            hover_name="inventor_name",
            hover_data={
                "patent_count": True,
                "weight_score": True,
                "collaboration_count": True,
                "bubble_size": False,
            },
            color_continuous_scale="Viridis",
            size_max=40,
            title="Inventor Profile: Patent Count vs Weight Score (Top 50 by Weight)",
            labels={
                "patent_count":        "Number of Patents",
                "weight_score":        "Weight Score",
                "collaboration_count": "Collaborations",
            },
        )
        fig.update_traces(marker=dict(opacity=0.82, line=dict(width=0.5, color="#0b0b0f")))
        fig.update_layout(
            xaxis_title="Number of Patents  |  Bubble Size = Complexity | Color = Collaborations",
        )
        dark_layout(fig, height=480)
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("<div class='subheader-title'>Top 15 Inventors — Bar Charts</div>", unsafe_allow_html=True)
        bc1, bc2 = st.columns(2)
        with bc1:
            if not topw.empty:
                st.plotly_chart(
                    make_bar(topw.sort_values("weight_score"),
                             "inventor_name", "weight_score",
                             "Top 15 by Weight Score", "YlGn"),
                    use_container_width=True,
                )
        with bc2:
            if not topq.empty:
                st.plotly_chart(
                    make_bar(topq.sort_values("patent_count"),
                             "inventor_name", "patent_count",
                             "Top 15 by Patent Count", "Reds"),
                    use_container_width=True,
                )

        st.markdown("<div class='subheader-title'>Inventor Share — Pie Charts</div>", unsafe_allow_html=True)
        st.caption("Among top 50 inventors — named slices are top 8, Others = remaining 42")
        top50_qty    = all_pts.nlargest(50, "patent_count")
        top50_weight = all_pts.nlargest(50, "weight_score")
        pc1, pc2 = st.columns(2)
        with pc1:
            st.plotly_chart(
                make_pie(top50_qty, "inventor_name", "patent_count",
                         "Top Inventors by Quantity (+ Others)"),
                use_container_width=True,
            )
        with pc2:
            st.plotly_chart(
                make_pie(top50_weight, "inventor_name", "weight_score",
                         "Top Inventors by Weight (+ Others)"),
                use_container_width=True,
            )

        st.markdown("<div class='subheader-title'>Top 15 Inventor Tables</div>", unsafe_allow_html=True)
        t1, t2 = st.columns(2)
        with t1:
            st.markdown("**🎯 By Weight**")
            st.dataframe(
                topw[["inventor_name", "patent_count", "weight_score", "collaboration_count"]],
                use_container_width=True, hide_index=True,
            )
        with t2:
            st.markdown("**📈 By Quantity**")
            st.dataframe(
                topq[["inventor_name", "patent_count", "weight_score", "collaboration_count"]],
                use_container_width=True, hide_index=True,
            )

        st.markdown(
            """
            <div class='info-box' style='margin-top:16px'>
            <b>How to read the scatter:</b>&nbsp;
            Top-Right = prolific AND important &nbsp;·&nbsp;
            Top-Left = selective but high quality &nbsp;·&nbsp;
            Bottom-Right = volume over quality &nbsp;·&nbsp;
            Bottom-Left = limited impact
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("---")
    st.markdown("<div class='subheader-title'>🔍 Search & Drill Down</div>", unsafe_allow_html=True)

    inv_df = get_inventor_list()
    if inv_df.empty:
        st.warning("Inventor list is empty.")
    else:
        inv_search   = st.text_input("Filter by name…", placeholder="e.g., Bartley K. Andre", key="inv_search")
        inv_filtered = inv_df
        if inv_search.strip():
            inv_filtered = inv_df[inv_df["inventor_name"].str.contains(
                re.escape(inv_search.strip()), case=False, na=False)]

        inv_options = inv_filtered["inventor_name"].head(2000).tolist()
        if not inv_options:
            st.warning("No inventors match your search.")
        else:
            inv_selected = st.selectbox("Select an inventor:", inv_options, key="inv_select")
            inv_row = inv_df[inv_df["inventor_name"] == inv_selected].head(1)
            inv_id  = str(inv_row["inventor_id"].iloc[0]) if not inv_row.empty else None

            if inv_id:
                detail = get_top_patents_for_inventor(inv_id, 10)
                if detail.empty:
                    st.warning("No patents found for this inventor.")
                else:
                    st.markdown(
                        f"<div class='subheader-title'>📋 Top 10 Patents — {inv_selected}</div>",
                        unsafe_allow_html=True,
                    )
                    st.dataframe(
                        detail[["patent_id", "title", "year", "complexity_chars",
                                "inventor_count", "company_count", "weight_score"]]
                        .rename(columns={
                            "inventor_count": "inventors_on_patent",
                            "company_count":  "companies_on_patent",
                        }),
                        use_container_width=True, hide_index=True,
                    )
                    st.markdown(
                        "<div class='info-box'>Weight = Recency (40%) + Collaboration (30%) + Complexity (30%) per patent.</div>",
                        unsafe_allow_html=True,
                    )


# ══════════════════════════════════════════════════
# TAB — COMPANIES
# ══════════════════════════════════════════════════
with tab_companies:

    comp_all    = get_top_companies(50)
    comp_top15w = comp_all.nlargest(15, "weight_score") if not comp_all.empty else comp_all
    comp_top15q = comp_all.nlargest(15, "patent_count") if not comp_all.empty else comp_all

    if comp_all.empty:
        st.warning("No company data available.")
    else:
        st.markdown("<div class='subheader-title'>Top 15 Companies — Bar Charts</div>", unsafe_allow_html=True)
        cb1, cb2 = st.columns(2)
        with cb1:
            st.plotly_chart(
                make_bar(comp_top15w.sort_values("weight_score"),
                         "company_name", "weight_score",
                         "Top 15 by Weight Score", "Blues"),
                use_container_width=True,
            )
        with cb2:
            st.plotly_chart(
                make_bar(comp_top15q.sort_values("patent_count"),
                         "company_name", "patent_count",
                         "Top 15 by Patent Count", "Reds"),
                use_container_width=True,
            )

        st.markdown("<div class='subheader-title'>Company Share — Pie Charts</div>", unsafe_allow_html=True)
        cp1, cp2 = st.columns(2)
        with cp1:
            st.plotly_chart(
                make_pie(comp_all, "company_name", "patent_count",
                         "Top Companies by Quantity (+ Others)"),
                use_container_width=True,
            )
        with cp2:
            st.plotly_chart(
                make_pie(comp_all, "company_name", "weight_score",
                         "Top Companies by Weight (+ Others)"),
                use_container_width=True,
            )

        st.markdown("<div class='subheader-title'>🏭 Company Innovation Timeline</div>", unsafe_allow_html=True)
        st.caption("Top 20 companies — bubble size = patent count · color = avg complexity")
        timeline = get_company_innovation_timeline(30)
        if not timeline.empty:
            # FIX: Top 20, normalised bubble sizes
            timeline = timeline.nlargest(20, "patent_count").copy()
            timeline["bubble_size"] = normalize_bubble_sizes(timeline["patent_count"], 10, 45)

            fig = px.scatter(
                timeline,
                x="first_year",
                y="latest_year",
                size="bubble_size",
                color="avg_complexity",
                hover_name="company_name",
                hover_data={"patent_count": True, "avg_complexity": ":.0f", "bubble_size": False},
                color_continuous_scale="Reds",
                size_max=45,
                title="Company Innovation Timeline (Top 20)",
                labels={
                    "first_year":     "First Patent Year",
                    "latest_year":    "Latest Patent Year",
                    "avg_complexity": "Avg Complexity",
                    "patent_count":   "Patent Count",
                },
            )
            fig.update_traces(marker=dict(opacity=0.82, line=dict(width=0.5, color="#0b0b0f")))
            dark_layout(fig, height=480)
            fig.update_layout(
                xaxis_title="First Patent Year  |  Bubble Size = Patent Count | Color = Complexity",
                yaxis_title="Latest Patent Year",
            )
            st.plotly_chart(fig, use_container_width=True)

        st.markdown("<div class='subheader-title'>Top 15 by Weight — Table</div>", unsafe_allow_html=True)
        st.dataframe(comp_top15w.reset_index(drop=True), use_container_width=True, hide_index=True)

    st.markdown("---")
    st.markdown("<div class='subheader-title'>🔍 Search & Drill Down</div>", unsafe_allow_html=True)

    comp_list = get_company_list()
    if comp_list.empty:
        st.warning("Company list is empty.")
    else:
        comp_search   = st.text_input("Filter by company name…", placeholder="e.g., Samsung", key="comp_search")
        comp_filtered = comp_list
        if comp_search.strip():
            comp_filtered = comp_list[comp_list["company_name"].str.contains(
                re.escape(comp_search.strip()), case=False, na=False)]

        comp_options = comp_filtered["company_name"].head(1000).tolist()
        if not comp_options:
            st.warning("No companies match your search.")
        else:
            comp_selected = st.selectbox("Select a company:", comp_options, key="comp_select")
            comp_row = comp_list[comp_list["company_name"] == comp_selected].head(1)
            comp_id  = str(comp_row["company_id"].iloc[0]) if not comp_row.empty else None

            if comp_id:
                comp_detail = get_patents_for_company(comp_id, 10)
                if comp_detail.empty:
                    st.warning("No patents found for this company.")
                else:
                    st.markdown(
                        f"<div class='subheader-title'>📋 Top 10 Patents — {comp_selected}</div>",
                        unsafe_allow_html=True,
                    )
                    st.dataframe(
                        comp_detail[["patent_id", "title", "year", "complexity_chars",
                                     "inventor_count", "company_count", "weight_score"]]
                        .rename(columns={
                            "inventor_count": "inventors_on_patent",
                            "company_count":  "co_assignees",
                        }),
                        use_container_width=True, hide_index=True,
                    )
                    st.markdown(
                        "<div class='info-box'>Weight = Recency (40%) + Collaboration (30%) + Complexity (30%) per patent.</div>",
                        unsafe_allow_html=True,
                    )


# ══════════════════════════════════════════════════
# TAB — COUNTRIES
# ══════════════════════════════════════════════════
with tab_countries:

    ctry_all = get_top_countries(50)

    if ctry_all.empty:
        st.warning("No country data available.")
    else:
        ctry_all = ctry_all.copy()
        raw_w = ctry_all["patent_count"] * ctry_all["inventor_count"]
        ctry_all["weight_score"] = (raw_w / raw_w.max()).round(4)

        ctry_top15q = ctry_all.nlargest(15, "patent_count")
        ctry_top15w = ctry_all.nlargest(15, "weight_score")

        st.markdown("<div class='subheader-title'>Top 15 Countries — Bar Charts</div>", unsafe_allow_html=True)
        crb1, crb2 = st.columns(2)
        with crb1:
            st.plotly_chart(
                make_bar(ctry_top15q.sort_values("patent_count"),
                         "country", "patent_count",
                         "Top 15 by Patent Count", "Reds"),
                use_container_width=True,
            )
        with crb2:
            st.plotly_chart(
                make_bar(ctry_top15w.sort_values("weight_score"),
                         "country", "weight_score",
                         "Top 15 by Weight Score", "Blues"),
                use_container_width=True,
            )

        st.markdown("<div class='subheader-title'>Country Share — Pie Charts</div>", unsafe_allow_html=True)
        crp1, crp2 = st.columns(2)
        with crp1:
            st.plotly_chart(
                make_pie(ctry_all, "country", "patent_count",
                         "Top Countries by Quantity (+ Others)"),
                use_container_width=True,
            )
        with crp2:
            st.plotly_chart(
                make_pie(ctry_all, "country", "weight_score",
                         "Top Countries by Weight (+ Others)"),
                use_container_width=True,
            )

        st.markdown("<div class='subheader-title'>🌐 Country Innovation Ecosystem</div>", unsafe_allow_html=True)
        st.caption("Top 20 countries — bubble size = org involvement · color = avg complexity")
        eco = get_country_ecosystem(30)
        if not eco.empty:
            # FIX: Top 20, normalised bubble sizes
            eco = eco.nlargest(20, "total_patents").copy()
            eco["bubble_size"] = normalize_bubble_sizes(eco["org_involvement"], 10, 55)

            fig = px.scatter(
                eco,
                x="total_inventors",
                y="total_patents",
                size="bubble_size",
                color="avg_complexity",
                hover_name="country",
                hover_data={
                    "total_inventors": True,
                    "total_patents": True,
                    "org_involvement": True,
                    "avg_complexity": ":.0f",
                    "bubble_size": False,
                },
                color_continuous_scale="Greens",
                size_max=55,
                title="Country Innovation Ecosystem (Top 20)",
                labels={
                    "total_inventors": "Total Inventors",
                    "total_patents":   "Total Patents",
                    "org_involvement": "Org Involvement",
                    "avg_complexity":  "Avg Complexity",
                },
            )
            fig.update_traces(marker=dict(opacity=0.82, line=dict(width=0.5, color="#0b0b0f")))
            dark_layout(fig, height=480)
            fig.update_layout(
                xaxis_title="Total Inventors  |  Bubble Size = Org Involvement | Color = Complexity",
                yaxis_title="Total Patents",
            )
            st.plotly_chart(fig, use_container_width=True)

        st.markdown("<div class='subheader-title'>Top 15 Countries — Table</div>", unsafe_allow_html=True)
        st.dataframe(
            ctry_top15q[["country", "patent_count", "inventor_count", "weight_score"]].reset_index(drop=True),
            use_container_width=True, hide_index=True,
        )

    st.markdown("---")
    st.markdown("<div class='subheader-title'>🔍 Search & Drill Down</div>", unsafe_allow_html=True)

    ctry_list = get_country_list()
    if ctry_list.empty:
        st.warning("Country list is empty.")
    else:
        ctry_search   = st.text_input("Filter by country…", placeholder="e.g., Japan", key="ctry_search")
        ctry_filtered = ctry_list
        if ctry_search.strip():
            ctry_filtered = ctry_list[ctry_list["country_name"].str.contains(
                re.escape(ctry_search.strip()), case=False, na=False)]

        ctry_options = ctry_filtered["country_name"].head(200).tolist()
        if not ctry_options:
            st.warning("No countries match your search.")
        else:
            ctry_selected = st.selectbox("Select a country:", ctry_options, key="ctry_select")
            ctry_row = ctry_list[ctry_list["country_name"] == ctry_selected].head(1)
            ctry_id  = str(ctry_row["country_id"].iloc[0]) if not ctry_row.empty else None

            if ctry_id:
                ctry_detail = get_patents_for_country(ctry_id, 10)
                if ctry_detail.empty:
                    st.warning("No patents found for this country.")
                else:
                    st.markdown(
                        f"<div class='subheader-title'>📋 Top 10 Patents — {ctry_selected}</div>",
                        unsafe_allow_html=True,
                    )
                    st.dataframe(
                        ctry_detail[["patent_id", "title", "year", "complexity_chars",
                                     "inventor_count", "company_count", "weight_score"]]
                        .rename(columns={
                            "inventor_count": "inventors_on_patent",
                            "company_count":  "companies_on_patent",
                        }),
                        use_container_width=True, hide_index=True,
                    )
                    st.markdown(
                        "<div class='info-box'>Weight = Recency (40%) + Collaboration (30%) + Complexity (30%) per patent.</div>",
                        unsafe_allow_html=True,
                    )


# ══════════════════════════════════════════════════
# TAB — TRENDS
# ══════════════════════════════════════════════════
with tab_trends:

    st.markdown("<div class='subheader-title'>📈 Patents Filed Per Year</div>", unsafe_allow_html=True)
    trends = get_patent_trends()
    if trends.empty:
        st.warning("No trend data available.")
    else:
        fig = px.bar(
            trends, x="year", y="patent_count",
            color="patent_count", color_continuous_scale="Plasma",
            title="Patents Filed Per Year",
        )
        dark_layout(fig, height=420)
        fig.update_layout(coloraxis_showscale=True, xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("<div class='subheader-title'>📊 Complexity & Collaboration Over Time</div>", unsafe_allow_html=True)
    tr1, tr2 = st.columns(2)

    with tr1:
        complexity = get_patent_complexity_trend()
        if not complexity.empty:
            fig = px.line(complexity, x="year", y="avg_complexity",
                          markers=True, title="Patent Complexity Trend")
            fig.update_traces(line_color="#4da3ff", marker_color="#4da3ff")
            dark_layout(fig, height=400)
            fig.update_layout(xaxis_tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)

    with tr2:
        collab_df = get_collaboration_ratios()
        if not collab_df.empty:
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=collab_df["year"], y=collab_df["inventors_per_patent"],
                mode="lines+markers", name="Inventors per Patent",
                line=dict(color="#57d38c"), marker=dict(color="#57d38c"),
            ))
            fig.add_trace(go.Scatter(
                x=collab_df["year"], y=collab_df["companies_per_patent"],
                mode="lines+markers", name="Companies per Patent",
                line=dict(color="#ffb020"), marker=dict(color="#ffb020"),
            ))
            fig.update_layout(
                height=400, template=DARK_TEMPLATE,
                paper_bgcolor=DARK_PAPER, plot_bgcolor=DARK_BG,
                font=dict(color="#e6e6e6"),
                title="Collaboration Ratios Over Time",
                yaxis_title="Ratio", xaxis_title="Year",
                xaxis_tickangle=-45,
            )
            st.plotly_chart(fig, use_container_width=True)