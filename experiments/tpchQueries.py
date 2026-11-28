queries = {
    "Q1": """SELECT l_returnflag, l_linestatus, COUNT(*) FROM lineitem
             WHERE l_shipdate <= '1998-09-02' GROUP BY l_returnflag, l_linestatus""",
    "Q4": """SELECT o_orderpriority, COUNT(*) FROM orders
             WHERE o_orderdate >= '1993-07-01' AND o_orderdate < '1993-10-01' GROUP BY o_orderpriority""",
    "Q13": """SELECT COUNT(*) FROM customer JOIN orders ON c_custkey = o_custkey
              WHERE o_comment NOT LIKE '%special%requests%'""",
    "Q16": """SELECT p_brand, p_type, p_size, COUNT(*) FROM partsupp JOIN part ON ps_partkey = p_partkey
              WHERE p_brand <> 'Brand#45' AND p_type NOT LIKE 'MEDIUM POLISHED%' AND p_size IN (49, 14, 23, 45, 19, 3, 36, 9)
              GROUP BY p_brand, p_type, p_size""",
    "Q21": """SELECT s_name, COUNT(*) FROM supplier JOIN lineitem l1 ON s_suppkey = l1.l_suppkey
              JOIN orders ON o_orderkey = l1.l_orderkey JOIN nation ON s_nationkey = n_nationkey
              WHERE o_orderstatus = 'F' AND l1.l_receiptdate > l1.l_commitdate AND n_name = 'SAUDI ARABIA'
              GROUP BY s_name""",
}

publicTables = {"region", "nation", "part"}
