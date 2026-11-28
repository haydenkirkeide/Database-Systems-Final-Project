import csv
import os
import sys
import time
import numpy as np
from experiments.loadTpch import loadTpch
from experiments.tpchQueries import queries, publicTables
from flex.metrics import MetricStore, tableSchema
from flex.parser import parseQuery
from flex.smooth import smoothSensitivity, noiseScale, defaultDelta

class RowCountMetrics:
    def __init__(self, store):
        self.store = store

    def __getitem__(self, key):
        return self.store.rowCount(key.split(".", 1)[0])

def medianRelativeError(trueValues, scale, trials, rng):
    errors = []
    for _ in range(trials):
        noise = rng.laplace(0, scale, size=len(trueValues))
        errors.extend(np.abs(noise) / np.maximum(trueValues, 1))
    return float(np.median(errors)) * 100

def runScale(scale, dataRoot, dbRoot, epsilon, trials, rng):
    dataDir = os.path.join(dataRoot, "sf" + scale)
    dbPath = os.path.join(dbRoot, "tpch_sf" + scale + ".db")
    conn = loadTpch(dataDir, dbPath)
    schema = tableSchema(conn)
    store = MetricStore(conn, os.path.join(dbRoot, "mf_sf" + scale + ".json"))
    naive = RowCountMetrics(store)
    rows = []
    for name, sql in queries.items():
        trueRows = conn.execute(sql).fetchall()
        trueValues = np.array([r[-1] for r in trueRows], dtype=float)
        population = float(trueValues.sum())
        variants = {}
        for label, publics in (("flexPublic", publicTables), ("flexAllPrivate", ())):
            parsed = parseQuery(sql, schema, publics)
            n = sum(store.rowCount(leaf.table) for leaf in parsed.tree.leaves() if not leaf.public)
            delta = defaultDelta(n, epsilon)
            variants[label] = (parsed, store, delta)
        parsed, _, delta = variants["flexAllPrivate"]
        variants["naiveRowCount"] = (parsed, naive, delta)
        for label, (parsedQuery, metrics, delta) in variants.items():
            smooth = smoothSensitivity(parsedQuery.tree, metrics, epsilon, delta, None, 2 if parsedQuery.histogram else 1)
            noise = noiseScale(smooth, epsilon)
            error = medianRelativeError(trueValues, noise, trials, rng)
            rows.append({"scale": scale, "query": name, "joins": parsedQuery.tree.joinCount(), "variant": label,
                         "bins": len(trueRows), "population": population, "meanBinPopulation": population / max(len(trueRows), 1),
                         "smoothSensitivity": smooth, "noiseScale": noise, "medianRelErrorPct": error})
            print(scale, name, label, "S=%.3g" % smooth, "err=%.4g%%" % error, flush=True)
    conn.close()
    return rows

if __name__ == "__main__":
    dataRoot = sys.argv[1] if len(sys.argv) > 1 else "data"
    scales = sys.argv[2].split(",") if len(sys.argv) > 2 else ["0.01", "0.05", "0.1"]
    dbRoot = sys.argv[3] if len(sys.argv) > 3 else "/tmp/flexdb"
    os.makedirs(dbRoot, exist_ok=True)
    rng = np.random.default_rng(7)
    allRows = []
    for scale in scales:
        allRows.extend(runScale(scale, dataRoot, dbRoot, 0.1, 200, rng))
    with open("results/tpch.csv", "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(allRows[0].keys()))
        writer.writeheader()
        writer.writerows(allRows)
