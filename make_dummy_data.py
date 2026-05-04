import pandas as pd
import numpy as np

# Set random seed for consistent and reproducible results
np.random.seed(42)

suppliers = [
    "Alpha Components Inc.", "Beta Logix LLC", "Gamma Tech Solutions",
    "Delta Manufacturing", "Epsilon Global Logistics", 
    "Zeta Fasteners", "Theta Steel Works", "Iota Rubber Co.", 
    "Kappa Assembly", "Lambda Micro"
]

categories = ["Electronics", "Metals", "Plastics", "Logistics", "Packaging"]

data = {
    "supplier_id": [f"SUP_{i:03d}" for i in range(1, 11)],
    "supplier_name": suppliers,
    "category": np.random.choice(categories, size=10),
    "on_time_delivery_pct": np.random.uniform(78.0, 99.0, size=10).round(2),
    "defect_rate_pct": np.random.uniform(0.5, 4.8, size=10).round(2),
    "lead_time_days": np.random.randint(14, 55, size=10),
    "spend_volume_usd": np.random.randint(400000, 4800000, size=10),
    "esg_score": np.random.randint(55, 96, size=10),
    "recent_news_or_events": [
        "Normal operations; minor port delays.",
        "Labor shortages in logistics; 2-day delivery lag.",
        "Excellent ESG audit score.",
        "Weather disruption in shipping lane; potential delays.",
        "Component shortages reported in upstream supply.",
        "Consistent and reliable performance.",
        "Steel tariff implementation may increase prices.",
        "Batch quality defect identified; 100% replacement completed.",
        "Cost-reduction program introduced; early results positive.",
        "New facility opening, expected to double capacity."
    ]
}

df = pd.DataFrame(data)

# Calculate a baseline metric to mimic a raw scoring model
df["base_score"] = (
    (df["on_time_delivery_pct"] * 0.4) + 
    ((100 - df["defect_rate_pct"] * 10) * 0.3) + 
    ((60 - df["lead_time_days"]) * 0.3)
).round(2)

# Save to local CSV file
df.to_csv("supplier_data.csv", index=False)
print("Dataset created successfully! Here is a preview:")
print(df.head())