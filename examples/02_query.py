"""
Example 02 — Running queries and iterating results

Covers:
  conn.query(sql)      → AdsStatement
  stmt.fetch_assoc()   → dict | None
  stmt.fetch_row()     → list | None
  stmt.fetch_all()     → list[dict]
  Iteration with ``for row in stmt``
  conn.execute(sql)    → None  (INSERT / UPDATE / DELETE / DDL)
  AdsStatement context manager (``with`` statement)
"""
import sys
sys.path.insert(0, r'F:\Python_ads\bin')

import ads
from config import make_connection

conn = make_connection()

# ---------------------------------------------------------------------------
# 1. Fetch rows one at a time with fetch_assoc()
# ---------------------------------------------------------------------------
stmt = conn.query("SELECT CustID, Name, Balance FROM customers ORDER BY Name")

print("--- fetch_assoc loop ---")
while True:
    row = stmt.fetch_assoc()
    if row is None:
        break
    print(f"  {row['CustID']:5d}  {row['Name']:<30}  {row['Balance']:10.2f}")

stmt.close()

# ---------------------------------------------------------------------------
# 2. Iterate with ``for`` — yields dicts until StopIteration
# ---------------------------------------------------------------------------
print("\n--- for-loop iteration ---")
with conn.query("SELECT InvNo, InvDate, Total FROM invoices "
                "WHERE Total > 1000 ORDER BY InvDate DESC") as stmt:
    for row in stmt:
        print(f"  #{row['InvNo']}  {row['InvDate']}  {row['Total']}")

# ---------------------------------------------------------------------------
# 3. Fetch all rows at once
# ---------------------------------------------------------------------------
stmt  = conn.query("SELECT TOP 10 Name, Balance FROM customers ORDER BY Balance DESC")
rows  = stmt.fetch_all()
stmt.close()

print(f"\nTop 10 by balance ({len(rows)} rows):")
for r in rows:
    print(f"  {r['Name']:<30}  {r['Balance']:10.2f}")

# ---------------------------------------------------------------------------
# 4. Fetch as indexed list with fetch_row()
# ---------------------------------------------------------------------------
stmt = conn.query("SELECT Name, Status FROM customers WHERE Status = 'ACTIVE'")
print("\n--- fetch_row (active customers) ---")
while True:
    row = stmt.fetch_row()
    if row is None:
        break
    print(f"  {row[0]:<30}  {row[1]}")
stmt.close()

# ---------------------------------------------------------------------------
# 5. Column metadata
# ---------------------------------------------------------------------------
stmt = conn.query("SELECT CustID, Name, Balance FROM customers WHERE 1=0")
print(f"\nColumn count: {stmt.column_count()}")
stmt.close()

# ---------------------------------------------------------------------------
# 6. Non-SELECT via execute()
# ---------------------------------------------------------------------------
conn.execute("UPDATE settings SET Value = '1' WHERE Key = 'maintenance'")
print("\nSettings updated.")

conn.close()
