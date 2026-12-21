"""Embeds each mood station description (stations/mood-station-descriptions.md) with the same model as the records, so a station
can rank records by cosine to its description. Writes stations/station-vectors.json {station: 768 floats, unit length}.
Run after editing a description: python3 stations.py [station names to preview top records for]"""
import json,re,struct,sys,numpy as np
from fastembed import TextEmbedding
md=open('stations/mood-station-descriptions.md').read()
st={}
for m in re.finditer(r'## (.+?)\n\*\*Description:\*\* (.+?)\n\*\*Tempo / energy:\*\* .+?\n\*\*Guard:\*\* (.+?)\n',md,re.S):
    st[m.group(1)]=(m.group(2),[g.strip() for g in re.sub(r'\(.*?\)','',m.group(3)).rstrip('.').split(',')])
raw=open('embeddings.bin','rb').read();n,d=struct.unpack('<II',raw[4:12])
ids=list(np.frombuffer(raw,'<i4',n,12));V=np.frombuffer(raw,'i1',n*d,12+4*n).reshape(n,d).astype('f4');V/=np.linalg.norm(V,axis=1,keepdims=True)
cat={int(r['id']):r for r in json.load(open('catalog.json'))}
m=TextEmbedding("BAAI/bge-base-en-v1.5")
names=list(st);Q=np.array(list(m.embed([st[k][0] for k in names])));Q/=np.linalg.norm(Q,axis=1,keepdims=True)
json.dump({k:[round(float(x),5) for x in Q[i]] for i,k in enumerate(names)},open('stations/station-vectors.json','w'))
for i,k in enumerate(names):
    if k not in sys.argv[1:]: continue
    s=V@Q[i];o=np.argsort(-s)
    print('##',k,'  guard:',', '.join(st[k][1]))
    top=[j for j in o[:200] if 'holiday' not in (cat[ids[j]].get('title','')+cat[ids[j]]['genre']).lower()][:12]
    for j in top: r=cat[ids[j]];print(f"   {s[j]:.2f} {r['artist']} - {r['title']} [{r['genre']}]"+('' if r['genre'] in st[k][1] else '  (outside guard)'))
