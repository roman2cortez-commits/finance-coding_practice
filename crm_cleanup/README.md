# CRM Cleanup & Pipeline Report

A Python tool that cleans a private equity business development CRM export and
builds a weekly pipeline report in Excel.

Sourcing teams log thousands of founder conversations in a CRM, and the data gets
messy: the same company entered twice ("Apex Software" vs. "APEX SOFTWARE, Inc."),
missing emails, contacts with no owner, and relationships nobody has touched in
months. This script fixes that automatically.

## What it does

1. **Standardizes** company names, website domains, stages, and dates
2. **Removes duplicates** by matching on website domain (or normalized name),
   keeping the most recently updated record
3. **Flags data issues**: missing or invalid emails, missing vertical, no owner,
   unknown stage
4. **Finds stale relationships**: active companies with no activity in 90+ days
5. **Builds a pipeline report** by stage and by deal team member

## Output (`pipeline_report.xlsx`)

| Sheet | Contents |
|---|---|
| Pipeline Summary | Companies, total revenue, avg. days since activity, and stale count per stage |
| By Owner | Each team member's companies by stage |
| Stale - Follow Up | Companies to call this week, oldest first |
| Data Issues | Records that need fixing |
| Duplicates Removed | What was merged, for review |
| Clean CRM | The full cleaned dataset |

## How to run

```bash
pip install pandas openpyxl
python make_sample_data.py              # creates a fake crm_export.csv
python crm_cleanup.py crm_export.csv    # writes pipeline_report.xlsx
```

Options:

```bash
python crm_cleanup.py crm_export.csv --stale-days 60 --as-of 2026-11-09 --output report.xlsx
```

All sample companies and contacts are fictional.
