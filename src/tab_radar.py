import streamlit as st
import plotly.graph_objects as go
from src.utils import render_dashboard_glossary

def render_radar_tab(df, current_category):
    st.subheader("Multi-Vendor Category Comparison")
    
    # We only want to compare the LATEST performance snapshot
    latest_month = df["month"].max()
    cat_df = df[(df["category"] == current_category) & (df["month"] == latest_month)].copy()
    
    if not cat_df.empty:
        # NORMALIZATION LOGIC: Transform raw MSI metrics into 0-100 scores for the radar axes
        cat_df['asn_score'] = cat_df['past_due_asns'].apply(lambda x: max(0.0, 100.0 - (x * 6.5)))
        cat_df['lt_score'] = cat_df['lead_time_dev_days'].apply(lambda x: max(0.0, 100.0 - (x * 8.0)))
        cat_df['ppv_score'] = cat_df['ppv_variance_usd'].apply(lambda x: max(0.0, 100.0 - (x / 150.0)))
        cat_df['change_score'] = cat_df['commit_changes_count'].apply(lambda x: max(0.0, 100.0 - (x * 12.5)))

        # Define the axes for the radar chart
        radar_categories = [
            'Commits (%)', 
            'Advance Shipping Notice Reliability', 
            'Lead Time Deviation', 
            'Cost (PPV) Score', 
            'Predictability'
        ]
        
        # 1. To close the radar loop, append the first category to the end of our categories list
        closed_categories = radar_categories + [radar_categories[0]]
        
        fig = go.Figure()
        
        for _, row in cat_df.iterrows():
            # Define raw data points matching our categories
            raw_scores = [
                row['supplier_commits_pct'],
                row['asn_score'],
                row['lt_score'],
                row['ppv_score'],
                row['change_score']
            ]
            
            # 2. Append the first data point to the end of the array to match our closed loop
            closed_scores = raw_scores + [raw_scores[0]]

            fig.add_trace(go.Scatterpolar(
                r=closed_scores,                  # Use the closed loop scores
                theta=closed_categories,          # Use the closed loop categories
                fill='toself',
                fillcolor='rgba(0, 110, 255, 0.1)',  # Translucent fill for overlaps
                name=row['supplier_name'],
                hovertemplate=(
                    f"<b>{row['supplier_name']}</b><br>"
                    f"Commits: {row['supplier_commits_pct']}%<br>"
                    f"Past-Due ASN: {row['past_due_asns']}<br>"
                    f"LT Deviation: {row['lead_time_dev_days']} days<br>"
                    f"PPV Variance: ${row['ppv_variance_usd']:,}<br>"
                    f"Commit Changes: {row['commit_changes_count']}<br>"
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
            title=f"MSI Performance Footprint: {current_category} ({latest_month})",
            height=600
        )
        st.plotly_chart(fig, width="stretch")
        
        st.caption("Note: All metrics normalized to 0-100 scale. Larger area indicates superior performance.")
    else:
        st.warning("No suppliers match this category.")
    
    # Render the shared glossary component at the absolute bottom
    render_dashboard_glossary()