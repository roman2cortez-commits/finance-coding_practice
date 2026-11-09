"""CRM cleanup and pipeline reporting for a PE business development team.

Reads a CRM export (CSV), cleans it, flags data-quality problems and stale
relationships, and writes an Excel report with a pipeline summary.

Usage:
    python crm_cleanup.py crm_export.csv
    python crm_cleanup.py crm_export.csv --stale-days 60 --as-of 2026-11-09
"""
import argparse
import re
import sys
from datetime import date

import pandas as pd

STAGE_ORDER = ["Identified", "Contacted", "Engaged", "Meeting Held", "Diligence", "Passed"]
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
LEGAL_SUFFIXES = re.compile(r"[,\s]+(inc|llc|corp|co|ltd)\.?$", re.IGNORECASE)


# ---------- Step 1: standardize ----------

def normalize_company(name):
    """'  APEX Software, Inc. ' -> 'apex software' so duplicates match."""
    if pd.isna(name):
        return ""
    name = LEGAL_SUFFIXES.sub("", str(name).strip())
    return re.sub(r"\s+", " ", name).lower()


def normalize_domain(url):
    """'http://www.apexsoftware.com/about' -> 'apexsoftware.com'."""
    if pd.isna(url):
        return ""
    url = re.sub(r"^https?://", "", str(url).strip().lower())
    return url.removeprefix("www.").split("/")[0]


def standardize(df):
    df = df.copy()
    df["Company"] = df["Company"].str.strip()
    df["Stage"] = df["Stage"].str.strip().str.title().replace({"Meeting held": "Meeting Held"})
    df["Last Activity"] = pd.to_datetime(df["Last Activity"], errors="coerce")
    df["company_key"] = df["Company"].apply(normalize_company)
    df["domain_key"] = df["Website"].apply(normalize_domain)
    return df


# ---------- Step 2: find and merge duplicates ----------

def deduplicate(df):
    """Treat rows with the same website domain (or same normalized name) as one
    company. Keep the most recently touched row; return (clean, removed)."""
    df = df.sort_values("Last Activity", ascending=False)
    key = df["domain_key"].where(df["domain_key"] != "", df["company_key"])
    is_dupe = key.duplicated(keep="first")
    return df[~is_dupe].copy(), df[is_dupe].copy()


# ---------- Step 3: flag data-quality issues ----------

def flag_issues(df):
    issues = []
    for _, row in df.iterrows():
        problems = []
        email = row.get("Contact Email")
        if pd.isna(email) or str(email).strip() == "":
            problems.append("Missing email")
        elif not EMAIL_PATTERN.match(str(email)):
            problems.append("Invalid email")
        if pd.isna(row.get("Vertical")):
            problems.append("Missing vertical")
        if pd.isna(row.get("Owner")):
            problems.append("No owner assigned")
        if row.get("Stage") not in STAGE_ORDER:
            problems.append(f"Unknown stage '{row.get('Stage')}'")
        issues.append("; ".join(problems))
    df = df.copy()
    df["Data Issues"] = issues
    return df


# ---------- Step 4: stale relationships ----------

def add_staleness(df, as_of, stale_days):
    df = df.copy()
    df["Days Since Activity"] = (pd.Timestamp(as_of) - df["Last Activity"]).dt.days
    active = ~df["Stage"].isin(["Passed"])
    df["Stale"] = active & (df["Days Since Activity"] > stale_days)
    return df


# ---------- Step 5: pipeline report ----------

def pipeline_summary(df):
    summary = (df.groupby("Stage")
                 .agg(Companies=("Company", "count"),
                      Total_Revenue_M=("Est. Revenue ($M)", "sum"),
                      Avg_Days_Since_Activity=("Days Since Activity", "mean"),
                      Stale=("Stale", "sum"))
                 .reindex(STAGE_ORDER).fillna(0))
    summary["Total_Revenue_M"] = summary["Total_Revenue_M"].round(1)
    summary["Avg_Days_Since_Activity"] = summary["Avg_Days_Since_Activity"].round(0)
    summary = summary.astype({"Companies": int, "Stale": int})
    return summary.reset_index()


def owner_summary(df):
    return (pd.crosstab(df["Owner"].fillna("Unassigned"), df["Stage"])
              .reindex(columns=STAGE_ORDER, fill_value=0)
              .assign(Stale=df.groupby(df["Owner"].fillna("Unassigned"))["Stale"].sum())
              .reset_index())


def write_report(path, clean, removed, summary, owners):
    out_cols = ["Company", "Website", "Contact Name", "Contact Email", "Title",
                "Vertical", "Est. Revenue ($M)", "Employees", "Stage", "Owner",
                "Last Activity", "Days Since Activity", "Stale", "Data Issues"]
    stale = clean[clean["Stale"]].sort_values("Days Since Activity", ascending=False)
    issues = clean[clean["Data Issues"] != ""]

    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        summary.to_excel(writer, sheet_name="Pipeline Summary", index=False)
        owners.to_excel(writer, sheet_name="By Owner", index=False)
        stale[out_cols].to_excel(writer, sheet_name="Stale - Follow Up", index=False)
        issues[out_cols].to_excel(writer, sheet_name="Data Issues", index=False)
        removed[out_cols[:11]].to_excel(writer, sheet_name="Duplicates Removed", index=False)
        clean[out_cols].to_excel(writer, sheet_name="Clean CRM", index=False)

        for ws in writer.book.worksheets:
            ws.freeze_panes = "A2"
            for column in ws.columns:
                width = max(len(str(c.value or "")) for c in column)
                ws.column_dimensions[column[0].column_letter].width = min(width + 2, 40)


def main():
    parser = argparse.ArgumentParser(description="Clean a CRM export and build a pipeline report.")
    parser.add_argument("csv_path")
    parser.add_argument("--stale-days", type=int, default=90)
    parser.add_argument("--as-of", default=date.today().isoformat())
    parser.add_argument("--output", default="pipeline_report.xlsx")
    args = parser.parse_args()

    try:
        raw = pd.read_csv(args.csv_path)
    except FileNotFoundError:
        sys.exit(f"Error: file not found: {args.csv_path}")

    df = standardize(raw)
    clean, removed = deduplicate(df)
    clean = add_staleness(flag_issues(clean), args.as_of, args.stale_days)
    summary = pipeline_summary(clean)
    owners = owner_summary(clean)
    write_report(args.output, clean, removed, summary, owners)

    print(f"Rows in export:        {len(raw)}")
    print(f"Duplicates removed:    {len(removed)}")
    print(f"Unique companies:      {len(clean)}")
    print(f"Rows with data issues: {(clean['Data Issues'] != '').sum()}")
    print(f"Stale (> {args.stale_days} days):    {clean['Stale'].sum()}")
    print("\nPipeline summary:")
    print(summary.to_string(index=False))
    print(f"\nReport written to {args.output}")


if __name__ == "__main__":
    main()
