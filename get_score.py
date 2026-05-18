#  & "C:\Users\onyxs\AppData\Local\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.12_qbz5n2kfra8p0\python.exe" -m pip install plotly  

import streamlit as st
import pandas as pd
import base64
from src.utils import load_msi_data
from src.tab_analysis import render_analysis_tab
from src.tab_trends import render_trends_tab
from src.tab_supplier_selection import render_supplier_selection_story

st.set_page_config(page_title="MSI Supplier Demo", layout="wide")
# 1. Add this CSS at the top of your script (or in your existing style block)
st.markdown("""
    <style>
    /* Force columns to align their items to the center vertically */
    [data-testid="column"] {
        display: flex;
        flex-direction: column;
        justify-content: center;
    }
    /* Specifically target the image container to prevent top-padding */
    [data-testid="stImage"] {
        margin-top: auto;
        margin-bottom: auto;
    }
    
    /* Target the image itself inside that container and clip it to a circle */
    [data-testid="stImage"] img {
        clip-path: circle(35% at 50% 50%);
        object-fit: contain;
    }
    </style>
    """, unsafe_allow_html=True)

# 2. Use a container to keep the header logic isolated
header_container = st.container()

with header_container:
    # A 4:1 ratio is usually the sweet spot for a long title + logo
    col_title, col_logo = st.columns([4, 1])

    with col_title:
        # Use st.markdown with a custom h2 tag for even tighter vertical control
        st.markdown("<h2 style='margin:0;'>Supply Chain Demo: Supplier Scoring Agent</h2>", unsafe_allow_html=True)

    with col_logo:
        # Now use the encoded SVG as the image source
        st.image('msi_logo.png', width=100)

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


# --- get_score.py ---

# 1. Sidebar Control Center
st.sidebar.header("Global Controls")

# Supplier Selection
selected_supplier = st.sidebar.selectbox(
    "Select Supplier to Analyze", 
    sorted(df["supplier_name"].unique())
)

# Automatically find the category for that supplier
current_category = df[df["supplier_name"] == selected_supplier]["category"].iloc[0]

# Display the category in the sidebar so the user sees the context
st.sidebar.info(f"**Category:** {current_category}")

# Model URL (also good to keep in the sidebar)
# selected_model_url = st.sidebar.text_input("Model Endpoint", value="http://localhost:11434/api/generate")

# 2. Pass these into your Tabs
tab1, tab2, tab3 = st.tabs(["Category Comparison", "Performance Trends", "Single Supplier Deep-Dive"])

with tab1:
    # STEP 1: The Macro Sourcing Story & Radar Footprint
    render_supplier_selection_story(df, current_category)

with tab2:
    # STEP 2: The Trajectory, Moving Regressions & Shaded Horizon
    render_trends_tab(df, selected_supplier, selected_model_url)

with tab3:
    # STEP 3: The Micro Drill-Down, Historical Tables & Incident Log
    render_analysis_tab(df, selected_supplier, selected_model_url)