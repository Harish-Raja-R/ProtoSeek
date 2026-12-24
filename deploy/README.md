# ProtoSeek hosted catalog

[Production](https://protoseek-rfc-lab.netlify.app/) · [API and credits](https://protoseek-rfc-lab.netlify.app/docs.html)

This is a manual Netlify deployment from data/web. No Git build is required. Publish only the generated dist directory and functions subdirectory. Local log files, the raw full-text mirror, the upstream model files and the research workspace should remain outside the public web root.

## Build

Start with the prepared catalog, verified local model weights and the ColBERT cache described in the root README. The configuration uses reports/tuning.json and static/results.json.

```sh
mkdir -p data/web/assets
uv venv data/onnx-env --python 3.12
uv pip install --python data/onnx-env/bin/python onnxruntime==1.32.0 onnx==1.24.0
npm install --prefix data/web --ignore-scripts --no-audit --no-fund onnxruntime-node@1.22.0
PYTHONPATH=.:data/onnx-env/lib/python3.12/site-packages .venv/bin/python deploy/export.py
.venv/bin/python deploy/build.py
node --preserve-symlinks deploy/smoke.cjs
```

These commands target macOS or Linux. Export requires the project's Python 3.12 neural environment. The local smoke test runs the Node handler directly with local encoders. The production smoke test uses HTTPS.

## Publish from the linked directory

```sh
(cd data/web && npx netlify-cli deploy --prod --dir dist --functions functions --no-build)
node --preserve-symlinks deploy/smoke.cjs https://protoseek-rfc-lab.netlify.app
```

Link a new checkout to the existing Netlify project first. Do not create another project when updating this deployment. The production UI is a generated copy. Edit index.html and static/ in the project root and rebuild before redeploying.

## Serving architecture

The catalog search function loads lexical and sparse postings, the title and abstract records, and quantized cached ColBERT document vectors. Two separate Node functions run the quantized SPLADE and ColBERT query encoders. The search endpoint calls only the encoders needed by a method. Exact RFC lookup skips neural inference. Each function is packaged with its own dependencies for Linux. The public catalog has no dependency on a running development machine.

This hosted version uses simplified WordPiece preprocessing, ONNX dynamic quantization and int8 document vectors. The original benchmark is for the local Python implementation. Do not present hosted rankings or timings as a replication of those results. Search requests may appear in hosting logs. The hosted demonstration is for noncommercial research. Retain the attribution and licenses in docs.html. Monitoring usage is recommended because neural requests can invoke multiple functions.
