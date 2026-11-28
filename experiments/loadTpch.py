import os
import sqlite3

tables = {
    "region": ["r_regionkey", "r_name", "r_comment"],
    "nation": ["n_nationkey", "n_name", "n_regionkey", "n_comment"],
    "part": ["p_partkey", "p_name", "p_mfgr", "p_brand", "p_type", "p_size", "p_container", "p_retailprice", "p_comment"],
    "supplier": ["s_suppkey", "s_name", "s_address", "s_nationkey", "s_phone", "s_acctbal", "s_comment"],
    "partsupp": ["ps_partkey", "ps_suppkey", "ps_availqty", "ps_supplycost", "ps_comment"],
    "customer": ["c_custkey", "c_name", "c_address", "c_nationkey", "c_phone", "c_acctbal", "c_mktsegment", "c_comment"],
    "orders": ["o_orderkey", "o_custkey", "o_orderstatus", "o_totalprice", "o_orderdate", "o_orderpriority", "o_clerk", "o_shippriority", "o_comment"],
    "lineitem": ["l_orderkey", "l_partkey", "l_suppkey", "l_linenumber", "l_quantity", "l_extendedprice", "l_discount", "l_tax", "l_returnflag", "l_linestatus", "l_shipdate", "l_commitdate", "l_receiptdate", "l_shipinstruct", "l_shipmode", "l_comment"],
}

indexes = ["lineitem(l_orderkey)", "lineitem(l_suppkey)", "orders(o_custkey)", "orders(o_orderkey)", "supplier(s_suppkey)",
           "supplier(s_nationkey)", "customer(c_custkey)", "partsupp(ps_partkey)", "part(p_partkey)", "nation(n_nationkey)"]

integerSuffixes = ("key", "size", "number", "availqty", "priority")
realSuffixes = ("price", "cost", "acctbal", "quantity", "discount", "tax")

def columnType(name):
    base = name.split("_", 1)[1]
    if base.endswith("shippriority") or base.endswith(integerSuffixes[:4]):
        return "INTEGER"
    if base.endswith(realSuffixes):
        return "REAL"
    return "TEXT"

def loadTpch(dataDir, dbPath):
    if os.path.exists(dbPath):
        os.remove(dbPath)
    conn = sqlite3.connect(dbPath)
    for name, columns in tables.items():
        conn.execute("CREATE TABLE " + name + " (" + ", ".join(c + " " + columnType(c) for c in columns) + ")")
        marks = ",".join("?" * len(columns))
        with open(os.path.join(dataDir, name + ".tbl")) as handle:
            rows = (line.rstrip("\n").split("|")[:len(columns)] for line in handle)
            conn.executemany("INSERT INTO " + name + " VALUES (" + marks + ")", rows)
    for index in indexes:
        table, column = index[:-1].split("(")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_" + table + "_" + column + " ON " + index)
    conn.commit()
    return conn

if __name__ == "__main__":
    import sys
    loadTpch(sys.argv[1], sys.argv[2])
    print("loaded", sys.argv[2])
