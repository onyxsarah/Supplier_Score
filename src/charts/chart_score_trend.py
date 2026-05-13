# src/charts/chart_score_trend.py
import plotly.graph_objects as go
import numpy as np

def generate_score_trend_chart(vendor_trend, future_df, months_all, score_upper, score_lower):
    fig = go.Figure()

    # Slice math arrays to ONLY grab the last historical point + the future points
    n_hist = len(vendor_trend)
    forecast_months = months_all[n_hist - 1:]
    forecast_upper = list(score_upper[n_hist - 1:])
    forecast_lower = list(score_lower[n_hist - 1:])

    # 1. Shaded Band (ONLY on the projected/transition slice - Hidden from legend)
    fig.add_trace(go.Scatter(
        x=forecast_months + forecast_months[::-1],
        y=list(np.clip(forecast_upper, 0, 100)) + list(np.clip(forecast_lower, 0, 100))[::-1],
        fill='toself',
        fillcolor='rgba(31, 119, 180, 0.20)', # Enhanced opacity blue
        line=dict(color='rgba(255,255,255,0)'),
        hoverinfo="skip",
        showlegend=False,
        name="Performance Score 95% Confidence Interval"
    ))

    # 2. Actual Performance Score (Solid Line)
    fig.add_trace(go.Scatter(
        x=vendor_trend['month'],
        y=vendor_trend['base_score'],
        name="Actual Performance Score",
        line=dict(color="#1f77b4", width=3),
        mode='lines+markers'
    ))
    
    # 3. Projected Performance Score (Dashed Line)
    proj_score_x = [vendor_trend['month'].iloc[-1]] + list(future_df['month'])
    proj_score_y = [vendor_trend['base_score'].iloc[-1]] + list(future_df['base_score'])
    
    fig.add_trace(go.Scatter(
        x=proj_score_x,
        y=proj_score_y,
        name="Projected Performance Score",
        line=dict(color="#1f77b4", width=3, dash='dash'),
        mode='lines+markers'
    ))

    fig.update_layout(
        height=380,
        margin=dict(l=20, r=20, t=20, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode="x unified"
    )
    fig.update_yaxes(title_text="Performance Score", range=[0, 105])

    return fig