"""Full factorial ablation of the repository's branch-and-bound search.
Uses repository generator and heuristic logic, with exact integer-scaled costs
(equivalent to Fraction comparisons for binary floating-point inputs).
Timings measure the instrumented search only, not preprocessing or heuristics.
No repository files are modified.
"""
import random, statistics, time, csv, argparse
from collections import Counter
from fractions import Fraction
from pathlib import Path

def generate(t,f,seed,p=.3):
    rng=random.Random(seed); fs=[f'f{i}' for i in range(f)]
    cov=[{x for x in fs if rng.random()<p} for _ in range(t)]
    for x in sorted(set(fs)-set().union(*cov)):
        cov[rng.randrange(t)].add(x)
    tests=[(i,s,rng.uniform(1,10)) for i,s in enumerate(cov)]
    return [z for z in tests if z[1]],set(fs)

def setup(tests,target, arithmetic):
    if arithmetic=='fraction':
        costs={i:Fraction(c) for i,s,c in tests}; scale=1
    else:
        ratios={i:c.as_integer_ratio() for i,s,c in tests}
        scale=max(d for a,d in ratios.values())
        costs={i:a*(scale//d) for i,(a,d) in ratios.items()}
    rem=set(target); cov=[set(s) for i,s,c in tests]; g=[]
    while rem:
        j=min((j for j,s in enumerate(cov) if s),key=lambda j:(tests[j][2]/len(cov[j]),j))
        new=cov[j].copy(); g.append(tests[j][0]);rem-=new
        for s in cov:
            for f in new:s.discard(f)
    candidates=[g]
    for mode in [0,1]:
        counts=Counter(x for _,s,_ in tests for x in s);kept=[]
        for i,s,c in sorted(tests,key=lambda z:z[2] if mode==0 else z[2]/len(z[1]),reverse=True):
            if all(counts[x]>=2 for x in s):
                for x in s:counts[x]-=1
            else:kept.append(i)
        candidates.append(kept)
    best=min(sum(costs[i] for i in a) for a in candidates)
    ordered=sorted(tests,key=lambda z:z[2]/len(z[1])); n=len(ordered)
    suffix=[set() for _ in range(n+1)]
    for j in range(n-1,-1,-1):suffix[j]=suffix[j+1]|ordered[j][1]
    return [(i,s,costs[i]) for i,s,c in ordered],suffix,best,scale

def search(tests,target,suffix,best,mask):
    n=len(tests);stack=[(0,target,0,())];nodes=0;counts=[0]*4
    cost_on,coverage_on,complete_on,redundant_on=(bool(mask&x) for x in (1,2,4,8))
    while stack:
        i,remaining,cost,selected=stack.pop();nodes+=1
        if cost_on and cost>=best:counts[0]+=1;continue
        if not remaining:
            if cost<best:best=cost
            if complete_on:counts[2]+=1;continue
        if i==n:continue
        if coverage_on and not remaining<=suffix[i]:counts[1]+=1;continue
        t=tests[i];stack.append((i+1,remaining,cost,selected))
        if not redundant_on or remaining&t[1]:
            stack.append((i+1,remaining-t[1],cost+t[2],selected+(t,)))
        else:counts[3]+=1
    return best,nodes,counts

def main():
    p=argparse.ArgumentParser();p.add_argument('--sizes',type=int,nargs='+',default=[6,10,14,16,18]);p.add_argument('--seeds',type=int,default=30);p.add_argument('--arithmetic',choices=['integer','fraction'],default='integer');p.add_argument('--output',type=Path,default=Path(__file__).resolve().parents[1]/'data'/'reproduced'/'pruning_ablation_results.csv');a=p.parse_args()
    out=a.output; out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['T','F','seed','mask','relevant_tests','nodes','seconds','cost_prunes','coverage_prunes','complete_stops','redundant_skips','optimal_cost'])
        for t in a.sizes:
            for seed in range(a.seeds):
                tests,target=generate(t,max(3,t//2),seed);ordered,suffix,best,scale=setup(tests,target,a.arithmetic)
                order=list(range(16));random.Random(seed).shuffle(order);opt=None
                for mask in order:
                    start=time.perf_counter();ans,nodes,counts=search(ordered,target,suffix,best,mask);elapsed=time.perf_counter()-start
                    if opt is None:opt=ans
                    assert ans==opt
                    if mask==0:assert nodes==2**(len(ordered)+1)-1
                    w.writerow([t,max(3,t//2),seed,mask,len(ordered),nodes,elapsed,*counts,float(ans/scale)])
                f.flush()
            print('done',t,flush=True)
if __name__=='__main__':main()
