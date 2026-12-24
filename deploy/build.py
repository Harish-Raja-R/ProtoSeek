"""Package only allowlisted public assets and three isolated Node functions."""
import json,shutil,zipfile,os
from pathlib import Path
base=Path('data/web')
dist=base/'dist'
assets=base/'assets'
models=base/'node_modules'
def archive(name,files):
    dst=base/'functions'/(name+'.zip')
    with zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        for rel,src in files.items():z.write(src,rel)
    with zipfile.ZipFile(dst) as z:
        size=sum(f.file_size for f in z.infolist())
        assert size<250000000
        print(name,size,dst.stat().st_size,flush=True)
def prepare():
    (dist/'static').mkdir(parents=True,exist_ok=True)
    (base/'functions').mkdir(exist_ok=True)
    for f in ['manrope.woff2','serif.woff2','satellite.png','site.css','site.js','field.js','results.json','serif-license.txt','LICENSE']:
        shutil.copyfile('static/'+f,dist/'static'/f)
    html=Path('index.html').read_text().replace('/docs','/docs.html').replace('API docs ↗','API & credits ↗').replace('Compare nDCG','Local research results use full-precision models. Hosted search uses quantized neural inference. Compare nDCG')
    (dist/'index.html').write_text(html)
    shutil.copyfile('deploy/docs.html',dist/'docs.html')
    js=(dist/'static/site.js').read_text().replace("fetch('/api/info')","fetch('/info.json')").replace("'RFC catalog'","'Catalog · INT8'")
    (dist/'static/site.js').write_text(js)
    (dist/'_redirects').write_text('/api/info /info.json 200\n/api/search /.netlify/functions/search 200\n/docs /docs.html 200\n')
    (dist/'_headers').write_text('/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: no-referrer\n  X-Frame-Options: DENY\n')
    catalog=Path('data/catalog')
    meta=json.loads((catalog/'manifest.json').read_text())
    statuses=sorted({json.loads(t)['status'] for t in (catalog/'docs.jsonl').open()})
    info=dict(mode='catalog',methods=['count','tfidf','bm25','splade','rrf','colbert','hybrid','tuned'],documents=meta['rows'],rows=meta['rows'],statuses=statuses,sha256=meta['sha256'],fallback=0,precision='quantized')
    (dist/'info.json').write_text(json.dumps(info))
    (assets/'selected.json').write_text(json.dumps(json.loads(Path('reports/tuning.json').read_text())['selected']))
    files={f.name:f for f in assets.iterdir() if f.suffix in ['.ptr','.values','.ids'] or f.name in ['idf','tokens','vectors','offset','selected.json']}
    files.update({'terms.json':catalog/'terms.json','docs.jsonl':catalog/'docs.jsonl','vocab.txt':Path('data/splade/vocab.txt'),'search.js':Path('deploy/runtime/search.js')})
    test=base/'test'
    test.mkdir(exist_ok=True)
    for n,f in files.items():
        if not (test/n).exists(): (test/n).symlink_to(f.resolve())
    archive('search',files)
    for name in ['splade','colbert']:
        files={'query.onnx':assets/(name+'.onnx'),'vocab.txt':Path('data/splade/vocab.txt'),name+'.js':Path('deploy/runtime/encode.js')}
        folder=test/name
        folder.mkdir(exist_ok=True)
        for n,f in files.items():shutil.copyfile(f,folder/n)
        for m in ['onnxruntime-common','onnxruntime-node']:
            for f in (models/m).rglob('*'):
                rel=str(f.relative_to(models/m))
                if f.is_file() and (rel=='package.json' or rel.startswith(('dist/cjs/','bin/napi-v6/linux/')) or m=='onnxruntime-node' and rel.startswith('dist/')):
                    files[str(f.relative_to(base))]=f
        archive(name,files)
if __name__=='__main__':prepare()
