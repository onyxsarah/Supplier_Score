import streamlit as st
from src.utils import get_llm_score

def render_trends_tab(df, selected_model_url):
    st.subheader("Supplier Performance & Trend Analysis")
    
    # 1. Latest Snapshot Table
    latest_month = df["month"].max()
    st.write(f"### Current Rankings ({latest_month})")
    
    # Filter to show only the most recent data in the main table
    comparison_df = df[df["month"] == latest_month][
        ['supplier_name', 'category', 'base_score', 'supplier_commits_pct', 'past_due_asns', 'ppv_variance_usd']
    ]
    st.dataframe(comparison_df.set_index('supplier_name'), use_container_width=True)
    
    st.write("---")
    
    # 2. THE "ART OF THE POSSIBLE": Trend Analysis
    st.subheader("Predictive Trend Monitoring")
    st.write("Analyze how MSI metrics are evolving to anticipate future supply chain disruptions.")

    # Let user pick a supplier to see their specific history
    trend_supplier = st.selectbox("Select a Supplier to view Trends", df["supplier_name"].unique())
    vendor_trend = df[df["supplier_name"] == trend_supplier].sort_values("month")

    # Create two columns for charts
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.write(f"**Score Trend: {trend_supplier}**")
        # Line chart showing the base_score over time
        st.line_chart(vendor_trend.set_index("month")["base_score"])

    with chart_col2:
        st.write(f"**Metric Drifts (Commits vs. PPV)**")
        # Showing how commits and PPV fluctuate
        # We normalize PPV briefly just for the chart display
        trend_display = vendor_trend.set_index("month")[["supplier_commits_pct", "ppv_variance_usd"]]
        st.line_chart(trend_display)

    # # 3. Scenario Forecasting Note
    # st.info(f"**Proactive Insight:** Observe the correlation between news events in Tab 1 and the score dips in the charts above. This allows for predictive planning before the next procurement cycle.")
    st.write("---")
    if st.button("Generate AI Trend Insights"):
        with st.spinner("Analyzing historical patterns..."):
            # 1. Prepare the data for the LLM (last 6 months)
            recent_history = vendor_trend.tail(6)[
                ['month', 'base_score', 'supplier_commits_pct', 'ppv_variance_usd']
            ].to_string(index=False)
            
            # 2. Craft the 'Trend' Prompt
            trend_prompt = f"""
            Analyze the following 6-month performance trend for {trend_supplier}:
            
            {recent_history}
            
            Identify any specific 'drifts' (e.g., is accuracy falling while cost is rising?). 
            Predict potential risks for the next quarter and provide a strategic recommendation.
            """
            
            # 3. Call the LLM (Reusing your utility function)
            insights = get_llm_score(
                trend_supplier, 
                vendor_trend['base_score'].iloc[-1], # Latest score
                trend_prompt, 
                selected_model_url
            )
            
            # 4. Display the output
            st.markdown("### 🤖 AI Trend Insights")
            st.write(insights["justification"])