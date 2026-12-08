"""Prespecified exploratory fixture grid. No performance claim beyond these traces."""
from accps import *
from random import Random
import csv,json,time,statistics
from pathlib import Path
D=Path(__file__).resolve().parents[1]/'generated'/'pilot'

def traces(C,N):
    rng=Random(170);q=C+1
    yield 'constant',[0]*N
    yield 'long_runs',[(i//100)%q for i in range(N)]
    yield 'cyclic',[i%q for i in range(N)]
    yield 'uniform',[rng.randrange(q) for _ in range(N)]
    yield 'hot_bank',[rng.randrange(C) if rng.random()<.995 else C for _ in range(N)]
    yield 'bank_switch',[(i%(C))+(i//(4*C*C))%2 for i in range(N)]
    # scaled D/E adversarial witness with disjoint marker support
    k=N//(3*C+1);base=[];alt=[]
    for j in range(k):
        rare=0 if j%2==0 else C;p=[rare]+list(range(1,C));pad=[C-1]*(C+1);v=pad.copy()
        if j%max(1,C//32)==0:v[C//2]=C-rare
        base+=p+pad+p;alt+=p+v+p
    yield 'D_base',base+[C-1]*(N-len(base))
    yield 'D_marker',alt+[C-1]*(N-len(alt))

def main():
    D.mkdir(parents=True,exist_ok=True)
    rows=[];C=64;N=32768;eps=F(1,512);delta=F(1,20)
    variants={'ACCPS':{},'no_run':{'run_test':False},'no_prefix':{'det':False},'no_blocks':{'blocks':False},'hoeffding':{'variance':False},'fixed_looks':{'adaptive':False},'no_memo':{'memo':False},'full_read':{'run_test':False,'det':False,'blocks':False}}
    for name,w in traces(C,N):
        lc=lru(w,C);lo,hi=rr_cold(w,C);gaplo=F(lc)-hi;gaphi=F(lc)-lo
        for b in (8192,N):
            for method,kw in variants.items():
                for seed in range(17000,17005):
                    t=time.perf_counter();o=select(w.__getitem__,N,C,eps,delta,b,seed,**kw);elapsed=time.perf_counter()-t
                    a=o['action'];reglo=max(F(0),gaplo if a=='LRU' else -gaphi) if a else None;reghi=max(F(0),gaphi if a=='LRU' else -gaplo) if a else None
                    # net benefit relative to fixed LRU; range in miss units
                    savedlo=gaplo if a=='RR' else F(0) if a=='LRU' else None;savedhi=gaphi if a=='RR' else F(0) if a=='LRU' else None
                    rows.append(dict(trace=name,C=C,N=N,actual_q=len(set(w)),budget=b,method=method,seed=seed,**{k:v for k,v in o.items() if k!='budget'},runtime_s=elapsed,LRU=lc,RR_lo=float(lo),RR_hi=float(hi),regret_lo=float(reglo/N) if a else '',regret_hi=float(reghi/N) if a else '',violation=int(reglo>eps*N) if a else '',saved_lo=float(savedlo) if a else '',saved_hi=float(savedhi) if a else '',break_even_qcost_ratio=float(F(o['charged'])/savedlo) if a and savedlo>0 else ''))
        print(name,flush=True)
    with (D/'synthetic_runs.csv').open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=rows[0]);wr.writeheader();wr.writerows(rows)
    sums=[]
    for b in (8192,N):
        for method in variants:
            group=[r for r in rows if r['budget']==b and r['method']==method];cert=[r for r in group if r['action']];sums.append(dict(budget=b,method=method,runs=len(group),certified=len(cert),early=sum(r['mode'] in ('RUN','PREFIX','BLOCK','ZERO') for r in group),full=sum(r['mode']=='FULL' for r in group),block=sum(r['mode']=='BLOCK' for r in group),violations=sum(r['violation'] for r in cert),mean_distinct=statistics.mean(r['distinct'] for r in group),mean_charged=statistics.mean(r['charged'] for r in group),mean_nominal=statistics.mean(r['nominal'] for r in group),mean_runtime_s=statistics.mean(r['runtime_s'] for r in group)))
    (D/'synthetic_summary.json').write_text(json.dumps(sums,indent=2));print(json.dumps(sums,indent=2))
if __name__=='__main__':main()
