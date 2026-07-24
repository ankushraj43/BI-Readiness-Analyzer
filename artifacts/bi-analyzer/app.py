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
st.title("📊 BI Readiness Analyzer")
st.markdown("Upload a CSV or Excel file to assess your data's readiness for Business Intelligence.")

# --- Gemini Client (lazy init) ---
def get_gemini_client():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY environment variable is not set.")
    return genai.Client(api_key=api_key)


# --- Step 3: Profiling, Validation, Cleansing Functions ---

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
            issues.append({"column": col, "type": "Type Mismatch",
                            "detail": f"'{col}' looks numeric but is stored as text"})

    for col in df.columns:
        if 'date' in col.lower():
            parsed = pd.to_datetime(df[col], errors='coerce')
            fail_rate = parsed.isna().mean()
            if 0 < fail_rate < 1:
                issues.append({"column": col, "type": "Inconsistent Date Format",
                                "detail": f"{round(fail_rate*100,1)}% of values in '{col}' failed to parse"})

    dup_count = df.duplicated().sum()
    if dup_count > 0:
        issues.append({"column": "ALL", "type": "Duplicate Rows",
                        "detail": f"{dup_count} fully duplicate rows found"})

    for col in df.columns:
        if col.lower().endswith('id') or col.lower() == 'id':
            if df[col].duplicated().sum() > 0:
                issues.append({"column": col, "type": "Duplicate Identifier",
                                "detail": f"'{col}' looks like an ID column but has duplicates"})

    for col in df.select_dtypes(include='object').columns:
        unique_ratio = df[col].nunique() / len(df)
        if unique_ratio > 0.95:
            issues.append({"column": col, "type": "High Cardinality",
                            "detail": f"'{col}' has {df[col].nunique()} unique values — likely an identifier"})
    return issues


def generate_cleansing_suggestions(df, issues, profile):
    suggestions = []
    for col, pct in profile['missing'].items():
        if pct > 0:
            if pct < 5:
                action = f"Impute with median/mode ({pct}% missing — low risk)"
            elif pct < 30:
                action = f"Impute carefully or flag as 'Unknown' ({pct}% missing — moderate risk)"
            else:
                action = f"Consider dropping this column ({pct}% missing — high risk)"
            suggestions.append({"column": col, "issue": "Missing Data", "action": action})

    for issue in issues:
        if issue["type"] == "Type Mismatch":
            suggestions.append({"column": issue["column"], "issue": issue["type"],
                                 "action": f"Convert '{issue['column']}' using pd.to_numeric()"})
        elif issue["type"] == "Inconsistent Date Format":
            suggestions.append({"column": issue["column"], "issue": issue["type"],
                                 "action": "Standardize date format with an explicit format string"})
        elif issue["type"] == "Duplicate Rows":
            suggestions.append({"column": "ALL", "issue": issue["type"],
                                 "action": "Remove with df.drop_duplicates()"})
        elif issue["type"] == "Duplicate Identifier":
            suggestions.append({"column": issue["column"], "issue": issue["type"],
                                 "action": f"Investigate why '{issue['column']}' has duplicates"})
        elif issue["type"] == "High Cardinality":
            suggestions.append({"column": issue["column"], "issue": issue["type"],
                                 "action": f"Treat '{issue['column']}' as a key, not a dashboard filter"})
    return suggestions


# --- Step 4: Chart Recommendation Engine + Gemini Report ---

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


# --- Step 6: PDF Export ---

def generate_pdf_report(findings_text):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    pdf.cell(200, 10, txt="BI Readiness Report", ln=True, align='C')
    pdf.multi_cell(0, 10, txt=f"\n{findings_text}")
    return pdf.output(dest='S').encode('latin1')


# --- File Upload ---
uploaded_file = st.file_uploader(
    "Upload your data file",
    type=["csv", "xlsx", "xls"],
    help="Supported formats: CSV, Excel (.xlsx, .xls)"
)

if uploaded_file is not None:
    try:
        file_ext = uploaded_file.name.rsplit(".", 1)[-1].lower()
        if file_ext == "csv":
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file, engine="openpyxl")

        st.success(f"✅ File **{uploaded_file.name}** loaded successfully!")

        # --- Summary Stats ---
        st.subheader("📋 Dataset Overview")
        col1, col2, col3 = st.columns(3)
        col1.metric("Rows", f"{df.shape[0]:,}")
        col2.metric("Columns", f"{df.shape[1]:,}")
        col3.metric("Total Cells", f"{df.shape[0] * df.shape[1]:,}")

        # --- Data Preview ---
        st.subheader("🔍 Data Preview")
        preview_rows = st.slider("Rows to preview", min_value=5, max_value=min(100, df.shape[0]), value=10)
        st.dataframe(df.head(preview_rows), use_container_width=True)

        # --- Step 3: Profiling, Validation, Cleansing ---
        profile, corr_matrix = profile_dataframe(df)
        issues = validate_dataframe(df)
        suggestions = generate_cleansing_suggestions(df, issues, profile)

        st.subheader("⚠️ Data Validation Issues")
        if issues:
            st.table(pd.DataFrame(issues))
        else:
            st.success("No major issues found!")

        st.subheader("🧹 Cleansing Suggestions")
        if suggestions:
            st.table(pd.DataFrame(suggestions))
        else:
            st.info("No cleansing needed.")

        # --- Chart Insights ---
        st.subheader("📊 Insight Charts")
        classification = classify_columns(df)
        chart_recs = recommend_charts(df, classification)
        numeric_cols = [c for c, t in classification.items() if t == 'numeric']
        categorical_cols = [c for c, t in classification.items() if t == 'categorical']
        datetime_cols = [c for c, t in classification.items() if t == 'datetime']

        # 1. Missing Data Bar
        st.markdown("#### 🔴 Missing Data by Column")
        missing_pct = (df.isnull().mean() * 100).round(1).reset_index()
        missing_pct.columns = ['Column', 'Missing %']
        missing_pct = missing_pct[missing_pct['Missing %'] > 0]
        if not missing_pct.empty:
            fig = px.bar(missing_pct.sort_values('Missing %', ascending=False),
                         x='Column', y='Missing %', color='Missing %',
                         color_continuous_scale='Reds',
                         title='Missing Data % by Column')
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.success("✅ No missing data — dataset is complete.")

        # 2. Correlation Heatmap
        if len(numeric_cols) >= 2:
            st.markdown("#### 🔗 Correlation Heatmap")
            corr = df[numeric_cols].corr().round(2)
            fig = px.imshow(corr, text_auto=True, color_continuous_scale='RdBu_r',
                            zmin=-1, zmax=1, aspect='auto',
                            title='Numeric Column Correlations (−1 = inverse, +1 = strong positive)')
            st.plotly_chart(fig, use_container_width=True)

        # 3. Distributions (Histogram + Box marginal)
        if numeric_cols:
            st.markdown("#### 📐 Value Distributions")
            cols_to_show = numeric_cols[:4]
            grid = st.columns(2)
            for i, col in enumerate(cols_to_show):
                fig = px.histogram(df, x=col, nbins=40, marginal='box',
                                   title=f'Distribution — {col}',
                                   color_discrete_sequence=['#636EFA'])
                fig.update_layout(bargap=0.05)
                grid[i % 2].plotly_chart(fig, use_container_width=True)

        # 4. Monthly Trend (multi-metric)
        if datetime_cols and numeric_cols:
            st.markdown("#### 📅 Monthly Trends")
            date_col = datetime_cols[0]
            metrics = numeric_cols[:3]
            tmp = df[[date_col] + metrics].copy()
            tmp[date_col] = pd.to_datetime(tmp[date_col], errors='coerce')
            tmp = tmp.dropna(subset=[date_col]).set_index(date_col)
            tmp = tmp.resample('ME').sum().reset_index()
            tmp[date_col] = tmp[date_col].dt.strftime('%Y-%m')
            fig = px.line(tmp, x=date_col, y=metrics,
                          title='Monthly Trend by Metric', markers=True)
            st.plotly_chart(fig, use_container_width=True)

            # 5. Month-over-Month % Change
            if len(tmp) > 1:
                st.markdown("#### 📈 Month-over-Month % Change")
                mom = tmp.set_index(date_col)[metrics[0]].pct_change().mul(100).round(1).reset_index()
                mom.columns = [date_col, 'MoM %']
                fig = px.bar(mom.dropna(), x=date_col, y='MoM %',
                             color='MoM %', color_continuous_scale='RdYlGn',
                             title=f'MoM % Change — {metrics[0]}')
                fig.add_hline(y=0, line_dash='dash', line_color='grey')
                st.plotly_chart(fig, use_container_width=True)

        # 6. Pareto Analysis
        if categorical_cols and numeric_cols:
            st.markdown("#### 🏆 Pareto Analysis (80/20 Rule)")
            cat_col, num_col = categorical_cols[0], numeric_cols[0]
            pareto = (df.groupby(cat_col)[num_col].sum()
                        .sort_values(ascending=False).head(15).reset_index())
            pareto['Cumulative %'] = (pareto[num_col].cumsum() /
                                      pareto[num_col].sum() * 100).round(1)
            fig = go.Figure()
            fig.add_bar(x=pareto[cat_col], y=pareto[num_col],
                        name=num_col, marker_color='#636EFA')
            fig.add_scatter(x=pareto[cat_col], y=pareto['Cumulative %'],
                            name='Cumulative %', yaxis='y2',
                            line=dict(color='crimson', width=2),
                            marker=dict(size=6))
            fig.add_hline(y=80, line_dash='dot', line_color='orange',
                          annotation_text='80%', yref='y2')
            fig.update_layout(
                title=f'Pareto: {num_col} by {cat_col}',
                yaxis2=dict(overlaying='y', side='right',
                            range=[0, 110], ticksuffix='%'),
                legend=dict(x=0.7, y=0.95)
            )
            st.plotly_chart(fig, use_container_width=True)

        # 7. Box Plot by Category
        if categorical_cols and numeric_cols:
            st.markdown("#### 📦 Distribution by Category")
            cat_col = categorical_cols[0]
            top_cats = df[cat_col].value_counts().head(10).index
            filtered = df[df[cat_col].isin(top_cats)]
            fig = px.box(filtered, x=cat_col, y=numeric_cols[0],
                         color=cat_col, points='outliers',
                         title=f'{numeric_cols[0]} spread by {cat_col}')
            st.plotly_chart(fig, use_container_width=True)

        # 8. Scatter Matrix
        if len(numeric_cols) >= 3:
            st.markdown("#### 🔍 Scatter Matrix — Numeric Relationships")
            dims = numeric_cols[:4]
            color_col = categorical_cols[0] if categorical_cols else None
            plot_df = df.copy()
            if color_col:
                top_cats = df[color_col].value_counts().head(8).index
                plot_df = plot_df[plot_df[color_col].isin(top_cats)]
            fig = px.scatter_matrix(plot_df, dimensions=dims, color=color_col,
                                    title='Scatter Matrix — spot clusters & correlations')
            fig.update_traces(diagonal_visible=False)
            st.plotly_chart(fig, use_container_width=True)

        # 9. Stacked Bar Breakdown
        if len(categorical_cols) >= 2 and numeric_cols:
            st.markdown("#### 🧱 Stacked Breakdown")
            cat1, cat2, num = categorical_cols[0], categorical_cols[1], numeric_cols[0]
            top1 = df[cat1].value_counts().head(8).index
            top2 = df[cat2].value_counts().head(8).index
            stacked = (df[df[cat1].isin(top1) & df[cat2].isin(top2)]
                       .groupby([cat1, cat2])[num].sum().reset_index())
            fig = px.bar(stacked, x=cat1, y=num, color=cat2, barmode='stack',
                         title=f'{num} by {cat1}, stacked by {cat2}')
            st.plotly_chart(fig, use_container_width=True)

        st.divider()

        # --- Step 4: Gemini BI Readiness Report ---
        if st.button("Generate BI Readiness Report"):
            with st.spinner("Assessing BI readiness..."):
                report = generate_bi_readiness_report(profile, issues, suggestions, chart_recs)
                st.session_state['report'] = report
                st.subheader("📋 BI Readiness Report")
                st.markdown(report)

        # --- Step 6: PDF Export ---
        if 'report' in st.session_state:
            if st.button("Download PDF Report"):
                pdf_bytes = generate_pdf_report(st.session_state['report'])
                st.download_button("Download", data=pdf_bytes, file_name="bi_readiness_report.pdf")

    except Exception as e:
        st.error(f"❌ Error loading file: {e}")
else:
    st.info("👆 Upload a CSV or Excel file to get started.")