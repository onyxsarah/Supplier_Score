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

# --- EXACT DAILY TIMELINE ENGINE ---
# Set the final anchor point to exactly today's date
today = datetime.today()
dates = []

# Step backward in exact 30-day increments for 12 data points
for i in range(12):
    past_date = today - timedelta(days=i * 30)
    dates.append(past_date.strftime("%Y-%m-%d"))

# Sort chronologically so the oldest date is first
dates.sort()

# Dynamically find the date flag for our disruption scenario (3 periods ago)
scenario_start_date = dates[-3] 

data_list = []

for supplier in suppliers:
    # Base performance levels for each supplier to keep them consistent
    base_commit = np.random.uniform(80, 95)
    base_ppv = np.random.randint(-1000, 5000)
    
    for date_str in dates:
        # Add random noise to simulate real-world monthly fluctuation
        commit_accuracy = np.clip(base_commit + np.random.normal(0, 3), 0, 100)
        past_due = np.random.randint(0, 10)
        lt_dev = np.random.randint(0, 8)
        changes = np.random.randint(0, 5)
        ppv = base_ppv + np.random.normal(0, 500)
        
        # Inject the tariff scenario using the exact rolling date threshold
        news = "Normal operations."
        if supplier == "Beta Logix LLC" and date_str >= scenario_start_date:
            ppv += 5000  # Cost spike
            commit_accuracy -= 15 # Reliability drop
            news = "Tariff implementation impact: costs surging, logistics slowed."

        data_list.append({
            "month": date_str,  # Kept column name as 'month' so your frontend queries don't break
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

# Scoring Logic (Applied monthly/per interval)
def calculate_score(row):
    asn_s = max(0, 100 - (row["past_due_asns"] * 6))
    lt_s = max(0, 100 - (row["lead_time_dev_days"] * 8))
    ch_s = max(0, 100 - (row["commit_changes_count"] * 12))
    ppv_s = max(0, 100 - (row["ppv_variance_usd"] / 150))
    
    return round((row["supplier_commits_pct"] * 0.3) + (asn_s * 0.2) + (lt_s * 0.2) + (ch_s * 0.15) + (ppv_s * 0.15), 2)

df["base_score"] = df.apply(calculate_score, axis=1)

df.to_csv("supplier_timeseries_data.csv", index=False)
print("Time-series dataset created! Total rows:", len(df))
print(f"Generated Date Range: {dates[0]} through {dates[-1]}")