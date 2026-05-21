"""
Example 03 — Parameterized queries with AdsPreparedStatement

Always use prepared statements when any part of the query comes from
external input.  Named markers use :name syntax in the SQL; bind methods
strip the leading colon automatically, so you can pass either 'val' or ':val'.

Bind methods:
  prep.bind_string(name, value)                   — str and memo fields
  prep.bind_int(name, value)                      — integer / shortint
  prep.bind_double(name, value)                   — double / numeric
  prep.bind_bool(name, value)                     — logical
  prep.bind_date(name, 'CCYYMMDD')                — date fields
  prep.bind_timestamp(name, 'YYYY-MM-DD HH:MM:SS')— timestamp fields
  prep.bind_money(name, int)                      — money (SIGNED64 scaled)
  prep.bind_binary(name, bytes, ADS_BINARY)       — binary / image blobs
  prep.bind_null(name)                            — NULL
  prep.bind(name, value)                          — auto-detect Python type
"""
import sys, datetime
sys.path.insert(0, r'F:\Python_ads\bin')

import ads
from config import make_connection

conn = make_connection()

# ---------------------------------------------------------------------------
# 1. Parameterized SELECT — prevent SQL injection
# ---------------------------------------------------------------------------
prep = conn.prepare(
    "SELECT CustID, Name, Balance "
    "FROM   customers "
    "WHERE  Status = :status "
    "AND    Balance >= :minbal "
    "ORDER  BY Balance DESC"
)
prep.bind_string('status', 'ACTIVE')
prep.bind_double('minbal', 1000.0)

stmt = prep.execute()   # returns AdsStatement for SELECT
print("--- Active customers with balance >= 1000 ---")
for row in stmt:
    print(f"  {row['CustID']:5d}  {row['Name']:<30}  {row['Balance']:10.2f}")
# stmt.close() is called automatically when prep transferred ownership

# ---------------------------------------------------------------------------
# 2. Parameterized INSERT — all common bind types
# ---------------------------------------------------------------------------
prep2 = conn.prepare(
    "INSERT INTO products (SKU, Description, Price, Stock, Active, CreatedAt) "
    "VALUES (:sku, :desc, :price, :stock, :active, :created)"
)
prep2.bind_string   ('sku',     'WIDGET-99')
prep2.bind_string   ('desc',    'Deluxe Widget')
prep2.bind_double   ('price',   24.99)
prep2.bind_int      ('stock',   250)
prep2.bind_bool     ('active',  True)
prep2.bind_timestamp('created', datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
prep2.execute()   # returns True for DML
prep2.close()
print("\nProduct inserted.")

# ---------------------------------------------------------------------------
# 3. Re-use the same prepared statement in a batch (DML keeps handle open)
# ---------------------------------------------------------------------------
batch = conn.prepare(
    "INSERT INTO price_history (SKU, Price, RecordedOn) "
    "VALUES (:sku, :price, :ts)"
)
prices = [
    ('WIDGET-99', 24.99, '2026-01-01 00:00:00'),
    ('GADGET-01', 49.99, '2026-01-01 00:00:00'),
    ('DONUT-42',   3.99, '2026-01-01 00:00:00'),
]
for sku, price, ts in prices:
    batch.bind_string   ('sku',   sku)
    batch.bind_double   ('price', price)
    batch.bind_timestamp('ts',    ts)
    batch.execute()
batch.close()
print(f"{len(prices)} price history rows inserted.")

# ---------------------------------------------------------------------------
# 4. Parameterized UPDATE inside a transaction
# ---------------------------------------------------------------------------
tx = conn.begin_transaction()
try:
    upd = conn.prepare(
        "UPDATE customers SET Status = :status WHERE CustID = :id"
    )
    upd.bind_string('status', 'INACTIVE')
    upd.bind_int   ('id',     42)
    upd.execute()
    upd.close()

    audit = conn.prepare(
        "INSERT INTO audit_log (Action, TableName, RecordID, ChangedAt) "
        "VALUES (:action, :tbl, :recid, :ts)"
    )
    audit.bind_string   ('action', 'DEACTIVATE')
    audit.bind_string   ('tbl',    'customers')
    audit.bind_int      ('recid',  42)
    audit.bind_timestamp('ts',     datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    audit.execute()
    audit.close()

    tx.commit()
    print("Customer 42 deactivated and audited.")
except ads.AdsError as e:
    tx.rollback()
    print(f"Rolled back: {e}")

# ---------------------------------------------------------------------------
# 5. Auto-type detection with bind()
#    None → NULL, bool → logical, int → long, float → double,
#    str  → string, bytes → binary
# ---------------------------------------------------------------------------
prep5 = conn.prepare(
    "INSERT INTO log_entries (Message, Severity, OccurredAt, Resolved) "
    "VALUES (:msg, :sev, :ts, :resolved)"
)
prep5.bind('msg',      'Disk space warning')
prep5.bind('sev',      3)
prep5.bind('ts',       datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
prep5.bind('resolved', False)
prep5.execute()
prep5.close()
print("Log entry written via bind().")

# ---------------------------------------------------------------------------
# 6. NULL handling
# ---------------------------------------------------------------------------
prep6 = conn.prepare(
    "UPDATE customers SET MiddleName = :mn WHERE CustID = :id"
)
prep6.bind_null('mn')
prep6.bind_int ('id', 7)
prep6.execute()
prep6.close()
print("MiddleName set to NULL for customer 7.")

# ---------------------------------------------------------------------------
# 7. Money field (SIGNED64 scaled integer)
#    ADS_MONEY with 4 decimal places: $1234.56 → 12345600
# ---------------------------------------------------------------------------
money_prep = conn.prepare(
    "UPDATE accounts SET Balance = :bal WHERE AccountID = :id"
)
money_prep.bind_money('bal', 1234_5600)   # $1234.56
money_prep.bind_int  ('id',  1001)
money_prep.execute()
money_prep.close()
print("Balance updated via bind_money.")

# ---------------------------------------------------------------------------
# 8. Binary / image BLOB (bytes object)
# ---------------------------------------------------------------------------
with open('sample.jpg', 'rb') as f:
    image_data = f.read()

img_prep = conn.prepare(
    "UPDATE employees SET Photo = :photo WHERE EmpID = :id"
)
img_prep.bind_binary('photo', image_data, ads.ADS_IMAGE)
img_prep.bind_int   ('id',    5)
img_prep.execute()
img_prep.close()
print("Employee photo stored.")

# ---------------------------------------------------------------------------
# 9. Memo field — bind_string works for ADS_MEMO columns
# ---------------------------------------------------------------------------
notes = 'Extended product description. ' * 100   # >2900 chars

memo_prep = conn.prepare(
    "UPDATE products SET Notes = :notes WHERE SKU = :sku"
)
memo_prep.bind_string('notes', notes)
memo_prep.bind_string('sku',   'WIDGET-99')
memo_prep.execute()
memo_prep.close()
print(f"Product notes updated ({len(notes)} chars).")

conn.close()
