#  & "C:\Users\onyxs\AppData\Local\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.12_qbz5n2kfra8p0\python.exe" -m pip install plotly  

import streamlit as st
import pandas as pd
from src.utils import load_msi_data
from src.tab_analysis import render_analysis_tab
from src.tab_trends import render_trends_tab
from src.tab_radar import render_radar_tab

# 1. Page Configuration
st.set_page_config(page_title="Supply Chain Agentic System", layout="wide")
st.title("Supply Chain Demo: Supplier Scoring Agent")

# 2. Load the Data
@st.cache_data
def load_data():
    return pd.read_csv("supplier_timeseries_data.csv")

df = load_data()

# 3. Model Selection Dropdown
model_options = {
    "LM Studio (Mistral - Port 1234)": "http://localhost:1234/v1/chat/completions",
    "Ollama (Llama 3 - Port 11434)": "http://localhost:11434/api/generate"
}

st.sidebar.header("System Configuration")
selected_model_name = st.sidebar.selectbox("Select LLM/Server:", list(model_options.keys()))
selected_model_url = model_options[selected_model_name]


# 5. Dashboard Layout (Tabs)
tab1, tab2, tab3 = st.tabs(["Single Supplier Analysis", "Comparison & Trends", "Category Comparison"])

# --- Tab 1: Single Supplier Analysis ---
with tab1:
    render_analysis_tab(df, selected_model_url)

# --- Tab 2: Comparison & Trend Analysis ---
with tab2:
    render_trends_tab(df, selected_model_url)

# --- TAB 3: Category Comparison (Radar) ---
with tab3:
    render_radar_tab(df)