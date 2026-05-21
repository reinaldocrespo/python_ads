"""
Example 01 — Connecting to an ADS server

Demonstrates AdsConnection construction, is_alive(), close(), and
the context-manager form (``with`` statement).
"""
import sys
sys.path.insert(0, r'F:\Python_ads\bin')   # adjust to your build output

import ads

# ---------------------------------------------------------------------------
# Connection parameters — adjust for your environment
# ---------------------------------------------------------------------------
ADS_PATH     = r'\\SERVER:6262\SHARE\data\mydb.add'
ADS_USER     = 'admin'
ADS_PASSWORD = 'secret'

# ---------------------------------------------------------------------------
# 1. Explicit connect / is_alive / close
# ---------------------------------------------------------------------------
conn = ads.AdsConnection(
    ADS_PATH,
    server_type = ads.ADS_REMOTE_SERVER,
    user        = ADS_USER,
    password    = ADS_PASSWORD,
)

print(f'Connected.  alive={conn.is_alive()}')
conn.close()
print(f'After close: alive={conn.is_alive()}')

# ---------------------------------------------------------------------------
# 2. Context manager — connection closed automatically on exit
# ---------------------------------------------------------------------------
with ads.AdsConnection(ADS_PATH,
                        server_type=ads.ADS_REMOTE_SERVER,
                        user=ADS_USER,
                        password=ADS_PASSWORD) as conn:
    print(f'Inside with: alive={conn.is_alive()}')
    stmt = conn.query("SELECT COUNT(*) AS n FROM customers")
    row  = stmt.fetch_assoc()
    stmt.close()
    print(f'Customer count: {row["n"]}')

# conn is automatically closed here

# ---------------------------------------------------------------------------
# 3. Local (file-server) connection — no ADS service required
# ---------------------------------------------------------------------------
local = ads.AdsConnection(
    r'C:\data\localdb.add',
    server_type = ads.ADS_LOCAL_SERVER,
)
print(f'Local connection alive={local.is_alive()}')
local.close()
