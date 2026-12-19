"""Fixed descriptive hypothesis registry, not trading signals."""
import json, hashlib
from pathlib import Path
from collector import SYMBOLS

def registry():
    definitions=[('digit',str(i)) for i in range(10)]
    definitions += [('parity','even'),('global','uniformity'),('pairs','independence')]
    definitions += [('lag_equality',str(i)) for i in range(1,11)]
    definitions += [('lag_parity_agreement',str(i)) for i in range(1,11)]
    definitions += [('threshold',str(i)) for i in range(1,8)]
    return [dict(id=f'{s}:{kind}:{arg}',symbol=s,kind=kind,parameter=arg,status='implemented_in_audit') for s in SYMBOLS for j,(kind,arg) in enumerate(definitions)]

def manifest():
    rows=registry(); canonical=json.dumps(rows,sort_keys=True,separators=(',',':')).encode()
    return dict(version='1.0',sha256=hashlib.sha256(canonical).hexdigest(),count=len(rows),hypotheses=rows,warning='Catalogo descritivo. Testes aproximados sob referencia IID uniforme. Nao representa previsao ou retorno.')

if __name__=='__main__':
    Path('hypotheses.json').write_text(json.dumps(manifest(),indent=2,ensure_ascii=False))
