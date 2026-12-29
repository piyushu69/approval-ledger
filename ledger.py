"""One decision and at most one local outbox entry per proposed action."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from tempfile import TemporaryDirectory


def submit(path, key, action):
    if key is None:
        raise ValueError("A proposal ID is required")
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS proposals (
            id TEXT NOT NULL PRIMARY KEY, action TEXT NOT NULL,
            state TEXT NOT NULL DEFAULT 'pending'
            CHECK(state IN ('pending','approved','rejected')));
        CREATE TABLE IF NOT EXISTS outbox (
            id TEXT NOT NULL PRIMARY KEY, action TEXT NOT NULL);
        """)
        db.execute("INSERT INTO proposals(id, action) VALUES (?,?)", (key, action))


def decide(path, key, decision):
    if key is None:
        raise ValueError("A proposal ID is required")
    if decision not in ("approved", "rejected"):
        raise ValueError("Expected approved or rejected")
    with closing(sqlite3.connect(path)) as db, db:
        changed = db.execute(
            "UPDATE proposals SET state=? WHERE id=? AND state='pending'",
            (decision, key),
        ).rowcount
        if changed and decision == "approved":
            db.execute(
                "INSERT INTO outbox SELECT id,action FROM proposals WHERE id=?", (key,)
            )
        return bool(changed)


def race(path, count):
    with ThreadPoolExecutor(max_workers=8) as pool:
        return sum(pool.map(lambda _: decide(path, "demo", "approved"), range(count)))


if __name__ == "__main__":
    with TemporaryDirectory() as root:
        path = root + "/demo.db"
        submit(path, "demo", "Create a draft report")
        print("Successful transitions in 32 attempts:", race(path, 32))
        with closing(sqlite3.connect(path)) as db:
            print("Queued actions:", db.execute("SELECT * FROM outbox").fetchall())
