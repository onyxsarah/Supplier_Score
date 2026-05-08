#  & "C:\Users\onyxs\AppData\Local\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.12_qbz5n2kfra8p0\python.exe" -m pip install plotly  

import streamlit as st
import pandas as pd
import base64
from src.utils import load_msi_data
from src.tab_analysis import render_analysis_tab
from src.tab_trends import render_trends_tab
from src.tab_radar import render_radar_tab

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
    </style>
    """, unsafe_allow_html=True)

# 2. Use a container to keep the header logic isolated
header_container = st.container()

# 1. Prepare the SVG string
svg_code = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100">
  <circle cx="50" cy="50" r="48" fill="#001529"/>
  <path d="M24,67 
           C24,67 26,33 41,33 
           C46,33 50,42 50,42 
           C50,42 54,33 59,33 
           C74,33 76,67 76,67 
           L66,67 
           C66,67 64,45 59,45 
           C55,45 50,55 50,55 
           L50,55 
           C50,55 45,45 41,45 
           C36,45 34,67 34,67 
           Z" fill="white"/>
</svg>
"""

"""
<svg width="300" height="300" viewBox="0 0 300 300" xmlns="http://www.w3.org/2000/svg">
  <circle cx="150" cy="150" r="145" fill="black" />

  <path
    d="
      M 95 230
      Q 120 140 150 65
      Q 180 140 205 230
      L 185 230
      Q 170 170 150 130
      Q 130 170 115 230
      Z
    "
    fill="white"
  />

  <polygon
    points="138,135 150,170 162,135"
    fill="black"
  />
</svg>
"""

# 2. Convert to Base64
b64_svg = base64.b64encode(svg_code.encode()).decode()
logo_url = f"data:image/svg+xml;base64,{b64_svg}"

with header_container:
    # A 4:1 ratio is usually the sweet spot for a long title + logo
    col_title, col_logo = st.columns([4, 1])

    with col_title:
        # Use st.markdown with a custom h2 tag for even tighter vertical control
        st.markdown("<h2 style='margin:0;'>Supply Chain Demo: Supplier Scoring Agent</h2>", unsafe_allow_html=True)

    with col_logo:
        # Now use the encoded SVG as the image source
        st.image(logo_url, width=100)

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
    df["supplier_name"].unique()
)

# Automatically find the category for that supplier
current_category = df[df["supplier_name"] == selected_supplier]["category"].iloc[0]

# Display the category in the sidebar so the user sees the context
st.sidebar.info(f"**Category:** {current_category}")

# Model URL (also good to keep in the sidebar)
# selected_model_url = st.sidebar.text_input("Model Endpoint", value="http://localhost:11434/api/generate")

# 2. Pass these into your Tabs
tab1, tab2, tab3 = st.tabs(["Single Supplier", "Trends", "Category Comparison"])

with tab1:
    # Pass the globally selected supplier
    render_analysis_tab(df, selected_supplier, selected_model_url)

with tab2:
    # Pass the globally selected supplier
    render_trends_tab(df, selected_supplier, selected_model_url)

with tab3:
    # Pass the category associated with that supplier
    render_radar_tab(df, current_category)