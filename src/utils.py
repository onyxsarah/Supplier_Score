import streamlit as st
import pandas as pd
import requests
import json
import re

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
    

def get_llm_forecast_insights(prompt, model_url):
    """
    Sends a forecasting prompt to LM Studio or Ollama, cleans the output, 
    and returns a structured dictionary for the Trends tab.
    """
    headers = {"Content-Type": "application/json"}
    
    # 1. Format the payload depending on the server type
    if "1234" in model_url:  # LM Studio (OpenAI format)
        payload = {
            "model": "local-model",
            "messages": [
                {"role": "system", "content": "You are an expert supply chain forecasting assistant. You respond only with strict JSON."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.2
        }
    else:  # Ollama format
        payload = {
            "model": "llama3:latest",
            "prompt": prompt,
            "stream": False,
            "format": "json"  # Forces Ollama to return valid JSON
        }

    try:
        # 2. Make the API Call
        response = requests.post(model_url, headers=headers, data=json.dumps(payload), timeout=30)
        response.raise_for_status()
        
        # 3. Extract the raw text
        if "1234" in model_url:
            raw_text = response.json()["choices"][0]["message"]["content"]
        else:
            raw_text = response.json()["response"]
            
        # 4. Clean up any markdown block wrappers (```json ... ```)
        cleaned_text = raw_text.strip()
        if cleaned_text.startswith("```json"):
            cleaned_text = cleaned_text[7:]
        elif cleaned_text.startswith("```"):
            cleaned_text = cleaned_text[3:]
        if cleaned_text.endswith("```"):
            cleaned_text = cleaned_text[:-3]
        cleaned_text = cleaned_text.strip()

        # 5. Fix invalid backslashes (prevents the 'Invalid \escape' parser crash!)
        valid_escapes = r'(["\\\/bfnrt]|u[0-9a-fA-F]{4})'
        cleaned_text = re.sub(r'\\(?!' + valid_escapes + r')', r'\\\\', cleaned_text)
        
        # 6. Extract the JSON object
        match = re.search(r'\{.*\}', cleaned_text, re.DOTALL)
        if match:
            parsed_result = json.loads(match.group(0))
        else:
            parsed_result = json.loads(cleaned_text)
            
        return parsed_result
        
    except Exception as e:
        # Graceful UI fallback: Package the error into the "justification" key 
        # so st.write(insights["justification"]) never throws a KeyError
        return {
            "justification": f"### ⚠️ Could Not Load AI Insights\n\n**Error Details:** `{str(e)}`"
        }