import sqlite3
import numpy as np
import pytest
from flex.metrics import MetricStore, tableSchema, computeMaxFreq
from flex.parser import parseQuery, UnsupportedQuery
from flex.pipeline import privateQuery
from flex.sensitivity import elasticSensitivity

def makeDb():
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
    CREATE TABLE edges (source INTEGER, dest INTEGER);
    CREATE TABLE orders (o_id INTEGER, o_cust INTEGER, o_status TEXT);
    CREATE TABLE cust (c_id INTEGER, c_nation INTEGER);
    CREATE TABLE nation (n_id INTEGER, n_name TEXT);
    """)
    conn.executemany("INSERT INTO edges VALUES (?, ?)", [(1, 2), (2, 3), (3, 1), (1, 3), (3, 2), (2, 1)])
    conn.executemany("INSERT INTO cust VALUES (?, ?)", [(1, 1), (2, 1), (3, 2)])
    conn.executemany("INSERT INTO orders VALUES (?, ?, ?)", [(i, 1 + i % 3, "F") for i in range(30)])
    conn.executemany("INSERT INTO nation VALUES (?, ?)", [(1, "A"), (2, "B")])
    return conn

def testMaxFreq():
    conn = makeDb()
    assert computeMaxFreq(conn, "orders", "o_cust") == 10
    assert computeMaxFreq(conn, "edges", "source") == 2

def testMetricCacheRoundTrip(tmp_path):
    conn = makeDb()
    path = str(tmp_path / "mf.json")
    store = MetricStore(conn, path)
    assert store["orders.o_cust"] == 10
    reloaded = MetricStore(None, path)
    assert reloaded["orders.o_cust"] == 10

def testParserBuildsTriangleTree():
    conn = makeDb()
    sql = "SELECT COUNT(*) FROM edges e1 JOIN edges e2 ON e1.dest = e2.source JOIN edges e3 ON e2.dest = e3.source AND e3.dest = e1.source"
    parsed = parseQuery(sql, tableSchema(conn))
    assert parsed.tree.joinCount() == 2
    assert parsed.tree.tables == ["e1", "e2", "e3"]
    assert parsed.tree.leftKey == "e2.dest"
    assert parsed.tree.rightKey == "e3.source"

def testParserResolvesUnqualifiedColumns():
    conn = makeDb()
    sql = "SELECT COUNT(*) FROM orders JOIN cust ON o_cust = c_id JOIN nation ON c_nation = n_id"
    parsed = parseQuery(sql, tableSchema(conn), publicTables={"nation"})
    assert parsed.tree.right.public
    metrics = MetricStore(conn)
    assert elasticSensitivity(parsed.tree, 0, metrics) >= 1

def testWhereClauseJoin():
    conn = makeDb()
    sql = "SELECT COUNT(*) FROM orders, cust WHERE o_cust = c_id AND o_status = 'F'"
    assert parseQuery(sql, tableSchema(conn)).tree.joinCount() == 1

def testRejectsUnsupported():
    conn = makeDb()
    with pytest.raises(UnsupportedQuery):
        parseQuery("SELECT SUM(o_id) FROM orders", tableSchema(conn))
    with pytest.raises(UnsupportedQuery):
        parseQuery("SELECT COUNT(*) FROM orders, cust", tableSchema(conn))

def testPipelineNoJoinHistogram():
    conn = makeDb()
    result = privateQuery("SELECT o_status, COUNT(*) FROM orders GROUP BY o_status", conn, 0.5, delta=1e-6, rng=np.random.default_rng(1))
    assert result.trueRows == [("F", 30)]
    assert result.parsed.histogram
    assert result.smooth == 2.0
    assert result.noisyRows[0][1] != 30

def testPipelineJoinPublicHasSmallerNoise():
    conn = makeDb()
    sql = "SELECT COUNT(*) FROM orders JOIN nation ON o_cust = n_id"
    privateNation = privateQuery(sql, conn, 0.5, delta=1e-6)
    publicNation = privateQuery(sql, conn, 0.5, delta=1e-6, publicTables={"nation"})
    assert publicNation.smooth < privateNation.smooth

def testDefaultDeltaUsed():
    conn = makeDb()
    result = privateQuery("SELECT COUNT(*) FROM orders", conn, 0.5)
    assert 0 < result.delta < 1
