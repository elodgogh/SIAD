"""Additional matched-cap comparisons; certified coverage distinguished from heuristic outputs."""
from accps import *
from experiment import traces
from revised_E import revised_select,hybrid_select
from multilevel import correction,limits
from optimized_schedule import schedule
import csv,json,time,statistics
from pathlib import Path
D=Path(__file__).resolve().parents[1]/'generated'/'pilot'

def heuristic(get,N,C,b,seed,method):
    rng=Random(seed);r=Reader(get,N,b)
    if method in ('fixed_lru','fixed_rr'):return dict(action='LRU' if method=='fixed_lru' else 'RR',mode='HEURISTIC',distinct=0,nominal=0,charged=0)
    if method=='uniform_compressed':chunks=[r.read(sorted(rng.sample(range(N),b)))]
    else:
        L=32 if method=='blocks32' else 4*C
        assert N%L==0 and b%L==0
        chunks=[r.read(range(j*L,(j+1)*L)) for j in rng.sample(range(N//L),b//L)]
    lr=sum(lru(w,C) for w in chunks);rr=sum(sum(rr_cold(w,C),F(0))/2 for w in chunks)
    return dict(action='LRU' if lr<=rr else 'RR',mode='HEURISTIC',distinct=len(r.values),nominal=r.nominal,charged=r.charged)

def run_trace(item):
    C=64;N=32768;eps=F(1,512);delta=F(1,20);rows=[]
    configs={'ACCPS_ML':{'blocks':'multilevel'},'ML_only':{'blocks':'multilevel','run_test':False,'det':False},'ML_Hoeffding':{'blocks':'multilevel','variance':False}}
    methods=[*configs,'fixed_lru','fixed_rr','blocks32','blocks4C','uniform_compressed','E_memo','HYBRID']
    name,w=item
    lc=lru(w,C);lo,hi=rr_cold(w,C);gl=F(lc)-hi;gh=F(lc)-lo
    for b in (8192,N):
        for method in methods:
            for seed in range(17000,17005):
                t=time.perf_counter();cert=True
                if method in configs:o=select(w.__getitem__,N,C,eps,delta,b,seed,**configs[method])
                elif method in ('E_memo','HYBRID'):
                    if b<N:
                        # E requires N at this configuration; hybrid gate may abstain at cap.
                        o=select(w.__getitem__,N,C,eps,delta,b,seed,blocks='multilevel') if method=='HYBRID' else dict(action=None,mode='UNCERTIFIED',distinct=0,nominal=0,charged=0)
                    else:o=hybrid_select(w.__getitem__,N,C,eps,seed,delta) if method=='HYBRID' else revised_select(w.__getitem__,N,C,eps,seed,delta,improved=False)
                else:o=heuristic(w.__getitem__,N,C,b,seed,method);cert=False
                a=o['action'];reglo=max(F(0),gl if a=='LRU' else -gh) if a else None;reghi=max(F(0),gh if a=='LRU' else -gl) if a else None
                sl=gl if a=='RR' else F(0) if a else None;sh=gh if a=='RR' else F(0) if a else None
                rows.append(dict(trace=name,C=C,N=N,actual_q=len(set(w)),budget=b,method=method,seed=seed,action=a,mode=o['mode'],certified=int(bool(a) and cert),distinct=o['distinct'],nominal=o['nominal'],charged=o['charged'],runtime_s=time.perf_counter()-t,regret_lo=float(reglo/N) if a else '',regret_hi=float(reghi/N) if a else '',violation=int(reglo>eps*N) if a else '',saved_lo=float(sl) if a else '',saved_hi=float(sh) if a else ''))
    return rows,methods

def main():
    D.mkdir(parents=True,exist_ok=True)
    from concurrent.futures import ProcessPoolExecutor
    rows=[];methods=[]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for r,methods in pool.map(run_trace,traces(64,32768)):
            rows.extend(r);print(r[0]['trace'],flush=True)
    with (D/'matched_runs.csv').open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=rows[0]);wr.writeheader();wr.writerows(rows)
    summarize(rows,methods)

def summarize(rows,methods):
    summary=[]
    for b in (8192,32768):
        for method in methods:
            g=[r for r in rows if r['budget']==b and r['method']==method];a=[r for r in g if r['action']];summary.append(dict(budget=b,method=method,runs=len(g),actions=len(a),certified=sum(r['certified'] for r in g),early=sum(r['mode'] in ('RUN','PREFIX','BLOCK','MULTILEVEL','ZERO') for r in g),multilevel=sum(r['mode']=='MULTILEVEL' for r in g),violations=sum(r['violation'] for r in a),mean_distinct=statistics.mean(r['distinct'] for r in g),mean_regret_hi=statistics.mean(r['regret_hi'] for r in a) if a else None,mean_saved_lo=statistics.mean(r['saved_lo'] for r in a) if a else None))
    (D/'matched_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
