import streamlit as st
import pandas as pd
from src.utils import get_llm_score
import json
import re
from src.utils import render_dashboard_glossary

def safe_parse_json(output):
    """Parses local model JSON string outputs safely, filtering backslash flaws."""
    if isinstance(output, dict):
        return output
    if isinstance(output, str):
        cleaned = re.sub(r"^```json\s*|\s*```$", "", output.strip(), flags=re.MULTILINE)
        cleaned = cleaned.replace(r"\_", "_")
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            try:
                sanitized = re.sub(r'(?<!\\)\Hex(?!["\\/bfnrtu])', r'\\\\', cleaned)
                return json.loads(sanitized)
            except json.JSONDecodeError:
                return {"justification": output}
    return {}

def render_analysis_tab(df, selected_supplier, selected_model_url):    
    # Isolate all records for the selected supplier sorted sequentially
    supplier_history = df[df["supplier_name"] == selected_supplier].sort_values("month")
    supplier_row = supplier_history.iloc[-1] # Newest snapshot row
    latest_month = supplier_row["month"]

    # Target anchor elements
    actual_score = supplier_row["base_score"]
    actual_commits = supplier_row["supplier_commits_pct"]
    actual_ppv = supplier_row["ppv_variance_usd"]
    actual_news = supplier_row["recent_news_or_events"]
    actual_incident = supplier_row.get("historical_incident_log", "No logged deviations.")

    # --- TOP ROW: HIGHLIGHT SUMMARY CARDS ---
    st.markdown(f"## 🛠️ Performance Deep-Dive: {selected_supplier}")
    
    m_col1, m_col2, m_col3, m_col4 = st.columns(4)
    with m_col1:
        st.metric(label="Current Health Score", value=f"{actual_score} / 100")
    with m_col2:
        # Calculate trailing momentum change vs prior period
        prior_score = supplier_history.iloc[-2]["base_score"] if len(supplier_history) > 1 else actual_score
        score_delta = round(actual_score - prior_score, 2)
        
        # --- DYNAMIC 3% THRESHOLD GATE ---
        # Turn indicator gray if score delta is within the 3-point dead-band
        score_color_mode = "off" if abs(score_delta) <= 3.0 else "normal"
        
        st.metric(
            label="Score Momentum", 
            value=f"{score_delta} pts", 
            delta=f"{score_delta} pts",
            delta_color=score_color_mode
        )
    with m_col3:
        st.metric(label="Order Confirmation Rate", value=f"{actual_commits}%")
    with m_col4:
        st.metric(label="Financial Variance (PPV)", value=(f"-${abs(actual_ppv):,.2f}" if actual_ppv < 0 else f"${actual_ppv:,.2f}"))

    st.write("---")

    # --- MIDDLE SECTION: OPERATIONAL RAW METRICS & AI AGENT ---
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("📋 Core KPI Execution Snapshot")
        st.info(f"**News/Event Context:** {actual_news}")
        
        # Nicely styled operational table display
        kpi_data = {
            "Operational Metric Dimension": [
                "Supplier Commit Rate (%)", 
                "Past-Due Advance Shipping Notices (ASNs)", 
                "Lead Time Variance (Days)", 
                "Schedule Change Vulnerability"
            ],
            "Current Realized Value": [
                f"{actual_commits}%",
                f"{supplier_row['past_due_asns']} open alerts",
                f"{supplier_row['lead_time_dev_days']} days deviation",
                f"{supplier_row['commit_changes_count']} adjustments"
            ]
        }
        st.table(pd.DataFrame(kpi_data))
        
        # Explicit Alert Box for the New Historical Incident Field
        st.markdown("### 🚨 Logged Operational Exceptions")
        if "CRITICAL" in actual_incident:
            st.error(f"**Flagged Incident:** {actual_incident}")
        elif "Minor" in actual_incident or "delay" in actual_incident.lower():
            st.warning(f"**Flagged Incident:** {actual_incident}")
        else:
            st.success(f"**Flagged Incident:** {actual_incident}")

    with col2:
        st.subheader("🤖 GenAI Synthesis & Root-Cause Analysis")
        st.write("Trigger the LLM scoring agent to analyze combined market macro events alongside local incident exceptions.")
        
        strict_analysis_prompt = f"""
        You are a supply chain risk analysis agent evaluating {selected_supplier}. 
        We have calculated their current operational composite score to be exactly {actual_score}/100.
        
        CURRENT PERFORMANCE SNAPSHOT:
        - Composite Score: {actual_score}/100
        - Supplier Commitments: {actual_commits}%
        - Purchase Price Variance (PPV): ${actual_ppv:,}
        - Logged Category Macro Events: "{actual_news}"
        - Internal Facility Incident Log: "{actual_incident}"
        
        TASK:
        Write an executive data-driven justification explaining this performance. Reference their actual score of {actual_score}/100.
        Connect internal facility incidents or global macro news back to why their final score sits at {actual_score}.
        
        OUTPUT FORMAT:
        Return response strictly as a JSON object with a single key "justification". Do not wrap in markdown code blocks.
        """

        if st.button("Run Dynamic Root-Cause Agent"):
            with st.spinner("Synthesizing metrics and external events..."):
                ai_output = get_llm_score(
                    supplier_row['supplier_name'],
                    actual_score,
                    strict_analysis_prompt,
                    selected_model_url
                )
                
                parsed_output = safe_parse_json(ai_output)
                justification = parsed_output.get("justification", "No justification text available.")

                st.markdown("#### **Agent Justification Output:**")
                st.info(justification)

    st.write("---")

# --- BOTTOM SECTION: COMPLETE CHRONOLOGICAL AUDIT TRAIL ---
    st.subheader("⏳ Complete 12-Month Historical Audit Ledger")
    st.write("Review all trailing data blocks saved into the central data store for this partner profile.")
    
    # Format dataframe columns to look presentation-ready
    audit_ledger = supplier_history.copy()
    audit_ledger = audit_ledger[[
        "month", "logging_time", "base_score", "supplier_commits_pct", 
        "past_due_asns", "lead_time_dev_days", "ppv_variance_usd", "historical_incident_log"
    ]].rename(columns={
        "month": "Recording Date",
        "logging_time": "Logging Time",
        "base_score": "Composite Score",
        "supplier_commits_pct": "Commit Rate",
        "past_due_asns": "Past-Due ASNs",
        "lead_time_dev_days": "Lead Time Dev (Days)",
        "ppv_variance_usd": "PPV Variance ($)",
        "historical_incident_log": "Logged Incident Log Record"
    })
    
    # Hide the default dataframe index entirely for a clean tabular layout
    st.dataframe(audit_ledger, width='stretch', hide_index=True)

    # Render system glossary at the absolute baseline footer line
    render_dashboard_glossary()