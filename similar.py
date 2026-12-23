"""The app's "Also worth pulling" ranking, ported to Python so the website's record map lists the same neighbours as the app.

Mirrors LikeScan in the app's SimilarRow.swift: same kind of music, or a neighbouring kind when the artists are listed near each
other; near links, shared circles, era, notes and artist-vector bonuses; one record per artist. Left out: the small sound-alike
bonus (tempo and loudness), which only counts where both records have measured songs.
Needs embeddings.bin and near.json (a copy of the app's Resources/near.json) next to it.
"""
import json,struct,re,math,unicodedata,sys
import numpy as np
L=''
cat=json.load(open(L+'catalog.json'))
near=json.load(open('near.json'))
raw=open(L+'embeddings.bin','rb').read();n,d=struct.unpack('<II',raw[4:12])
ids=np.frombuffer(raw,'<i4',n,12);V=np.frombuffer(raw,'i1',n*d,12+4*n).reshape(n,d).astype('float32')/127
row={int(i):k for k,i in enumerate(ids)}
NEI={"Jazz":["Fusion","Bossa nova","Soul"],"Fusion":["Jazz","Funk","City pop"],"City pop":["Fusion","Funk","Soul","Dream pop"],"Soul":["Funk","Jazz","Hip hop"],"Funk":["Soul","Fusion","Hip hop"],"Hip hop":["Soul","Funk","Trip hop","Jazz"],"Bossa nova":["Jazz","Folk","Soul"],"Folk":["Rock","Bossa nova","Dream pop"],"Rock":["Folk","Dream pop","Electronic"],"Electronic":["Ambient","Trip hop","Rock"],"Ambient":["Electronic","Dream pop"],"Dream pop":["Ambient","Rock","Trip hop"],"Trip hop":["Hip hop","Electronic","Dream pop","Reggae & dub"],"Reggae & dub":["Afrobeat & highlife","Soul","Trip hop"],"Afrobeat & highlife":["Funk","Jazz-funk & boogie","Latin & salsa"],"Latin & salsa":["Brazilian","Afrobeat & highlife","Jazz"],"Brazilian":["Bossa nova","Latin & salsa","Fusion"],"Blues":["Soul","Rock","Gospel"],"Soundtracks & library":["Jazz","Psych & krautrock","Ambient"],"Psych & krautrock":["Rock","Electronic","Soundtracks & library"],"Gospel":["Soul","Blues"],"Jazz-funk & boogie":["Funk","Fusion","Soul","City pop"],"Americana & country":["Folk","Singer-songwriter","Rock"],"Pop":["Disco & dance","R&B","Indie & alternative"],"Indie & alternative":["Dream pop","Rock","Singer-songwriter"],"Singer-songwriter":["Folk","Americana & country","Indie & alternative"],"Punk & new wave":["Rock","Indie & alternative","Electronic"],"Disco & dance":["Funk","Pop","Jazz-funk & boogie"],"R&B":["Soul","Pop","Hip hop"],"Classical & modern classical":["Ambient","Soundtracks & library","Jazz"],"World & Celtic":["Folk","Afrobeat & highlife","Brazilian"]}
def vec(r): 
    k=row.get(r.get('albumID') or r['id']); 
    return None if k is None else V[k]
def acts(a):
    s=unicodedata.normalize('NFKD',a).encode('ascii','ignore').decode().lower()
    s=re.sub(r',? (jr|sr)\b\.?',r' \1',s)
    s=re.sub(r' & |, | and | with | feat\.? ','\n',s)
    return [re.sub(r'^the | (quartet|quintet|trio|orchestra|band|group|ensemble)$','',x) for x in s.split('\n')]
def shares(a,b):
    x,y=acts(a),acts(b)
    return (y and x and (x[0] in y or y[0] in x)) or False
def seasonal(r):
    t=r['title'].lower()
    return 'holiday' in (r.get('seasons') or []) or t.endswith('christmas') or 'of christmas' in t
live=[r for r in cat if not r.get('held')]
byid={r['id']:r for r in cat}
# artist vectors
from collections import defaultdict
av=defaultdict(list)
for r in live:
    if seasonal(r): continue
    v=vec(r)
    if v is not None: av[r['artist']].append(v)
AV={}
for a,l in av.items():
    s=np.sum(l,0);nn=np.linalg.norm(s)
    if nn>1e-6: AV[a]=s/nn
names=list(AV);M=np.stack([AV[a] for a in names]);nidx={a:i for i,a in enumerate(names)}
rankcache={}
def place(b,a):
    if a not in AV or b not in nidx: return None
    if a not in rankcache:
        s=M@AV[a];o=np.argsort(-s);rk=np.empty(len(o),int);rk[o]=np.arange(len(o));rankcache[a]=rk
    r=rankcache[a][nidx[b]]
    # exclude self (rank 0 is self)
    return int(r)-1
def agrees(a,b):
    p=place(b,a)
    if p is None: return True
    q=place(a,b)
    return p<150 or (q if q is not None else 10**9)<150
hub=defaultdict(int)
for l in near.values():
    for a in l: hub[a]+=1
rev=defaultdict(dict)
for a,l in near.items():
    for i,b in enumerate(l): rev[b][a]=i
def nw(a): return 1/(1+.5*max(0,math.log2(max(hub.get(a,0),1)/8)))
circ={}
def circle(a):
    if a in circ: return circ[a]
    out={a:1.0};l=near.get(a,[])
    for i,b in enumerate(l): out[b]=max(out.get(b,0),(1-.5*i/max(1,len(l)))*math.sqrt(nw(b)))
    for b in rev.get(a,{}): out[b]=max(out.get(b,0),.6*math.sqrt(nw(b)))
    circ[a]=out;return out
def kin(a,b):
    x,y=circle(a),circle(b)
    if len(x)<3 or len(y)<3: return None
    dot=sum(v*y[k] for k,v in x.items() if k in y)
    return dot/math.sqrt(sum(v*v for v in x.values())*sum(v*v for v in y.values()))
bya=defaultdict(lambda:defaultdict(int))
for r in cat: bya[r['artist']][r['genre']]+=1
gcache={}
def genres(a):
    if a in gcache: return gcache[a]
    out=defaultdict(float)
    for b in near.get(a,[]):
        g=bya.get(b)
        if not g: continue
        t=sum(g.values())
        for k,nn in g.items(): out[k]+=nn/t
    gcache[a]=out;return out
def scene(a,b):
    x,y=genres(a),genres(b)
    if not x or not y: return None
    dot=sum(v*y.get(k,0) for k,v in x.items())
    return dot/math.sqrt(sum(v*v for v in x.values())*sum(v*v for v in y.values()))
def era(r):
    m=re.search(r'(\d+)(st|nd|rd|th) [Aa]nniversary',r['title'])
    if r['year']>=2024 and m and r['year']-int(m.group(1))>=1950: return r['year']-int(m.group(1))
    return r['year']
def app_rank(rec,count=12):
    album=rec.get('albumID') or rec['id'];me=vec(rec)
    mine=set(near.get(rec['artist'],[]));nxt=set(NEI.get(rec['genre'],[]));lst=near.get(rec['artist'],[])
    def sim(r):
        v=vec(r)
        if v is None or me is None: return None
        e=float(me@v)/ (np.linalg.norm(me)*np.linalg.norm(v))  # cos
        # app: dot/16129 on int8-normalised, = cosine
        if r['artist'] in near.get(rec['artist'],[]) or rec['artist'] in near.get(r['artist'],[]): e+=.08
        return e
    own=sorted(float(me@vec(r))/(np.linalg.norm(me)*np.linalg.norm(vec(r))) for r in live if r['genre']==rec['genre'] and r['id']!=album and vec(r) is not None)
    floor=own[len(own)//2]
    sc=[]
    for r in live:
        if r.get('seasonOnly') or seasonal(r) or shares(r['artist'],rec['artist']) or r['id']==album: continue
        same=r['genre']==rec['genre'];theirs=r['artist'] in mine;ours=rec['artist'] in near.get(r['artist'],[])
        k=kin(rec['artist'],r['artist'])
        if not(same or ((theirs or ours or (k or 0)>=.22) and r['genre'] in nxt)): continue
        e=sim(r)
        if e is None: continue
        if not(same or (e>=floor and agrees(rec['artist'],r['artist']))): continue
        link=0.0
        if theirs and r['artist'] in lst: link+=(.5+.5*(1-lst.index(r['artist'])/max(1,len(lst))))*.10
        if ours: link+=.08
        if theirs and ours: link+=.06
        s=e+(.10 if same else 0)+link*(1 if same else .5)
        if k is not None: s+=.8*k
        elif not theirs and not ours: s-=.08
        sc_=scene(rec['artist'],r['artist'])
        if sc_ is not None: s+=.2*(sc_-.8)
        s-=min(.12,abs(era(r)-era(rec))/150)
        if '(instrumental' in r['title'].lower() and 'instrumental' not in rec['title'].lower(): s-=.10
        if r.get('note'): s+=.03
        ab=AV.get(rec['artist']);bb=AV.get(r['artist'])
        s+=.3*max(0,(float(ab@bb) if ab is not None and bb is not None else .7)-.7)
        sc.append((s,r))
    out=[]
    for s,r in sorted(sc,key=lambda x:(-x[0],x[1]['id'])):
        if any(shares(o['artist'],r['artist']) for _,o in out): continue
        out.append((s,r))
        if len(out)==count: break
    return out
def site_rank(rec,count=12):
    me=vec(rec);me=me/np.linalg.norm(me)
    ds=[]
    for r in live:
        v=vec(r)
        if v is None or r['id']==rec['id']: continue
        ds.append((float(me@(v/np.linalg.norm(v))),r))
    ds.sort(key=lambda x:-x[0]);out=[];seen={rec['artist']}
    for s,r in ds:
        if r['artist'] in seen: continue
        seen.add(r['artist']);out.append((s,r))
        if len(out)==count:break
    return out


def neighbours_for(rec_id, count=20):
    """(catalog id, score) of the closest records to `rec_id`, best first (empty if it has no vector)."""
    rec = byid.get(rec_id)
    if rec is None or vec(rec) is None: return []
    return [(r["id"], s) for s, r in app_rank(rec, count)]


def depth(rec_ids, xy):
    """A third map coordinate for each dot, 0-100, so the map can be shaded by depth.
    It is the strongest direction in the embeddings that the flat x/y positions do not already show:
    regress x and y on the top embedding components, drop that part, take the leading component of what is left.
    Dots without an embedding get 50."""
    ks = [row.get(c) for c in rec_ids]
    have = [i for i, k in enumerate(ks) if k is not None]
    X = V[[ks[i] for i in have]]; X = X - X.mean(0)
    U, S, Vt = np.linalg.svd(X, full_matrices=False)
    P = U[:, :60] * S[:60]
    A = np.array([xy[i] for i in have], dtype='float64'); A = A - A.mean(0)
    B = np.c_[P, np.ones(len(P))]
    coef = np.linalg.lstsq(B, A, rcond=None)[0]
    fit = B @ coef                      # the part of x/y the embedding explains
    Q, _ = np.linalg.qr(np.c_[fit - fit.mean(0)])   # directions x/y already cover
    R = P - Q @ (Q.T @ P)
    u, s, vt = np.linalg.svd(R - R.mean(0), full_matrices=False)
    z = u[:, 0] * s[0]
    lo, hi = np.percentile(z, [2, 98])
    z = np.clip((z - lo) / (hi - lo), 0, 1)
    out = [50] * len(rec_ids)
    for j, i in enumerate(have): out[i] = int(round(z[j] * 100))
    return out
