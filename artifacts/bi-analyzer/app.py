import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import io

st.set_page_config(
    page_title="BI Readiness Analyzer",
    page_icon="📊",
    layout="wide"
)
st.title("📊 BI Readiness Analyzer")
st.markdown("Upload a CSV or Excel file to assess your data's readiness for Business Intelligence.")

# --- Analysis Functions (added for Step 3) ---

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

        # --- Step 3: Profiling, Validation, Cleansing (added) ---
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

    except Exception as e:
        st.error(f"❌ Error loading file: {e}")
else:
    st.info("👆 Upload a CSV or Excel file to get started.")