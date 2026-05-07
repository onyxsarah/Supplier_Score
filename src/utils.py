import streamlit as st
import pandas as pd
import requests
import json

@st.cache_data
def load_msi_data():
    return pd.read_csv("supplier_timeseries_data.csv")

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
    