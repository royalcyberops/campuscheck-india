import csv
import os
import sqlite3
from pathlib import Path
from app.matching import normalize, hostname

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SOURCES = {
    "ugc": ("UGC university directory", "https://www.ugc.gov.in/universitydetails/university?type=MuOh4z0uqRaY2k8Ag10I0g=="),
    "warnings": ("UGC fake universities · Feb 2026", "https://www.ugc.gov.in/universitydetails/Fakeuniversity"),
    "aishe": ("AISHE survey · 2022–23", "https://unnatbharatabhiyan.gov.in/public/uploads/aishe_codes/University%20Institution%20AISHE%20Code.pdf"),
}

def load():
    tables = {}
    # Vercel's deployment files are read-only. Rebuild the cache per worker.
    database = ":memory:" if os.getenv("VERCEL") else DATA / "registry.sqlite"
    with sqlite3.connect(database) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN IMMEDIATE")
        for name in SOURCES:
            with (DATA / "registries" / (name + ".csv")).open(encoding="utf8") as stream:
                fields, *rows = csv.reader(stream)
            db.execute(f"DROP TABLE IF EXISTS {name}")
            columns = ", ".join(f'"{field}" TEXT' for field in fields)
            db.execute(f"CREATE TABLE {name} ({columns}, normalized TEXT, host TEXT)")
            values = []
            for row in rows:
                website = dict(zip(fields, row)).get("website", "")
                values.append([*row, normalize(row[0]), hostname(website)])
            placeholders = ",".join(["?"] * (len(fields)+2))
            db.executemany(f"INSERT INTO {name} VALUES ({placeholders})", values)
            tables[name] = [dict(r) for r in db.execute(f"SELECT * FROM {name}")]
    return tables

tables = load()
names = {r["normalized"]: r["name"] for table in tables.values() for r in table}

def lookup(table, name, host=""):
    if host:
        return [r for r in tables[table] if r["host"].removeprefix("www.") == host.removeprefix("www.")]
    return [r for r in tables[table] if r["normalized"] == normalize(name)]
