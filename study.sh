#!/bin/bash
set -eu
py=.venv/bin/python
run(){
 out=reports/$1-$2
 "$py" evaluate.py --index data/$1 --queries data/$2.jsonl --methods tfidf count bm25 splade rrf colbert hybrid tuned --out "$out"
 "$py" report.py "$out"
}
if [ "$1" = catalog ]; then
 run catalog questions-test
 run catalog community
 run benchmark test
else
 test -f data/full/splade.version
 run full questions-test
 run full community
fi
