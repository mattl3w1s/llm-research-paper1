import json, numpy as np, collections, glob, datetime
rng=np.random.default_rng(7)
def boot(x,B=10000,q=(2.5,97.5)):
    x=np.asarray(x,float); idx=rng.integers(0,len(x),(B,len(x))); return np.round(np.percentile(x[idx].mean(1),q),4)
def ov(e):
    s=e['subject'].lower(); a=e['answer'].lower(); return a in s or s in a
m=json.load(open('experiments/002/runs/test_1796069899836687000/manifest.json'))
ents=[json.loads(l) for l in open('experiments/002/entities_expanded.jsonl')]
el=[p for p in m['per_pair'] if p['eligible']]
A=lambda k:np.array([p[k] for p in el],float)
dn=[p['pair']['donor_index'] for p in el]; rc=[p['pair']['recipient_index'] for p in el]
cls=lambda i:ents[i]['class']; same=np.array([cls(a)==cls(b) for a,b in zip(dn,rc)]); d=A('primary_contrast')
do=np.array([ov(ents[i]) for i in dn])
for s in (True,False):
  for o in (True,False):
    k=(same==s)&(do==o); print('same',s,'donor-ov',o,k.sum(),round(d[k].mean(),3),boot(d[k]))
# excluding FR donors and GB, same-class
k=same&np.array([cls(a)!='wikidata_fr_admin' for a in dn]); print('same-class excl FR',k.sum(),d[k].mean(),boot(d[k]))
# class-cluster bootstrap for same-class? skip. answer char-length confound
la=np.array([len(p['pair']['donor_answer'])-len(p['pair']['recipient_answer']) for p in el])
print('corr(clean margin, len diff)',np.corrcoef(A('clean_margin'),la)[0,1],'corr(Delta,lendiff)',np.corrcoef(d,la)[0,1],'corr(mean_patch_gain,lendiff)',np.corrcoef(A('mean_patch_gain'),la)[0,1])
# all elig screening
allp=m['per_pair']; print('elig rate by donor ov', {o: round(np.mean([p['eligible'] for p in allp if ov(ents[p['pair']['donor_index']])==o]),3) for o in (True,False)}, 'by recip ov',{o: round(np.mean([p['eligible'] for p in allp if ov(ents[p['pair']['recipient_index']])==o]),3) for o in (True,False)})
print('#### 003a nulls')
rows=[json.loads(l) for l in open(glob.glob('experiments/003a/runs/test_*/pairs.jsonl')[0])]
el=[p for p in rows if p['eligible']]
print('null unrelated',sum(p['unrelated_gain'] is None for p in el),'errors',collections.Counter(str(p['error'])[:60] for p in rows).most_common(4))
u=np.array([p['unrelated_gain'] for p in el if p['unrelated_gain'] is not None]); print('unrelated mean',u.mean())
print('#### 003b dev C-F')
rows=[json.loads(l) for l in open('experiments/003b/runs/dev_1796133074363762000/pairs.jsonl')]
for k in sorted(set(r['rank'] for r in rows)):
    rr=[r for r in rows if r['rank']==k and r['eligible']]
    C=np.array([r['compressed_primary'] for r in rr]); F=np.array([r['full_primary'] for r in rr]); print(k,'C-F',round((C-F).mean(),3),boot(C-F))
print('#### 003c')
ents=[json.loads(l) for l in open('experiments/003c/entities.jsonl')]; print('overlap',np.mean([ov(e) for e in ents]), collections.Counter(e['class'] for e in ents).most_common(8))
for f in glob.glob('publication/paper1/archives/003c/dev_*/*'): print(f)
for rid in ['1796069899836687000','1796097257131362000','1796133074363762000','1796139177895605000','1796143550046303000']:
    print(rid, datetime.datetime.fromtimestamp(int(rid)/1e9, datetime.timezone.utc))
