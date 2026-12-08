from pathlib import Path
import csv,json,time,statistics
from random import Random
from fractions import Fraction as F
from concurrent.futures import ProcessPoolExecutor
from accps import select,lru,rr_cold
from revised_E import hybrid_select,revised_select
from matched_experiment import heuristic
ROOT=Path(__file__).resolve().parents[1]
FAMILIES=('constant','runs','cyclic','uniform','skew','sticky','bank_switch','sweeps','marker','mixed')
def make(C,N,f,r):
    rng=Random(171000+C*100000+N*7+r*100+FAMILIES.index(f));q=C+1
    if f=='constant': return [r]*N
    if f=='runs':
        w=[]
        while len(w)<N:w.extend([rng.randrange(q)]*rng.randint(20,120))
        return w[:N]
    if f=='cyclic':
        p=list(range(q));rng.shuffle(p);return [p[i%q] for i in range(N)]
    if f=='uniform':return [rng.randrange(q) for _ in range(N)]
    if f=='skew':return rng.choices(range(q),weights=[1/(i+1)**1.2 for i in range(q)],k=N)
    if f=='sticky':
        w=[rng.randrange(q)]
        for _ in range(N-1):w.append(w[-1] if rng.random()<.85 else rng.randrange(q))
        return w
    if f=='bank_switch':return [((i//(8*C))%2)+rng.randrange(C) for i in range(N)]
    if f in ('sweeps','marker'):
        w=[]
        for j in range(N//(3*C+1)):
            rare=0 if (j+r)%2==0 else C;p=[rare]+list(range(1,C));pad=[C-1]*(C+1)
            if f=='marker' and j%max(1,C//32)==0:pad[rng.randrange(C)]=C-rare
            w+=p+pad+p
        return w+[C-1]*(N-len(w))
    return [rng.randrange(C) if i<N//2 else (i+r)%q for i in range(N)]
def run(job):
    C,N,f,r=job;w=make(*job);assert len(w)==N and len(set(w))<=C+1
    lc=lru(w,C);rl,rh=rr_cold(w,C);gl=F(lc)-rh;gh=F(lc)-rl;rows=[];eps=F(1,8*C);delta=F(1,20)
    for rep in range(2):
      seed=17100+rep
      for b,methods in [(N//4,('gate','fixed_lru','fixed_rr','blocks32','blocks4C','uniform_compressed')),(N,('hybrid','E_original','fixed_lru','fixed_rr'))]:
        for method in methods:
            t=time.perf_counter()
            if method=='gate':o=select(w.__getitem__,N,C,eps,delta,b,seed,blocks=False)
            elif method=='hybrid':o=hybrid_select(w.__getitem__,N,C,eps,seed,delta,pre_budget=min(8192,N//4))
            elif method=='E_original':o=revised_select(w.__getitem__,N,C,eps,seed,delta,improved=False)
            else:o=heuristic(w.__getitem__,N,C,b,seed,method)
            a=o['action'];assert o['distinct']<=b and o['charged']<=b
            if method in ('hybrid','E_original'):assert a
            lo=max(F(0),gl if a=='LRU' else -gh) if a else None
            hi=max(F(0),gh if a=='LRU' else -gl) if a else None
            saved=gl if a=='RR' else F(0) if a else None
            rows.append(dict(C=C,N=N,family=f,realization=r,q_actual=len(set(w)),epsilon=str(eps),seed=seed,budget=b,cap_fraction=b/N,method=method,action=a or '',mode=o['mode'],distinct=o['distinct'],nominal=o['nominal'],charged=o['charged'],regret_lo=float(lo/N) if a else '',regret_hi=float(hi/N) if a else '',definite_violation=int(lo>eps*N) if a else '',possible_violation=int(hi>eps*N) if a else '',saved_miss_lo=float(saved) if a else '',runtime_s=time.perf_counter()-t))
    return rows
def summarize(rows,keys):
    groups={}
    for r in rows:groups.setdefault(tuple(r[k] for k in keys),[]).append(r)
    out=[]
    for k,g in groups.items():
        a=[r for r in g if r['action']];out.append(dict(zip(keys,k))|dict(runs=len(g),fixtures=len({(r['C'],r['N'],r['family'],r['realization']) for r in g}),actions=len(a),early=sum(r['mode'] in ('RUN','PREFIX','ZERO') for r in g),full=sum(r['mode']=='FULL' for r in g),definite_violations=sum(int(r['definite_violation']) for r in a),possible_violations=sum(int(r['possible_violation']) for r in a),mean_query_fraction=statistics.mean(r['distinct']/r['N'] for r in g),mean_nominal_fraction=statistics.mean(r['nominal']/r['N'] for r in g),mean_regret_hi=statistics.mean(float(r['regret_hi']) for r in a) if a else None,mean_saved_miss_lo=statistics.mean(float(r['saved_miss_lo']) for r in a) if a else None))
    return out
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,default=ROOT/'generated'/'results');parser.add_argument('--workers',type=int,default=4);args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    jobs=[(C,N,f,r) for C in (4,16,64,256) for N in (4096,32768) for f in FAMILIES for r in range(2)];rows=[];t=time.monotonic()
    with ProcessPoolExecutor(max_workers=args.workers) as pool, (args.out/'runs.csv').open('w',newline='') as fp:
        writer=None
        for i,rs in enumerate(pool.map(run,jobs),1):
            if writer is None:writer=csv.DictWriter(fp,fieldnames=rs[0]);writer.writeheader()
            writer.writerows(rs);fp.flush();rows.extend(rs)
            if i%5==0 or i==len(jobs):
                elapsed=time.monotonic()-t;print(f'[{"#"*int(30*i/len(jobs)):<30}] {i}/{len(jobs)} ETA {elapsed*(len(jobs)-i)/i:.1f} s',flush=True)
    for name,keys in [('summary',['method']),('by_family',['method','family']),('by_capacity',['method','C'])]:
        (args.out/f'{name}.json').write_text(json.dumps(summarize(rows,keys+['cap_fraction']),indent=2))
    print(len(rows),'rows',len({(r['C'],r['N'],r['family'],r['realization']) for r in rows}),'unique capacity-word combinations')
