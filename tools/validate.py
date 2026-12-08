"""Validate the frozen SIAD v1.0.0 snapshot and optionally regenerated outputs."""
import argparse,csv,json,sys,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'code'))
from closeout import summarize,make

def load(p): return json.loads(p.read_text(encoding='utf-8'))
def records(p):
    with p.open(newline='',encoding='utf-8') as f: return list(csv.DictReader(f))
def compare(a,b,matched_pilot=False):
    x,y=records(a),records(b)
    assert len(x)==len(y) and x[0].keys()==y[0].keys(), (a,b)
    nominal_differences=0
    for i,(u,v) in enumerate(zip(x,y),2):
        for k in u:
            if k=='runtime_s' or u[k]==v[k]:continue
            # The supplied exploratory matched grid predates the final hybrid
            # accounting. Keep the archived values, and allow only this known
            # difference in the non-charged nominal count on full fallbacks.
            if matched_pilot and k=='nominal' and u['method']=='HYBRID' and u['budget']=='32768' and u['mode']=='FULL' and u['trace'] in ('uniform','hot_bank','bank_switch','D_base','D_marker'):
                historical={'17000':'41088','17001':'41344','17002':'41728','17003':'41216','17004':'41344'}
                assert u[k]==historical[u['seed']] and v[k]=='35840',(a.name,i,k)
                nominal_differences+=1
            else:raise AssertionError((a.name,i,k,u[k],v[k]))
    return nominal_differences

def main():
    p=argparse.ArgumentParser();p.add_argument('--replay',action='store_true');p.add_argument('--pilots',action='store_true');p.add_argument('--diagnostics',action='store_true');args=p.parse_args()
    meta=load(ROOT/'PROJECT_METADATA.json'); assert meta['version']==(ROOT/'VERSION').read_text().strip()=='v1.0.0'
    assert load(ROOT/'codemeta.json')['version']==meta['version']
    for n in ['README.md','CITATION.cff','CITATION.bib','CITATION.ris','ARTICLE_METADATA.json','codemeta.json']:
        t=(ROOT/n).read_text();assert meta['title'] in t and meta['version'] in t,n
    raw=records(ROOT/'results/runs.csv'); assert len(raw)==3200
    rows=[]; fixtures={}
    for r in raw:
        for k in ('C','N','realization','seed','budget','q_actual','distinct','nominal','charged'):r[k]=int(r[k])
        r['cap_fraction']=float(r['cap_fraction']); assert r['distinct']<=r['charged']<=r['budget'] and r['nominal']>=r['distinct']
        if r['method'] in ('hybrid','E_original'):assert r['action'] and r['possible_violation']=='0'
        if r['method']=='gate' and r['action']:assert r['possible_violation']=='0'
        key=(r['C'],r['N'],r['family'],r['realization']);fixtures.setdefault(key,set()).add(r['q_actual']);rows.append(r)
    assert len(fixtures)==160
    words={}
    for k,counts in fixtures.items():
        w=tuple(make(*k)); assert len(w)==k[1] and counts=={len(set(w))},k
        group=words.setdefault(k[:2],set()); assert w not in group,k; group.add(w)
    for n,keys in [('summary',['method']),('by_family',['method','family']),('by_capacity',['method','C'])]:
        assert summarize(rows,keys+['cap_fraction'])==load(ROOT/'results'/f'{n}.json'),n
    h=[r for r in rows if r['method']=='hybrid'];g=[r for r in rows if r['method']=='gate']
    assert len(h)==len(g)==320 and sum(r['mode']=='RUN' for r in h)==64 and sum(r['mode']=='PREFIX' for r in h)==12 and sum(r['mode']=='FULL' for r in h)==244
    assert sum(bool(r['action']) for r in g)==76 and sum(float(r['saved_miss_lo'])>0 for r in h)==110
    assert sum(all(r['mode']=='FULL' for r in h if r['family']==f) for f in {r['family'] for r in h})==6
    assert abs(statistics.mean(r['distinct']/r['N'] for r in h)-.7753124237060547)<1e-14
    a=records(ROOT/'pilot/synthetic_runs.csv');b=records(ROOT/'pilot/matched_runs.csv'); assert len(a)==640 and len(b)==800
    def group(rs,m,budget):return [r for r in rs if r['method']==m and int(r['budget'])==budget]
    for rs,m,cap,distinct in [(a,'no_blocks',32768,20936.75),(a,'no_blocks',8192,2327.75),(b,'ACCPS_ML',32768,20927.6),(a,'ACCPS',8192,5462)]:
        g=group(rs,m,cap);assert len(g)==40 and abs(statistics.mean(int(r['distinct']) for r in g)-distinct)<1e-9,(m,cap)
    assert sum(bool(r['action']) for r in group(a,'no_blocks',8192))==15
    for g in load(ROOT/'pilot/matched_summary.json'):
        rs=group(b,g['method'],g['budget']);dec=[r for r in rs if r['action']]
        assert len(rs)==g['runs'] and len(dec)==g['actions'] and sum(int(r['certified']) for r in rs)==g['certified']
        assert statistics.mean(int(r['distinct']) for r in rs)==g['mean_distinct']
    print('PASS: 160 distinct regenerated fixtures; 3,200 primary records; 1,440 pilot records; main findings and summaries')
    if args.replay:
        compare(ROOT/'results/runs.csv',ROOT/'generated/results/runs.csv')
        for n in ['summary','by_family','by_capacity']:
            assert load(ROOT/'results'/f'{n}.json')==load(ROOT/'generated/results'/f'{n}.json'),n
        print('PASS: primary replay, every non-runtime field and matching summary values')
    if args.pilots:
        compare(ROOT/'pilot/synthetic_runs.csv',ROOT/'generated/pilot/synthetic_runs.csv')
        differences=compare(ROOT/'pilot/matched_runs.csv',ROOT/'generated/pilot/matched_runs.csv',matched_pilot=True)
        assert load(ROOT/'pilot/matched_summary.json')==load(ROOT/'generated/pilot/matched_summary.json')
        print(f'PASS: both pilot replays and matched summary; {differences} documented nominal-count differences (timing excluded)')
    if args.diagnostics:
        for n in ['verification','sampled_branch_regression']:
            assert load(ROOT/'results'/f'{n}.json')==load(ROOT/'generated'/f'{n}.json'),n
        print('PASS: finite verification and sampled-branch replay')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Run Python without -O')
    main()
