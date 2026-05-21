"""
Shared connection factory for all examples.
Copy this file to config_local.py and fill in real values;
config_local.py is excluded from version control.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'bin'))

try:
    import ads
except ImportError:
    raise ImportError(
        "Could not import 'ads'. "
        "Build the extension first (nmake /f Makefile.win) and ensure "
        "the bin/ directory is on sys.path."
    )

# Try a local override first
try:
    from config_local import make_connection  # type: ignore
except ImportError:
    def make_connection() -> ads.AdsConnection:
        return ads.AdsConnection(
            r'\\SERVER:6262\SHARE\data\mydb.add',
            server_type = ads.ADS_REMOTE_SERVER,
            user        = 'admin',
            password    = 'secret',
        )
