"""Offline synthetic SQLite counter race; no model APIs, Dogwood, or billing.
Run: python3 budget_race_repro.py
"""
import json
import platform
import sqlite3
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LIMIT, COST = 10, 6

def run_case(atomic):
    with tempfile.TemporaryDirectory() as folder:
        db = Path(folder) / "synthetic.sqlite"
        with sqlite3.connect(db) as con:
            con.execute("CREATE TABLE budget (scope TEXT PRIMARY KEY, used INTEGER NOT NULL)")
            con.execute("INSERT INTO budget VALUES (?, ?)", ("synthetic-session", 0))
        barrier = threading.Barrier(2, timeout=5)
        def worker(request_id):
            con = sqlite3.connect(db, timeout=5, isolation_level=None)
            try:
                if atomic:
                    barrier.wait()
                    result = con.execute("UPDATE budget SET used=used+? WHERE scope=? AND used+?<=?",
                                         (COST, "synthetic-session", COST, LIMIT))
                    return {"request": request_id, "allowed": result.rowcount == 1}
                used = con.execute("SELECT used FROM budget WHERE scope=?", ("synthetic-session",)).fetchone()[0]
                allowed = used + COST <= LIMIT
                barrier.wait()
                if allowed:
                    con.execute("UPDATE budget SET used=used+? WHERE scope=?", (COST, "synthetic-session"))
                return {"request": request_id, "observed_used": used, "allowed": allowed}
            finally:
                con.close()
        with ThreadPoolExecutor(max_workers=2) as pool:
            decisions = list(pool.map(worker, ["A", "B"]))
        with sqlite3.connect(db) as con:
            used = con.execute("SELECT used FROM budget").fetchone()[0]
        return {"method": "atomic_conditional_update" if atomic else "split_check_then_update",
                "limit": LIMIT, "cost_per_request": COST, "decisions": decisions,
                "final_used": used, "accepted": sum(d["allowed"] for d in decisions),
                "invariant_violated": used > LIMIT}

def main():
    unsafe, atomic = run_case(False), run_case(True)
    checks = {
        "unsafe_both_read_zero": all(d["observed_used"] == 0 for d in unsafe["decisions"]),
        "unsafe_accepts_two": unsafe["accepted"] == 2,
        "unsafe_exceeds_limit": unsafe["final_used"] == 12 and unsafe["invariant_violated"],
        "atomic_accepts_exactly_one": atomic["accepted"] == 1,
        "atomic_preserves_limit": atomic["final_used"] == 6 and not atomic["invariant_violated"],
    }
    result = {"python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
              "platform": platform.system(),
              "scope": "offline synthetic concurrent SQLite counter; no Agent SDK, Dogwood, cloud or real billing",
              "cases": [unsafe, atomic], "checks": checks, "passed": sum(checks.values()), "total": len(checks)}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    assert all(checks.values())

if __name__ == "__main__":
    main()
