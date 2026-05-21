"""
Example 04 — ISAM table navigation with AdsTable

AdsTable bypasses the SQL engine and works directly with the physical
table file.  It is faster for sequential scans, record-by-record edits,
and append operations.  Use indexes (set_order / seek_key) for fast lookups.

Covers:
  AdsTable(conn, path, type, lock, charset, mode)
  goto_top()  goto_bottom()  goto_record(n)
  skip(n)     at_eof()  at_bof()
  get_string()  get_long()  get_double()  get_logical()
  set_string()  set_long()  set_double()  set_logical()
  write_record()     cancel_update()
  append_record()    delete_record()
  record_count()     record_num()
  get_record()       — returns all fields as a dict
  set_order(tag)     — activate index for ordered navigation
  seek_key(key)      — binary search by index key
  create_index(...)  — create a new index file / tag
  close()
"""
import sys
sys.path.insert(0, r'F:\Python_ads\bin')

import ads
from config import make_connection

conn = make_connection()

TABLE_PATH = r'\\SERVER:6262\SHARE\data\customers.adt'

# ---------------------------------------------------------------------------
# 1. Open a table directly (physical .adt or .dbf path)
# ---------------------------------------------------------------------------
tbl = ads.AdsTable(
    conn, TABLE_PATH,
    ads.ADS_ADT,
    ads.ADS_COMPATIBLE_LOCKING,
    ads.ADS_ANSI,
    ads.ADS_SHARED,
)

print(f"Records in customers: {tbl.record_count()}")

# ---------------------------------------------------------------------------
# 2. Sequential scan using get_record() (returns dict of all fields)
# ---------------------------------------------------------------------------
tbl.goto_top()
count = 0
print("\n--- Full table scan ---")
while not tbl.at_eof():
    row = tbl.get_record()
    print(f"  {row['CustID']:5d}  {row['Name']:<30}  {row['Balance']:10.2f}")
    tbl.skip(1)
    count += 1
print(f"Scanned {count} records.")

# ---------------------------------------------------------------------------
# 3. Field-by-field reads
# ---------------------------------------------------------------------------
tbl.goto_record(1)
cust_id = tbl.get_long  ('CustID')
name    = tbl.get_string('Name').strip()
balance = tbl.get_double('Balance')
active  = tbl.get_logical('Active')
print(f"\nRecord 1: #{cust_id} {name}  bal={balance}  active={active}")

# ---------------------------------------------------------------------------
# 4. Backward scan from the bottom
# ---------------------------------------------------------------------------
tbl.goto_bottom()
print("\nLast 3 records (reverse):")
for _ in range(3):
    if tbl.at_bof():
        break
    print(f"  #{tbl.record_num()}  {tbl.get_string('Name').strip()}")
    tbl.skip(-1)

# ---------------------------------------------------------------------------
# 5. Edit fields on the current record
# ---------------------------------------------------------------------------
tbl.goto_record(1)
tbl.set_string ('Status',  'ACTIVE')
tbl.set_double ('Balance', 500.00)
tbl.write_record()
print("\nRecord 1 updated.")

# Discard edits instead:
# tbl.cancel_update()

# ---------------------------------------------------------------------------
# 6. Append a new record
# ---------------------------------------------------------------------------
tbl.append_record()          # positions on blank new record
tbl.set_long   ('CustID',  9999)
tbl.set_string ('Name',    'Test Customer')
tbl.set_string ('Status',  'NEW')
tbl.set_double ('Balance', 0.0)
tbl.set_logical('Active',  True)
tbl.write_record()
print(f"New record appended at #{tbl.record_num()}.")

# ---------------------------------------------------------------------------
# 7. Delete the record we just appended
# ---------------------------------------------------------------------------
tbl.delete_record()
print("Record deleted (logically marked).")

# ---------------------------------------------------------------------------
# 8. Create an index on the open table then navigate by it
# ---------------------------------------------------------------------------
INDEX_PATH = r'\\SERVER:6262\SHARE\data\customers.cdx'

tbl.create_index(INDEX_PATH, 'NAME', 'UPPER(Name)', ads.ADS_ASCENDING)
print("\nIndex on Name created.")

tbl.set_order('NAME')        # activate the NAME tag

print("\nCustomers in name order:")
tbl.goto_top()
while not tbl.at_eof():
    print(f"  {tbl.get_string('Name').strip()}")
    tbl.skip(1)

# ---------------------------------------------------------------------------
# 9. Seek to an exact key
# ---------------------------------------------------------------------------
found = tbl.seek_key('TEST CUSTOMER')
if found:
    print(f"\nFound: #{tbl.record_num()}  {tbl.get_string('Name').strip()}")
else:
    print("\nKey not found.")

# ---------------------------------------------------------------------------
# 10. Close the table
# ---------------------------------------------------------------------------
tbl.close()
print("\nDone.")
conn.close()
