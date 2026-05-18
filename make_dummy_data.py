import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# Set random seed for consistency
np.random.seed(42)

# --- CONFIGURING VARIABLE COMPETITION DEPTH ---
# All categories have at least 3 competitors; some are scaled up to 4 or 5.
categories = ["Electronics", "Metals", "Plastics", "Logistics", "Packaging"]

category_mapping = {
    "Electronics": [
        "Alpha Components Inc.", "Lambda Micro", "Omicron Circuits"
    ],  # 3 Competitors
    "Metals": [
        "Theta Steel Works", "Beta Logix LLC", "Sigma Foundry", "Titan Ironworks"
    ],  # 4 Competitors
    "Plastics": [
        "Gamma Tech Solutions", "Iota Rubber Co.", "Upsilon Polymers"
    ],  # 3 Competitors
    "Logistics": [
        "Epsilon Global Logistics", "Zeta Fasteners", "Rho Freight Systems", 
        "Apex Supply Chain", "Horizon Freight"
    ],  # 5 Competitors
    "Packaging": [
        "Delta Manufacturing", "Kappa Assembly", "Phi Container Corp.", "BoxCraft Solutions"
    ]   # 4 Competitors
}

# Flatten the mapping to easily look up a supplier's category
vendor_cats = {}
suppliers = []
for cat, vendor_list in category_mapping.items():
    suppliers.extend(vendor_list)
    for vendor in vendor_list:
        vendor_cats[vendor] = cat

# --- EXACT DAILY TIMELINE ENGINE ---
today = datetime.today()
dates = []
for i in range(12):
    past_date = today - timedelta(days=i * 30)
    dates.append(past_date.strftime("%Y-%m-%d"))
dates.sort()

# Macro scenario starts 3 periods ago
scenario_start_date = dates[-3] 

data_list = []

# Historical operational incident log templates
incident_templates = [
    "Minor packaging cosmetic scuffs flagged at receiving dock.",
    "Customs clearance inspection delay at port of entry. Resolved in 48 hours.",
    "Routine annual ISO-9001 facility quality audit completed with zero non-conformances.",
    "Temporary forklift maintenance breakdown caused minor loading delay.",
    "Scheduled software update to supplier ERP caused an order confirmation delay.",
    "No operational anomalies reported this period."
]

for supplier in suppliers:
    cat = vendor_cats[supplier]
    
    # Establish distinct baselines so suppliers don't perform identically
    base_commit = np.random.uniform(82, 96)
    base_ppv = np.random.randint(-1200, 3500)
    
    for date_str in dates:
        commit_accuracy = np.clip(base_commit + np.random.normal(0, 2.5), 0, 100)
        past_due = np.random.randint(0, 6)
        lt_dev = np.random.randint(0, 5)
        changes = np.random.randint(0, 4)
        ppv = base_ppv + np.random.normal(0, 300)
        
        # Pick a random historical operational incident log text
        incident_log = np.random.choice(incident_templates)
        
        # Dynamic, context-aware Category News Scenarios
        news = "Normal sector operations. Steady demand."
        
        if cat == "Electronics":
            if date_str >= scenario_start_date:
                news = "Global semiconductor fabrication plant maintenance tightening wafer supply."
                commit_accuracy -= 6
                lt_dev += 2
        elif cat == "Metals":
            if date_str >= scenario_start_date:
                news = "Tariff implementation impact: localized raw material costs surging, logistics slowed."
                if supplier == "Beta Logix LLC":
                    ppv += 4500  
                    commit_accuracy -= 14 
                    incident_log = "CRITICAL: Shipment held at border security check due to tariff paperwork audit."
        elif cat == "Logistics" and date_str >= scenario_start_date:
            news = "Regional fuel surcharge index increases by 12.5% affecting trailing spot-market rates."
            ppv += 1200
        elif cat == "Packaging":
            news = "Corrugated board raw material prices stabilizing after paper mill supply corrections."

        data_list.append({
            "month": date_str,
            "supplier_name": supplier,
            "category": cat,
            "supplier_commits_pct": round(commit_accuracy, 2),
            "past_due_asns": past_due,
            "lead_time_dev_days": lt_dev,
            "commit_changes_count": changes,
            "ppv_variance_usd": round(ppv, 2),
            "recent_news_or_events": news,
            "historical_incident_log": incident_log
        })

df = pd.DataFrame(data_list)

# Scoring Logic Engine
def calculate_score(row):
    asn_s = max(0, 100 - (row["past_due_asns"] * 6))
    lt_s = max(0, 100 - (row["lead_time_dev_days"] * 8))
    ch_s = max(0, 100 - (row["commit_changes_count"] * 12))
    ppv_s = max(0, 100 - (row["ppv_variance_usd"] / 150))
    return round((row["supplier_commits_pct"] * 0.3) + (asn_s * 0.2) + (lt_s * 0.2) + (ch_s * 0.15) + (ppv_s * 0.15), 2)

df["base_score"] = df.apply(calculate_score, axis=1)

df.to_csv("supplier_timeseries_data.csv", index=False)
print("Expanded variable-competitor time-series dataset successfully created!")
print(f"Total rows generated: {len(df)} (20 Suppliers total across 5 categories)")