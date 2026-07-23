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

    except Exception as e:
        st.error(f"❌ Error loading file: {e}")
else:
    st.info("👆 Upload a CSV or Excel file to get started.")
