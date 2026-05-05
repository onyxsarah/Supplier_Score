#  & "C:\Users\onyxs\AppData\Local\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.12_qbz5n2kfra8p0\python.exe" -m pip install plotly  

import streamlit as st
import pandas as pd
import requests
import json
import re
import plotly.graph_objects as go

# 1. Page Configuration
st.set_page_config(page_title="Supply Chain Agentic System", layout="wide")
st.title("Supply Chain Demo: Supplier Scoring Agent")

# 2. Load the Data
@st.cache_data
def load_data():
    return pd.read_csv("supplier_data.csv")

df = load_data()

# 3. Model Selection Dropdown
model_options = {
    "LM Studio (Mistral - Port 1234)": "http://localhost:1234/v1/chat/completions",
    "Ollama (Llama 3 - Port 11434)": "http://localhost:11434/api/generate"
}

st.sidebar.header("System Configuration")
selected_model_name = st.sidebar.selectbox("Select LLM/Server:", list(model_options.keys()))
selected_model_url = model_options[selected_model_name]

# 4. Inference Function for Both Servers
def get_llm_score(supplier_name, performance_score, news_event, model_url):
    import re
    headers = {"Content-Type": "application/json"}
    
    # Check if the user selected LM Studio (uses OpenAI format)
    if "1234" in model_url:
        payload = {
            "model": "local-model",
            "messages": [
                {"role": "system", "content": "You are a supply chain risk analyst."},
                {"role": "user", "content": f"""
Analyze the supplier '{supplier_name}' with a baseline performance score of {performance_score}.
Recent event/news: "{news_event}"

Provide a final adjusted score from 1 to 100 based on the news, and give a brief justification.
Respond in JSON format with keys "adjusted_score" and "justification".
                """}
            ],
            "temperature": 0.2
        }
    else: # Ollama API format
        prompt = f"""
You are a supply chain risk analyst. 
Analyze the supplier '{supplier_name}' with a baseline performance score of {performance_score}.
Recent event/news: "{news_event}"

Provide a final adjusted score from 1 to 100 based on the news, and give a brief justification.
Respond in JSON format with keys "adjusted_score" and "justification".
        """
        payload = {
            "model": "llama3:latest", # Exact name from your `ollama list` output
            "prompt": prompt,
            "stream": False,
            "format": "json"          # Enforces a valid JSON response from Ollama
        }

    try:
        response = requests.post(model_url, headers=headers, data=json.dumps(payload))
        response.raise_for_status() # Check for HTTP errors
        
        if "1234" in model_url:
            result = response.json()
            raw_text = result["choices"][0]["message"]["content"]
        else:
            result = response.json()
            raw_text = result["response"]
            
        # Clean up any markdown blocks or conversational padding
        raw_text = raw_text.replace("```json", "").replace("```", "").strip()
        
        # Extract JSON object using regex if there's residual surrounding text
        match = re.search(r'\{.*\}', raw_text, re.DOTALL)
        if match:
            parsed_result = json.loads(match.group(0))
        else:
            parsed_result = json.loads(raw_text)
            
        return parsed_result
        
    except Exception as e:
        return {"adjusted_score": performance_score, "justification": f"Connection Error: {e}"}
    
# 5. Dashboard Layout (Tabs)
tab1, tab2, tab3 = st.tabs(["Single Supplier Analysis", "Comparison & Trends", "Category Comparison"])

# --- Tab 1: Single Supplier Analysis ---
with tab1:
    st.sidebar.header("Supplier Selection")
    selected_supplier = st.sidebar.selectbox("Choose a supplier to analyze:", df["supplier_name"].tolist())

    supplier_row = df[df["supplier_name"] == selected_supplier].iloc[0]

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Operational Metrics")
        st.metric(label="On-Time Delivery", value=f"{supplier_row['on_time_delivery_pct']}%")
        st.metric(label="Defect Rate", value=f"{supplier_row['defect_rate_pct']}%")
        st.metric(label="Lead Time", value=f"{supplier_row['lead_time_days']} days")
        st.metric(label="Spend Volume", value=f"${supplier_row['spend_volume_usd']:,}")

    with col2:
        st.subheader("External Risk Analysis")
        st.info(f"**News/Event:** {supplier_row['recent_news_or_events']}")
        
        if st.button("Run AI Scoring Agent"):
            with st.spinner("Analyzing data and events..."):
                ai_output = get_llm_score(
                    supplier_row['supplier_name'],
                    supplier_row['base_score'],
                    supplier_row['recent_news_or_events'],
                    selected_model_url
                )
                
                st.metric(label="Adjusted Score (1-100)", value=ai_output["adjusted_score"])
                st.write("**Agent Justification:**", ai_output["justification"])

# --- Tab 2: Comparison Pane ---
with tab2:
    st.subheader("Supplier Performance & Trend Analysis")
    st.write("Compare key operational indicators across all available vendors.")
    
    # Display comparison table
    comparison_df = df[['supplier_name', 'category', 'base_score', 'lead_time_days', 'esg_score', 'spend_volume_usd']]
    st.dataframe(comparison_df.set_index('supplier_name'), use_container_width=True)
    
    st.write("---")
    st.subheader("Base Score Comparison")
    
    # Plotly or simple Streamlit charts comparing performance
    st.bar_chart(df.set_index('supplier_name')['base_score'])

# --- TAB 3: Category Comparison (Radar) ---
with tab3:
    st.subheader("Multi-Vendor Category Comparison")
    
    selected_cat = st.selectbox("Select Category", df["category"].unique(), key="category_select")
    cat_df = df[df["category"] == selected_cat]
    
    if not cat_df.empty:
        # Create a display copy to normalize defect rates (e.g., defect_score = 100 - (pct * 10))
        plot_df = cat_df.copy()
        plot_df['defect_score'] = plot_df['defect_rate_pct'].apply(lambda x: max(0.0, 100.0 - (x * 10.0)))
        
        categories = ['On-Time Delivery (%)', 'Defect Rate Score (Inv)', 'Base Score', 'ESG Score']
        fig = go.Figure()
        
        for _, row in plot_df.iterrows():
            fig.add_trace(go.Scatterpolar(
                r=[
                    row['on_time_delivery_pct'],
                    row['defect_score'],
                    row['base_score'],
                    row['esg_score']
                ],
                theta=categories,
                fill='toself',
                fillcolor='rgba(0, 110, 255, 0.1)', # Adds a transparent tint
                name=row['supplier_name'],
                hovertemplate=(
                    "<b>%{fullData.name}</b><br>"
                    "On-Time: %{r[0]}%<br>"
                    "Defect Rate: " + str(row['defect_rate_pct']) + "%<br>"
                    "Base Score: %{r[2]}<br>"
                    "ESG Score: %{r[3]}<br>"
                    "<extra></extra>"
                )
            ))
            
        fig.update_layout(
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0, 100]
                )
            ),
            showlegend=True,
            title=f"Performance Footprint for Category: {selected_cat}",
            height=500
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("No suppliers match this category.")