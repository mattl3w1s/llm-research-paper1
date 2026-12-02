import json, numpy as np, collections, glob
rng=np.random.default_rng(42)
def boot(x,B=10000,q=(2.5,97.5)):
    x=np.asarray(x,float); idx=rng.integers(0,len(x),(B,len(x))); return np.round(np.percentile(x[idx].mean(1),q),4)
def ov(e):
    s=e['subject'].lower(); a=e['answer'].lower(); return a in s or s in a
def eq(e): return e['subject'].lower()==e['answer'].lower()
print('#### 002')
m=json.load(open('experiments/002/runs/test_1796069899836687000/manifest.json'))
ents=[json.loads(l) for l in open('experiments/002/entities_expanded.jsonl')]
el=[p for p in m['per_pair'] if p['eligible']]
A=lambda k:np.array([p[k] for p in el],float)
dn=[p['pair']['donor_index'] for p in el]; rc=[p['pair']['recipient_index'] for p in el]
print('exact subject==answer donors',np.mean([eq(ents[i]) for i in dn]),'recips',np.mean([eq(ents[i]) for i in rc]))
ro=np.array([ov(ents[i]) for i in rc]); do=np.array([ov(ents[i]) for i in dn])
for k in ['mean_patch_gain','random_norm_gain','unrelated_gain','shuffled_gain_mean','aligned_gain','within_model_gain','primary_contrast']:
    g=A(k); print(k,'recip-ov',round(g[ro].mean(),3),'recip-no-ov',round(g[~ro].mean(),3),'| donor-ov',round(g[do].mean(),3),'donor-no-ov',round(g[~do].mean(),3))
cal=json.load(open('experiments/002/freeze_expanded.json'))['calibration_indices']
print('cal classes',collections.Counter(ents[i]['class'] for i in cal),'cal overlap',np.mean([ov(ents[i]) for i in cal]))
cls=lambda i:ents[i]['class']
same=np.array([cls(a)==cls(b) for a,b in zip(dn,rc)]); d=A('primary_contrast')
print('same-class n',same.sum(),'mean',d[same].mean(),'CI',boot(d[same]),'frac>0',(d[same]>0).mean(),'| cross',d[~same].mean(),boot(d[~same]))
# same class by class
by=collections.defaultdict(list)
for a,s,x in zip(dn,same,d):
    if s: by[cls(a)].append(x)
print({k:(len(v),round(float(np.mean(v)),3)) for k,v in by.items()})
# within-model specific contrast
w=A('within_model_gain')-A('shuffled_gain_mean'); print('within - shuffled',w.mean(),boot(w),'within-aligned',(A('within_model_gain')-A('aligned_gain')).mean(),boot(A('within_model_gain')-A('aligned_gain')))
fl=np.array([p['aligned_prefers_donor'] for p in el]); cm=A('clean_margin')
print('flip aligned same-class',fl[same].mean(),'cross',fl[~same].mean(), 'mean-patch flip same',((cm+A('mean_patch_gain'))>0)[same].mean(),'cross',((cm+A('mean_patch_gain'))>0)[~same].mean())

print('#### 003a')
ents=[json.loads(l) for l in open('experiments/003a/entities.jsonl')]
rows=[json.loads(l) for l in open(glob.glob('experiments/003a/runs/test_*/pairs.jsonl')[0])]
el=[p for p in rows if p['eligible']]; print(len(rows),len(el))
A=lambda k:np.array([p[k] for p in el],float)
dn=[p['pair']['donor_index'] for p in el]; rc=[p['pair']['recipient_index'] for p in el]
print('unique donors',len(set(dn)),'recips',len(set(rc)),'overlap rate all ents',np.mean([ov(e) for e in ents]),'donor ov',np.mean([ov(ents[i]) for i in dn]))
cm=A('clean_margin')
for k in ['within_c_gain','direct_gain','composed_gain','shuffled_direct_mean','shuffled_chain_mean','unrelated_gain','mean_patch_gain','random_norm_gain','identity_gain']:
    g=A(k); print(k,round(g.mean(),3),'flip',round(((cm+g)>0).mean(),4))
ig=A('identity_gain'); print('identity gain: mean',ig.mean(),'std',ig.std(),'max abs',abs(ig).max(),'nonzero frac',(ig!=0).mean())
print('direct',A('primary_direct').mean(),boot(A('primary_direct')),'composed',A('primary_composed').mean(),boot(A('primary_composed')))
dd=np.array([p['direct_prefers_donor'] for p in el],float); cc=np.array([p['composed_prefers_donor'] for p in el],float)
print('rates',dd.mean(),cc.mean(),'diff',(cc-dd).mean(),'one-sided 5pct',boot(cc-dd,q=(5,)),'discordant',(cc!=dd).sum())
print('counterfactual zero composed: diff',(-dd).mean(),'5pct',boot(-dd,q=(5,)))
cls=lambda i:ents[i]['class']
same=np.array([cls(a)==cls(b) for a,b in zip(dn,rc)])
for k in ['primary_direct','primary_composed']:
    x=A(k); print(k,'same-class n',same.sum(),x[same].mean(),boot(x[same]) if same.sum()>5 else '','cross',x[~same].mean(),boot(x[~same]))
w=A('within_c_gain'); print('within-C minus shuffled_direct',(w-A('shuffled_direct_mean')).mean(), 'within-unrelated',(w-A('unrelated_gain')).mean())
print('n classes',len(set(cls(i) for i in dn)))
cal=json.load(open('experiments/003a/freeze.json')); print({k:(len(v) if isinstance(v,list) else v) for k,v in cal.items() if not isinstance(v,dict)})

print('#### 003b heldout')
ents=[json.loads(l) for l in open('experiments/003b/entities.jsonl')]
rows=[json.loads(l) for l in open(glob.glob('experiments/003b/runs/test_*/pairs.jsonl')[0])]
pc=[json.loads(l) for l in open(glob.glob('experiments/003b/runs/test_*/paired_contrasts_rank299.jsonl')[0])]
B=lambda k:np.array([p[k] for p in pc],float)
print(len(rows),'overlap all',np.mean([ov(e) for e in ents]))
F=B('primary_full'); C=B('primary_compressed')
print('F',F.mean(),boot(F),'C',C.mean(),boot(C),'D',B('D_primary_surplus').mean(),boot(B('D_primary_surplus')),'Dcn',B('D_common_null').mean(),boot(B('D_common_null')))
print('G299',B('G_299').mean(),'Gfull',B('G_full').mean(),'S299',B('S_299').mean(),'Sfull',B('S_full').mean(),'G299-Gfull',boot(B('G_299')-B('G_full')),'S299-Sfull',(B('S_299')-B('S_full')).mean(),boot(B('S_299')-B('S_full')))
print('C-F',(C-F).mean(),boot(C-F))
R=lambda k:np.array([p[k] for p in rows],float)
print('within',R('within_recipient_primary').mean(),'unrel',R('unrelated_gain').mean(),'mean',R('mean_gain').mean(),'norm',R('norm_matched_gain').mean(),'ident max',abs(R('identity_gain')).max(), 'flips full/comp',np.mean([p['flip_full'] for p in rows]),np.mean([p['flip_compressed'] for p in rows]))
dn=[p['pair']['donor_index'] for p in rows]; rc=[p['pair']['recipient_index'] for p in rows]
cls=lambda i:ents[i]['class']; same=np.array([cls(a)==cls(b) for a,b in zip(dn,rc)]); print('same-class',same.sum(),'F same',F[same].mean() if same.any() else None,'F cross',F[~same].mean(), collections.Counter(cls(i) for i in dn))
print('#### 003b dev')
rows=[json.loads(l) for l in open('experiments/003b/runs/dev_1796133074363762000/pairs.jsonl')]
for k in sorted(set(r['rank'] for r in rows)):
    rr=[r for r in rows if r['rank']==k and r['eligible']]
    C=np.array([r['compressed_primary'] for r in rr]); F=np.array([r['full_primary'] for r in rr]); G=np.array([r['compressed_gain'] for r in rr]); Gf=np.array([r['full_gain'] for r in rr]); Sf=np.array([r['full_shuffle_mean'] for r in rr])
    ro_=[r['random_orthonormal_gain'] for r in rr]; rp=[r['random_projection_gain'] for r in rr]
    print(k,len(rr),'C',round(C.mean(),3),'D',round((C-.9*F).mean(),3),boot(C-.9*F),'G-Gf',round((G-Gf).mean(),3),boot(G-Gf),'Dcn',round(((G-Sf)-.9*(Gf-Sf)).mean(),3),'G',round(G.mean(),3),'Gf',round(Gf.mean(),3),'rand_orth',None if ro_[0] is None else round(np.mean(ro_),3),'rand_proj',None if rp[0] is None else round(np.mean(rp),3))
