"""
Example 07 — Creating and using indexes

ADS supports several index styles:
  CDX  — FoxPro-compatible compound index (multiple tags per file)
  NTX  — Clipper-compatible single-tag
  ADT  — native ADS compact (preferred with ADT tables)

Indexes can be managed via:
  1. SQL DDL  — CREATE INDEX / DROP INDEX (through conn.execute())
  2. AdsTable — create_index(), set_order(), seek_key()  (direct ISAM API)

Covers:
  CREATE INDEX / CREATE UNIQUE INDEX / DROP INDEX (SQL)
  AdsTable.create_index(file, tag, expr, options)
  AdsTable.set_order(tag)       — activate an index for navigation
  AdsTable.seek_key(key)        — fast key lookup (exact match)
  Ordered sequential scan after set_order()
"""
import sys
sys.path.insert(0, r'F:\Python_ads\bin')

import ads
from config import make_connection

conn = make_connection()

# ---------------------------------------------------------------------------
# 1. Create indexes via SQL DDL
# ---------------------------------------------------------------------------
print("--- SQL DDL indexes ---")

conn.execute("CREATE INDEX idx_cust_status ON customers (Status)")
print("  idx_cust_status created.")

conn.execute("CREATE INDEX idx_cust_name ON customers (Name ASC)")
print("  idx_cust_name created.")

conn.execute("CREATE UNIQUE INDEX idx_cust_email ON customers (Email)")
print("  idx_cust_email (unique) created.")

conn.execute("CREATE INDEX idx_ord_date ON orders (OrderDate DESC)")
print("  idx_ord_date created.")

# ---------------------------------------------------------------------------
# 2. Indexed queries — the SQL optimizer uses the index automatically
# ---------------------------------------------------------------------------
stmt = conn.query(
    "SELECT CustID, Name FROM customers WHERE Status = 'ACTIVE' ORDER BY Name"
)
rows = stmt.fetch_all()
stmt.close()
print(f"\nActive customers (indexed scan): {len(rows)} rows")

# ---------------------------------------------------------------------------
# 3. Create an index via AdsTable (ISAM API)
# ---------------------------------------------------------------------------
TABLE_PATH = r'\\SERVER:6262\SHARE\data\products.adt'
INDEX_PATH = r'\\SERVER:6262\SHARE\data\products.cdx'

tbl = ads.AdsTable(
    conn, TABLE_PATH,
    ads.ADS_ADT,
    ads.ADS_COMPATIBLE_LOCKING,
    ads.ADS_ANSI,
    ads.ADS_SHARED,
)

tbl.create_index(INDEX_PATH, 'SKU', 'SKU', ads.ADS_ASCENDING)
print("\nISAM index on products.SKU created.")

# ---------------------------------------------------------------------------
# 4. Activate an index and do ordered navigation
# ---------------------------------------------------------------------------
tbl.set_order('SKU')

print("\nProducts in SKU order:")
tbl.goto_top()
while not tbl.at_eof():
    sku  = tbl.get_string('SKU').strip()
    desc = tbl.get_string('Description').strip()
    print(f"  {sku:<20}  {desc}")
    tbl.skip(1)

# ---------------------------------------------------------------------------
# 5. Seek to an exact key (binary search)
# ---------------------------------------------------------------------------
found = tbl.seek_key('WIDGET-99')
if found:
    desc = tbl.get_string('Description').strip()
    print(f"\nFound WIDGET-99: {desc}")
else:
    print("\nWIDGET-99 not found.")

# ---------------------------------------------------------------------------
# 6. Compound key index (multi-column expression)
# ---------------------------------------------------------------------------
CUST_INDEX = r'\\SERVER:6262\SHARE\data\customers.cdx'

cust_tbl = ads.AdsTable(
    conn,
    r'\\SERVER:6262\SHARE\data\customers.adt',
    ads.ADS_ADT,
    ads.ADS_COMPATIBLE_LOCKING,
    ads.ADS_ANSI,
    ads.ADS_SHARED,
)

# Compound index: Status + Name (padded to fixed widths for correct sort)
cust_tbl.create_index(
    CUST_INDEX,
    'STATNAME',
    "PADR(Status,10) + PADR(Name,60)",
    ads.ADS_ASCENDING,
)
print("\nCompound Status+Name index created on customers.")

cust_tbl.set_order('STATNAME')
cust_tbl.goto_top()
prev_status = None
while not cust_tbl.at_eof():
    status = cust_tbl.get_string('Status').strip()
    name   = cust_tbl.get_string('Name').strip()
    if status != prev_status:
        print(f"\n  [{status}]")
        prev_status = status
    print(f"    {name}")
    cust_tbl.skip(1)

cust_tbl.close()
tbl.close()

# ---------------------------------------------------------------------------
# 7. Drop an index via SQL DDL
# ---------------------------------------------------------------------------
conn.execute("DROP INDEX idx_cust_status ON customers")
print("\nidx_cust_status dropped.")

print("\nDone.")
conn.close()
