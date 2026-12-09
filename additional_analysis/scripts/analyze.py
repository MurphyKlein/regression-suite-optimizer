#!/usr/bin/env python3
"""Reproduce runtime/gap distribution and factorial branch-and-bound analyses.

Original benchmark CSVs are read from results/expanded. Recorded ablation
CSVs are read from additional_analysis/data/raw. Only summaries and plots are
written; the original measurements and optimizer are never modified.
"""
from __future__ import annotations

import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, median, stdev, variance

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, ScalarFormatter

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / 'additional_analysis'
HEURISTICS = ('greedy', 'absolute', 'ratio')
TECHNIQUES = {1: 'cost', 2: 'coverage', 4: 'completed', 8: 'redundant'}
NAMES = {'greedy': 'Weighted greedy', 'absolute': 'Absolute cost deletion',
         'ratio': 'Cost/coverage deletion', 'cost': 'Cost pruning',
         'coverage': 'Coverage pruning', 'completed': 'Completed solution',
         'redundant': 'Redundant inclusion'}
COLORS = {'greedy': '#3266ad', 'absolute': '#d18432', 'ratio': '#16846e',
          'cost': '#3266ad', 'coverage': '#d18432', 'completed': '#8a6bb5',
          'redundant': '#16846e'}


def read_rows(path):
    with Path(path).open(newline='') as f:
        return list(csv.DictReader(f))


def write_rows(path, rows):
    if not rows:
        raise ValueError(f'No rows for {path}')
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({k: f'{v:.10g}' if isinstance(v, float) else v
                             for k, v in row.items()})


def quantile(values, p):
    """Linear interpolation (Hyndman-Fan type 7, numpy default)."""
    values = sorted(values)
    if not values:
        raise ValueError('Empty sample')
    h = (len(values)-1)*p
    j = int(h)
    return values[j] + (h-j)*(values[min(j+1, len(values)-1)]-values[j])


def describe(values):
    values = list(values)
    if not values or not all(math.isfinite(v) for v in values):
        raise ValueError('Expected a nonempty, finite sample')
    return dict(n=len(values), mean=mean(values),
                sd=stdev(values) if len(values)>1 else float('nan'),
                variance=variance(values) if len(values)>1 else float('nan'),
                min=min(values), q25=quantile(values, .25),
                median=median(values), q75=quantile(values, .75),
                q90=quantile(values, .90), max=max(values))


def benchmark_summaries(directory, quality=False):
    """The expanded runtime files store min/median/max of exactly 3 repeats.

    Reconstruct all three observations per seed; report descriptive statistics
    over the pooled 15 timings. This is not a sample of 15 independent inputs.
    Quality statistics use one exact-optimum comparison per independent seed.
    """
    results = []
    for sweep in ('tests', 'functions'):
        groups = defaultdict(list)
        filename = ('quality_' if quality else '') + sweep + '.csv'
        for row in read_rows(Path(directory)/filename):
            if row['algorithm'] in HEURISTICS:
                groups[(int(row[sweep]), row['algorithm'])].append(row)
        for (size, algorithm), rows in sorted(groups.items(),
                key=lambda kv: (kv[0][0], HEURISTICS.index(kv[0][1]))):
            seeds = {int(r['seed']) for r in rows}
            assert len(seeds) == len(rows), 'Duplicate seed rows'
            if quality:
                values = [float(r['optimality_gap_percent']) for r in rows]
                # Treat only numerical roundoff as an exact optimum.
                values = [0.0 if abs(v)<1e-9 else v for v in values]
                assert min(values) >= 0, 'Negative optimality gap'
            else:
                assert all(int(r['repeats']) == 3 for r in rows), (
                    'min/median/max cannot reconstruct arbitrary repeat counts')
                values = [1000*float(r[col]) for r in rows
                          for col in ('min_seconds', 'median_seconds', 'max_seconds')]
            stats = describe(values)
            extra = (dict(optimal_percent=100*sum(v==0 for v in values)/len(values))
                     if quality else dict(cv_percent=100*stats['sd']/stats['mean']))
            results.append(dict(sweep=sweep, size=size, algorithm=algorithm,
                                seeds=len(seeds), **stats, **extra))
    return results


def ablation_summaries(path, sweep):
    """Validate the 16 coalitions per instance, then compute exact Shapley.

    Each marginal is measured in avoided nodes, not CPU time. Normalize each
    instance by its own total node reduction before averaging percentages.
    """
    key = 'T' if sweep == 'size' else 'density'
    groups = defaultdict(dict)
    for row in read_rows(path):
        x = int(row[key]) if sweep == 'size' else float(row[key])
        instance = (x, int(row['seed']))
        mask = int(row['mask'])
        if mask in groups[instance]:
            raise ValueError(f'Duplicate configuration {instance}, {mask}')
        groups[instance][mask] = row
    per_seed, by_mask, by_shapley = [], defaultdict(list), defaultdict(list)
    for (x, seed), rows in sorted(groups.items()):
        assert set(rows) == set(range(16)), 'Incomplete factorial design'
        assert len({r['optimal_cost'] for r in rows.values()}) == 1, (
            'Exact variants disagree')
        assert len({r['relevant_tests'] for r in rows.values()}) == 1
        n = {m: int(r['nodes']) for m, r in rows.items()}
        relevant = int(rows[0]['relevant_tests'])
        assert n[0] == 2**(relevant+1)-1, 'Incorrect unpruned tree size'
        saved = n[0]-n[15]
        assert saved >= 0
        phi = {b: sum((n[s]-n[s|b])/(4*math.comb(3,s.bit_count()))
                      for s in range(16) if not s&b) for b in TECHNIQUES}
        assert math.isclose(sum(phi.values()), saved, rel_tol=1e-12, abs_tol=1e-8)
        for b, technique in TECHNIQUES.items():
            pct = 100*phi[b]/saved if saved else None
            record = dict(sweep=sweep, x=x, seed=seed, technique=technique,
                          shapley_nodes=phi[b], total_saved_nodes=saved,
                          shapley_percent=pct if pct is not None else '')
            per_seed.append(record)
            by_shapley[x, technique].append(record)
        for mask, row in rows.items():
            by_mask[x, mask].append(row)
    masks = []
    for (x, mask), rows in sorted(by_mask.items()):
        nodes = describe([int(r['nodes']) for r in rows])
        times = describe([1000*float(r['seconds']) for r in rows])
        masks.append(dict(sweep=sweep, x=x, mask=mask,
                          enabled='+'.join(t for b,t in TECHNIQUES.items() if mask&b) or 'none',
                          seeds=len(rows), **{f'nodes_{k}':v for k,v in nodes.items() if k!='n'},
                          **{f'ms_{k}':v for k,v in times.items() if k!='n'}))
    shapley = []
    for (x, technique), rows in sorted(by_shapley.items(), key=lambda kv: (
            kv[0][0], list(TECHNIQUES.values()).index(kv[0][1]))):
        pcts = [r['shapley_percent'] for r in rows if r['shapley_percent']!='']
        nodes = describe([r['shapley_nodes'] for r in rows])
        p = describe(pcts) if pcts else {'n':0, 'mean':float('nan'), 'sd':float('nan')}
        shapley.append(dict(sweep=sweep, x=x, technique=technique,
                            seeds=len(rows), nonzero_savings_seeds=p['n'],
                            mean_percent=p['mean'], sd_percent=p['sd'],
                            mean_nodes=nodes['mean'], sd_nodes=nodes['sd']))
    return shapley, masks, per_seed


def number_rows(path):
    rows = read_rows(path)
    for row in rows:
        for key,value in row.items():
            try: row[key] = float(value)
            except ValueError: pass
    return rows


def configure_plotting():
    plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':10,
                         'axes.labelsize':10, 'axes.titlesize':12,
                         'axes.spines.top':False, 'axes.spines.right':False,
                         'figure.facecolor':'white', 'axes.facecolor':'white',
                         'svg.fonttype':'none', 'svg.hashsalt':'rtso-analysis',
                         'axes.grid':True, 'grid.color':'#d8dce3',
                         'grid.alpha':.7, 'grid.linewidth':.6})


def save(fig, directory, name, fmt):
    directory.mkdir(parents=True, exist_ok=True)
    # Stable SVG IDs and no generation date, so unchanged data produces a
    # stable figure with the same Matplotlib version.
    meta = {'Date':None} if fmt=='svg' else None
    fig.savefig(directory/f'{name}.{fmt}', dpi=180, bbox_inches='tight', metadata=meta)
    plt.close(fig)


def sweep_plot(rows, mode, quality, directory, fmt):
    fig, axs = plt.subplots(1,2,figsize=(10.8,4.1),layout='constrained')
    title_map={'iqr':'Median and interquartile range', 'mean_sd':'Mean ± sample SD',
               'p90':'90th percentile', 'max':'Maximum observed',
               'optimal':'Exact-optimum frequency', 'cv':'Coefficient of variation'}
    ylabel = ('Optimality gap (%)' if quality else 'Optimization runtime (ms)')
    if mode=='optimal': ylabel='Exact optimum found (%)'
    if mode=='cv': ylabel='Coefficient of variation (%)'
    for ax,sweep in zip(axs,('tests','functions')):
        for alg in HEURISTICS:
            data=sorted((r for r in rows if r['sweep']==sweep and r['algorithm']==alg),key=lambda r:r['size'])
            x=[r['size'] for r in data]
            lo=hi=None
            if mode=='iqr':
                y=[r['median'] for r in data];lo=[r['q25'] for r in data];hi=[r['q75'] for r in data]
            elif mode=='mean_sd':
                y=[r['mean'] for r in data];lo=[max(0,r['mean']-r['sd']) for r in data];hi=[r['mean']+r['sd'] for r in data]
            else:
                field={'p90':'q90','max':'max','optimal':'optimal_percent','cv':'cv_percent'}[mode]
                y=[r[field] for r in data]
            if lo is not None:
                if not quality and any(v<=0 for v in lo):
                    raise ValueError('Nonpositive lower bound for log-runtime plot')
                ax.fill_between(x,lo,hi,color=COLORS[alg],alpha=.14,linewidth=0)
            ax.plot(x,y,color=COLORS[alg],marker='o',markersize=4,linewidth=1.9,label=NAMES[alg])
        ax.set_xlabel('Number of '+sweep);ax.set_ylabel(ylabel)
        if quality:
            ax.set_title('Fixed F = 8, p = 30%' if sweep=='tests' else 'Fixed T = 14, p = 30%')
            ax.set_ylim(bottom=0,top=100 if mode=='optimal' else None)
        else:
            ax.set_title('Fixed F = 200, p = 10%' if sweep=='tests' else 'Fixed T = 1,000, p = 5%')
            ax.set_xscale('log',base=2)
            if mode!='cv': ax.set_yscale('log')
            else: ax.set_ylim(bottom=0)
            ticks=sorted({r['size'] for r in rows if r['sweep']==sweep})
            ax.set_xticks(ticks,[f'{int(t):,}' for t in ticks],rotation=30)
        ax.legend(loc='best',fontsize=8,frameon=True,framealpha=.9)
    fig.suptitle(('True optimality gap' if quality else 'Heuristic runtime')+' — '+title_map[mode],fontsize=14,fontweight='bold')
    prefix='optimality_gap' if quality else 'runtime'
    save(fig,directory,f'{prefix}_{mode}',fmt)


def ablation_axis(ax,sweep,rows):
    x=sorted({r['x'] for r in rows})
    ax.set_xlabel('Number of tests (F = floor(T/2), p = 30%)' if sweep=='size'
                  else 'Input coverage probability (T = 18, F = 9)')
    ax.set_xticks(x)
    if sweep=='density': ax.xaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    return x


def ablation_plots(shapley,masks,sweep,directory,fmt):
    prefix=f'ablation_{sweep}'
    fig,ax=plt.subplots(figsize=(7.9,4.6),layout='constrained')
    for technique in TECHNIQUES.values():
        data=sorted((r for r in shapley if r['technique']==technique),key=lambda r:r['x'])
        x=[r['x'] for r in data];y=[r['mean_percent'] for r in data]
        lo=[max(0,r['mean_percent']-r['sd_percent']) for r in data]
        hi=[min(100,r['mean_percent']+r['sd_percent']) for r in data]
        ax.fill_between(x,lo,hi,color=COLORS[technique],alpha=.14,linewidth=0)
        ax.plot(x,y,color=COLORS[technique],marker='o',linewidth=1.9,label=NAMES[technique])
    ablation_axis(ax,sweep,shapley)
    ax.set_ylabel('Share of avoided search nodes (%)');ax.set_ylim(0,100)
    ax.set_title('Shapley attribution — mean ± sample SD',fontweight='bold')
    ax.legend(fontsize=9);save(fig,directory,prefix+'_shapley',fmt)
    fig,ax=plt.subplots(figsize=(8.2,4.5),layout='constrained')
    xs=sorted({r['x'] for r in shapley});pos=list(range(len(xs)));bottom=[0.]*len(xs)
    for technique in TECHNIQUES.values():
        lookup={r['x']:r['mean_percent'] for r in shapley if r['technique']==technique}
        vals=[lookup[x] for x in xs]
        ax.bar(pos,vals,bottom=bottom,label=NAMES[technique],color=COLORS[technique],width=.75)
        for i,v in enumerate(vals):
            if v>=8: ax.text(i,bottom[i]+v/2,f'{v:.1f}%',ha='center',va='center',color='white',fontsize=9,fontweight='bold')
        bottom=[a+b for a,b in zip(bottom,vals)]
    ax.set_xticks(pos,[f'{int(x)}' if sweep=='size' else f'{100*x:.0f}%' for x in xs]);ax.set_ylim(0,100)
    ax.set_xlabel('Number of tests' if sweep=='size' else 'Input coverage probability')
    ax.set_ylabel('Share of avoided search nodes (%)');ax.set_title('Shapley attribution — relative contribution',fontweight='bold')
    ax.legend(loc='upper center',bbox_to_anchor=(.5,-.13),ncol=2,fontsize=9,frameon=False)
    save(fig,directory,prefix+'_shapley_stacked',fmt)
    fig,ax=plt.subplots(figsize=(7.9,4.6),layout='constrained')
    for mask,label,color in [(0,'No pruning','#d18432'),(15,'All pruning','#16846e')]:
        data=sorted((r for r in masks if r['mask']==mask),key=lambda r:r['x'])
        ax.plot([r['x'] for r in data],[r['nodes_median'] for r in data],marker='o',linewidth=2,color=color,label=label)
    ablation_axis(ax,sweep,masks);ax.set_yscale('log');ax.set_ylabel('Median search nodes visited (log scale)')
    ax.set_title('Search-tree size with and without pruning',fontweight='bold');ax.legend()
    save(fig,directory,prefix+'_nodes',fmt)
    fig,ax=plt.subplots(figsize=(8,4.7),layout='constrained')
    for mask,label,color in [(15,'All pruning','#253441')]+[(15^b,'Without '+NAMES[t].lower(),COLORS[t]) for b,t in TECHNIQUES.items()]:
        data=sorted((r for r in masks if r['mask']==mask),key=lambda r:r['x'])
        ax.plot([r['x'] for r in data],[r['nodes_median'] for r in data],marker='o',linewidth=1.8,color=color,label=label)
    ablation_axis(ax,sweep,masks);ax.set_yscale('log');ax.set_ylabel('Median nodes visited (log scale)')
    ax.set_title('Leave-one-out pruning analysis',fontweight='bold');ax.legend(fontsize=8)
    save(fig,directory,prefix+'_leave_one_out',fmt)
    # Timing results use the instrumented search loop only. They are not
    # interchangeable with the original repository's end-to-end timings.
    fig,ax=plt.subplots(figsize=(7.9,4.6),layout='constrained')
    for mask,label,color in [(0,'No pruning','#d18432'),(15,'All pruning','#16846e')]:
        data=sorted((r for r in masks if r['mask']==mask),key=lambda r:r['x'])
        ax.plot([r['x'] for r in data],[r['ms_median'] for r in data],marker='o',linewidth=2,color=color,label=label)
    ablation_axis(ax,sweep,masks);ax.set_yscale('log');ax.set_ylabel('Median instrumented search time (ms, log scale)')
    ax.set_title('Instrumented search time',fontweight='bold');ax.legend()
    save(fig,directory,prefix+'_search_time',fmt)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--benchmark-dir',type=Path,default=ROOT/'results'/'expanded')
    parser.add_argument('--raw-dir',type=Path,default=ANALYSIS/'data'/'raw')
    parser.add_argument('--summary-dir',type=Path,default=ANALYSIS/'data'/'summaries')
    parser.add_argument('--plot-dir',type=Path,default=ANALYSIS/'plots')
    parser.add_argument('--format',choices=['svg','png'],default='svg')
    parser.add_argument('--plot-only',action='store_true',help='Use saved summary CSVs rather than rereading raw data')
    args=parser.parse_args();s=args.summary_dir
    if not args.plot_only:
        write_rows(s/'runtime_summary.csv',benchmark_summaries(args.benchmark_dir))
        write_rows(s/'optimality_gap_summary.csv',benchmark_summaries(args.benchmark_dir,True))
        for sweep,fn in [('size','pruning_ablation_results.csv'),('density','density_ablation.csv')]:
            sh,masks,individual=ablation_summaries(args.raw_dir/fn,sweep)
            for suffix,rows in [('shapley',sh),('masks',masks),('shapley_by_seed',individual)]:
                write_rows(s/f'{sweep}_ablation_{suffix}.csv',rows)
    configure_plotting()
    runtime=number_rows(s/'runtime_summary.csv');quality=number_rows(s/'optimality_gap_summary.csv')
    for mode in ('iqr','mean_sd','cv'): sweep_plot(runtime,mode,False,args.plot_dir,args.format)
    for mode in ('iqr','mean_sd','p90','max','optimal'): sweep_plot(quality,mode,True,args.plot_dir,args.format)
    for sweep in ('size','density'):
        ablation_plots(number_rows(s/f'{sweep}_ablation_shapley.csv'),
                       number_rows(s/f'{sweep}_ablation_masks.csv'),sweep,args.plot_dir,args.format)
    print('Summaries:',s,'\nPlots:',args.plot_dir)

if __name__=='__main__': main()
