import sqlite3
import tempfile
import unittest
from contextlib import closing

from ledger import decide, race, submit


class LedgerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = folder.name + "/db"
        submit(self.path, "demo", "draft")

    def rows(self):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("SELECT * FROM outbox").fetchall()

    def test_race(self):
        self.assertEqual(race(self.path, 32), 1)
        self.assertEqual(self.rows(), [("demo", "draft")])

    def test_rejection_is_final(self):
        self.assertTrue(decide(self.path, "demo", "rejected"))
        self.assertFalse(decide(self.path, "demo", "approved"))
        self.assertEqual(self.rows(), [])

    def test_rollback(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO outbox VALUES ('demo','conflict')")
        with self.assertRaises(sqlite3.IntegrityError):
            decide(self.path, "demo", "approved")
        self.assertTrue(decide(self.path, "demo", "rejected"))

    def test_null_key_cannot_leave_unreachable_proposals(self):
        with self.assertRaises(ValueError):
            submit(self.path, None, "unreachable")
        with self.assertRaises(ValueError):
            decide(self.path, None, "approved")
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT id FROM proposals").fetchall(), [("demo",)])
