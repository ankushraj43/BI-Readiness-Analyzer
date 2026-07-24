import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import io
import os
from google import genai
from fpdf import FPDF

st.set_page_config(
    page_title="BI Readiness Analyzer",
    page_icon="📊",
    layout="wide"
)

# ── Global CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

/* Base */
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

/* App background */
.stApp { background: #0b0f1a; color: #e2e8f0; }

/* Sidebar */
[data-testid="stSidebar"] { background: #111827; }

/* Hide default header decoration */
[data-testid="stHeader"] { background: transparent; }

/* Top hero */
.hero {
    background: linear-gradient(135deg, #1e1b4b 0%, #0f172a 50%, #0b1120 100%);
    border: 1px solid #2d2f6e;
    border-radius: 16px;
    padding: 36px 40px 32px;
    margin-bottom: 28px;
}
.hero h1 {
    font-size: 2.2rem;
    font-weight: 700;
    background: linear-gradient(90deg, #818cf8, #60a5fa, #34d399);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin: 0 0 8px 0;
}
.hero p { color: #94a3b8; font-size: 1rem; margin: 0; }

/* Upload zone */
[data-testid="stFileUploader"] {
    background: #111827;
    border: 2px dashed #374151;
    border-radius: 12px;
    padding: 12px;
    transition: border-color 0.2s;
}
[data-testid="stFileUploader"]:hover { border-color: #6366f1; }

/* Metric cards */
.metric-grid { display: flex; gap: 16px; margin: 20px 0; }
.metric-card {
    flex: 1;
    background: linear-gradient(135deg, #1e293b, #0f172a);
    border: 1px solid #1e40af33;
    border-radius: 14px;
    padding: 22px 24px;
    position: relative;
    overflow: hidden;
}
.metric-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    border-radius: 14px 14px 0 0;
}
.metric-card.blue::before  { background: linear-gradient(90deg, #6366f1, #818cf8); }
.metric-card.teal::before  { background: linear-gradient(90deg, #14b8a6, #34d399); }
.metric-card.amber::before { background: linear-gradient(90deg, #f59e0b, #fb923c); }
.metric-icon { font-size: 1.6rem; margin-bottom: 8px; }
.metric-value {
    font-size: 2rem;
    font-weight: 700;
    color: #f1f5f9;
    line-height: 1;
    margin-bottom: 4px;
}
.metric-label { font-size: 0.8rem; color: #64748b; text-transform: uppercase; letter-spacing: 0.08em; }

/* Section headers */
.section-header {
    display: flex;
    align-items: center;
    gap: 10px;
    margin: 36px 0 16px;
    padding-bottom: 10px;
    border-bottom: 1px solid #1e293b;
}
.section-header .icon {
    width: 36px; height: 36px;
    background: linear-gradient(135deg, #6366f1, #818cf8);
    border-radius: 8px;
    display: flex; align-items: center; justify-content: center;
    font-size: 1rem;
}
.section-header h2 {
    font-size: 1.15rem;
    font-weight: 600;
    color: #e2e8f0;
    margin: 0;
}
.section-header .badge {
    margin-left: auto;
    background: #1e293b;
    color: #94a3b8;
    font-size: 0.72rem;
    padding: 3px 10px;
    border-radius: 20px;
    border: 1px solid #334155;
}

/* Chart subsection labels */
.chart-label {
    font-size: 0.78rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: #6366f1;
    margin: 28px 0 6px;
}

/* Custom tables */
.styled-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.85rem;
    border-radius: 10px;
    overflow: hidden;
    margin: 8px 0 16px;
}
.styled-table thead tr {
    background: #1e293b;
    color: #94a3b8;
    text-transform: uppercase;
    font-size: 0.72rem;
    letter-spacing: 0.08em;
}
.styled-table th, .styled-table td {
    padding: 10px 16px;
    text-align: left;
}
.styled-table tbody tr {
    background: #0f172a;
    border-bottom: 1px solid #1e293b;
    color: #cbd5e1;
}
.styled-table tbody tr:hover { background: #1e293b; }
.badge-error   { background:#450a0a; color:#fca5a5; padding:2px 8px; border-radius:4px; font-size:0.75rem; }
.badge-warning { background:#431407; color:#fdba74; padding:2px 8px; border-radius:4px; font-size:0.75rem; }
.badge-info    { background:#0c1a4e; color:#93c5fd; padding:2px 8px; border-radius:4px; font-size:0.75rem; }

/* Success / info overrides */
[data-testid="stAlert"] { border-radius: 10px; }

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, #6366f1, #4f46e5);
    color: white;
    border: none;
    border-radius: 10px;
    padding: 10px 28px;
    font-weight: 600;
    font-size: 0.9rem;
    font-family: 'Inter', sans-serif;
    transition: opacity 0.2s, transform 0.1s;
    cursor: pointer;
}
.stButton > button:hover { opacity: 0.88; transform: translateY(-1px); }
.stButton > button:active { transform: translateY(0); }

/* Slider */
[data-testid="stSlider"] > div { color: #6366f1; }

/* Dataframe */
[data-testid="stDataFrame"] {
    border: 1px solid #1e293b;
    border-radius: 10px;
    overflow: hidden;
}

/* Divider */
hr { border-color: #1e293b !important; margin: 32px 0 !important; }

/* Report output */
.report-box {
    background: #0f172a;
    border: 1px solid #1e40af44;
    border-left: 4px solid #6366f1;
    border-radius: 10px;
    padding: 24px 28px;
    color: #cbd5e1;
    line-height: 1.7;
    font-size: 0.92rem;
    white-space: pre-wrap;
}

/* Success upload banner */
.upload-success {
    background: linear-gradient(90deg, #064e3b22, #0f172a);
    border: 1px solid #059669;
    border-radius: 10px;
    padding: 12px 20px;
    color: #34d399;
    font-weight: 500;
    margin: 12px 0;
}
</style>
""", unsafe_allow_html=True)

# ── Plotly dark template ───────────────────────────────────────────────────────
PLOT_TEMPLATE = "plotly_dark"
PLOT_LAYOUT = dict(
    paper_bgcolor="#111827",
    plot_bgcolor="#111827",
    font=dict(family="Inter", color="#94a3b8", size=12),
    title_font=dict(family="Inter", color="#e2e8f0", size=14),
    margin=dict(t=48, b=32, l=16, r=16),
    colorway=["#6366f1","#34d399","#f59e0b","#f87171","#60a5fa","#a78bfa","#fb923c"],
    xaxis=dict(gridcolor="#1e293b", linecolor="#334155", tickcolor="#334155"),
    yaxis=dict(gridcolor="#1e293b", linecolor="#334155", tickcolor="#334155"),
    legend=dict(bgcolor="#0f172a", bordercolor="#1e293b", borderwidth=1),
)

def styled_fig(fig):
    fig.update_layout(template=PLOT_TEMPLATE, **PLOT_LAYOUT)
    return fig

# ── Helpers ────────────────────────────────────────────────────────────────────
def section(icon, title, badge=None):
    badge_html = f'<span class="badge">{badge}</span>' if badge else ""
    st.markdown(f"""
    <div class="section-header">
        <div class="icon">{icon}</div>
        <h2>{title}</h2>
        {badge_html}
    </div>""", unsafe_allow_html=True)

def chart_label(text):
    st.markdown(f'<div class="chart-label">{text}</div>', unsafe_allow_html=True)

def render_table(df_table, badge_col=None):
    badge_types = {"Type Mismatch":"error","Duplicate Rows":"error",
                   "Duplicate Identifier":"error","Inconsistent Date Format":"warning",
                   "High Cardinality":"info","Missing Data":"warning"}
    rows = ""
    for _, row in df_table.iterrows():
        cells = ""
        for col, val in row.items():
            if col == badge_col and val in badge_types:
                cls = badge_types[val]
                cells += f'<td><span class="badge-{cls}">{val}</span></td>'
            else:
                cells += f"<td>{val}</td>"
        rows += f"<tr>{cells}</tr>"
    headers = "".join(f"<th>{c}</th>" for c in df_table.columns)
    st.markdown(
        f'<table class="styled-table"><thead><tr>{headers}</tr></thead><tbody>{rows}</tbody></table>',
        unsafe_allow_html=True
    )

# ── Gemini client ──────────────────────────────────────────────────────────────
def get_gemini_client():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY environment variable is not set.")
    return genai.Client(api_key=api_key)

# ── Analysis functions ─────────────────────────────────────────────────────────
def profile_dataframe(df):
    profile = {}
    profile['dtypes'] = df.dtypes.astype(str).to_dict()
    profile['missing'] = (df.isnull().sum() / len(df) * 100).round(2).to_dict()
    numeric_df = df.select_dtypes(include='number')
    profile['summary_stats'] = numeric_df.describe().to_dict()
    outliers = {}
    for col in numeric_df.columns:
        Q1, Q3 = numeric_df[col].quantile(0.25), numeric_df[col].quantile(0.75)
        IQR = Q3 - Q1
        lower, upper = Q1 - 1.5 * IQR, Q3 + 1.5 * IQR
        outliers[col] = int(((numeric_df[col] < lower) | (numeric_df[col] > upper)).sum())
    profile['outliers'] = outliers
    corr = numeric_df.corr()
    strong_corr = {}
    for i in corr.columns:
        for j in corr.columns:
            if i != j and abs(corr.loc[i, j]) > 0.5:
                pair = tuple(sorted([i, j]))
                strong_corr[pair] = round(corr.loc[i, j], 2)
    profile['strong_correlations'] = strong_corr
    return profile, corr


def validate_dataframe(df):
    issues = []
    for col in df.select_dtypes(include='object').columns:
        sample = df[col].dropna().astype(str).head(50)
        numeric_like = sample.str.replace('.', '', regex=False).str.replace('-', '', regex=False).str.isnumeric().mean()
        if numeric_like > 0.8:
            issues.append({"Column": col, "Type": "Type Mismatch",
                            "Detail": f"'{col}' looks numeric but is stored as text"})
    for col in df.columns:
        if 'date' in col.lower():
            parsed = pd.to_datetime(df[col], errors='coerce')
            fail_rate = parsed.isna().mean()
            if 0 < fail_rate < 1:
                issues.append({"Column": col, "Type": "Inconsistent Date Format",
                                "Detail": f"{round(fail_rate*100,1)}% of values failed to parse"})
    dup_count = df.duplicated().sum()
    if dup_count > 0:
        issues.append({"Column": "ALL", "Type": "Duplicate Rows",
                        "Detail": f"{dup_count} fully duplicate rows found"})
    for col in df.columns:
        if col.lower().endswith('id') or col.lower() == 'id':
            if df[col].duplicated().sum() > 0:
                issues.append({"Column": col, "Type": "Duplicate Identifier",
                                "Detail": f"'{col}' looks like an ID but has duplicates"})
    for col in df.select_dtypes(include='object').columns:
        if df[col].nunique() / len(df) > 0.95:
            issues.append({"Column": col, "Type": "High Cardinality",
                            "Detail": f"'{col}' has {df[col].nunique()} unique values — likely a key"})
    return issues


def generate_cleansing_suggestions(df, issues, profile):
    suggestions = []
    for col, pct in profile['missing'].items():
        if pct > 0:
            if pct < 5:
                action = f"Impute with median/mode ({pct}% missing — low risk)"
            elif pct < 30:
                action = f"Impute carefully or flag 'Unknown' ({pct}% missing — moderate)"
            else:
                action = f"Consider dropping column ({pct}% missing — high risk)"
            suggestions.append({"Column": col, "Issue": "Missing Data", "Recommended Action": action})
    for issue in issues:
        t = issue["Type"]
        col = issue["Column"]
        if t == "Type Mismatch":
            suggestions.append({"Column": col, "Issue": t, "Recommended Action": f"Convert using pd.to_numeric()"})
        elif t == "Inconsistent Date Format":
            suggestions.append({"Column": col, "Issue": t, "Recommended Action": "Standardize with an explicit format string"})
        elif t == "Duplicate Rows":
            suggestions.append({"Column": "ALL", "Issue": t, "Recommended Action": "Remove with df.drop_duplicates()"})
        elif t == "Duplicate Identifier":
            suggestions.append({"Column": col, "Issue": t, "Recommended Action": f"Investigate why '{col}' has duplicates"})
        elif t == "High Cardinality":
            suggestions.append({"Column": col, "Issue": t, "Recommended Action": f"Treat as a key, not a dashboard filter"})
    return suggestions


def classify_columns(df):
    classification = {}
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]) or 'date' in col.lower():
            classification[col] = 'datetime'
        elif pd.api.types.is_numeric_dtype(df[col]):
            classification[col] = 'numeric'
        elif df[col].nunique() / len(df) > 0.9:
            classification[col] = 'identifier'
        else:
            classification[col] = 'categorical'
    return classification


def recommend_charts(df, classification):
    recommendations = []
    numeric_cols = [c for c, t in classification.items() if t == 'numeric']
    categorical_cols = [c for c, t in classification.items() if t == 'categorical']
    datetime_cols = [c for c, t in classification.items() if t == 'datetime']
    if datetime_cols and numeric_cols:
        recommendations.append({"kpi": f"{numeric_cols[0]} Trend Over Time", "chart": "Line Chart",
                                 "why": "Shows performance trends over time", "x": datetime_cols[0], "y": numeric_cols[0]})
    if categorical_cols and numeric_cols:
        recommendations.append({"kpi": f"Total {numeric_cols[0]} by {categorical_cols[0]}", "chart": "Bar Chart",
                                 "why": "Compares totals across categories", "x": categorical_cols[0], "y": numeric_cols[0]})
    if len(numeric_cols) >= 2:
        recommendations.append({"kpi": f"{numeric_cols[0]} vs {numeric_cols[1]}", "chart": "Scatter Plot",
                                 "why": "Reveals correlation between two metrics", "x": numeric_cols[0], "y": numeric_cols[1]})
    if categorical_cols:
        recommendations.append({"kpi": f"Share by {categorical_cols[0]}", "chart": "Pie/Treemap",
                                 "why": "Shows composition/proportion", "x": categorical_cols[0], "y": None})
    return recommendations


def generate_bi_readiness_report(profile, issues, suggestions, chart_recs):
    context = f"""
    Data quality issues: {issues}
    Cleansing suggestions: {suggestions}
    Recommended KPIs/charts: {[r['kpi'] + ' (' + r['chart'] + ')' for r in chart_recs]}
    Missing data: {profile['missing']}
    """
    response = get_gemini_client().models.generate_content(
        model="gemini-flash-latest",
        contents=f"""You are a senior BI consultant. Based on this analysis, write:
        1. A BI Readiness Score out of 10 with justification
        2. Top 3 priority fixes before building dashboards
        3. What this data is well-suited to visualize in Tableau/Power BI
        Be specific and concise.\n\n{context}"""
    )
    return response.text


def generate_pdf_report(findings_text):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    pdf.cell(200, 10, txt="BI Readiness Report", ln=True, align='C')
    pdf.multi_cell(0, 10, txt=f"\n{findings_text}")
    return pdf.output(dest='S').encode('latin1')


# ══════════════════════════════════════════════════════════════════════════════
#  HERO
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<div class="hero">
  <h1>📊 BI Readiness Analyzer</h1>
  <p>Upload a CSV or Excel file to audit your data quality, explore key patterns,
     and generate an AI-powered readiness report for Tableau or Power BI.</p>
</div>
""", unsafe_allow_html=True)

# ── File upload ────────────────────────────────────────────────────────────────
uploaded_file = st.file_uploader(
    "Upload your data file",
    type=["csv", "xlsx", "xls"],
    help="Supported formats: CSV, Excel (.xlsx, .xls) · Max 200 MB"
)

if uploaded_file is not None:
    try:
        file_ext = uploaded_file.name.rsplit(".", 1)[-1].lower()
        df = pd.read_csv(uploaded_file) if file_ext == "csv" else pd.read_excel(uploaded_file, engine="openpyxl")

        st.markdown(
            f'<div class="upload-success">✅ &nbsp;<strong>{uploaded_file.name}</strong> loaded — '
            f'{df.shape[0]:,} rows × {df.shape[1]} columns</div>',
            unsafe_allow_html=True
        )

        # ── Dataset Overview ───────────────────────────────────────────────────
        section("📋", "Dataset Overview")
        completeness = round((1 - df.isnull().mean().mean()) * 100, 1)
        st.markdown(f"""
        <div class="metric-grid">
          <div class="metric-card blue">
            <div class="metric-icon">📄</div>
            <div class="metric-value">{df.shape[0]:,}</div>
            <div class="metric-label">Total Rows</div>
          </div>
          <div class="metric-card teal">
            <div class="metric-icon">🗂️</div>
            <div class="metric-value">{df.shape[1]}</div>
            <div class="metric-label">Columns</div>
          </div>
          <div class="metric-card amber">
            <div class="metric-icon">✅</div>
            <div class="metric-value">{completeness}%</div>
            <div class="metric-label">Data Completeness</div>
          </div>
        </div>
        """, unsafe_allow_html=True)

        # ── Data Preview ───────────────────────────────────────────────────────
        section("🔍", "Data Preview")
        preview_rows = st.slider("Rows to preview", min_value=5, max_value=min(100, df.shape[0]), value=10)
        st.dataframe(df.head(preview_rows), use_container_width=True)

        # ── Profiling ──────────────────────────────────────────────────────────
        profile, corr_matrix = profile_dataframe(df)
        issues = validate_dataframe(df)
        suggestions = generate_cleansing_suggestions(df, issues, profile)

        section("⚠️", "Data Validation Issues", badge=f"{len(issues)} found" if issues else "Clean")
        if issues:
            render_table(pd.DataFrame(issues), badge_col="Type")
        else:
            st.success("No validation issues detected — your dataset looks clean!")

        section("🧹", "Cleansing Suggestions", badge=f"{len(suggestions)} actions" if suggestions else "None")
        if suggestions:
            render_table(pd.DataFrame(suggestions), badge_col="Issue")
        else:
            st.info("No cleansing actions needed.")

        # ── Insight Charts ─────────────────────────────────────────────────────
        section("📊", "Insight Charts")
        classification = classify_columns(df)
        chart_recs = recommend_charts(df, classification)
        numeric_cols    = [c for c, t in classification.items() if t == 'numeric']
        categorical_cols = [c for c, t in classification.items() if t == 'categorical']
        datetime_cols   = [c for c, t in classification.items() if t == 'datetime']

        # 1. Missing data bar
        chart_label("Missing Data by Column")
        missing_pct = (df.isnull().mean() * 100).round(1).reset_index()
        missing_pct.columns = ['Column', 'Missing %']
        missing_pct = missing_pct[missing_pct['Missing %'] > 0]
        if not missing_pct.empty:
            fig = px.bar(missing_pct.sort_values('Missing %', ascending=False),
                         x='Column', y='Missing %', color='Missing %',
                         color_continuous_scale=[[0,"#1e3a5f"],[0.5,"#f59e0b"],[1,"#ef4444"]],
                         title='Missing Data % by Column')
            st.plotly_chart(styled_fig(fig), use_container_width=True)
        else:
            st.success("✅ No missing data — dataset is 100% complete.")

        # 2. Correlation heatmap
        if len(numeric_cols) >= 2:
            chart_label("Correlation Heatmap")
            corr = df[numeric_cols].corr().round(2)
            fig = px.imshow(corr, text_auto=True,
                            color_continuous_scale=[[0,"#ef4444"],[0.5,"#1e293b"],[1,"#6366f1"]],
                            zmin=-1, zmax=1, aspect='auto',
                            title='Numeric Column Correlations  (−1 inverse · 0 none · +1 strong positive)')
            st.plotly_chart(styled_fig(fig), use_container_width=True)

        # 3. Distributions
        if numeric_cols:
            chart_label("Value Distributions")
            grid = st.columns(2)
            for i, col in enumerate(numeric_cols[:4]):
                fig = px.histogram(df, x=col, nbins=40, marginal='box',
                                   title=f'Distribution — {col}',
                                   color_discrete_sequence=["#6366f1"])
                fig.update_layout(bargap=0.05)
                grid[i % 2].plotly_chart(styled_fig(fig), use_container_width=True)

        # 4. Monthly trend + MoM
        if datetime_cols and numeric_cols:
            date_col = datetime_cols[0]
            metrics  = numeric_cols[:3]
            tmp = df[[date_col] + metrics].copy()
            tmp[date_col] = pd.to_datetime(tmp[date_col], errors='coerce')
            tmp = tmp.dropna(subset=[date_col]).set_index(date_col)
            tmp = tmp.resample('ME').sum().reset_index()
            tmp[date_col] = tmp[date_col].dt.strftime('%Y-%m')

            chart_label("Monthly Trends")
            fig = px.line(tmp, x=date_col, y=metrics,
                          title='Monthly Trend by Metric', markers=True)
            st.plotly_chart(styled_fig(fig), use_container_width=True)

            if len(tmp) > 1:
                chart_label("Month-over-Month % Change")
                mom = tmp.set_index(date_col)[metrics[0]].pct_change().mul(100).round(1).reset_index()
                mom.columns = [date_col, 'MoM %']
                fig = px.bar(mom.dropna(), x=date_col, y='MoM %',
                             color='MoM %',
                             color_continuous_scale=[[0,"#ef4444"],[0.5,"#f59e0b"],[1,"#34d399"]],
                             title=f'MoM % Change — {metrics[0]}')
                fig.add_hline(y=0, line_dash='dash', line_color='#475569')
                st.plotly_chart(styled_fig(fig), use_container_width=True)

        # 5. Pareto
        if categorical_cols and numeric_cols:
            chart_label("Pareto Analysis — 80/20 Rule")
            cat_col, num_col = categorical_cols[0], numeric_cols[0]
            pareto = (df.groupby(cat_col)[num_col].sum()
                        .sort_values(ascending=False).head(15).reset_index())
            pareto['Cumulative %'] = (pareto[num_col].cumsum() / pareto[num_col].sum() * 100).round(1)
            fig = go.Figure()
            fig.add_bar(x=pareto[cat_col], y=pareto[num_col],
                        name=num_col, marker_color='#6366f1', marker_line_width=0)
            fig.add_scatter(x=pareto[cat_col], y=pareto['Cumulative %'],
                            name='Cumulative %', yaxis='y2',
                            line=dict(color='#34d399', width=2), marker=dict(size=6))
            fig.add_hline(y=80, line_dash='dot', line_color='#f59e0b',
                          annotation_text='80%', yref='y2',
                          annotation_font_color='#f59e0b')
            fig.update_layout(
                title=f'Pareto: {num_col} by {cat_col}',
                yaxis2=dict(overlaying='y', side='right', range=[0, 110],
                            ticksuffix='%', gridcolor='#1e293b'),
                legend=dict(x=0.65, y=0.95)
            )
            st.plotly_chart(styled_fig(fig), use_container_width=True)

        # 6. Box plot
        if categorical_cols and numeric_cols:
            chart_label("Distribution by Category")
            cat_col  = categorical_cols[0]
            top_cats = df[cat_col].value_counts().head(10).index
            filtered = df[df[cat_col].isin(top_cats)]
            fig = px.box(filtered, x=cat_col, y=numeric_cols[0],
                         color=cat_col, points='outliers',
                         title=f'{numeric_cols[0]} spread by {cat_col}')
            st.plotly_chart(styled_fig(fig), use_container_width=True)

        # 7. Scatter matrix
        if len(numeric_cols) >= 3:
            chart_label("Scatter Matrix — Numeric Relationships")
            dims     = numeric_cols[:4]
            color_col = categorical_cols[0] if categorical_cols else None
            plot_df  = df.copy()
            if color_col:
                top_cats = df[color_col].value_counts().head(8).index
                plot_df  = plot_df[plot_df[color_col].isin(top_cats)]
            fig = px.scatter_matrix(plot_df, dimensions=dims, color=color_col,
                                    title='Scatter Matrix — spot clusters & correlations')
            fig.update_traces(diagonal_visible=False, marker_size=3)
            st.plotly_chart(styled_fig(fig), use_container_width=True)

        # 8. Stacked bar
        if len(categorical_cols) >= 2 and numeric_cols:
            chart_label("Stacked Breakdown")
            cat1, cat2, num = categorical_cols[0], categorical_cols[1], numeric_cols[0]
            top1 = df[cat1].value_counts().head(8).index
            top2 = df[cat2].value_counts().head(8).index
            stacked = (df[df[cat1].isin(top1) & df[cat2].isin(top2)]
                       .groupby([cat1, cat2])[num].sum().reset_index())
            fig = px.bar(stacked, x=cat1, y=num, color=cat2, barmode='stack',
                         title=f'{num} by {cat1}, stacked by {cat2}')
            st.plotly_chart(styled_fig(fig), use_container_width=True)

        st.divider()

        # ── Gemini BI Report ───────────────────────────────────────────────────
        section("🤖", "AI-Powered BI Readiness Report")
        if st.button("✨ Generate BI Readiness Report"):
            with st.spinner("Consulting Gemini AI..."):
                try:
                    report = generate_bi_readiness_report(profile, issues, suggestions, chart_recs)
                    st.session_state['report'] = report
                except Exception as e:
                    st.error(f"Gemini error: {e}")

        if 'report' in st.session_state:
            st.markdown(
                f'<div class="report-box">{st.session_state["report"]}</div>',
                unsafe_allow_html=True
            )
            st.markdown("<br>", unsafe_allow_html=True)
            pdf_bytes = generate_pdf_report(st.session_state['report'])
            st.download_button(
                label="📄 Download PDF Report",
                data=pdf_bytes,
                file_name="bi_readiness_report.pdf",
                mime="application/pdf"
            )

    except Exception as e:
        st.error(f"❌ Error loading file: {e}")

else:
    st.markdown("""
    <div style="text-align:center; padding: 60px 20px; color: #475569;">
        <div style="font-size:3rem; margin-bottom:16px;">⬆️</div>
        <div style="font-size:1.1rem; font-weight:600; color:#64748b; margin-bottom:8px;">
            Drop your file above to get started
        </div>
        <div style="font-size:0.85rem; color:#334155;">
            Supports CSV · XLSX · XLS &nbsp;·&nbsp; Up to 200 MB
        </div>
    </div>
    """, unsafe_allow_html=True)
