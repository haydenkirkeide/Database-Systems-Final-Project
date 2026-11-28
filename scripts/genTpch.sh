#!/bin/sh
# usage: scripts/genTpch.sh <scaleFactor> <outDir>   (needs git, make, gcc)
set -e
scale=${1:-0.01}
out=${2:-data/tpch_sf$scale}
machine=${MACHINE:-LINUX}
[ "$(uname)" = "Darwin" ] && machine=MAC
mkdir -p "$out" data
[ -d data/tpch-dbgen ] || git clone --depth 1 https://github.com/electrum/tpch-dbgen.git data/tpch-dbgen
(cd data/tpch-dbgen && make -s MACHINE=$machine DATABASE=ORACLE CC=gcc >/dev/null 2>&1 || true)
cp data/tpch-dbgen/dbgen data/tpch-dbgen/dists.dss "$out"/
(cd "$out" && ./dbgen -f -s "$scale" >/dev/null && chmod u+r *.tbl && rm -f dbgen dists.dss)
echo "generated $out"
