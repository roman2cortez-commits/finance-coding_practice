"""Generate a fake CRM export (crm_export.csv) with realistic messiness.

All companies and people are made up. Run once to create sample data:
    python make_sample_data.py
"""
import random
from datetime import date, timedelta

import pandas as pd

random.seed(42)

TODAY = date(2026, 11, 9)
STAGES = ["Identified", "Contacted", "Engaged", "Meeting Held", "Diligence", "Passed"]
VERTICALS = ["Healthcare IT", "Fintech", "GovTech", "Legal Tech", "Supply Chain",
             "HR Tech", "EdTech", "Construction Tech", "Insurance Tech", "Cybersecurity"]
PREFIXES = ["Apex", "Bright", "Cedar", "Delta", "Ember", "Forge", "Granite", "Harbor",
            "Iron", "Juniper", "Keystone", "Lumen", "Maple", "Northwind", "Orbit",
            "Pinnacle", "Quarry", "Ridge", "Summit", "Tidal", "Union", "Vertex",
            "Willow", "Zenith", "Atlas", "Beacon", "Cobalt", "Drift", "Echo", "Falcon"]
SUFFIXES = ["Software", "Systems", "Labs", "Cloud", "Analytics", "Health", "Pay", "Works"]
FIRST = ["Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Sam", "Jamie",
         "Chris", "Pat", "Dana", "Avery", "Quinn", "Reese", "Drew", "Blake"]
LAST = ["Nguyen", "Patel", "Garcia", "Kim", "Smith", "Lopez", "Chen", "Brown",
        "Davis", "Martinez", "Wilson", "Clark", "Lewis", "Young", "Hall"]
OWNERS = ["R. Cortez", "J. Lee", "M. Shah", "K. Brooks"] #names used as a placeholder for demostration purposes 


all_names = [f"{p} {s}" for p in PREFIXES for s in SUFFIXES]
rows = []
for name in random.sample(all_names, 120):
    domain = name.lower().replace(" ", "") + ".com"
    first, last = random.choice(FIRST), random.choice(LAST)
    rows.append({
        "Company": name,
        "Website": f"https://www.{domain}",
        "Contact Name": f"{first} {last}",
        "Contact Email": f"{first.lower()}@{domain}",
        "Title": random.choice(["CEO", "Founder & CEO", "CFO", "COO", "President"]),
        "Vertical": random.choice(VERTICALS),
        "Est. Revenue ($M)": round(random.uniform(3, 80), 1),
        "Employees": random.randint(15, 400),
        "Stage": random.choices(STAGES, weights=[30, 30, 15, 10, 5, 10])[0],
        "Owner": random.choice(OWNERS),
        "Last Activity": TODAY - timedelta(days=random.randint(0, 180)),
    })

df = pd.DataFrame(rows)

# Inject common CRM messiness
dupes = df.sample(15, random_state=1).copy()
dupes["Company"] = dupes["Company"].apply(
    lambda c: random.choice([c.upper(), c + ", Inc.", c + " LLC", "  " + c + " "]))
dupes["Website"] = dupes["Website"].str.replace("https://www.", "http://", regex=False)
dupes["Last Activity"] = dupes["Last Activity"] - timedelta(days=30)
df = pd.concat([df, dupes], ignore_index=True)

for col, n in [("Contact Email", 6), ("Vertical", 5), ("Owner", 4)]:
    df.loc[df.sample(n, random_state=n).index, col] = None
df.loc[df.sample(4, random_state=7).index, "Contact Email"] = "not-an-email"
df.loc[df.sample(6, random_state=8).index, "Stage"] = "contacted "  # bad casing/spaces

df = df.sample(frac=1, random_state=3).reset_index(drop=True)
df.to_csv("crm_export.csv", index=False)
print(f"Wrote crm_export.csv with {len(df)} rows")
