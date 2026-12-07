"""Evaluate a controlled NetworkX 3.6.1 source mutation using original optimizer outputs.
Run from repository root. Installed NetworkX and optimizer files are never edited.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

import networkx as nx

ALGORITHMS = ('greedy', 'absolute', 'ratio', 'brute-force', 'branch-and-bound')
OLD = b'return (dist, paths)'
NEW = b'return (dist, {node: path[:-1] for node, path in paths.items()})'


def run_suite(root, test_file, selected, report):
    env = os.environ.copy()
    env['PYTHONPATH'] = str(root)
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    env['PYTEST_DISABLE_PLUGIN_AUTOLOAD'] = '1'
    test_args = ([str(test_file) + name[len('test_weighted.py'):] for name in selected]
                 if selected is not None else [str(test_file)])
    cmd = [sys.executable, '-B', '-m', 'pytest', '-q', '-p', 'no:cacheprovider',
           '--junitxml', str(report), *test_args]
    result = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True)
    if result.returncode not in (0, 1) or not report.exists():
        raise RuntimeError(result.stdout + '\n' + result.stderr)
    cases = list(ET.parse(report).iter('testcase'))
    failed = [c.get('classname', '') + '::' + c.get('name', '') for c in cases if c.find('failure') is not None]
    errors = [c.get('name', '') for c in cases if c.find('error') is not None]
    skipped = [c.get('name', '') for c in cases if c.find('skipped') is not None]
    if errors or skipped or not cases or (result.returncode == 1 and not failed):
        raise RuntimeError(f'Unexpected pytest result: errors={errors}, skipped={skipped}\n{result.stdout}\n{result.stderr}')
    if selected is not None and len(cases) != len(selected):
        raise RuntimeError('Number of executed tests differs from selection')
    return {'executed': len(cases), 'passed': len(cases)-len(failed), 'failed': len(failed), 'failed_tests': failed}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data-dir', type=Path, default=Path('results/real_world_local'))
    args = parser.parse_args()
    data = args.data_dir.resolve()
    if nx.__version__ != '3.6.1':
        raise RuntimeError(f'Expected NetworkX 3.6.1, found {nx.__version__}')
    instance = json.loads((data/'networkx_small.json').read_text(encoding='utf-8'))
    valid_names = {t['name'] for t in instance['tests']}
    if 'multi_source_dijkstra' not in instance['changed_functions']:
        raise RuntimeError('Expected multi_source_dijkstra among small scenario targets')
    suites = {'full_module': None, 'small_all': sorted(valid_names)}
    for alg in ALGORITHMS:
        output = json.loads((data/f'optimizer_small_{alg}.txt').read_text(encoding='utf-8'))[alg]
        names = output['selected_tests']
        if not names or not set(names) <= valid_names or len(names) != len(set(names)):
            raise RuntimeError(f'Invalid selected test list: {alg}')
        suites[alg] = names
    results = {'networkx_version': nx.__version__, 'python_version': sys.version,
               'modified_function': 'multi_source_dijkstra', 'original': OLD.decode(), 'mutation': NEW.decode(),
               'note': 'One artificial defect in a temporary source copy; selection is from the unmodified baseline.',
               'suites': {}}
    with tempfile.TemporaryDirectory(prefix='nx_mutation_') as tmp:
        root = Path(tmp).resolve()
        package = root/'networkx'
        shutil.copytree(Path(nx.__file__).resolve().parent, package,
                        ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        source = package/'algorithms'/'shortest_paths'/'weighted.py'
        test_file = source.parent/'tests'/'test_weighted.py'
        original = source.read_bytes()
        # Ensure the exact replacement is confined to multi_source_dijkstra.
        start = original.index(b'def multi_source_dijkstra(')
        end = original.index(b'\ndef ', start+1)
        chunk = original[start:end]
        if chunk.count(OLD) != 1:
            raise RuntimeError('Expected exactly one matching return in multi_source_dijkstra')
        for phase in ('baseline', 'mutated'):
            if phase == 'mutated':
                source.write_bytes(original[:start] + chunk.replace(OLD, NEW, 1) + original[end:])
            cache = {}
            for label, names in suites.items():
                key = None if names is None else tuple(sorted(names))
                if key not in cache:
                    cache[key] = run_suite(root, test_file, names, root/f'{phase}_{label}.xml')
                r = cache[key]
                if phase == 'baseline' and r['failed']:
                    raise RuntimeError(f'Baseline failed for {label}: {r}')
                results['suites'].setdefault(label, {})[phase] = r
                print(f'{phase:8} {label:16} executed={r["executed"]:2} passed={r["passed"]:2} failed={r["failed"]:2}', flush=True)
    for label, r in results['suites'].items():
        r['detected_mutation'] = r['baseline']['failed'] == 0 and r['mutated']['failed'] > 0
    dest = data/'networkx_mutation_results.json'
    dest.write_text(json.dumps(results, indent=2)+'\n', encoding='utf-8')
    print('Saved:', dest)
    print('Original installed NetworkX was not modified.')

if __name__ == '__main__':
    main()
