"""
Example 05 — Transaction control

ADS supports explicit transactions via AdsTransaction.
Transactions span all tables opened through the same connection.

Covers:
  conn.begin_transaction()  → AdsTransaction
  tx.commit()
  tx.rollback()
  tx.is_active()
  Context manager (``with`` statement — auto-rollback on exception)
  try/finally rollback guard
  Read-your-writes within a transaction
"""
import sys
sys.path.insert(0, r'F:\Python_ads\bin')

import ads
from config import make_connection

conn = make_connection()

# ---------------------------------------------------------------------------
# 1. Basic commit
# ---------------------------------------------------------------------------
tx = conn.begin_transaction()
print(f"Active: {tx.is_active()}")

conn.execute(
    "UPDATE accounts SET Balance = Balance - 500 WHERE AccountID = 101"
)
conn.execute(
    "UPDATE accounts SET Balance = Balance + 500 WHERE AccountID = 202"
)

tx.commit()
print("Transfer committed.")

# ---------------------------------------------------------------------------
# 2. Rollback on error
# ---------------------------------------------------------------------------
tx2 = conn.begin_transaction()
try:
    conn.execute("INSERT INTO orders (OrderID, CustID) VALUES (1, 9999)")
    conn.execute("INSERT INTO order_lines (OrderID, SKU) VALUES (1, 'NOEXIST')")
    raise RuntimeError("Inventory check failed.")
    tx2.commit()
except Exception as e:
    tx2.rollback()
    print(f"Order rolled back: {e}")

# ---------------------------------------------------------------------------
# 3. Context manager — rolls back automatically if an exception propagates
# ---------------------------------------------------------------------------
with conn.begin_transaction() as tx3:
    conn.execute(
        "UPDATE products SET Stock = Stock - 5 WHERE SKU = 'WIDGET-99'"
    )
    # If an exception is raised here, __exit__ calls rollback automatically.
    # If no exception, you must explicitly commit before the block exits.
    tx3.commit()
    print("Stock decremented (context manager).")

# ---------------------------------------------------------------------------
# 4. try/finally rollback guard for long transactions
# ---------------------------------------------------------------------------
tx4 = conn.begin_transaction()
try:
    prep = conn.prepare(
        "UPDATE products SET Stock = Stock - :qty "
        "WHERE SKU = :sku AND Stock >= :qty"
    )
    prep.bind_int   ('qty', 5)
    prep.bind_string('sku', 'WIDGET-99')
    prep.execute()
    prep.close()

    # … more work …
    tx4.commit()
    print("Stock decremented (try/finally).")
finally:
    if tx4.is_active():
        tx4.rollback()
        print("Rolled back in finally.")

# ---------------------------------------------------------------------------
# 5. Read-your-writes within a transaction
# ---------------------------------------------------------------------------
tx5 = conn.begin_transaction()
try:
    conn.execute("UPDATE customers SET Status = 'LOCKED' WHERE CustID = 7")

    stmt  = conn.query("SELECT Status FROM customers WHERE CustID = 7")
    row   = stmt.fetch_assoc()
    stmt.close()
    print(f"Within transaction, Status = {row['Status']}")   # 'LOCKED'
    tx5.rollback()
except ads.AdsError as e:
    tx5.rollback()
    raise

conn.close()
