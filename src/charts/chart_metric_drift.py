# src/charts/chart_metric_drift.py
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np

def generate_metric_drift_chart(vendor_trend, future_df, months_all, commits_upper, commits_lower, ppv_upper, ppv_lower):
    fig = make_subplots(specs=[[{"secondary_y": True}]])

    # Slice indices to only target transition point (last actual month) + predictions
    n_hist = len(vendor_trend)
    forecast_months = months_all[n_hist - 1:]
    
    # Slice limits for Commits
    commits_f_upper = list(commits_upper[n_hist - 1:])
    commits_f_lower = list(commits_lower[n_hist - 1:])
    
    # Slice limits for PPV
    ppv_f_upper = list(ppv_upper[n_hist - 1:])
    ppv_f_lower = list(ppv_lower[n_hist - 1:])

    # 1. Commits Confidence Band (Left Axis - Enhanced Opacity, Forecast Only)
    fig.add_trace(
        go.Scatter(
            x=forecast_months + forecast_months[::-1],
            y=list(np.clip(commits_f_upper, 0, 100)) + list(np.clip(commits_f_lower, 0, 100))[::-1],
            fill='toself',
            fillcolor='rgba(31, 119, 180, 0.22)', # Significantly darker translucent blue
            line=dict(color='rgba(255,255,255,0)'),
            hoverinfo="skip",
            showlegend=False,
            name="Commits Forecast Range"
        ),
        secondary_y=False,
    )

    # 2. PPV Variance Confidence Band (Mapped to Right Axis, Forecast Only)
    fig.add_trace(
        go.Scatter(
            x=forecast_months + forecast_months[::-1],
            y=ppv_f_upper + ppv_f_lower[::-1],
            fill='toself',
            fillcolor='rgba(255, 127, 14, 0.15)', # Elegant orange
            line=dict(color='rgba(255,255,255,0)'),
            hoverinfo="skip",
            showlegend=False,
            name="PPV Forecast Range"
        ),
        secondary_y=True,
    )

    # 3. Actual Commits (Solid Line)
    fig.add_trace(
        go.Scatter(
            x=vendor_trend['month'],
            y=vendor_trend['supplier_commits_pct'],
            name="Commits (Actual)",
            line=dict(color="#1f77b4", width=3),
            mode='lines+markers'
        ),
        secondary_y=False,
    )
    
    # 4. Projected Commits (Dashed Line)
    proj_commits_x = [vendor_trend['month'].iloc[-1]] + list(future_df['month'])
    proj_commits_y = [vendor_trend['supplier_commits_pct'].iloc[-1]] + list(future_df['supplier_commits_pct'])
    fig.add_trace(
        go.Scatter(
            x=proj_commits_x,
            y=proj_commits_y,
            name="Commits (Proj)",
            line=dict(color="#1f77b4", width=3, dash='dash'),
            mode='lines+markers'
        ),
        secondary_y=False,
    )

    # 5. Actual PPV (Solid Line)
    fig.add_trace(
        go.Scatter(
            x=vendor_trend['month'],
            y=vendor_trend['ppv_variance_usd'],
            name="PPV (Actual)",
            line=dict(color="#ff7f0e", width=3),
            mode='lines+markers'
        ),
        secondary_y=True,
    )
    
    # 6. Projected PPV (Dashed Line)
    proj_ppv_x = [vendor_trend['month'].iloc[-1]] + list(future_df['month'])
    proj_ppv_y = [vendor_trend['ppv_variance_usd'].iloc[-1]] + list(future_df['ppv_variance_usd'])
    fig.add_trace(
        go.Scatter(
            x=proj_ppv_x,
            y=proj_ppv_y,
            name="PPV (Proj)",
            line=dict(color="#ff7f0e", width=3, dash='dash'),
            mode='lines+markers'
        ),
        secondary_y=True,
    )

    # Layout & Styling
    fig.update_layout(
        height=380,
        margin=dict(l=20, r=20, t=20, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode="x unified"
    )
    fig.update_yaxes(title_text="Commits (%)", range=[0, 105], secondary_y=False)
    fig.update_yaxes(title_text="PPV Variance ($)", secondary_y=True)

    return fig