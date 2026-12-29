"""SQLite journal. Commit after each attempt, keep previous errors and raw evidence."""
import hashlib
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(4 * 1024**2), b""):
            sha.update(block)
    return sha.hexdigest()


def key_for(spec):
    return hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()


def database(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    with db:
        db.execute("""CREATE TABLE IF NOT EXISTS trials (
            id INTEGER PRIMARY KEY, job TEXT NOT NULL, finished TEXT NOT NULL,
            status TEXT NOT NULL, spec TEXT NOT NULL, result TEXT NOT NULL)""")
        db.execute("CREATE INDEX IF NOT EXISTS by_job ON trials(job,id)")
    return db


def save(db, job, spec, result):
    with db:
        db.execute("INSERT INTO trials(job,finished,status,spec,result) VALUES (?,?,?,?,?)",
                   (job, datetime.now(timezone.utc).isoformat(), result["status"],
                    json.dumps(spec), json.dumps(result, allow_nan=False)))


def prior(db, job):
    row = db.execute("SELECT status FROM trials WHERE job=? ORDER BY finished DESC, id DESC LIMIT 1",
                     (job,)).fetchone()
    return row[0] if row else None


def latest(paths):
    merged = {}
    for path in paths:
        if not path.is_file():
            raise ValueError(f"Missing result database: {path}")
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            for job, finished, spec, result in db.execute(
                    "SELECT job,finished,spec,result FROM trials ORDER BY id"):
                if job not in merged or merged[job]["finished"] <= finished:
                    merged[job] = dict(job=job, finished=finished, spec=json.loads(spec),
                                       result=json.loads(result))
    return list(merged.values())


def merge(dest, paths):
    """Combine completed, trusted local databases. Idempotent by job and attempt time."""
    if any(p.resolve() == dest.resolve() or not p.is_file() for p in paths):
        raise ValueError("Specify existing source databases distinct from the destination")
    added = 0
    with closing(database(dest)) as db, db:
        for path in paths:
            with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as src:
                src.execute("PRAGMA trusted_schema=OFF")
                for row in src.execute("SELECT job,finished,status,spec,result FROM trials ORDER BY id"):
                    job, finished, status, spec, result = row
                    if key_for(json.loads(spec)) != job or json.loads(result)["status"] != status:
                        raise ValueError("Inconsistent trial in input database")
                    if db.execute("SELECT 1 FROM trials WHERE job=? AND finished=?",
                                  (job, finished)).fetchone():
                        continue
                    db.execute("INSERT INTO trials(job,finished,status,spec,result) VALUES (?,?,?,?,?)",
                               row)
                    added += 1
    return added
