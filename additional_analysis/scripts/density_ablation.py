"""Run the same 16-mask ablation while varying input coverage probability."""
import argparse
import csv
import random
import time
from pathlib import Path
from pruning_ablation import generate, setup, search


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--densities',type=float,nargs='+',default=[.05,.1,.2,.3,.5,.7,.9,1.0])
    p.add_argument('--tests',type=int,default=18)
    p.add_argument('--functions',type=int,default=9)
    p.add_argument('--seeds',type=int,default=30)
    p.add_argument('--arithmetic',choices=['integer','fraction'],default='integer')
    p.add_argument('--output',type=Path,default=Path(__file__).resolve().parents[1]/'data'/'reproduced'/'density_ablation.csv')
    a=p.parse_args()
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['density','T','F','seed','mask','relevant_tests','nodes','seconds','cost_prunes','coverage_prunes','complete_stops','redundant_skips','optimal_cost'])
        for density in a.densities:
            for seed in range(a.seeds):
                tests,target=generate(a.tests,a.functions,seed,density)
                ordered,suffix,best,scale=setup(tests,target,a.arithmetic)
                order=list(range(16));random.Random(seed).shuffle(order);opt=None
                for mask in order:
                    start=time.perf_counter();ans,nodes,counts=search(ordered,target,suffix,best,mask);elapsed=time.perf_counter()-start
                    if opt is None:opt=ans
                    assert ans==opt
                    if mask==0:assert nodes==2**(len(ordered)+1)-1
                    w.writerow([density,a.tests,a.functions,seed,mask,len(ordered),nodes,elapsed,*counts,float(ans/scale)])
                f.flush()
            print('done',density,flush=True)

if __name__=='__main__':main()
