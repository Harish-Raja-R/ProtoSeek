PY=.venv/bin/python
INDEX?=data/catalog
METHODS=tfidf count bm25 splade rrf colbert hybrid
SPLIT?=dev
PORT?=8765
.PHONY: setup sync lexical models neural full run test queries evaluate all
setup:
	uv sync --frozen --extra neural
sync:
	$(PY) corpus.py sync
lexical:
	$(PY) search.py $(INDEX)
models:
	$(PY) download.py
neural:
	$(PY) neural.py $(INDEX)
full:
	$(PY) corpus.py mirror full
	$(PY) search.py data/full
run:
	INDEX=$(INDEX) $(PY) -m uvicorn app:app --host 127.0.0.1 --port $(PORT)
test:
	$(PY) -m pytest -q
queries:
	mkdir -p data
	for name in dev test; do curl -fsSL --retry 3 https://huggingface.co/datasets/hatoum/supersede-rfc/resolve/14672b69b16f0a166d4f754572fe816004e5f159/queries/$$name.jsonl -o data/$$name.jsonl || exit 1; done
evaluate:
	$(PY) evaluate.py --queries data/$(SPLIT).jsonl --index $(INDEX) --out reports/$(notdir $(INDEX))-$(SPLIT) --methods $(METHODS)
	$(PY) report.py reports/$(notdir $(INDEX))-$(SPLIT)
all:
	$(MAKE) setup sync lexical models neural queries test
benchmark: queries
	curl -fsSL --retry 3 https://huggingface.co/datasets/hatoum/supersede-rfc/resolve/14672b69b16f0a166d4f754572fe816004e5f159/corpus/corpus.jsonl -o data/benchmark.jsonl
	$(PY) benchmark.py
	$(PY) search.py data/benchmark
cache:
	$(PY) precompute.py $(INDEX)

.PHONY: questions tune study verify
questions:
	mkdir -p data
	for name in dev test; do curl -fsSL --retry 3 https://huggingface.co/datasets/hatoum/supersede-rfc/resolve/14672b69b16f0a166d4f754572fe816004e5f159/questions/$$name.jsonl -o data/questions-$$name.jsonl || exit 1; done
	$(PY) questions.py
tune:
	$(PY) tuning.py
study:
	bash study.sh catalog
	bash study.sh full
	$(PY) publication.py
verify:
	$(PY) audit_index.py data/catalog data/benchmark data/full
	$(PY) -m pytest -q

.PHONY: paper
paper:
	$(PY) publication.py
	$(PY) render_paper.py
	$(PY) package.py
