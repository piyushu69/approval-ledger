# Approval Ledger

[Piyush Upadhyay](https://github.com/piyushu69) · Python 3.11

I wanted to see what two simultaneous approvals would do to the same request. In [ledger.py](ledger.py), the state change and the outbox insert share a transaction. If the insert fails, the request stays pending and a retry can still succeed.

[Read the rollback test](test_ledger.py) · [Inspect the race benchmark](bench.py)

What happens if two workers resume the same agent task? This Python demo records the first decision and queues at most one local action. It never executes the action.

## Try it with Python 3.11

```sh
python ledger.py
python -m unittest -v
python bench.py
```

The demo sends 32 approvals through eight worker threads. Inspect the one queued report in the output. No server or dependencies are required.

## Why it works

Both submission and decision reject a missing (None) proposal ID. SQLite can accept multiple NULL values in a TEXT PRIMARY KEY column, but an equality lookup cannot match them. New tables also enforce NOT NULL. Existing tables retain their schema.

A conditional update changes only a pending row. The winning transaction writes the action into an outbox before committing. If that insert fails, SQLite rolls back the decision. A rejection is final. The tests cover retries, conflicting decisions after rejection and rollback.

[Local benchmark](benchmark.txt) · All ten batches had exactly one successful transition. Each batch used a fresh database. Timings include thread startup and connection overhead.

This pattern protects local state. A real dispatcher still needs an idempotency key at the destination to handle a crash after delivery. Production use also requires caller authentication and authorization.

Built with Codex assistance.
