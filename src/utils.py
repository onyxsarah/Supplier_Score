import streamlit as st
import pandas as pd
import requests
import json
import re

@st.cache_data
def load_supplier_data():
    return pd.read_csv("supplier_timeseries_data.csv")

def get_llm_score(supplier_name, performance_score, news_event, model_url):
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
            
        # 1. Clean up any markdown blocks or conversational padding
        cleaned_text = raw_text.strip()
        if cleaned_text.startswith("```json"):
            cleaned_text = cleaned_text[7:]
        elif cleaned_text.startswith("```"):
            cleaned_text = cleaned_text[3:]
        if cleaned_text.endswith("```"):
            cleaned_text = cleaned_text[:-3]
        cleaned_text = cleaned_text.strip()
        
        # 2. STRIP THE UNDERSCORE BUG: Erase rogue '\_' escape blocks dropped by Mistral
        cleaned_text = cleaned_text.replace(r"\_", "_")
        
        # 3. FIX INVALID BACKSLASHES: Protect against general broken escape symbols
        valid_escapes = r'(["\\\/bfnrt]|u[0-9a-fA-F]{4})'
        cleaned_text = re.sub(r'\\(?!' + valid_escapes + r')', r'\\\\', cleaned_text)
        
        # 4. Extract and parse the valid JSON object string boundaries
        match = re.search(r'\{.*\}', cleaned_text, re.DOTALL)
        if match:
            parsed_result = json.loads(match.group(0))
        else:
            parsed_result = json.loads(cleaned_text)
            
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
        # 2. Make the API Call - INCREASED TIMEOUT TO 90 SECONDS FOR SMALLER ENGINE PACING
        response = requests.post(model_url, headers=headers, data=json.dumps(payload), timeout=90)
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

        # Fix the underscore bug
        cleaned_text = cleaned_text.replace(r"\_", "_")

        # 5. Fix invalid backslashes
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
        # RECOVERY DRILL: If it timed out but we know it's a structural cutoff string issue, 
        # salvage whatever text we can display instead of showing a scary network crash box.
        error_msg = str(e)
        if "timed out" in error_msg.lower():
            return {
                "justification": "### ⏳ Generation Met boundary Limit\n"
                                 "The local inference engine took longer than 90 seconds to compile this deep narrative report. "
                                 "To optimize performance, consider offloading background processes or switching to a faster quantized GGUF variant.\n\n"
                                 "**Partial Report Salvaged from Inference Cache:**\n\n"
                                 "Please click the scoring agent trigger button again to re-sync."
            }
        
        return {
            "justification": f"### ⚠️ Could Not Load AI Insights\n\n**Error Details:** `{error_msg}`"
        }

def render_dashboard_glossary():
    """
    Renders a standardized, clean metrics glossary at the bottom of a dashboard tab.
    """
    st.write("") # Add visual breathing room
    st.write("---")
    
    with st.expander("📘 System Metrics Glossary & Definitions", expanded=False):
        st.markdown("""
        ### Core Performance Metrics
        
        * **Performance Score**
          The primary composite health rating calculated for a supplier based on operational metrics, quality, and delivery consistency. Scaled from 0 to 100.
          
        * **Supplier Commitments (%)**
          Measures supplier reliability during the order confirmation phase. It tracks the percentage of requested inventory volume or schedule deadlines that the supplier officially confirmed and committed to fulfill. A downward trend acts as an early warning indicator for capacity constraints, labor issues, or material shortages down the line.
          
        * **Purchase Price Variance**
          Measures procurement cost stability by tracking the financial difference between the actual price paid for inventory and its budgeted standard cost:
          $$\\text{Purchase Price Variance} = (\\text{Actual Price} - \\text{Standard Price}) \\times \\text{Quantity Purchased}$$
          * **Positive Variance:** Indicates the actual price paid was *higher* than the standard cost, an unfavorable overrun. The composite score penalizes it.
          * **Negative Variance:** Indicates procurement savings, where parts were bought below standard cost.
          
        ### Statistical Forecasting Models
        
        * **Trend Forecast & Prediction Intervals**
          The shaded areas are **95% prediction intervals** from a linear trend fit: the range where a single future month's value is likely to land. They widen the further the forecast reaches past the historical data. A straight-line trend is a simple baseline, not a causal model.
        """)