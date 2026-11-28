import csv
import os
import sqlite3
import sys
import numpy as np
from flex.metrics import MetricStore, tableSchema
from flex.parser import parseQuery
from flex.smooth import smoothSensitivity, noiseScale, defaultDelta

triangleSql = """SELECT COUNT(*) FROM edges e1 JOIN edges e2 ON e1.dest = e2.source
                 JOIN edges e3 ON e2.dest = e3.source AND e3.dest = e1.source
                 WHERE e1.source < e2.source AND e2.source < e3.source"""

def syntheticEdges(nodes=9877, targetEdges=25998, degreeCap=65, seed=3):
    rng = np.random.default_rng(seed)
    weights = 1.0 / np.arange(1, nodes + 1) ** 0.6
    weights /= weights.sum()
    degree = np.zeros(nodes, dtype=int)
    seen = set()
    sizes = [2, 3, 4, 5]
    sizeProbs = [0.5, 0.3, 0.13, 0.07]
    while len(seen) < targetEdges:
        size = int(rng.choice(sizes, p=sizeProbs))
        authors = sorted(set(int(a) for a in rng.choice(nodes, size=size, p=weights)))
        newEdges = [(a, b) for i, a in enumerate(authors) for b in authors[i + 1:] if (a, b) not in seen]
        need = {}
        for a, b in newEdges:
            need[a] = need.get(a, 0) + 1
            need[b] = need.get(b, 0) + 1
        if not newEdges or any(degree[a] + c > degreeCap for a, c in need.items()):
            continue
        for a, b in newEdges:
            seen.add((a, b))
        for a, c in need.items():
            degree[a] += c
    edges = []
    for a, b in sorted(seen):
        edges.append((a, b))
        edges.append((b, a))
    return edges

def realEdges(path):
    edges = set()
    with open(path) as handle:
        for line in handle:
            if line.startswith("#") or not line.strip():
                continue
            a, b = line.split()[:2]
            if a != b:
                edges.add((int(a), int(b)))
                edges.add((int(b), int(a)))
    return sorted(edges)

def loadEdges(edges):
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE edges (source INTEGER, dest INTEGER)")
    conn.executemany("INSERT INTO edges VALUES (?, ?)", edges)
    conn.execute("CREATE INDEX idxSource ON edges(source)")
    conn.execute("CREATE INDEX idxDest ON edges(dest)")
    return conn

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else None
    source = "real" if path else "synthetic"
    edges = realEdges(path) if path else syntheticEdges()
    conn = loadEdges(edges)
    store = MetricStore(conn)
    parsed = parseQuery(triangleSql, tableSchema(conn))
    trueCount = conn.execute(triangleSql).fetchone()[0]
    rng = np.random.default_rng(11)
    rows = []
    for epsilon in (0.1, 0.5, 1.0):
        delta = defaultDelta(len(edges), epsilon)
        smooth = smoothSensitivity(parsed.tree, store, epsilon, delta)
        scale = noiseScale(smooth, epsilon)
        errors = np.abs(rng.laplace(0, scale, size=2000)) / max(trueCount, 1) * 100
        rows.append({"graph": source, "directedEdges": len(edges), "maxDegree": store["edges.source"], "trueTriangles": trueCount,
                     "epsilon": epsilon, "delta": delta, "smoothSensitivity": smooth, "noiseScale": scale,
                     "medianRelErrorPct": float(np.median(errors))})
        print(rows[-1], flush=True)
    os.makedirs("results", exist_ok=True)
    with open("results/triangle_" + source + ".csv", "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
