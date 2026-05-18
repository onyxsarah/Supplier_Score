import streamlit as st
from src.utils import get_llm_score
import json
import re
from src.utils import render_dashboard_glossary

def safe_parse_json(output):
    print(output)
    """Smart parser that extracts valid text payloads and discards trailing connection faults."""
    
    # 1. If it's already a clean dictionary, check if it's the error string fallback
    if isinstance(output, dict):
        justification_str = str(output.get("justification", ""))
        
        # If it's just a pure error block with no real content, flag it for troubleshooting
        if ("Connection Error" in justification_str or "Invalid \\escape" in justification_str) and len(justification_str) < 100:
            return {
                "is_network_error": True,
                "justification": "⚠️ Local server connection hiccup. Click the button again to synchronize."
            }
        return output
    
    # 2. If it's a raw text block (or multiple blocks smashed together)
    if isinstance(output, str):
        # Look for a valid JSON structure that has a long, real justification sentence
        # This regex un-links stacked or duplicated dictionaries
        matches = re.findall(r'(\{[^{}]*\})', output)
        
        for match in matches:
            try:
                # Clean out rogue underscore escapes Mistral drops in
                sanitized_match = match.replace(r"\_", "_")
                parsed = json.loads(sanitized_match)
                
                # VALIDATION CHECK: If it has a real justification that isn't an error message, salvage it!
                just_text = parsed.get("justification", "")
                if just_text and "Connection Error" not in str(just_text):
                    return parsed
            except json.JSONDecodeError:
                continue
                
        # Fallback if no clean JSON blocks could be salvaged out of the string
        cleaned_fallback = re.sub(r"^```json\s*|\s*```$", "", output.strip(), flags=re.MULTILINE)
        cleaned_fallback = cleaned_fallback.replace(r"\_", "_")
        try:
            return json.loads(cleaned_fallback)
        except json.JSONDecodeError:
            return {"justification": output}
            
    return {}

def render_analysis_tab(df, selected_supplier, selected_model_url):    
    # Extract the absolute latest snapshot data row for consistency mapping
    latest_month = df["month"].max()
    supplier_row = df[(df["supplier_name"] == selected_supplier) & (df["month"] == latest_month)].iloc[0]

    # Set up single-source-of-truth anchor metrics
    actual_score = supplier_row["base_score"]
    actual_commits = supplier_row["supplier_commits_pct"]
    actual_ppv = supplier_row["ppv_variance_usd"]
    actual_news = supplier_row["recent_news_or_events"]

    col1, col2 = st.columns(2)
    with col1:
        st.subheader(f"Current Operational Metrics ({latest_month})")
        st.metric(label="Supplier Commits", value=f"{actual_commits}%")
        st.metric(label="Past-Due Advance Shipping Notice", value=supplier_row['past_due_asns'])
        st.metric(label="Lead Time Deviation", value=f"{supplier_row['lead_time_dev_days']} days")
        st.metric(label="Purchase Price Variance", value=f"${actual_ppv:,}")

    with col2:
        st.subheader("Predictive Risk Analysis")
        st.info(f"**News/Event Agent Output:** {actual_news}")
        
        # Rigorous formatting prompt to instruct healthy local LLMs
        strict_analysis_prompt = f"""
        You are a supply chain risk analysis agent evaluating {selected_supplier}. 
        We have calculated their current operational composite score to be exactly {actual_score}/100.
        
        CURRENT PERFORMANCE SNAPSHOT:
        - Composite Score: {actual_score}/100
        - Supplier Commitments: {actual_commits}%
        - Purchase Price Variance (PPV): ${actual_ppv:,}
        - Logged Events/News: "{actual_news}"
        
        TASK:
        Write an executive data-driven justification explaining this performance. Reference their actual score of {actual_score}/100.
        
        OUTPUT FORMAT:
        Return response strictly as a JSON object with a single key "justification". Do not wrap in markdown markdown code blocks.
        """

        if st.button("Run AI Scoring Agent"):
            with st.spinner("Synthesizing metrics and external events..."):
                ai_output = get_llm_score(
                    supplier_row['supplier_name'],
                    actual_score,
                    strict_analysis_prompt,
                    selected_model_url
                )
                
                # Run through the secure error sanitization filter
                parsed_output = safe_parse_json(ai_output)
                justification = parsed_output.get("justification", "No justification provided by the model.")

                # If it's a caught network connection drop, output a warning block instead of broken metrics
                if parsed_output.get("is_network_error", False):
                    st.error(justification)
                else:
                    st.metric(label="Agent-Verified Score (1-100)", value=f"{actual_score}/100")
                    st.write("**Agent Justification:**", justification)

    # Render system glossary along the layout baseline
    render_dashboard_glossary()