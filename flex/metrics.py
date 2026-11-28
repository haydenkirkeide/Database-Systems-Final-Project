import json
import os
import re

identifier = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

def checkIdentifier(name):
    if not identifier.match(name):
        raise ValueError("bad identifier: " + name)
    return name

def computeMaxFreq(conn, table, column):
    checkIdentifier(table)
    checkIdentifier(column)
    sql = "SELECT COALESCE(MAX(c), 0) FROM (SELECT COUNT(*) AS c FROM " + table + " WHERE " + column + " IS NOT NULL GROUP BY " + column + ")"
    return int(conn.execute(sql).fetchone()[0])

def countRows(conn, table):
    checkIdentifier(table)
    return int(conn.execute("SELECT COUNT(*) FROM " + table).fetchone()[0])

def tableSchema(conn):
    schema = {}
    tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
    for table in tables:
        schema[table] = [r[1] for r in conn.execute("PRAGMA table_info(" + checkIdentifier(table) + ")")]
    return schema

class MetricStore:
    def __init__(self, conn, path=None):
        self.conn = conn
        self.path = path
        self.cache = {}
        self.rows = {}
        if path and os.path.exists(path):
            with open(path) as handle:
                saved = json.load(handle)
            self.cache = saved.get("mf", {})
            self.rows = saved.get("rows", {})

    def rowCount(self, table):
        if table not in self.rows:
            self.rows[table] = countRows(self.conn, table)
            self.save()
        return self.rows[table]

    def __getitem__(self, key):
        table, column = key.split(".", 1)
        if key not in self.cache:
            self.cache[key] = computeMaxFreq(self.conn, table, column)
            self.save()
        return self.cache[key]

    def save(self):
        if self.path:
            with open(self.path, "w") as handle:
                json.dump({"mf": self.cache, "rows": self.rows}, handle, indent=1, sort_keys=True)

    def refresh(self, keys):
        for key in keys:
            self.cache.pop(key, None)
        self.rows = {}
        self.save()
