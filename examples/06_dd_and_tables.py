"""
Example 06 — Data Dictionary (DD) and table creation

ADS stores table, index, and user metadata in a Data Dictionary (.add file).
Tables are created via SQL DDL statements executed through the connection.
The AdsDictionary class gives access to DD-level metadata.

Covers:
  conn.execute(DDL)                — CREATE TABLE, ALTER TABLE, DROP TABLE
  AdsDictionary.from_connection()  — open the DD for the current connection
  dictionary.get_database_property()
  dictionary.get_table_property()
"""
import sys
sys.path.insert(0, r'F:\Python_ads\bin')

import ads
from config import make_connection

conn = make_connection()

def ddl(sql: str, label: str) -> None:
    try:
        conn.execute(sql)
        print(f"  OK  {label}")
    except ads.AdsError as e:
        print(f"  ERR {label}: {e}")

print("--- Creating tables ---")

# ---------------------------------------------------------------------------
# 1. Customers table — broad type coverage
# ---------------------------------------------------------------------------
ddl("""
    CREATE TABLE customers (
        CustID       INTEGER     NOT NULL,
        Name         VARCHAR(60) NOT NULL,
        Email        VARCHAR(100),
        Phone        VARCHAR(20),
        Balance      DOUBLE      DEFAULT 0,
        CreditLimit  MONEY,
        Active       LOGICAL     DEFAULT TRUE,
        Notes        MEMO,
        CreatedAt    TIMESTAMP   DEFAULT NOW(),
        BirthDate    DATE,
        CONSTRAINT pk_customers PRIMARY KEY (CustID)
    )
""", "CREATE TABLE customers")

# ---------------------------------------------------------------------------
# 2. Products table with auto-increment key
# ---------------------------------------------------------------------------
ddl("""
    CREATE TABLE products (
        ProductID    AUTOINC     NOT NULL,
        SKU          CHAR(20)    NOT NULL,
        Description  VARCHAR(80),
        UnitPrice    MONEY       DEFAULT 0,
        Stock        INTEGER     DEFAULT 0,
        Reorder      INTEGER     DEFAULT 10,
        Active       LOGICAL     DEFAULT TRUE,
        Photo        IMAGE,
        CONSTRAINT pk_products PRIMARY KEY (ProductID)
    )
""", "CREATE TABLE products")

# ---------------------------------------------------------------------------
# 3. Orders and order lines — foreign keys
# ---------------------------------------------------------------------------
ddl("""
    CREATE TABLE orders (
        OrderID      AUTOINC     NOT NULL,
        CustID       INTEGER     NOT NULL,
        OrderDate    TIMESTAMP   DEFAULT NOW(),
        ShippedDate  TIMESTAMP,
        TotalAmount  MONEY       DEFAULT 0,
        Status       CHAR(10)    DEFAULT 'PENDING',
        CONSTRAINT pk_orders    PRIMARY KEY (OrderID),
        CONSTRAINT fk_ord_cust  FOREIGN KEY (CustID) REFERENCES customers (CustID)
    )
""", "CREATE TABLE orders")

ddl("""
    CREATE TABLE order_lines (
        LineID       AUTOINC     NOT NULL,
        OrderID      INTEGER     NOT NULL,
        ProductID    INTEGER     NOT NULL,
        Qty          INTEGER     DEFAULT 1,
        UnitPrice    MONEY       DEFAULT 0,
        CONSTRAINT pk_ol         PRIMARY KEY (LineID),
        CONSTRAINT fk_ol_order   FOREIGN KEY (OrderID)   REFERENCES orders (OrderID),
        CONSTRAINT fk_ol_product FOREIGN KEY (ProductID) REFERENCES products (ProductID)
    )
""", "CREATE TABLE order_lines")

# ---------------------------------------------------------------------------
# 4. Lookup table with seed data
# ---------------------------------------------------------------------------
ddl("""
    CREATE TABLE status_codes (
        Code         CHAR(10)    NOT NULL,
        Description  VARCHAR(60),
        CONSTRAINT pk_status PRIMARY KEY (Code)
    )
""", "CREATE TABLE status_codes")

for code, desc in [('PENDING', 'Awaiting processing'),
                   ('ACTIVE',  'Active record'),
                   ('CLOSED',  'Record closed')]:
    ddl(
        f"INSERT INTO status_codes (Code, Description) VALUES ('{code}', '{desc}')",
        f"seed status_codes {code}",
    )

# ---------------------------------------------------------------------------
# 5. Alter table — add a new column
# ---------------------------------------------------------------------------
ddl("ALTER TABLE customers ADD COLUMN Region CHAR(4)",
    "ALTER TABLE customers ADD Region")

# ---------------------------------------------------------------------------
# 6. Drop a table (careful — irreversible)
# ---------------------------------------------------------------------------
# ddl("DROP TABLE status_codes", "DROP TABLE status_codes")

# ---------------------------------------------------------------------------
# 7. Inspect DD metadata via AdsDictionary
# ---------------------------------------------------------------------------
print("\n--- DD properties ---")
try:
    dd  = ads.AdsDictionary.from_connection(conn)
    ver = dd.get_database_property('VERSION')
    print(f"  DD version: {ver}")
    dd.close()
except ads.AdsError as e:
    print(f"  Dictionary probe: {e}")

print("\nDone.")
conn.close()
