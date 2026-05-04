import sys

def check_python_path():
    print("Currently running Python interpreter located at:")
    print(sys.executable)

if __name__ == "__main__":
    check_python_path()
    
print("Python", sys.version)

import streamlit as st
import pandas as pd
import requests
import json

# 1. Page Configuration
st.set_page_config(page_title="Supply Chain Agentic System", layout="wide")
st.title("Supply Chain Demo: Supplier Scoring Agent")

# 2. Load the Dummy Data
@st.cache_data
def load_data():
    return pd.read_csv("supplier_data.csv")

df = load_data()

# 3. LM Studio Inference Function
def get_llm_score(supplier_name, performance_score, news_event):
    """Calls the local LM Studio server running Llama 3."""
    url = "http://localhost:1234/v1/chat/completions"
    
    headers = {"Content-Type": "application/json"}
    payload = {
        "model": "local-model", # Keep or use your exact loaded model ID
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
    
    try:
        response = requests.post(url, headers=headers, data=json.dumps(payload))
        result = response.json()
        
        raw_text = result["choices"][0]["message"]["content"]
        parsed_result = json.loads(raw_text)
        return parsed_result
    except Exception as e:
        return {"adjusted_score": performance_score, "justification": f"LM Studio Connection Error: {e}"}

# 4. Dashboard Layout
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
                supplier_row['recent_news_or_events']
            )
            
            st.metric(label="Adjusted Score (1-100)", value=ai_output["adjusted_score"])
            st.write("**Agent Justification:**", ai_output["justification"])