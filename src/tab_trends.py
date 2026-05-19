# src/tab_trends.py
import streamlit as st
import pandas as pd
import numpy as np
from src.utils import get_llm_forecast_insights, render_dashboard_glossary

# Import your brand-new modular chart scripts!
from src.charts.chart_score_trend import generate_score_trend_chart
from src.charts.chart_metric_drift import generate_metric_drift_chart

def render_trends_tab(df, selected_supplier, selected_model_url):
    st.subheader("Supplier Performance & Trend Analysis")

    # Get historical data sorted by month
    vendor_trend = df[df["supplier_name"] == selected_supplier].sort_values("month").copy()
    vendor_trend['month_dt'] = pd.to_datetime(vendor_trend['month'])
    
    # --- 1. ADVANCED FORECASTING & WORKING-HOTELLING BAND ENGINE ---
    x_hist = np.array([d.toordinal() for d in vendor_trend['month_dt']])
    n = len(x_hist)
    
    last_date = vendor_trend['month_dt'].max()
    future_dates = [last_date + pd.DateOffset(months=i) for i in range(1, 4)]
    x_future = np.array([d.toordinal() for d in future_dates])
    
    x_all = np.concatenate([x_hist, x_future])
    months_all = list(vendor_trend['month']) + [d.strftime('%Y-%m-%d') for d in future_dates]

    def compute_wh_bounds(x_history, y_history, x_target):
        # 1. Fit linear regression
        slope, intercept = np.polyfit(x_history, y_history, 1)
        y_fit_hist = slope * x_history + intercept
        y_fit_target = slope * x_target + intercept
        
        # 2. Standard error of regression
        residuals = y_history - y_fit_hist
        dof = n - 2
        s_e = np.sqrt(np.sum(residuals**2) / dof) if dof > 0 else 0.0
        
        # 3. Leverage calculations
        x_mean = np.mean(x_history)
        ssx = np.sum((x_history - x_mean)**2)
        
        # 4. Working-Hotelling Critical Value
        f_crit = 4.25 if n < 15 else 3.84
        W = np.sqrt(2 * f_crit)
        
        # Calculate base standard error of fit for all target points
        se_fit = s_e * np.sqrt(1/n + ((x_target - x_mean)**2) / ssx) if ssx > 0 else np.zeros_like(x_target)
        
        # 5. Amplify future uncertainty to make the curve visually pronounced
        amplified_se = np.copy(se_fit)
        for i in range(len(x_target)):
            if i >= n: # If it's a forecasted month
                months_out = i - n + 1
                amplified_se[i] = se_fit[i] * (1.35 ** months_out)
        
        lower_bound = y_fit_target - W * amplified_se
        upper_bound = y_fit_target + W * amplified_se
        
        return y_fit_target, lower_bound, upper_bound

    # Calculate math data
    score_fit, score_lower, score_upper = compute_wh_bounds(x_hist, vendor_trend['base_score'].values, x_all)
    commits_fit, commits_lower, commits_upper = compute_wh_bounds(x_hist, vendor_trend['supplier_commits_pct'].values, x_all)
    ppv_fit, ppv_lower, ppv_upper = compute_wh_bounds(x_hist, vendor_trend['ppv_variance_usd'].values, x_all)

    future_df = pd.DataFrame({
        'month': [d.strftime('%Y-%m') for d in future_dates],
        'base_score': score_fit[n:],
        'supplier_commits_pct': commits_fit[n:],
        'ppv_variance_usd': ppv_fit[n:]
    })

    # --- 2. RENDER MODULAR CHARTS ---
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.write(f"**Performance Score Trend & 3-Month Forecast: {selected_supplier}**")
        fig_score = generate_score_trend_chart(
            vendor_trend, future_df, months_all, score_upper, score_lower
        )
        st.plotly_chart(fig_score, width="stretch")

    with chart_col2:
        st.write(f"**Metric Drifts (Supplier Commitments vs. Purchase Price Variance) + Forecast**")
        fig_drift = generate_metric_drift_chart(
            vendor_trend, future_df, months_all, 
            commits_upper, commits_lower, ppv_upper, ppv_lower
        )
        st.plotly_chart(fig_drift, width="stretch")

    st.write("---")
    
    # --- 3. GENERATIVE FORECAST INSIGHTS ---
    if st.button("Generate AI Trend & Forecast Insights"):
        with st.spinner("Analyzing historical patterns and math projections..."):
            
            # Extract category peer context for competitive cross-evaluation
            current_category = vendor_trend["category"].iloc[0]
            latest_month_str = df["month"].max()
            category_peers = df[(df["category"] == current_category) & (df["month"] == latest_month_str)]
            
            peers_summary = ""
            for _, row in category_peers.iterrows():
                peers_summary += f"- {row['supplier_name']}: Current Score={row['base_score']}/100, PPV Variance=${row['ppv_variance_usd']:,}\n"
            
            # Prepare past 6 months to string
            recent_history = vendor_trend.tail(6)[
                ['month', 'base_score', 'supplier_commits_pct', 'ppv_variance_usd']
            ].to_string(index=False)
            
            # Prepare 3-month math forecast to string
            future_projection = future_df[
                ['month', 'base_score', 'supplier_commits_pct', 'ppv_variance_usd']
            ].to_string(index=False)
            
            # ENHANCED PROMPT: Transmits category context and enforces strict cross-supplier analysis rules
            trend_prompt = f"""
            You are an expert supply chain risk mitigation agent. Review the performance history and 3-month statistical projection for {selected_supplier}.
            
            ACTUAL 6-MONTH PERFORMANCE HISTORY FOR {selected_supplier}:
            {recent_history}
            
            STATISTICAL 3-MONTH PROJECTION FOR {selected_supplier}:
            {future_projection}
            
            CURRENT COMPETITIVE STANDINGS FOR THE "{current_category.upper()}" SECTOR PEER GROUP (As of {latest_month_str}):
            {peers_summary}
            
            TASK:
            1. Evaluate if the statistical forecast makes sense based on historical trend acceleration/deceleration.
            2. Identify specific risk boundaries (e.g., sliding commitment rates or spikes in purchase price variance cost structures).
            3. Act as a predictive sourcing strategist: Provide 2 highly concrete mitigation strategies. 
            
            CRITICAL EVALUATION GUARDRAILS:
            - NEVER use generic textbook advice like "diversify your supplier base" or "negotiate better pricing structures."
            - Look directly at the COMPETITIVE PEER STANDINGS matrix provided above. If {selected_supplier} is trending down or experiencing a critical cost deviation, cross-examine their local category peers. Explicitly name which alternative competitor (e.g., Omicron Circuits, Lambda Micro, etc.) possesses the healthy baseline score or favorable PPV position to safely absorb a tactical volume pivot next quarter.

            OUTPUT FORMAT:
            You must return your response strictly as a JSON object with a single key "justification". Do not include any markdown styling, code blocks, or extra text in the raw response.
            
            Example format:
            {{
                "justification": "### 1. Forecast Evaluation\\nYour text...\\n\\n### 2. Key Risk Areas\\nYour text...\\n\\n### 3. Tactical Mitigation Pathways\\n* Strategy 1\\n* Strategy 2"
            }}
            """
            
            insights = get_llm_forecast_insights(
                trend_prompt, 
                selected_model_url
            )
            
            st.markdown("### 🤖 AI Forecast & Mitigation Strategies")
            
            if isinstance(insights, dict) and "justification" in insights:
                st.write(insights["justification"])
            elif isinstance(insights, dict) and "error" in insights:
                st.error(insights["error"])
            else:
                st.write(insights)
    
    st.write("---")
    
    # --- 4. CLEANED LATEST SNAPSHOT RANKINGS TABLE ---
    latest_month = df["month"].max()
    st.write(f"### Current Rankings ({latest_month})")
    
    # Build clean overview dataset sliced out by the maximum reporting interval
    comparison_df = df[df["month"] == latest_month][[
        'supplier_name', 'category', 'base_score', 'supplier_commits_pct', 'past_due_asns', 'ppv_variance_usd'
    ]].rename(columns={
        'supplier_name': 'Supplier Name',
        'category': 'Category Sector',
        'base_score': 'Composite Score',
        'supplier_commits_pct': 'Commit Rate',
        'past_due_asns': 'Past-Due ASNs',
        'ppv_variance_usd': 'PPV Variance ($)'
    }).sort_values(by="Composite Score", ascending=False)
    
    # Apply precise string formatting rules to clear raw metric float leaks
    styled_comparison = (
        comparison_df.style
        .format({
            "Composite Score": "{:.2f}",
            "Commit Rate": "{:.2f}%",
            "Past-Due ASNs": "{:.0f}",
            "PPV Variance ($)": "${:,.2f}"
        })
    )
    
    # Render with a hidden row index column to drop numeric database offsets
    st.dataframe(styled_comparison, use_container_width=True, hide_index=True)
    
    # Render the shared glossary component at the absolute bottom
    render_dashboard_glossary()