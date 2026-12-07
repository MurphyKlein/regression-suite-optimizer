"""Collect real pytest test/function coverage and costs from NetworkX 3.6.1.
Run from optimizer root: python experiments/real_world_networkx.py
"""
import argparse, hashlib, json, os, platform, statistics, sys, time
from pathlib import Path
import networkx as nx
import pytest

TARGETS = ['dijkstra_path','dijkstra_path_length','single_source_dijkstra',
    'single_source_dijkstra_path','single_source_dijkstra_path_length',
    'multi_source_dijkstra','multi_source_dijkstra_path','multi_source_dijkstra_path_length',
    'dijkstra_predecessor_and_distance','bidirectional_dijkstra',
    'all_pairs_dijkstra','all_pairs_dijkstra_path','all_pairs_dijkstra_path_length']
SMALL = ['multi_source_dijkstra','multi_source_dijkstra_path','multi_source_dijkstra_path_length']
ROOT = Path(nx.__file__).resolve().parent
SOURCE = ROOT/'algorithms/shortest_paths/weighted.py'
TEST = ROOT/'algorithms/shortest_paths/tests/test_weighted.py'

def dump(path, obj):
    path.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')

class Measure:
    def __init__(self, trace=False):
        self.trace = trace
        self.coverage = {}
        self.times = {}
        self.outcomes = {}
        self.source = str(SOURCE)
    @pytest.hookimpl(hookwrapper=True)
    def pytest_runtest_call(self, item):
        seen=set()
        def profile(frame, event, arg):
            if event == 'call' and frame.f_code.co_filename == self.source:
                # Match module-level named functions only; ignore nested functions.
                name=frame.f_code.co_qualname
                if name in TARGETS:
                    seen.add(name)
        prior=sys.getprofile()
        if self.trace: sys.setprofile(profile)
        start=time.perf_counter_ns()
        try:
            yield
        finally:
            elapsed=time.perf_counter_ns()-start
            if self.trace: sys.setprofile(prior)
            self.coverage[item.nodeid]=seen
            self.times[item.nodeid]=elapsed
    def pytest_runtest_logreport(self, report):
        if report.when=='call': self.outcomes[report.nodeid]=report.outcome

def run(trace=False, names=None):
    plugin=Measure(trace)
    args=['-q','--disable-warnings','-p','no:cacheprovider','--rootdir',str(TEST.parent)]
    args += [str(TEST)] if names is None else [str(TEST.parent / n) for n in names]
    rc=pytest.main(args,plugins=[plugin])
    if rc != 0 or not plugin.times or any(v!='passed' for v in plugin.outcomes.values()) or set(plugin.times)!=set(plugin.outcomes):
        raise RuntimeError(f'pytest did not fully pass: {rc}, {plugin.outcomes}')
    return plugin

def main():
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,default=Path('results/real_world')); p.add_argument('--repeats',type=int,default=5); a=p.parse_args()
    if a.repeats<1: p.error('repeats must be positive')
    if nx.__version__!='3.6.1': p.error('install networkx==3.6.1 for reproducibility')
    os.environ['PYTEST_DISABLE_PLUGIN_AUTOLOAD']='1'
    a.output.mkdir(parents=True,exist_ok=True)
    traced=run(True); runs=[run() for _ in range(a.repeats)]
    assert all(set(r.times)==set(traced.times) for r in runs)
    assert all(hasattr(__import__('networkx.algorithms.shortest_paths.weighted',fromlist=[n]),n) for n in TARGETS)
    rows=[{'name':n,'covers':sorted(traced.coverage[n]),'cost':statistics.median(r.times[n] for r in runs)/1e9} for n in sorted(traced.times)]
    # Scope: complete weighted test module, plus a smaller set of actual tests
    # from the upstream multi-source class for tractable exact comparison.
    small=[dict(t,covers=sorted(set(t['covers'])&set(SMALL))) for t in rows if '::TestMultiSourceDijkstra::' in t['name']]
    assert small and len(small)<=22
    for filename,targets,tests in [('networkx_full.json',TARGETS,rows),('networkx_small.json',SMALL,small)]:
        dump(a.output/filename,{'changed_functions':targets,'tests':tests})
    dump(a.output/'networkx_metadata.json',{'networkx':nx.__version__,'pytest':pytest.__version__,'python':sys.version,'platform':platform.platform(),'test_module':'networkx/algorithms/shortest_paths/tests/test_weighted.py','source_module':'networkx/algorithms/shortest_paths/weighted.py','source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'test_sha256':hashlib.sha256(TEST.read_bytes()).hexdigest(),'upstream':'https://github.com/networkx/networkx/tree/networkx-3.6.1','change_scenario':'hypothetical changed function lists, not a historical diff','coverage':'actual Python function entry during pytest call phase; no setup/teardown; coverage from one profiled passing run','cost':'median unprofiled pytest call hook wall time in seconds; excludes setup, teardown and collection; includes call-hook overhead','repeats':a.repeats,'raw_call_ns':{n:[r.times[n] for r in runs] for n in sorted(traced.times)},'full_count':len(rows),'small_count':len(small)})
    print(f'Wrote {len(rows)} full and {len(small)} small test records to {a.output}')
if __name__=='__main__': main()
