import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from src.utils import render_dashboard_glossary

def _usd(x):
    """Format dollars with the sign before the symbol, e.g. -$450.78."""
    return f"-${abs(x):,.2f}" if x < 0 else f"${x:,.2f}"


def _days(x):
    return f"{x:g} day" if x == 1 else f"{x:g} days"


def render_supplier_selection_story(df, selected_category):
    st.markdown(f"## 🏆 Strategic Sourcing Selection: {selected_category}")
    st.write("An automated evaluation of operational reliability and cost control to identify our optimal sourcing partner.")
    
    # 1. Isolate the most recent snapshot of data for the category
    latest_month = df["month"].max()
    cat_df = df[(df["month"] == latest_month) & (df["category"] == selected_category)].copy()
    
    if cat_df.empty:
        st.warning("No supplier data found for this category context.")
        return

    # 2. Identify leaders based on specific procurement goals
    champion = cat_df.sort_values(by="base_score", ascending=False).iloc[0]
    # PPV = actual price minus standard price, so the lowest (most negative) value is the most favorable.
    cost_leader = cat_df.sort_values(by="ppv_variance_usd", ascending=True).iloc[0]
    delivery_leader = cat_df.sort_values(by="supplier_commits_pct", ascending=False).iloc[0]
    
    # --- SECTION A: RECOMMENDATION & SCORES AT THE TOP ---
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown(f"### 🎯 Recommended Sourcing Champion: **{champion['supplier_name']}**")
        
        # Build the justification from the data itself, so every claim matches the table below.
        name = champion['supplier_name']
        commits_avg = cat_df['supplier_commits_pct'].mean()
        lt_avg = cat_df['lead_time_dev_days'].mean()
        lt_best = cat_df.sort_values(by="lead_time_dev_days", ascending=True).iloc[0]

        lines = [
            f"**Why select {name}?**\n",
            f"* **Overall Health:** {name} has the highest composite score in the *{selected_category}* "
            f"category at **{champion['base_score']}/100**.",
        ]

        # Commitments: state where the champion sits relative to the category, good or bad
        if champion['supplier_commits_pct'] >= commits_avg:
            lines.append(
                f"* **Order Commitments:** Confirms **{champion['supplier_commits_pct']}%** of orders, "
                f"above the category average of {commits_avg:.1f}%."
            )
        else:
            lines.append(
                f"* **Watch Item, Order Commitments:** Confirms **{champion['supplier_commits_pct']}%** of orders, "
                f"below the category average of {commits_avg:.1f}% "
                f"({delivery_leader['supplier_name']} leads at {delivery_leader['supplier_commits_pct']}%)."
            )

        # Lead time: only call it a strength when it actually is one
        if champion['supplier_name'] == lt_best['supplier_name']:
            lines.append(
                f"* **Delivery Predictability:** Lowest lead-time deviation in the category "
                f"(**{_days(champion['lead_time_dev_days'])}**)."
            )
        elif champion['lead_time_dev_days'] <= lt_avg:
            lines.append(
                f"* **Delivery Predictability:** Lead-time deviation of **{_days(champion['lead_time_dev_days'])}**, "
                f"better than the category average of {lt_avg:.1f} days."
            )
        else:
            lines.append(
                f"* **Watch Item, Lead Time:** Deviation of **{_days(champion['lead_time_dev_days'])}** is above the "
                f"category average of {lt_avg:.1f} days ({lt_best['supplier_name']} is lowest at "
                f"{_days(lt_best['lead_time_dev_days'])})."
            )

        # Cost: name the trade-off plainly
        if champion['supplier_name'] == cost_leader['supplier_name']:
            lines.append(
                f"* **Cost Control:** Also has the most favorable (lowest) Purchase Price Variance in the category "
                f"(**{_usd(champion['ppv_variance_usd'])}**)."
            )
        else:
            lines.append(
                f"* **Cost Trade-off:** {cost_leader['supplier_name']} has the most favorable (lowest) Purchase Price Variance "
                f"(**{_usd(cost_leader['ppv_variance_usd'])}** vs. {_usd(champion['ppv_variance_usd'])}). "
                f"The recommendation favors {name}'s overall score; a buyer should weigh that cost gap."
            )

        justification_text = "\n".join(lines)

        st.info(justification_text)

    with col2:
        st.markdown("### 📊 Selection Context")
        
        # --- DYNAMIC THRESHOLD COLOR LOGIC ---
        # 1. Performance Score Variance Calculation
        score_avg = cat_df['base_score'].mean()
        score_diff = champion['base_score'] - score_avg
        # Check if variance is within the 3-point dead-band threshold
        score_color_mode = "off" if abs(score_diff) <= 3.0 else "normal"
        
        st.metric(
            label="Category Top Performance", 
            value=f"{champion['base_score']}/100", 
            delta=f"{round(score_diff, 1)} pts vs avg",
            delta_color=score_color_mode
        )
        
        # 2. Delivery Standard Variance Calculation
        commits_avg = cat_df['supplier_commits_pct'].mean()
        commits_diff = champion['supplier_commits_pct'] - commits_avg
        # Check if percentage deviation is within the 3% dead-band threshold
        commits_color_mode = "off" if abs(commits_diff) <= 3.0 else "normal"

        st.metric(
            label="Category Delivery Standard", 
            value=f"{champion['supplier_commits_pct']}% Commits",
            delta=f"{round(commits_diff, 1)} pp vs avg",
            delta_color=commits_color_mode
        )

    st.write("---")

# --- SECTION B: THE DATA TABLE (BOTTOM) ---
    st.write("### 📋 Current Category Overview Table")
    
    # 1. Build, SORT BY BASE_SCORE (Descending), and rename columns
    display_df = (
        cat_df.sort_values(by="base_score", ascending=False)
        .set_index("supplier_name")[
            ["base_score", "supplier_commits_pct", "lead_time_dev_days", "ppv_variance_usd"]
        ].rename(columns={
            "base_score": "Composite Performance Score",
            "supplier_commits_pct": "Supplier Commitments (%)",
            "lead_time_dev_days": "Lead Time Deviation (Days)",
            "ppv_variance_usd": "Purchase Price Variance ($)"
        })
    )
    
    # 2. Fix the index header name from 'supplier_name' to 'Supplier Name'
    display_df = display_df.rename_axis("Supplier Name")

    # 3. Define the row-highlighting function
    def highlight_max_row(row):
        max_score = display_df["Composite Performance Score"].max()
        if row["Composite Performance Score"] == max_score:
            return ['background-color: rgba(46, 204, 113, 0.2); color: white;'] * len(row)
        return [''] * len(row)

    # 4. Apply the style engine and formatting rules
    styled_df = (
        display_df.style
        .apply(highlight_max_row, axis=1)
        .format({
            "Composite Performance Score": "{:.2f}",
            "Supplier Commitments (%)": "{:.2f}%",
            "Lead Time Deviation (Days)": "{:.0f}",
            "Purchase Price Variance ($)": "${:,.2f}"
        })
    )

    # Pass the sorted and styled object directly to st.dataframe
    st.dataframe(styled_df, width='stretch', hide_index=False)
    
    # --- SECTION C: THE RADAR GRAPH (MIDDLE) ---
    st.write("### 🕸️ Competitive Vector Analysis")
    
    # NORMALIZATION LOGIC: Transform raw metrics into 0-100 scores for the radar axes
    cat_df['asn_score'] = cat_df['past_due_asns'].apply(lambda x: max(0.0, 100.0 - (x * 6.5)))
    cat_df['lt_score'] = cat_df['lead_time_dev_days'].apply(lambda x: max(0.0, 100.0 - (x * 8.0)))
    cat_df['ppv_score'] = cat_df['ppv_variance_usd'].apply(lambda x: max(0.0, 100.0 - (x / 150.0)))
    cat_df['change_score'] = cat_df['commit_changes_count'].apply(lambda x: max(0.0, 100.0 - (x * 12.5)))

    # Define the cleaned, expanded axes for the radar chart layout
    radar_categories = [
        'Supplier Commitments (%)', 
        'Advance Shipping Notice Reliability', 
        'Lead Time Deviation Score', 
        'Purchase Price Variance Score', 
        'Schedule Predictability'
    ]
    closed_categories = radar_categories + [radar_categories[0]]
    
    fig = go.Figure()
    
    for _, row in cat_df.iterrows():
        raw_scores = [
            row['supplier_commits_pct'],
            row['asn_score'],
            row['lt_score'],
            row['ppv_score'],
            row['change_score']
        ]
        closed_scores = raw_scores + [raw_scores[0]]

        fig.add_trace(go.Scatterpolar(
            r=closed_scores,
            theta=closed_categories,
            fill='toself',
            fillcolor='rgba(0, 110, 255, 0.05)', # Ultra translucent to support overlapping layers smoothly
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
                range=[0, 100],
                showticklabels=False
            )
        ),
        showlegend=True,
        title=f"Category Performance Overlap Footprint ({latest_month})",
        height=550,
        margin=dict(t=40, b=40, l=40, r=40)
    )
    st.plotly_chart(fig, width="stretch")
    st.caption("💡 *Note: All metrics normalized to a 0-100 scale. A larger shaded footprint indicates superior performance across multiple operations.*")

    st.write("---")
    
    # Render the system glossary right at the footer line
    render_dashboard_glossary()