"""Each song's listen count from ListenBrainz (free, openly licensed), so radio can favour the songs people love.

    python3 popularity.py

Writes popularity.json: { "<record id>": [listen count or null for each track, in tracklist order] }.
Only records that are new, or whose tracklist length changed, are looked up; everything else is kept.
Songs are found by artist and title (ListenBrainz's lookup, then a search for duplicate recordings when a count
looks far too low), then counted with its batch popularity call. No account or key needed."""
import json,sys,re,time,os,requests
S=requests.Session(); B=100
OUT='popularity.json'
old=json.load(open(OUT)) if os.path.exists(OUT) else {}
import datetime
whole=json.load(open('catalog.json'))
# New records, and records whose tracklist changed. Once a week (Sundays, or with --refresh) the recent records are counted again:
# a new release has almost no listens in its first weeks, so its first count says nothing about which songs turn out to be the hits.
refresh=datetime.datetime.utcnow().weekday()==6 or '--refresh' in sys.argv
recent=datetime.datetime.utcnow().year-1
try: fresh_ids={a.get('id') for a in json.load(open('new-releases.json')).get('albums',[]) if isinstance(a,dict)}
except Exception: fresh_ids=set()
cat=[r for r in whole if len(old.get(str(r['id']),[]))!=len(r['tracks']) or (refresh and (r.get('year',0)>=recent or r['id'] in fresh_ids))]
if not cat: print('nothing new'); sys.exit(0)
print('records to look up',len(cat),flush=True)
def clean(t):
    t=re.sub(r'\s*[\(\[](?:feat|with|ft)\.?[^\)\]]*[\)\]]','',t,flags=re.I)
    return re.sub(r'\s*[\[\(](?:[^\]\)]*(?:remaster|mix|live|karaoke|version|edit|unreleased|bonus)[^\]\)]*)[\]\)]\s*$','',t,flags=re.I).strip()
def norm(s): return re.sub(r'[^a-z0-9]+','',s.lower())
def post(url,body,tries=5):
    for k in range(tries):
        try:
            r=S.post(url,json=body,timeout=120)
            if r.status_code==200: return r.json()
            print('http',r.status_code,flush=True)
        except Exception as e: print('exc',str(e)[:50],flush=True)
        time.sleep(2*(k+1))
def get(url,params,tries=4):
    for k in range(tries):
        try:
            r=S.get(url,params=params,timeout=60)
            if r.status_code==200: return r.json()
        except Exception: pass
        time.sleep(2*(k+1))
items=[(r['id'],n,r['artist'],clean(t['title']),r['title']) for r in cat for n,t in enumerate(r['tracks'])]
print('tracks',len(items),flush=True); t0=time.time()
A={};Bm={}
for s in range(0,len(items),B):
    ch=items[s:s+B]
    j=post('https://labs.api.listenbrainz.org/acrr-lookup/json',[{"artist_credit_name":a,"recording_name":t,"release_name":rl} for _,_,a,t,rl in ch])
    for m in j or []:
        if m.get('recording_mbid'): A[s+m['index']]=m['recording_mbid']
    j=post('https://labs.api.listenbrainz.org/acr-lookup/json',[{"artist_credit_name":a,"recording_name":t} for _,_,a,t,rl in ch])
    for m in j or []:
        if m.get('recording_mbid'): Bm[s+m['index']]=m['recording_mbid']
    if (s//B)%50==0: print('map',s,len(items),round(time.time()-t0),flush=True)
cnt={}
def counts(ids):
    ids=[i for i in set(ids) if i not in cnt]
    for s in range(0,len(ids),200):
        j=post('https://api.listenbrainz.org/1/popularity/recording',{"recording_mbids":ids[s:s+200]})
        for x in j or []: cnt[x['recording_mbid']]=x['total_listen_count'] or 0
counts(list(A.values())+list(Bm.values())); print('counted pass1',round(time.time()-t0),flush=True)
def best(i): 
    c=[(cnt.get(m,0),m) for m in (A.get(i),Bm.get(i)) if m]; return max(c) if c else (0,None)
# pass 3: suspicious low counts -> search for duplicate recordings
amax={}
for i,(rid,n,*_) in enumerate(items): amax[rid]=max(amax.get(rid,0),best(i)[0])
extra={}
sus=[i for i,it in enumerate(items) if best(i)[0]<3000 and amax[it[0]]>=30000]
print('suspicious',len(sus),flush=True)
from concurrent.futures import ThreadPoolExecutor
done=[0]
def work(i):
    rid,n,a,t,rl=items[i]
    j=get('https://labs.api.listenbrainz.org/recording-search/json',{'query':f'{t} {a}'})
    extra[i]=[x['recording_mbid'] for x in (j or []) if norm(x['recording_name'])==norm(t) and (norm(a) in norm(x['artist_credit_name']) or norm(x['artist_credit_name']) in norm(a))][:8]
    done[0]+=1
    if done[0]%250==0: print('search',done[0],len(sus),round(time.time()-t0),flush=True)
with ThreadPoolExecutor(8) as ex: list(ex.map(work,sus))
counts([m for v in extra.values() for m in v]); print('pass3 done',round(time.time()-t0),flush=True)
out={}
for i,(rid,n,a,t,rl) in enumerate(items):
    c,m=best(i)
    for e in extra.get(i,[]):
        if cnt.get(e,0)>c: c,m=cnt[e],e
    out.setdefault(rid,[None]*0).append(c if m else None)
for k,v in out.items():
    prev=old.get(str(k))
    # A refresh only ever raises a count (a lookup that missed a song shouldn't wipe what was known).
    if prev and len(prev)==len(v): v=[max(a or 0,b or 0) or (None if a is None and b is None else 0) for a,b in zip(prev,v)]
    old[str(k)]=v
json.dump(old,open(OUT,'w'),separators=(',',':'))
print('done',round(time.time()-t0),'records',len(out),'total',len(old),flush=True)
