import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# Set random seed for consistency
np.random.seed(42)

# --- CONFIGURING VARIABLE COMPETITION DEPTH ---
categories = ["Electronics", "Metals", "Plastics", "Logistics", "Packaging"]

category_mapping = {
    "Electronics": ["Alpha Components Inc.", "Lambda Micro", "Omicron Circuits"],
    "Metals": ["Theta Steel Works", "Beta Logix LLC", "Sigma Foundry", "Titan Ironworks"],
    "Plastics": ["Gamma Tech Solutions", "Iota Rubber Co.", "Upsilon Polymers"],
    "Logistics": ["Epsilon Global Logistics", "Zeta Fasteners", "Rho Freight Systems", "Apex Supply Chain", "Horizon Freight"],
    "Packaging": ["Delta Manufacturing", "Kappa Assembly", "Phi Container Corp.", "BoxCraft Solutions"]
}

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

scenario_start_date = dates[-3] 
data_list = []

# Cleaned templates without the string formatting bloat
clean_logs = [
    "Operations standard; baseline tracking within acceptable tolerances.",
    "All shipments cleared customs and departed distribution centers on schedule.",
    "Routine annual ISO-9001 facility quality audit completed with zero non-conformances.",
    "Routine renewal of customs compliance certification processed successfully at port of entry.",
    "Carrier insurance documentation reviewed and updated in compliance with corporate master services agreement.",
    "Supplier ERP software minor version update completed successfully; normal system latency verified.",
    "Scheduled preventive maintenance on key production line completed with zero downtime incidents.",
    "Supplier internal facility safety drill completed; production paused for scheduled 45-minute window.",
    "Weekly quality assurance spot-check completed on manufacturing floor; zero defects recorded.",
    "Advanced Shipping Notices (ASNs) transmitting successfully via automated EDI channels."
]

minor_logs = [
    "Minor packaging cosmetic scuffs flagged at receiving dock.",
    "Temporary forklift maintenance breakdown caused minor loading delay.",
    "Scheduled software update to supplier ERP caused an order confirmation delay.",
    "Minor quality control deviation resolved during in-line production inspection.",
    "Brief sub-assembly equipment adjustment caused a minor 4-hour manufacturing lag.",
    "Brief staging yard bottleneck delayed outbound carrier departure by 90 minutes; line haul transit unaffected.",
    "Minor barcode printer calibration issue resolved by on-site logistics technician within 30 minutes."
]

moderate_logs = [
    "Customs clearance inspection delay at port of entry; resolved in 48 hours.",
    "Weather-related transportation delay due to regional storm system; cleared within 72 hours.",
    "Moderate: Power outage at production site due to grid failure caused a 2-day halt.",
    "Localized regional carrier bottleneck delayed cross-dock transfer by 48 hours.",
    "Raw material delivery delay forced a temporary 24-hour manufacturing re-scheduling."
]

critical_logs = [
    "Critical: Labor strike at assembly plant forced a 5-day manufacturing halt.",
    "Critical: Major fire incident at primary warehouse resulted in active inventory loss.",
    "Significant: Severe regional flooding damaged facility machinery and stopped production.",
    "Critical: IT infrastructure cyber breach compromised order processing channels for 1 week."
]

for supplier in suppliers:
    cat = vendor_cats[supplier]
    
    base_commit = np.random.uniform(85, 96)
    base_ppv = np.random.randint(-1200, 2500)
    
    for date_str in dates:
        commit_accuracy = np.clip(base_commit + np.random.normal(0, 2.0), 0, 100)
        past_due = np.random.randint(0, 4)
        lt_dev = np.random.randint(0, 4)
        changes = np.random.randint(0, 3)
        ppv = base_ppv + np.random.normal(0, 200)
        
        # Isolate the clock time cleanly
        random_hour = np.random.randint(7, 17)
        random_min = np.random.randint(10, 59)
        system_time = f"{random_hour:02d}:{random_min:02d} MST"

        severity_tier = np.random.choice(
            ["clean", "minor", "moderate", "critical"], 
            p=[0.50, 0.40, 0.08, 0.02]
        )
        
        if severity_tier == "clean":
            incident_log = np.random.choice(clean_logs)
        elif severity_tier == "minor":
            incident_log = np.random.choice(minor_logs)
        elif severity_tier == "moderate":
            incident_log = f"[WARNING] {np.random.choice(moderate_logs)}"
        else:
            incident_log = f"[ALERT] {np.random.choice(critical_logs)}"
            commit_accuracy -= 12
            lt_dev += 4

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
                    incident_log = "[COMPLIANCE ALERT] CRITICAL: Shipment held at border security check due to tariff paperwork audit."
        elif cat == "Logistics" and date_str >= scenario_start_date:
            news = "Regional fuel surcharge index increases by 12.5% affecting trailing spot-market rates."
            ppv += 1200
        elif cat == "Packaging":
            news = "Corrugated board raw material prices stabilizing after paper mill supply corrections."

        data_list.append({
            "month": date_str,
            "logging_time": system_time,  # 🌟 NEW CLEAN COLUMN
            "supplier_name": supplier,
            "category": cat,
            "supplier_commits_pct": round(max(0.0, min(100.0, commit_accuracy)), 2),
            "past_due_asns": int(past_due),
            "lead_time_dev_days": int(lt_dev),
            "commit_changes_count": int(changes),
            "ppv_variance_usd": round(ppv, 2),
            "recent_news_or_events": news,
            "historical_incident_log": incident_log
        })

df = pd.DataFrame(data_list)

def calculate_score(row):
    asn_s = np.clip(100 - (row["past_due_asns"] * 6), 0, 100)
    lt_s = np.clip(100 - (row["lead_time_dev_days"] * 8), 0, 100)
    ch_s = np.clip(100 - (row["commit_changes_count"] * 12), 0, 100)
    ppv_s = np.clip(100 - (row["ppv_variance_usd"] / 150), 0, 100)
    return round((row["supplier_commits_pct"] * 0.3) + (asn_s * 0.2) + (lt_s * 0.2) + (ch_s * 0.15) + (ppv_s * 0.15), 2)

df["base_score"] = df.apply(calculate_score, axis=1)
df.to_csv("supplier_timeseries_data.csv", index=False)