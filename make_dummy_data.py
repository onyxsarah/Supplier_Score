import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# Set random seed
np.random.seed(42)

suppliers = [
    "Alpha Components Inc.", "Beta Logix LLC", "Gamma Tech Solutions",
    "Delta Manufacturing", "Epsilon Global Logistics", 
    "Zeta Fasteners", "Theta Steel Works", "Iota Rubber Co.", 
    "Kappa Assembly", "Lambda Micro"
]
categories = ["Electronics", "Metals", "Plastics", "Logistics", "Packaging"]
vendor_cats = {s: np.random.choice(categories) for s in suppliers}

# Create 12 months of dates
months = [datetime(2025, i, 1).strftime("%Y-%m") for i in range(1, 13)]

data_list = []

for supplier in suppliers:
    # Base performance levels for each supplier to keep them consistent
    base_commit = np.random.uniform(80, 95)
    base_ppv = np.random.randint(-1000, 5000)
    
    for month in months:
        # Add random noise to simulate real-world monthly fluctuation
        commit_accuracy = np.clip(base_commit + np.random.normal(0, 3), 0, 100)
        past_due = np.random.randint(0, 10)
        lt_dev = np.random.randint(0, 8)
        changes = np.random.randint(0, 5)
        ppv = base_ppv + np.random.normal(0, 500)
        
        # Inject a "Scenario" into the timeline: 
        # Let's say in October 2025, a Tariff/Trade event hits 'Beta Logix'
        news = "Normal operations."
        if supplier == "Beta Logix LLC" and month >= "2025-10":
            ppv += 5000  # Cost spike
            commit_accuracy -= 15 # Reliability drop
            news = "Tariff implementation impact: costs surging, logistics slowed."

        data_list.append({
            "month": month,
            "supplier_name": supplier,
            "category": vendor_cats[supplier],
            "supplier_commits_pct": round(commit_accuracy, 2),
            "past_due_asns": past_due,
            "lead_time_dev_days": lt_dev,
            "commit_changes_count": changes,
            "ppv_variance_usd": round(ppv, 2),
            "recent_news_or_events": news
        })

df = pd.DataFrame(data_list)

# MSI Scoring Logic (Applied monthly)
def calculate_score(row):
    asn_s = max(0, 100 - (row["past_due_asns"] * 6))
    lt_s = max(0, 100 - (row["lead_time_dev_days"] * 8))
    ch_s = max(0, 100 - (row["commit_changes_count"] * 12))
    ppv_s = max(0, 100 - (row["ppv_variance_usd"] / 150))
    
    return round((row["supplier_commits_pct"] * 0.3) + (asn_s * 0.2) + (lt_s * 0.2) + (ch_s * 0.15) + (ppv_s * 0.15), 2)

df["base_score"] = df.apply(calculate_score, axis=1)

df.to_csv("supplier_timeseries_data.csv", index=False)
print("Time-series dataset created! Total rows:", len(df))