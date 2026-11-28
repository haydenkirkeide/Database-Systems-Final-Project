# FLEX: Elastic Sensitivity for SQL Counting Queries

Authors: Hayden Kirkeide and Kit Pastrana
COP 5725 Advanced Database Systems, Professor Wu

Python implementation of FLEX from "Towards Practical Differential Privacy for SQL Queries" (Johnson, Near, Song). Give it a SQL counting query and a privacy budget and it returns a differentially private answer using elastic sensitivity and smooth sensitivity, with no changes to the database.

## Pipeline

1. `flex/parser.py` parses restricted SQL with sqlglot (SELECT, WHERE, JOIN, GROUP BY, COUNT) into a join tree.
2. `flex/metrics.py` collects the max frequency (mf) of each join key with `GROUP BY` / `COUNT` and caches it in a JSON file.
3. `flex/sensitivity.py` computes elastic sensitivity at distance k with the paper's recursion (self-join and non-self-join rules, public-table optimization).
4. `flex/smooth.py` smooths it with beta = epsilon / (2 ln(2/delta)) and adds Laplace noise of scale 2S/epsilon. GROUP BY queries double the sensitivity (histogram rule).
5. `flex/pipeline.py` ties it together: `privateQuery(sql, conn, epsilon, delta=None, publicTables=(), ...)`. When `delta` is omitted it uses delta = n^(-epsilon ln n).

```python
import sqlite3
from flex.pipeline import privateQuery
conn = sqlite3.connect("tpch.db")
result = privateQuery("SELECT COUNT(*) FROM customer JOIN orders ON c_custkey = o_custkey", conn, 0.1, publicTables={"nation", "region", "part"})
print(result.noisyRows, result.smooth, result.analysisMs, result.perturbMs)
```

Supported: plain-table FROM/JOIN with an equality join condition (in `ON` or `WHERE`), table aliases (needed for self joins), arbitrary filters, `COUNT(*)`, `GROUP BY`. Rejected with `UnsupportedQuery`: other aggregates, `COUNT(DISTINCT ...)`, subqueries, joins without an equality condition.

## Setup and tests

```
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest
```

The tests include the paper's triangle-counting self-join (mf = 65: S = 12871 at k = 0 and 13669 at k = 2) and the public-table cases.

## Reproducing the experiments

```
scripts/genTpch.sh 0.01 data/sf0.01      # repeat for 0.05 and 0.1 (needs git, make, gcc)
python -m experiments.runTpch data 0.01,0.05,0.1 /tmp/flexdb
python -m experiments.runTriangle [path/to/ca-HepTh.txt]
python -m experiments.runOverhead data/sf0.1 /tmp/flexdb/overhead.db 30
python -m experiments.makePlots
```

Outputs go to `results/` (CSVs and PNGs).

## Results in this repo (what they are and are not)

- TPC-H uses scale factors 0.01, 0.05, 0.1 (not SF1), generated with dbgen and loaded into SQLite. Private tables: customer, orders, lineitem, supplier, partsupp. Public: region, nation, part. epsilon = 0.1, delta = n^(-epsilon ln n), 200 trials, median relative error per output bin.
- Queries are counting simplifications of Q1, Q4, Q13, Q16, Q21 (`experiments/tpchQueries.py`): EXISTS sub-queries and COUNT(DISTINCT) are removed, so Q4 has 0 joins, Q13 and Q16 have 1, Q21 has 3.
- The committed triangle result uses a synthetic collaboration-style graph (9,877 nodes, about 26k undirected edges, max degree capped at 65 to match ca-HepTh). It is not the SNAP dataset; the sandbox could not download it. Pass the real edge file to `runTriangle` to reproduce with real data.
- "Naive" baseline = the same recursion with every mf replaced by the table's row count (a worst-case bound), not the wPINQ numbers from the literature.
- Overhead is measured with mf already cached; metric collection is a one-time offline cost.

## Known limitations

- Filters are ignored in the sensitivity analysis (valid but loose, since they can only lower mf).
- Empty groups do not appear in a GROUP BY result, so group labels are assumed public.
- Elastic sensitivity is very large on multi-join queries and on small groups; see Q16, Q21 and triangle counting in `results/`.
- The paper's printed triangle polynomial (2k^2 + 199k + 8711) does not match its own recursion; this code follows the recursion (3k^2 + 393k + 12871 for mf = 65).
