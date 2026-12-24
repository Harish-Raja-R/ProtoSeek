"""Prepare catalog matrices and quantized ONNX query models for the Netlify deployment."""
import json,os,sys
from pathlib import Path
import numpy as np
from scipy import sparse
import torch
from torch import nn
from torch.nn import functional as F
from onnxruntime.quantization import quantize_dynamic, QuantType
from neural import Neural
root=Path("data/web/assets")
catalog=Path("data/catalog")
version=json.loads((catalog/'manifest.json').read_text())['sha256']
def matrix():
    for name in ['bm25','tfidf','count','splade']:
        x=sparse.load_npz(catalog/(name+'.npz')).tocsc()
        x.sort_indices()
        x.indptr.astype('int32').tofile(root/(name+'.ptr'))
        x.indices.astype('uint16').tofile(root/(name+'.ids'))
        x.data.astype('float32').tofile(root/(name+'.values'))
    np.load(catalog/'idf.npy').astype('float32').tofile(root/'idf')
    prefix=str(catalog/('colbert-'+version))
    ids=np.load(prefix+'.ids.npy',mmap_mode='r')
    vec=np.load(prefix+'.npy',mmap_mode='r')
    offset=[0]
    with (root/'tokens').open('wb') as a,(root/'vectors').open('wb') as b:
        for i,row in enumerate(ids):
            k=np.count_nonzero(row)
            offset.append(offset[-1]+k)
            row[:k].astype('uint16').tofile(a)
            np.clip(np.rint(vec[i,:k].astype('float32')*255),-127,127).astype('int8').tofile(b)
    np.array(offset,dtype='int32').tofile(root/'offset')
    print('document tokens',offset[-1],flush=True)
class Encoder(nn.Module):
    def __init__(self,kind):
        super().__init__()
        self.kind=kind
        neural=Neural()
        if kind=='colbert':
            _,self.model,proj,_=neural.colbert
            self.register_buffer('proj',proj)
        else:self.model=neural.splade[1]
    def forward(self,ids,mask):
        if self.kind=='splade':
            scores=self.model(input_ids=ids,attention_mask=mask).logits
            return torch.log1p(F.relu(scores.masked_fill(mask.unsqueeze(-1)==0,-1e4).amax(1)))
        states=self.model(input_ids=ids,attention_mask=mask).last_hidden_state
        return F.normalize(F.linear(states,self.proj),dim=-1)
def export(kind):
    size=32 if kind=='colbert' else 64
    ids=torch.ones((1,size),dtype=torch.long)
    mask=ids.clone()
    mask[:,8:]=0
    model=Encoder(kind).eval()
    file=str(root/(kind+'.fp32.onnx'))
    torch.onnx.export(model,(ids,mask),file,input_names=['ids','mask'],output_names=['output'],opset_version=17,dynamo=False)
    quantize_dynamic(file,str(root/(kind+'.onnx')),weight_type=QuantType.QInt8,op_types_to_quantize=['MatMul','Gather'])
    print(kind,'done',flush=True)
if __name__=='__main__':
    os.environ['DEVICE']='cpu'
    if len(sys.argv)==1:matrix()
    for m in sys.argv[1:] or ['colbert','splade']:export(m)
