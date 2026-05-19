"""
Unit tests for the Python ADS extension (ads.cp313-win_amd64.pyd).

Run from the repo root:
    python -m pytest tests/test_ads.py -v
or directly:
    python tests/test_ads.py

Prerequisites:
  - ads.cp313-win_amd64.pyd (and ACE DLLs) in ../test_env/
  - A reachable ADS server / dictionary at ADS_SERVER_PATH
  - An ADT table at ADS_TABLE_PATH

Set the environment variables below (or edit the constants) to match
your installation:

    ADS_SERVER_PATH   e.g.  C:\\data\\pmsys.add
    ADS_TABLE_PATH    e.g.  C:\\data\\pmsys\\sometable.adt
    ADS_USER          (optional, default "")
    ADS_PASSWORD      (optional, default "")
"""

import os
import sys
import unittest

# ---------------------------------------------------------------------------
# Bootstrap: make sure the pyd directory is on sys.path
# ---------------------------------------------------------------------------
_HERE = os.path.dirname(__file__)
_PYD_DIR = os.path.normpath(os.path.join(_HERE, "..", "test_env"))
if _PYD_DIR not in sys.path:
    sys.path.insert(0, _PYD_DIR)

import ads  # noqa: E402

# ---------------------------------------------------------------------------
# Configuration (override via environment variables)
# ---------------------------------------------------------------------------
ADS_SERVER_PATH = os.environ.get("ADS_SERVER_PATH", r"C:\data\pmsys.add")
ADS_TABLE_PATH  = os.environ.get("ADS_TABLE_PATH",  r"C:\data\pmsys\sometable.adt")
ADS_USER        = os.environ.get("ADS_USER", "")
ADS_PASSWORD    = os.environ.get("ADS_PASSWORD", "")

HAVE_SERVER = os.path.exists(ADS_SERVER_PATH)
HAVE_TABLE  = os.path.exists(ADS_TABLE_PATH)


# ===========================================================================
# Module-level / import tests — always run, no server needed
# ===========================================================================
class TestModuleImport(unittest.TestCase):
    """Verify the module loads and exposes the expected symbols."""

    def test_module_name(self):
        self.assertEqual(ads.__name__, "ads")

    def test_exception_type(self):
        self.assertTrue(issubclass(ads.AdsError, Exception))

    def test_classes_present(self):
        for name in ("AdsConnection", "AdsStatement", "AdsTable",
                     "AdsTransaction", "AdsDictionary"):
            with self.subTest(name=name):
                self.assertTrue(hasattr(ads, name), f"ads.{name} missing")
                self.assertIsInstance(getattr(ads, name), type)

    def test_constants_present(self):
        expected = [
            "ADS_LOCAL_SERVER", "ADS_REMOTE_SERVER",
            "ADS_NTX", "ADS_CDX", "ADS_ADT", "ADS_VFP",
            "ADS_ANSI", "ADS_OEM",
            "ADS_EXCLUSIVE", "ADS_SHARED",
            "ADS_COMPATIBLE_LOCKING", "ADS_PROPRIETARY_LOCKING",
            "ADS_CHECKRIGHTS", "ADS_IGNORERIGHTS",
            "ADS_RESPECTFILTERS", "ADS_IGNOREFILTERS",
            "ADS_TRIM", "ADS_LTRIM", "ADS_RTRIM",
            "ADS_LOGICAL", "ADS_NUMERIC", "ADS_DATE", "ADS_STRING",
            "ADS_MEMO", "ADS_IMAGE", "ADS_VARCHAR", "ADS_DOUBLE",
            "ADS_INTEGER", "ADS_SHORTINT", "ADS_TIME", "ADS_TIMESTAMP",
            "ADS_AUTOINC", "ADS_RAW", "ADS_CURDOUBLE", "ADS_MONEY",
            "ADS_ROWVERSION", "ADS_MODTIME", "ADS_NCHAR", "ADS_NMEMO",
        ]
        for name in expected:
            with self.subTest(name=name):
                self.assertTrue(hasattr(ads, name), f"ads.{name} missing")
                self.assertIsInstance(getattr(ads, name), int)

    def test_constant_values(self):
        self.assertEqual(ads.ADS_ADT, 3)
        self.assertEqual(ads.ADS_REMOTE_SERVER, 2)
        self.assertEqual(ads.ADS_LOCAL_SERVER, 1)
        self.assertEqual(ads.ADS_ANSI, 1)
        self.assertEqual(ads.ADS_OEM, 2)
        self.assertEqual(ads.ADS_TRIM, 3)

    def test_ads_error_is_exception(self):
        with self.assertRaises(ads.AdsError):
            raise ads.AdsError("test error")


# ===========================================================================
# Connection tests — require a live server
# ===========================================================================
@unittest.skipUnless(HAVE_SERVER, f"ADS server not found at {ADS_SERVER_PATH}")
class TestConnection(unittest.TestCase):

    def _connect(self):
        return ads.AdsConnection(
            ADS_SERVER_PATH,
            ads.ADS_REMOTE_SERVER,
            ADS_USER,
            ADS_PASSWORD,
            ads.ADS_CHECKRIGHTS,
        )

    def test_connect_and_close(self):
        conn = self._connect()
        self.assertIsInstance(conn, ads.AdsConnection)
        conn.close()

    def test_close_idempotent(self):
        conn = self._connect()
        conn.close()
        conn.close()  # must not raise

    def test_is_alive(self):
        conn = self._connect()
        try:
            self.assertTrue(conn.is_alive())
        finally:
            conn.close()

    def test_context_manager(self):
        with self._connect() as conn:
            self.assertIsInstance(conn, ads.AdsConnection)

    def test_bad_path_raises(self):
        with self.assertRaises(ads.AdsError):
            ads.AdsConnection(
                r"\\NONEXISTENT_HOST\nonexistent.add",
                ads.ADS_REMOTE_SERVER,
                "", "", 0,
            )

    def test_repr_open(self):
        conn = self._connect()
        try:
            r = repr(conn)
            self.assertIn("AdsConnection", r)
        finally:
            conn.close()

    def test_repr_closed(self):
        conn = self._connect()
        conn.close()
        self.assertIn("closed", repr(conn))


# ===========================================================================
# Query tests — require a live server
# ===========================================================================
@unittest.skipUnless(HAVE_SERVER, f"ADS server not found at {ADS_SERVER_PATH}")
class TestQuery(unittest.TestCase):

    def setUp(self):
        self.conn = ads.AdsConnection(
            ADS_SERVER_PATH,
            ads.ADS_REMOTE_SERVER,
            ADS_USER,
            ADS_PASSWORD,
            ads.ADS_CHECKRIGHTS,
        )

    def tearDown(self):
        self.conn.close()

    def test_query_returns_statement(self):
        stmt = self.conn.query("SELECT 1+1 AS result FROM system.iota")
        self.assertIsInstance(stmt, ads.AdsStatement)
        stmt.close()

    def test_fetch_assoc_returns_dict(self):
        with self.conn.query("SELECT 1+1 AS result FROM system.iota") as stmt:
            row = stmt.fetch_assoc()
            self.assertIsInstance(row, dict)
            self.assertIn("result", row)

    def test_fetch_all_returns_list(self):
        with self.conn.query("SELECT 1+1 AS result FROM system.iota") as stmt:
            rows = stmt.fetch_all()
            self.assertIsInstance(rows, list)
            self.assertGreater(len(rows), 0)

    def test_fetch_assoc_exhaustion(self):
        with self.conn.query("SELECT 1 AS x FROM system.iota") as stmt:
            stmt.fetch_all()
            self.assertIsNone(stmt.fetch_assoc())

    def test_fetch_row_returns_list(self):
        with self.conn.query("SELECT 1+1 AS result FROM system.iota") as stmt:
            row = stmt.fetch_row()
            self.assertIsInstance(row, list)
            self.assertEqual(len(row), stmt.column_count())

    def test_column_count(self):
        with self.conn.query("SELECT 1 AS a, 2 AS b, 3 AS c FROM system.iota") as stmt:
            self.assertEqual(stmt.column_count(), 3)

    def test_iteration(self):
        rows = list(self.conn.query("SELECT 1+1 AS x FROM system.iota"))
        self.assertGreater(len(rows), 0)
        self.assertIsInstance(rows[0], dict)

    def test_statement_context_manager(self):
        with self.conn.query("SELECT 1 AS x FROM system.iota") as stmt:
            row = stmt.fetch_assoc()
            self.assertIsNotNone(row)

    def test_execute_non_select(self):
        # execute() must not raise for valid DDL/DML
        # We call a no-op query; real DML would need a writable table
        result = self.conn.execute(
            "SELECT 1+1 AS x FROM system.iota"
        )
        self.assertIsNone(result)

    def test_statement_repr(self):
        with self.conn.query("SELECT 1 AS x FROM system.iota") as stmt:
            r = repr(stmt)
            self.assertIn("AdsStatement", r)


# ===========================================================================
# Transaction tests — require a live server
# ===========================================================================
@unittest.skipUnless(HAVE_SERVER, f"ADS server not found at {ADS_SERVER_PATH}")
class TestTransaction(unittest.TestCase):

    def setUp(self):
        self.conn = ads.AdsConnection(
            ADS_SERVER_PATH,
            ads.ADS_REMOTE_SERVER,
            ADS_USER,
            ADS_PASSWORD,
            ads.ADS_CHECKRIGHTS,
        )

    def tearDown(self):
        self.conn.close()

    def test_begin_transaction_returns_transaction(self):
        tx = self.conn.begin_transaction()
        self.assertIsInstance(tx, ads.AdsTransaction)
        self.assertTrue(tx.is_active())
        tx.rollback()

    def test_commit(self):
        tx = self.conn.begin_transaction()
        tx.commit()
        self.assertFalse(tx.is_active())

    def test_rollback(self):
        tx = self.conn.begin_transaction()
        tx.rollback()
        self.assertFalse(tx.is_active())

    def test_context_manager_commits_on_success(self):
        with self.conn.begin_transaction() as tx:
            self.assertTrue(tx.is_active())
        self.assertFalse(tx.is_active())

    def test_context_manager_rolls_back_on_exception(self):
        try:
            with self.conn.begin_transaction() as tx:
                raise ValueError("deliberate")
        except ValueError:
            pass
        self.assertFalse(tx.is_active())

    def test_repr(self):
        tx = self.conn.begin_transaction()
        try:
            r = repr(tx)
            self.assertIn("AdsTransaction", r)
            self.assertIn("True", r)
        finally:
            tx.rollback()


# ===========================================================================
# Table tests — require a specific table file
# ===========================================================================
@unittest.skipUnless(HAVE_TABLE, f"ADS table not found at {ADS_TABLE_PATH}")
class TestTable(unittest.TestCase):

    def _open(self):
        return ads.AdsTable.open(
            ADS_TABLE_PATH,
            connection=None,
            table_type=ads.ADS_ADT,
            lock_type=ads.ADS_COMPATIBLE_LOCKING,
            char_set=ads.ADS_ANSI,
            open_mode=ads.ADS_SHARED,
        )

    def test_open_and_close(self):
        t = self._open()
        self.assertIsInstance(t, ads.AdsTable)
        t.close()

    def test_context_manager(self):
        with self._open() as t:
            self.assertIsInstance(t, ads.AdsTable)

    def test_record_count_is_int(self):
        with self._open() as t:
            self.assertIsInstance(t.record_count(), int)

    def test_goto_top(self):
        with self._open() as t:
            t.goto_top()
            self.assertFalse(t.at_bof())

    def test_goto_bottom(self):
        with self._open() as t:
            t.goto_bottom()
            # after goto_bottom, skip(1) puts us at EOF
            t.skip(1)
            self.assertTrue(t.at_eof())

    def test_record_num_changes_on_skip(self):
        with self._open() as t:
            if t.record_count() < 2:
                self.skipTest("need at least 2 records")
            t.goto_top()
            n1 = t.record_num()
            t.skip(1)
            n2 = t.record_num()
            self.assertNotEqual(n1, n2)

    def test_get_record_returns_dict(self):
        with self._open() as t:
            t.goto_top()
            if t.at_eof():
                self.skipTest("table is empty")
            row = t.get_record()
            self.assertIsInstance(row, dict)
            self.assertGreater(len(row), 0)

    def test_at_eof_after_skip_past_end(self):
        with self._open() as t:
            t.goto_bottom()
            t.skip(1)
            self.assertTrue(t.at_eof())

    def test_repr_open(self):
        t = self._open()
        try:
            self.assertIn("AdsTable", repr(t))
        finally:
            t.close()

    def test_repr_closed(self):
        t = self._open()
        t.close()
        self.assertIn("closed", repr(t))


# ===========================================================================
# Error handling tests
# ===========================================================================
class TestErrorHandling(unittest.TestCase):

    def test_ads_error_message(self):
        try:
            raise ads.AdsError("test [5001] some ACE message")
        except ads.AdsError as e:
            self.assertIn("5001", str(e))

    def test_connection_bad_path(self):
        with self.assertRaises(ads.AdsError):
            ads.AdsConnection(
                r"\\BAD_HOST\bad.add",
                ads.ADS_REMOTE_SERVER,
                "", "", 0,
            )

    @unittest.skipUnless(HAVE_TABLE, f"ADS table not found at {ADS_TABLE_PATH}")
    def test_table_bad_field_name(self):
        with ads.AdsTable.open(ADS_TABLE_PATH) as t:
            t.goto_top()
            if t.at_eof():
                self.skipTest("table is empty")
            with self.assertRaises(ads.AdsError):
                t.get_string("__NONEXISTENT_FIELD__")


# ===========================================================================
# Dictionary tests — require a live server
# ===========================================================================
@unittest.skipUnless(HAVE_SERVER, f"ADS server not found at {ADS_SERVER_PATH}")
class TestDictionary(unittest.TestCase):

    def test_open_and_close(self):
        d = ads.AdsDictionary.open(
            ADS_SERVER_PATH,
            ads.ADS_REMOTE_SERVER,
            ADS_USER, ADS_PASSWORD,
            ads.ADS_CHECKRIGHTS,
        )
        self.assertIsInstance(d, ads.AdsDictionary)
        d.close()

    def test_from_connection(self):
        conn = ads.AdsConnection(
            ADS_SERVER_PATH,
            ads.ADS_REMOTE_SERVER,
            ADS_USER, ADS_PASSWORD,
            ads.ADS_CHECKRIGHTS,
        )
        try:
            d = ads.AdsDictionary.from_connection(conn)
            self.assertIsInstance(d, ads.AdsDictionary)
            d.close()
        finally:
            conn.close()

    def test_context_manager(self):
        with ads.AdsDictionary.open(
            ADS_SERVER_PATH,
            ads.ADS_REMOTE_SERVER,
            ADS_USER, ADS_PASSWORD,
            ads.ADS_CHECKRIGHTS,
        ) as d:
            self.assertIsInstance(d, ads.AdsDictionary)


if __name__ == "__main__":
    unittest.main(verbosity=2)
