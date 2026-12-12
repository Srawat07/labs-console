"""Fetch the real data: official US public holidays from the Nager.Date API.

Source: https://date.nager.at (public, no key). Endpoint per year:
https://date.nager.at/api/v3/PublicHolidays/{year}/US

Writes db/data/us_holidays.csv with one row per national holiday for 2026
and 2027, so the product can look ahead from the database's as_of date.

Run from the repository root:  uv run python db/fetch_holidays.py
"""

import csv
from pathlib import Path

import requests

DATA_DIR = Path(__file__).parent / "data"
YEARS = [2026, 2027]

rows = []
for year in YEARS:
    reply = requests.get(
        f"https://date.nager.at/api/v3/PublicHolidays/{year}/US", timeout=30
    )
    reply.raise_for_status()
    holidays = reply.json()
    kept = 0
    for holiday in holidays:
        # Keep nationwide holidays; a row with counties applies only to some states.
        if holiday.get("counties") is None:
            rows.append(
                {"holiday_date": holiday["date"], "holiday_name": holiday["name"]}
            )
            kept += 1
    print(f"{year}: API returned {len(holidays)} rows, kept {kept} nationwide holidays")

with open(DATA_DIR / "us_holidays.csv", "w", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=["holiday_date", "holiday_name"])
    writer.writeheader()
    writer.writerows(rows)
print(f"wrote db/data/us_holidays.csv: {len(rows)} rows")
