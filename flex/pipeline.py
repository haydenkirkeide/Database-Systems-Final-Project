import time
import numpy as np
from flex.metrics import MetricStore, tableSchema
from flex.parser import parseQuery
from flex.smooth import smoothSensitivity, noiseScale, defaultDelta, smoothingBeta, defaultMaxK

class PrivateResult:
    def __init__(self, columns, trueRows, noisyRows, smooth, scale, delta, analysisMs, perturbMs, parsed):
        self.columns = columns
        self.trueRows = trueRows
        self.noisyRows = noisyRows
        self.smooth = smooth
        self.scale = scale
        self.delta = delta
        self.analysisMs = analysisMs
        self.perturbMs = perturbMs
        self.parsed = parsed

def privateQuery(sql, conn, epsilon, delta=None, store=None, schema=None, publicTables=(), rng=None, maxK=None):
    rng = rng if rng is not None else np.random.default_rng()
    store = store if store is not None else MetricStore(conn)
    schema = schema if schema is not None else tableSchema(conn)
    cursor = conn.execute(sql)
    columns = [d[0] for d in cursor.description]
    trueRows = cursor.fetchall()
    start = time.perf_counter()
    parsed = parseQuery(sql, schema, publicTables)
    if delta is None:
        n = sum(store.rowCount(leaf.table) for leaf in parsed.tree.leaves() if not leaf.public)
        delta = defaultDelta(max(n, 3), epsilon)
    smooth = smoothSensitivity(parsed.tree, store, epsilon, delta, maxK, 2 if parsed.histogram else 1)
    scale = noiseScale(smooth, epsilon)
    middle = time.perf_counter()
    noise = rng.laplace(0, scale, size=len(trueRows))
    noisyRows = [tuple(row[:-1]) + (row[-1] + float(noise[i]),) for i, row in enumerate(trueRows)]
    end = time.perf_counter()
    return PrivateResult(columns, trueRows, noisyRows, smooth, scale, delta, (middle - start) * 1000, (end - middle) * 1000, parsed)
