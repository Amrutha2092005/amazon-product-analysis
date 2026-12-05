"""Rebuild the SQLite analysis, clean CSV and named query outputs offline."""
import csv
import re
import sqlite3
import tempfile
from pathlib import Path

from sample import FIELDS, generate

ROOT = Path(__file__).resolve().parents[1]
VIEW = "catalog"
KEY = "product_id"


def export(path, cursor):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow([field[0] for field in cursor.description])
        writer.writerows(cursor)


def main():
    data, results = ROOT / "data", ROOT / "results"
    data.mkdir(exist_ok=True)
    results.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=data) as temp:
        work = Path(temp)
        db_path = work / "analysis.sqlite"
        db = sqlite3.connect(db_path)
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("CREATE TABLE stage (" + ", ".join(f"{f} TEXT" for f in FIELDS) + ")")
            db.executemany("INSERT INTO stage VALUES (" + ",".join("?" for _ in FIELDS) + ")", generate())
            db.executescript((ROOT / "sql/01_clean.sql").read_text(encoding="utf-8"))
            assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
            assert not db.execute("PRAGMA foreign_key_check").fetchall()
            raw_count, unique_count = db.execute(f"SELECT count(*), count(DISTINCT {KEY}) FROM stage").fetchone()
            clean_count = db.execute(f"SELECT count(*) FROM {VIEW}").fetchone()[0]
            if clean_count != unique_count:
                raise ValueError("Clean export does not reconcile with unique source IDs")
            export(work / "clean.csv", db.execute(f"SELECT * FROM {VIEW} ORDER BY {KEY}"))
            sql = (ROOT / "sql/02_analysis.sql").read_text(encoding="utf-8")
            sections = re.split(r"^-- name: (\w+)\s*$", sql, flags=re.MULTILINE)
            for name, query in zip(sections[1::2], sections[2::2]):
                export(work / f"{name}.csv", db.execute(query))
            db.commit()
        finally:
            db.close()
        for path in work.iterdir():
            target = data if path.name in ("analysis.sqlite", "clean.csv") else results
            path.replace(target / path.name)
    print(f"{raw_count:,} staged rows → {clean_count:,} unique records. Results are in {results.name}/.")


if __name__ == "__main__":
    main()
