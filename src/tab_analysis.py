import streamlit as st
from src.utils import get_llm_score
import json
import re
from src.utils import render_dashboard_glossary

def safe_parse_json(output):
    """Safely parses LLM output into a dictionary, handling markdown blocks."""
    if isinstance(output, dict):
        return output
    
    if isinstance(output, str):
        # 1. Strip markdown code block wrappers if Ollama wrapped them
        cleaned = re.sub(r"^```json\s*|\s*```$", "", output.strip(), flags=re.MULTILINE)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            # Fallback if it's completely unparseable raw text
            return {"justification": output}
            
    return {}

def render_analysis_tab(df, selected_supplier, selected_model_url):    
    # st.sidebar.header("Supplier Selection")
    # selected_supplier = st.sidebar.selectbox("Choose a supplier to analyze:", df["supplier_name"].unique())

    # Since it's a time-series, we pull the most recent month's data for the current status
    latest_month = df["month"].max()
    supplier_row = df[(df["supplier_name"] == selected_supplier) & (df["month"] == latest_month)].iloc[0]

    col1, col2 = st.columns(2)
    with col1:
        st.subheader(f"Current Operational Metrics ({latest_month})")
        # MSI SPECIFIC METRICS
        st.metric(label="Supplier Commits", value=f"{supplier_row['supplier_commits_pct']}%")
        st.metric(label="Past-Due Advance Shipping Notice", value=supplier_row['past_due_asns'])
        st.metric(label="Lead Time Deviation", value=f"{supplier_row['lead_time_dev_days']} days")
        st.metric(label="Purchase Price Variance", value=f"${supplier_row['ppv_variance_usd']:,}")

    with col2:
        st.subheader("Predictive Risk Analysis")
        st.info(f"**News/Event Agent Output:** {supplier_row['recent_news_or_events']}")
        
        # We pass the new MSI metrics into the prompt via a combined context string
        msi_context = (
            f"Commits: {supplier_row['supplier_commits_pct']}%, "
            f"ASNs: {supplier_row['past_due_asns']}, "
            f"LT Dev: {supplier_row['lead_time_dev_days']} days, "
            f"Purchase Price Variance: ${supplier_row['ppv_variance_usd']}"
        )

        if st.button("Run AI Scoring Agent"):
            with st.spinner("Synthesizing metrics and external events..."):
                # Pass the detailed MSI context to the LLM
                ai_output = get_llm_score(
                    supplier_row['supplier_name'],
                    supplier_row['base_score'],
                    f"{supplier_row['recent_news_or_events']} | Data Context: {msi_context}",
                    selected_model_url
                )
                
                # 1. Safely parse the output first
                parsed_output = safe_parse_json(ai_output)

                # 2. Extract the justification safely with a default fallback
                justification = parsed_output.get("justification", "No justification provided by the model.")

                # 3. Render it in Streamlit
                st.metric(label="Agent-Adjusted Score (1-100)", value=ai_output["adjusted_score"])
                st.write("**Agent Justification:**", justification)

    # Render the shared glossary component at the absolute bottom
    render_dashboard_glossary()