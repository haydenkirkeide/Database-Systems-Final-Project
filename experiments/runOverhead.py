import csv
import sys
import numpy as np
from experiments.loadTpch import loadTpch
from experiments.tpchQueries import queries, publicTables
from experiments.runTriangle import triangleSql, syntheticEdges, loadEdges
from flex.metrics import MetricStore, tableSchema
from flex.pipeline import privateQuery

def measure(conn, sql, publics, reps, epsilon=0.1):
    store = MetricStore(conn)
    schema = tableSchema(conn)
    privateQuery(sql, conn, epsilon, store=store, schema=schema, publicTables=publics)
    analysis, perturb = [], []
    for _ in range(reps):
        result = privateQuery(sql, conn, epsilon, store=store, schema=schema, publicTables=publics)
        analysis.append(result.analysisMs)
        perturb.append(result.perturbMs)
    return float(np.mean(analysis)), float(np.mean(perturb))

if __name__ == "__main__":
    dataDir = sys.argv[1]
    dbPath = sys.argv[2]
    reps = int(sys.argv[3]) if len(sys.argv) > 3 else 30
    conn = loadTpch(dataDir, dbPath)
    rows = []
    for name, sql in queries.items():
        analysis, perturb = measure(conn, sql, publicTables, reps)
        rows.append({"query": name, "analysisMs": analysis, "perturbMs": perturb})
        print(rows[-1], flush=True)
    triangleConn = loadEdges(syntheticEdges())
    analysis, perturb = measure(triangleConn, triangleSql, (), reps)
    rows.append({"query": "triangle", "analysisMs": analysis, "perturbMs": perturb})
    print(rows[-1])
    with open("results/overhead.csv", "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["query", "analysisMs", "perturbMs"])
        writer.writeheader()
        writer.writerows(rows)
