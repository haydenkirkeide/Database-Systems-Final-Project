import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

colors = {"flexPublic": "#0072B2", "flexAllPrivate": "#E69F00", "naiveRowCount": "#999999"}
labels = {"flexPublic": "FLEX + public tables", "flexAllPrivate": "FLEX, all private", "naiveRowCount": "naive (row-count bound)"}
markers = {"Q1": "o", "Q4": "s", "Q13": "^", "Q16": "D", "Q21": "v"}

def readCsv(path):
    with open(path) as handle:
        return list(csv.DictReader(handle))

def errorVsPopulation(rows):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for row in rows:
        ax.scatter(float(row["meanBinPopulation"]), float(row["medianRelErrorPct"]), color=colors[row["variant"]],
                   marker=markers[row["query"]], s=36, alpha=0.9)
    for variant, color in colors.items():
        ax.scatter([], [], color=color, label=labels[variant])
    for query, marker in markers.items():
        ax.scatter([], [], color="black", marker=marker, label=query)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("mean population per output bin (rows)")
    ax.set_ylabel("median relative error (%)")
    ax.set_title("TPC-H counting queries, epsilon = 0.1")
    ax.axhline(100, color="black", linewidth=0.6, linestyle=":")
    ax.legend(fontsize=7, ncol=2)
    fig.tight_layout()
    fig.savefig("results/errorVsPopulation.png", dpi=160)

def publicOptimization(rows, scale):
    queries = [q for q in ("Q16", "Q21")]
    fig, ax = plt.subplots(figsize=(5.5, 4))
    width = 0.25
    for i, variant in enumerate(("flexPublic", "flexAllPrivate", "naiveRowCount")):
        values = [float(r["medianRelErrorPct"]) for q in queries for r in rows if r["scale"] == scale and r["query"] == q and r["variant"] == variant]
        ax.bar([x + (i - 1) * width for x in range(len(queries))], values, width, color=colors[variant], label=labels[variant])
    ax.set_xticks(range(len(queries)))
    ax.set_xticklabels(queries)
    ax.set_yscale("log")
    ax.set_ylabel("median relative error (%)")
    ax.set_title("Public-table optimization, SF " + scale)
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig("results/publicOptimization.png", dpi=160)

def overhead(rows):
    fig, ax = plt.subplots(figsize=(6, 3.8))
    names = [r["query"] for r in rows]
    analysis = [float(r["analysisMs"]) for r in rows]
    perturb = [float(r["perturbMs"]) for r in rows]
    ax.bar(names, analysis, color="#0072B2", label="analysis (parse + sensitivity)")
    ax.bar(names, perturb, bottom=analysis, color="#E69F00", label="perturbation")
    ax.set_ylabel("ms per query")
    ax.set_title("FLEX overhead")
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig("results/overhead.png", dpi=160)

if __name__ == "__main__":
    tpch = readCsv("results/tpch.csv")
    errorVsPopulation(tpch)
    publicOptimization(tpch, "0.1")
    overhead(readCsv("results/overhead.csv"))
