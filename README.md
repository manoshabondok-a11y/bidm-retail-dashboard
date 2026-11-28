# 📊 Executive Retail BI Dashboard

An interactive business-intelligence dashboard built with **Streamlit** and **Plotly** to explore retail sales, profit, discount impact, and performance across regions, categories, and customer segments.

🔗 **Live demo:** https://bidm-retail-dashboard-nambcegxtexfbxhtm2kaf7.streamlit.app

## Features
- **4 Sidebar Filters:** Order date range, Region, Category, and Customer segment (with empty-state handling).
- **5 KPI Cards:** Total Sales, Total Profit, Profit Margin %, Orders, and Avg Order Value with period-over-period comparisons.
- **4 Interactive Plotly Charts:** Monthly sales & profit trend, sales vs. profit by category, discount vs. margin scatter, and Category > Sub-category treemap drilldown.
- **Automated Insight Callout:** Dynamically updates key takeaways based on active filters.
- **CSV Export & Data Preview:** Download filtered records directly from the app.

## Dataset
- `data/retail_sales.csv` — Real retail sales dataset (**Sample Superstore** from Kaggle) loaded via a cloud-safe relative path and cached with `@st.cache_data`.

## Run locally

python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
