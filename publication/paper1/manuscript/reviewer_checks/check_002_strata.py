import json, numpy as np, collections
m=json.load(open('experiments/002/runs/test_1796069899836687000/manifest.json'))
ents=[json.loads(l) for l in open('experiments/002/entities_expanded.jsonl')]
pp=m['per_pair']; el=[p for p in pp if p['eligible']]
print('n',len(pp),'elig',len(el))
# calibration size / rank
fr=json.load(open('experiments/002/freeze_expanded.json'))
print('cal',len(fr['calibration_indices']),'keys',[k for k in fr if 'ind' in k or 'pair' in k])
sv=np.array(m['map_diagnostics']['singular_values']); print('n sv',len(sv),'sv>1e-6*max',(sv>1e-6*sv[0]).sum(), {k:(v if not isinstance(v,list) else len(v)) for k,v in m['map_diagnostics'].items()})
A=lambda k:np.array([p[k] for p in el],float)
d=A('primary_contrast'); cm=A('clean_margin')
rng=np.random.default_rng(42)
def boot(x,B=10000):
    idx=rng.integers(0,len(x),(B,len(x))); return np.percentile(x[idx].mean(1),[2.5,97.5])
print('Delta',d.mean(),np.median(d),boot(d),'frac>0',(d>0).mean())
for k in ['within_model_gain','aligned_gain','shuffled_gain_mean','mean_patch_gain','random_norm_gain','unrelated_gain','identity_gain']:
    g=A(k); print(k,round(g.mean(),3),'ratio',round(g.mean()/A('aligned_gain').mean(),3),'flip rate (clean+gain>0)',round(((cm+g)>0).mean(),4))
print('aligned_prefers_donor',np.mean([p['aligned_prefers_donor'] for p in el]),'within_prefers_donor',np.mean([p['within_prefers_donor'] for p in el]))
print('clean margin mean/median',cm.mean(),np.median(cm), 'max',cm.max())
# uniqueness
dn=[p['pair']['donor_index'] for p in el]; rc=[p['pair']['recipient_index'] for p in el]
print('unique donors',len(set(dn)),'unique recips',len(set(rc)),'entities in both roles',len(set(dn)&set(rc)))
da=[p['pair']['donor_answer'] for p in el]; print('unique donor answers',len(set(da)))
# region
reg=lambda i: ents[i]['class']
same=np.array([reg(p['pair']['donor_index'])==reg(p['pair']['recipient_index']) for p in el])
print('same-class pairs',same.sum(), 'Delta same',d[same].mean() if same.any() else None, boot(d[same]) if same.sum()>5 else None,'Delta cross',d[~same].mean())
# unrelated same region as donor?
us=np.array([reg(p['pair']['unrelated_index'])==reg(p['pair']['donor_index']) for p in el])
au=A('aligned_gain')-A('unrelated_gain')
print('unrelated same class as donor',us.sum(),'aligned-unrelated: same',au[us].mean() if us.any() else None, boot(au[us]) if us.sum()>5 else None,'diff',au[~us].mean())
c=collections.Counter(reg(i) for i in dn); print(c.most_common(12))
c2=collections.Counter(reg(i) for i in rc); print(c2.most_common(12))
# subject/answer overlap
def ov(e):
    s=e['subject'].lower(); a=e['answer'].lower()
    return a in s or s in a
def tokov(e):
    s=set(e['subject'].lower().replace('-',' ').split()); a=set(e['answer'].lower().replace('-',' ').split())
    return len(s&a)>0
do=np.array([ov(ents[i]) for i in dn]); ro=np.array([ov(ents[i]) for i in rc])
print('donor substring overlap',do.mean(),'recipient',ro.mean())
allexp=[e for e in ents if e.get('expansion')]
print('expansion entities overlap substr',np.mean([ov(e) for e in allexp]),'token',np.mean([tokov(e) for e in allexp]))
for name,mask in [('donor ov',do),('donor no-ov',~do)]:
    print(name,mask.sum(),'Delta',d[mask].mean(),boot(d[mask]),'flip',np.mean(np.array([p['aligned_prefers_donor'] for p in el])[mask]),'aligned gain',A('aligned_gain')[mask].mean(),'clean',cm[mask].mean())
for name,mask in [('recip ov',ro),('recip no-ov',~ro)]:
    print(name,mask.sum(),'Delta',d[mask].mean(),'clean',cm[mask].mean())
# eligibility by overlap among all 4000
inel=[p for p in pp if not p['eligible']]
print('inelig donor ov',np.mean([ov(ents[p['pair']['donor_index']]) for p in inel]),'recip ov',np.mean([ov(ents[p['pair']['recipient_index']]) for p in inel]))
print(json.dumps(inel[0])[:600])
# per class Delta
by=collections.defaultdict(list)
for p,x in zip(el,d): by[reg(p['pair']['donor_index'])].append(x)
for k,v in sorted(by.items(),key=lambda t:-len(t[1])): print(k,len(v),round(np.mean(v),3), 'donor-overlap rate', round(np.mean([ov(e) for e in ents if e['class']==k]),2))
