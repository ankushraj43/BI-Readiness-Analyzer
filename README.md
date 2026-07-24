# 📊 BI Readiness Analyzer

An AI-powered data readiness tool that helps analysts prepare raw CSV/Excel data for dashboarding in **Tableau** or **Power BI**. Upload a dataset and instantly get data profiling, validation checks, cleansing recommendations, chart/KPI suggestions with live visual previews, and an AI-generated BI Readiness Report — all in one place.

**🔗 Live Demo:** [bi-readiness-analyzer.ankushraj43.replit.app](https://bi-readiness-analyzer--ankushraj43.replit.app/)

---

## 💡 Why This Project

Before any dataset is dashboard-ready, an analyst typically spends significant time manually checking for missing values, inconsistent formats, duplicates, and figuring out which charts and KPIs actually make sense for the data. This tool automates that first-pass assessment — the same kind of work a BI analyst does before opening Tableau or Power BI — and adds an AI layer that explains the findings in plain English.

---

## ✨ Features

- **📁 Flexible Upload** — Accepts both CSV and Excel (`.xlsx`, `.xls`) files
- **📋 Dataset Overview** — Row count, column count, total cells, adjustable data preview
- **⚠️ Data Validation** — Flags type mismatches, inconsistent date formats, duplicate rows, duplicate identifiers, and high-cardinality columns
- **🧹 Cleansing Suggestions** — Specific, risk-rated recommendations for handling missing data and quality issues (not just "missing values exist" — actual guidance like "impute with median, low risk")
- **📊 KPI & Chart Recommendations** — Automatically classifies columns (numeric, categorical, datetime, identifier) and suggests appropriate chart types with **live rendered examples** using your actual data
- **🤖 AI-Generated BI Readiness Report** — Powered by Google's Gemini API, produces a readiness score out of 10, top priority fixes, and guidance on what the data is suited to visualize in Tableau/Power BI
- **📄 PDF Export** — Download the full readiness report for sharing with stakeholders

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Frontend / App | [Streamlit](https://streamlit.io/) |
| Data Processing | pandas, NumPy |
| Visualization | Plotly |
| AI / Insights | Google Gemini API (`google-genai`) |
| File Handling | openpyxl (Excel support) |
| Report Export | fpdf2 |
| Hosting | Replit |

---

## 🚀 Setup Instructions

### Prerequisites
- Python 3.8 or newer
- A free [Google Gemini API key](https://aistudio.google.com/) (no credit card required)

### 1. Clone the repository
```bash
git clone https://github.com/ankushraj43/BI-Readiness-Analyzer.git
cd BI-Readiness-Analyzer
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Add your Gemini API key
Create a `.env` file or set an environment variable:
```bash
export GEMINI_API_KEY="your-api-key-here"
```
(On Replit, this is set instead via the **Secrets** panel — no `.env` file needed.)

### 4. Run the app
```bash
streamlit run app.py
```

The app will open in your browser, typically at `http://localhost:8501`.

### 5. Try it out
Upload any CSV or Excel file to see the full analysis — data overview, validation issues, cleansing suggestions, chart recommendations, and the AI-generated readiness report.

---

## 📂 Project Structure

```
BI-Readiness-Analyzer/
├── app.py              # Main Streamlit application
├── requirements.txt    # Python dependencies
├── .streamlit/         # Streamlit configuration
└── README.md           # This file
```

---

## 🔮 Possible Future Enhancements

- Support for connecting directly to SQL databases (not just file upload)
- Automated dbt/Snowflake schema suggestions based on uploaded data
- Multi-file comparison (e.g. comparing schema drift across monthly extracts)
- User authentication for saved report history

---

## 👤 Author

Built by **Ankush Raj** — BI/Data Analyst with a background in Tableau, Power BI, SQL, Snowflake, and dbt.

📎 [LinkedIn](https://www.linkedin.com/in/ankush-raj-897420144/) &nbsp;|&nbsp; 📧 [Email](mailto:ankushraj43@gmail.com)

---