import streamlit as st
import plotly.graph_objects as go

def render_radar_tab(df, current_category):
    st.subheader("Multi-Vendor Category Comparison")
    
    # Filter by Category
    # selected_cat = st.selectbox("Select Category", df["category"].unique(), key="category_select")
    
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
            'ASN Reliability', 
            'LT Stability', 
            'Cost (PPV) Score', 
            'Predictability'
        ]
        
        fig = go.Figure()
        
        for _, row in cat_df.iterrows():
            fig.add_trace(go.Scatterpolar(
                r=[
                    row['supplier_commits_pct'],
                    row['asn_score'],
                    row['lt_score'],
                    row['ppv_score'],
                    row['change_score']
                ],
                theta=radar_categories,
                fill='toself',
                fillcolor='rgba(0, 110, 255, 0.1)',  # Translucent fill for overlaps
                name=row['supplier_name'],
                hovertemplate=(
                    f"<b>{row['supplier_name']}</b><br>"
                    f"Commits: {row['supplier_commits_pct']}%<br>"
                    f"Past-Due ASNs: {row['past_due_asns']}<br>"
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
        st.plotly_chart(fig, use_container_width=True)
        
        st.caption("Note: All metrics normalized to 0-100 scale. Larger area indicates superior performance.")
    else:
        st.warning("No suppliers match this category.")